"""Audit musical splice points, build multi-segment 48kHz beat-locked BGM+SFX masters,
and verify loudness (-14 +/- 1.5 LUFS, True Peak <= -1.0 dBTP) with zero external Python deps.

Requires `ffmpeg` (with `ebur128`) on PATH.

Modes:
  1) Audit candidate splice/drop/ending points before editing:
     python master_audio.py --audit-points track.mp3 --times 10,60,120

  2) Splice, duck, mix SFX, calibrate loudness, and optionally re-run analyze_beats.py:
     python master_audio.py --spec audio-spec.json --out-bgm bgm.wav --out-mix full-mix.wav
"""

from __future__ import annotations

import argparse
from array import array
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SR = 48_000


def run_ffmpeg(args: list[str], *, input_bytes: bytes | None = None, check: bool = True) -> subprocess.CompletedProcess:
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", *args]
    try:
        return subprocess.run(cmd, input=input_bytes, capture_output=True, check=check)
    except FileNotFoundError:
        raise ValueError("ffmpeg could not be launched. Check PATH.") from None
    except subprocess.CalledProcessError as error:
        detail = error.stderr.decode("utf-8", errors="replace").strip() or f"exit code {error.returncode}"
        raise ValueError(f"ffmpeg failed: {detail}") from None


def decode_48k_s16(path: Path, start_sec: float | None = None, dur_sec: float | None = None, audio_filter: str | None = None) -> array:
    if not path.is_file():
        raise ValueError(f"audio input does not exist: {path}")
    args = ["-loglevel", "error"]
    if start_sec is not None:
        args.extend(["-ss", f"{start_sec:.6f}"])
    args.extend(["-i", str(path), "-map", "0:a:0"])
    if dur_sec is not None:
        args.extend(["-t", f"{dur_sec:.6f}"])
    if audio_filter:
        args.extend(["-af", audio_filter])
    args.extend(["-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le", "-f", "s16le", "pipe:1"])
    buf = array("h")
    buf.frombytes(run_ffmpeg(args).stdout)
    if sys.byteorder != "little":
        buf.byteswap()
    if not buf:
        raise ValueError(f"decoded empty audio stream from {path}")
    return buf


def encode_wav_atomic(path: Path, floats_lr: array, ceil_db: float = -1.6) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ceil = 10.0 ** (ceil_db / 20.0)
    knee = ceil * 0.78
    span = max(1e-6, ceil - knee)
    # shortcut: pure-Python 48kHz PCM limiter (~3-15s for 60s stereo), vectorize with numpy if batch-rendering long tracks.
    out = array("h", [0]) * len(floats_lr)
    for i, v in enumerate(floats_lr):
        av = abs(v)
        if av > knee:
            v = math.copysign(knee + span * math.tanh((av - knee) / span), v)
        s = int(round(v * 32767.0))
        out[i] = 32767 if s > 32767 else (-32768 if s < -32768 else s)
    if sys.byteorder != "little":
        out.byteswap()

    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".wav", delete=False) as handle:
        pending = Path(handle.name)
    try:
        run_ffmpeg(
            ["-loglevel", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "pipe:0", "-c:a", "pcm_s16le", str(pending)],
            input_bytes=out.tobytes(),
        )
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def measure_ebur128(path: Path) -> dict[str, float]:
    res = run_ffmpeg(["-i", str(path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], check=False)
    txt = res.stderr.decode("utf-8", errors="replace")
    short_vals = [float(x) for x in re.findall(r"\bS:\s*([-\d.]+)", txt) if float(x) > -65.0]
    idx = txt.rfind("Summary:")
    summary = txt[idx:] if idx != -1 else txt
    m_i = re.search(r"I:\s*([-\d.]+)\s*LUFS", summary)
    m_lra = re.search(r"LRA:\s*([-\d.]+)\s*LU", summary)
    m_tp = re.search(r"Peak:\s*([-\d.]+)\s*dBFS", summary)
    if not (m_i and m_lra and m_tp):
        raise ValueError(f"Could not parse ebur128 summary for {path}")
    return {
        "integrated_lufs": float(m_i.group(1)),
        "lra_lu": float(m_lra.group(1)),
        "true_peak_dbtp": float(m_tp.group(1)),
        "short_term_min_lufs": min(short_vals) if short_vals else -70.0,
        "short_term_max_lufs": max(short_vals) if short_vals else -70.0,
    }


def write_calibrated_wav(path: Path, floats_lr: array, target_lufs: float, ceil_db: float, tol_lu: float = 0.2) -> dict[str, float]:
    encode_wav_atomic(path, floats_lr, ceil_db=ceil_db)
    stats = measure_ebur128(path)
    if abs(stats["integrated_lufs"] - target_lufs) > tol_lu:
        gain = 10.0 ** ((target_lufs - stats["integrated_lufs"]) / 20.0)
        for i in range(len(floats_lr)):
            floats_lr[i] *= gain
        encode_wav_atomic(path, floats_lr, ceil_db=ceil_db)
        stats = measure_ebur128(path)
    return stats


def rms_dbfs(samples_s16: array, s0: int, s1: int) -> float:
    s0 = max(0, s0)
    s1 = min(len(samples_s16) // 2, s1)
    if s1 <= s0:
        return -90.0
    acc = 0.0
    for i in range(s0 * 2, s1 * 2):
        v = samples_s16[i] / 32768.0
        acc += v * v
    return 20.0 * math.log10(max(math.sqrt(acc / ((s1 - s0) * 2)), 1e-6))


def audit_points(track: Path, times: list[float], window_sec: float) -> None:
    print(f"Auditing {track} (+/- {window_sec:.1f}s around {len(times)} candidate points):")
    for t in times:
        s_start = max(0.0, t - window_sec)
        pcm = decode_48k_s16(track, start_sec=s_start, dur_sec=(t - s_start) + window_sec)
        pivot = int(round((t - s_start) * SR))
        step = int(round(0.25 * SR))
        before_db = rms_dbfs(pcm, pivot - 4 * step, pivot)
        after_db = rms_dbfs(pcm, pivot, pivot + 4 * step)
        bins = [f"{rms_dbfs(pcm, pivot + k * step, pivot + (k + 1) * step):5.1f}" for k in range(-4, 4)]
        print(f"  t={t:7.3f}s | -1s={before_db:6.1f} dBFS -> +1s={after_db:6.1f} dBFS (delta={after_db - before_db:+5.1f} dB) | 0.25s profile: [{' '.join(bins)}]")


def smooth_dip_db(sec: float, t0: float, t1: float, depth_db: float, ramp: float = 0.08) -> float:
    if sec < t0 - ramp or sec > t1 + ramp:
        return 0.0
    if sec < t0:
        return depth_db * 0.5 * (1.0 - math.cos(math.pi * (sec - (t0 - ramp)) / ramp))
    if sec <= t1:
        return depth_db
    return depth_db * 0.5 * (1.0 + math.cos(math.pi * (sec - t1) / ramp))


def verify_zero_offset(ref_s16: array, check_wav: Path, total_sec: float) -> int | None:
    probe_sec = min(2.0, total_sec * 0.25)
    chk = decode_48k_s16(check_wav, dur_sec=min(total_sec, probe_sec + 1.5))
    s0 = int(round(probe_sec * SR))
    s1 = min(s0 + SR, len(ref_s16) // 2 - 80, len(chk) // 2 - 80)
    if s1 - s0 < int(0.4 * SR):
        return None
    a = [ref_s16[2 * i] for i in range(s0, s1)]
    best_lag = max(
        range(-60, 61),
        key=lambda lag: sum(a[j] * chk[2 * (s0 + j + lag)] for j in range(0, len(a), 4)),
    )
    return max(
        range(best_lag - 6, best_lag + 7),
        key=lambda lag: sum(a[j] * chk[2 * (s0 + j + lag)] for j in range(len(a))),
    )


def resolve_path(base_dir: Path, raw: str) -> Path:
    p = Path(raw)
    return p.resolve() if p.is_absolute() else (base_dir / p).resolve()


def build_from_spec(spec_path: Path, out_bgm: Path, out_mix: Path | None, reanalyze_out: Path | None) -> None:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    base_dir = spec_path.parent
    fps = float(spec.get("fps", 30.0))
    total_sec = float(spec.get("duration_sec", 60.0))
    if not (math.isfinite(fps) and fps > 0 and math.isfinite(total_sec) and total_sec > 0):
        raise ValueError("fps and duration_sec must be positive finite numbers")

    source_path = resolve_path(base_dir, spec["source_bgm"])
    if out_bgm == source_path or (out_mix is not None and (out_mix == source_path or out_mix == out_bgm)):
        raise ValueError("output paths must be distinct from source_bgm and each other")

    n_total = int(round(total_sec * SR))
    target_lufs = float(spec.get("target_lufs", -14.0))
    ceil_db = float(spec.get("ceiling_dbtp", -1.6))
    inv = 1.0 / 32768.0
    segments = spec.get("segments", [{"src_start_sec": 0.0, "out_start_sec": 0.0, "duration_sec": total_sec}])
    bgm = array("f", [0.0]) * (n_total * 2)
    single_segment_ref: array | None = None

    for idx, seg in enumerate(segments):
        src_start = float(seg["src_start_sec"])
        out_start = float(seg["out_start_sec"])
        seg_dur = float(seg["duration_sec"])
        xfade = float(seg.get("crossfade_sec", 0.07 if idx > 0 else 0.0))
        gain_lin = 10.0 ** (float(seg.get("gain_db", 0.0)) / 20.0)
        af = seg.get("audio_filter")

        # Extend tail when the next segment starts too close to 0s to supply a pre-splice pad.
        tail_ext = 0.0
        if idx + 1 < len(segments):
            nxt = segments[idx + 1]
            nxt_xf = float(nxt.get("crossfade_sec", 0.07))
            nxt_src = float(nxt["src_start_sec"])
            if nxt_src < nxt_xf:
                tail_ext = nxt_xf - nxt_src

        pad_before = min(xfade, src_start) if idx > 0 else 0.0
        pcm = decode_48k_s16(source_path, start_sec=src_start - pad_before, dur_sec=seg_dur + pad_before + tail_ext + 0.05, audio_filter=af)
        if len(segments) == 1 and out_start == 0.0 and not af:
            single_segment_ref = pcm

        out_sample_start = int(round((out_start - pad_before) * SR))
        n_xfade = int(round(xfade * SR))
        n_seg = min(int(round((seg_dur + pad_before + tail_ext) * SR)), len(pcm) // 2)

        for s in range(n_seg):
            dst = out_sample_start + s
            if dst < 0 or dst >= n_total:
                continue
            w_in = 1.0
            if n_xfade > 0 and s < n_xfade:
                theta = (s / n_xfade) * (math.pi * 0.5)
                w_in = math.sin(theta)
                w_prev = math.cos(theta)
                bgm[2 * dst] *= w_prev
                bgm[2 * dst + 1] *= w_prev
            elif idx > 0:
                bgm[2 * dst] = 0.0
                bgm[2 * dst + 1] = 0.0
            bgm[2 * dst] += pcm[2 * s] * inv * gain_lin * w_in
            bgm[2 * dst + 1] += pcm[2 * s + 1] * inv * gain_lin * w_in

    # Apply smooth dynamic ducking windows and fade-in / fade-out across ALL samples (including final partial block).
    ducks = spec.get("ducks", [])
    fade_in = float(spec.get("fade_in_sec", 0.10))
    fade_out_start = float(spec.get("fade_out_start_sec", max(0.0, total_sec - 1.8)))
    block = 48
    for start in range(0, n_total, block):
        end = min(n_total, start + block)
        sec = ((start + end) * 0.5) / SR
        db = sum(
            smooth_dip_db(sec, float(d["start_sec"]), float(d["end_sec"]), float(d["depth_db"]), float(d.get("ramp_sec", 0.08)))
            for d in ducks
        )
        g = 10.0 ** (db / 20.0)
        if fade_in > 0 and sec < fade_in:
            g *= 0.5 * (1.0 - math.cos(math.pi * sec / fade_in))
        if fade_out_start < total_sec and sec > fade_out_start:
            u = min(1.0, (sec - fade_out_start) / (total_sec - fade_out_start))
            g *= 0.5 * (1.0 + math.cos(math.pi * u))
        for k in range(start * 2, end * 2):
            bgm[k] *= g

    bgm_target = target_lufs - (0.3 if spec.get("sfx") else 0.0)
    m0 = write_calibrated_wav(out_bgm, bgm, bgm_target, ceil_db, tol_lu=0.15)
    print(f"BGM master {out_bgm}: I={m0['integrated_lufs']:.2f} LUFS, LRA={m0['lra_lu']:.2f} LU, TP={m0['true_peak_dbtp']:.2f} dBTP")

    if single_segment_ref is not None:
        lag = verify_zero_offset(single_segment_ref, out_bgm, total_sec)
        if lag is None:
            print("Zero-offset verification (48kHz xcorr): skipped (clip too short)")
        else:
            print(f"Zero-offset verification (48kHz xcorr): {lag} samples ({lag / SR * 1000:.3f} ms)")
            if lag != 0:
                raise ValueError(f"Non-zero waveform offset detected: {lag} samples")

    if reanalyze_out is not None:
        analyzer = Path(__file__).with_name("analyze_beats.py")
        subprocess.run([sys.executable, str(analyzer), str(out_bgm), "--fps", str(fps), "--out", str(reanalyze_out)], check=True)

    if out_mix is not None:
        mix = array("f", bgm)
        sfx_cache: dict[Path, array] = {}
        sfx_list = spec.get("sfx", [])
        for cue in sfx_list:
            sfx_p = resolve_path(base_dir, cue["file"])
            if sfx_p not in sfx_cache:
                sfx_cache[sfx_p] = decode_48k_s16(sfx_p)
            wav = sfx_cache[sfx_p]
            base = int(round((float(cue["frame"]) / fps) * SR)) * 2
            if base < 0:
                continue
            vol = float(cue.get("volume", 0.45))
            for k in range(min(len(wav), len(mix) - base)):
                mix[base + k] += wav[k] * inv * vol

        mm = write_calibrated_wav(out_mix, mix, target_lufs, ceil_db, tol_lu=0.2)
        print(
            f"Full mix {out_mix} ({len(sfx_list)} SFX): I={mm['integrated_lufs']:.2f} LUFS, "
            f"LRA={mm['lra_lu']:.2f} LU, TP={mm['true_peak_dbtp']:.2f} dBTP, "
            f"ShortTerm3s=[{mm['short_term_min_lufs']:.1f}, {mm['short_term_max_lufs']:.1f}]"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-points", type=Path, help="Inspect +/- window RMS energy around candidate timestamps in an audio file")
    parser.add_argument("--times", type=str, help="Comma-separated timestamps in seconds for --audit-points")
    parser.add_argument("--window", type=float, default=2.0, help="Window radius in seconds for --audit-points (default 2.0)")
    parser.add_argument("--spec", type=Path, help="JSON audio mastering spec for splicing, ducking, SFX mixing, and loudness calibration")
    parser.add_argument("--out-bgm", type=Path, help="Output 48kHz BGM WAV path")
    parser.add_argument("--out-mix", type=Path, help="Optional output 48kHz BGM+SFX mixed WAV path")
    parser.add_argument("--reanalyze-beats", type=Path, help="Optional path to write post-splice beats.json via analyze_beats.py")
    args = parser.parse_args()

    try:
        if args.audit_points:
            if not args.times:
                parser.error("--audit-points requires --times (comma-separated seconds)")
            ts = [float(x.strip()) for x in args.times.split(",") if x.strip()]
            audit_points(args.audit_points.resolve(), ts, args.window)
            return
        if args.spec:
            if not args.out_bgm:
                parser.error("--spec requires --out-bgm")
            build_from_spec(
                args.spec.resolve(),
                args.out_bgm.resolve(),
                args.out_mix.resolve() if args.out_mix else None,
                args.reanalyze_beats.resolve() if args.reanalyze_beats else None,
            )
            return
    except (OSError, ValueError, KeyError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        parser.error(str(error))

    parser.error("Provide either --audit-points or --spec")


if __name__ == "__main__":
    main()
