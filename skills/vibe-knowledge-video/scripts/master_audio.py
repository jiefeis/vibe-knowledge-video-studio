"""Audit musical splice points, build multi-segment 48kHz beat-locked BGM+SFX masters,
and verify loudness (-14 +/- 1.5 LUFS, True Peak <= -1.0 dBTP) with zero external Python deps.

Requires `ffmpeg` (with `ebur128`) on PATH.

Modes:
  1) Audit candidate splice/drop/ending points before editing:
     python master_audio.py --audit-points track.mp3 --times 10,231.135,426.411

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

SR = 48_000


def run_ffmpeg(args: list[str], *, input_bytes: bytes | None = None, check: bool = True) -> subprocess.CompletedProcess:
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", *args]
    return subprocess.run(cmd, input=input_bytes, capture_output=True, check=check)


def decode_48k_s16(path: Path, start_sec: float | None = None, dur_sec: float | None = None, audio_filter: str | None = None) -> array:
    args = ["-loglevel", "error"]
    if start_sec is not None:
        args.extend(["-ss", f"{start_sec:.6f}"])
    args.extend(["-i", str(path)])
    if dur_sec is not None:
        args.extend(["-t", f"{dur_sec:.6f}"])
    if audio_filter:
        args.extend(["-af", audio_filter])
    args.extend(["-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le", "-f", "s16le", "pipe:1"])
    raw = run_ffmpeg(args).stdout
    buf = array("h")
    buf.frombytes(raw)
    return buf


def encode_wav_s16(path: Path, floats_lr: array, ceil_db: float = -1.6) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ceil = 10.0 ** (ceil_db / 20.0)
    knee = ceil * 0.78
    span = max(1e-6, ceil - knee)
    out = array("h", [0]) * len(floats_lr)
    for i, v in enumerate(floats_lr):
        av = abs(v)
        if av > knee:
            v = math.copysign(knee + span * math.tanh((av - knee) / span), v)
        s = int(round(v * 32767.0))
        if s > 32767:
            s = 32767
        elif s < -32768:
            s = -32768
        out[i] = s
    run_ffmpeg(
        ["-loglevel", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "pipe:0", "-c:a", "pcm_s16le", str(path)],
        input_bytes=out.tobytes(),
    )


def measure_ebur128(path: Path) -> dict[str, float]:
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-i", str(path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    txt = res.stderr
    short_vals = [float(x) for x in re.findall(r"\bS:\s*([-\d.]+)", txt) if float(x) > -65.0]
    idx = txt.rfind("Summary:")
    summary = txt[idx:] if idx != -1 else txt
    m_i = re.search(r"I:\s*([-\d.]+)\s*LUFS", summary)
    m_lra = re.search(r"LRA:\s*([-\d.]+)\s*LU", summary)
    m_tp = re.search(r"Peak:\s*([-\d.]+)\s*dBFS", summary)
    if not (m_i and m_lra and m_tp):
        raise RuntimeError(f"Could not parse ebur128 output for {path}")
    return {
        "integrated_lufs": float(m_i.group(1)),
        "lra_lu": float(m_lra.group(1)),
        "true_peak_dbtp": float(m_tp.group(1)),
        "short_term_min_lufs": min(short_vals) if short_vals else -70.0,
        "short_term_max_lufs": max(short_vals) if short_vals else -70.0,
    }


def rms_dbfs(samples_s16: array, s0: int, s1: int) -> float:
    s0 = max(0, s0)
    s1 = min(len(samples_s16) // 2, s1)
    if s1 <= s0:
        return -90.0
    acc = 0.0
    count = (s1 - s0) * 2
    for i in range(s0 * 2, s1 * 2):
        v = samples_s16[i] / 32768.0
        acc += v * v
    rms = math.sqrt(acc / max(1, count))
    return 20.0 * math.log10(max(rms, 1e-6))


def audit_points(track: Path, times: list[float], window_sec: float) -> None:
    print(f"Auditing {track} (+/- {window_sec:.1f}s around {len(times)} candidate points):")
    for t in times:
        s_start = max(0.0, t - window_sec)
        dur = (t - s_start) + window_sec
        pcm = decode_48k_s16(track, start_sec=s_start, dur_sec=dur)
        pivot = int(round((t - s_start) * SR))
        step = int(round(0.25 * SR))
        before_db = rms_dbfs(pcm, max(0, pivot - 4 * step), pivot)
        after_db = rms_dbfs(pcm, pivot, min(len(pcm) // 2, pivot + 4 * step))
        delta = after_db - before_db
        bins = []
        for k in range(-4, 4):
            db = rms_dbfs(pcm, pivot + k * step, pivot + (k + 1) * step)
            bins.append(f"{db:5.1f}")
        print(f"  t={t:7.3f}s | -1s={before_db:6.1f} dBFS -> +1s={after_db:6.1f} dBFS (delta={delta:+5.1f} dB) | 0.25s profile: [{' '.join(bins)}]")


def smooth_dip_db(sec: float, t0: float, t1: float, depth_db: float, ramp: float = 0.08) -> float:
    if sec < t0 - ramp or sec > t1 + ramp:
        return 0.0
    if sec < t0:
        return depth_db * 0.5 * (1.0 - math.cos(math.pi * (sec - (t0 - ramp)) / ramp))
    if sec <= t1:
        return depth_db
    return depth_db * 0.5 * (1.0 + math.cos(math.pi * (sec - t1) / ramp))


def verify_zero_offset(ref_s16: array, check_wav: Path, probe_sec: float = 2.0) -> int:
    chk = decode_48k_s16(check_wav, dur_sec=probe_sec + 2.0)
    s0 = int(round(probe_sec * SR))
    s1 = min(s0 + SR, len(ref_s16) // 2 - 80, len(chk) // 2 - 80)
    if s1 <= s0 + 1000:
        return 0
    a = [ref_s16[2 * i] for i in range(s0, s1)]
    best_lag, best_val = 0, -1e30
    for lag in range(-60, 61):
        acc = 0.0
        for j in range(0, len(a), 4):
            acc += a[j] * chk[2 * (s0 + j + lag)]
        if acc > best_val:
            best_val = acc
            best_lag = lag
    r_lag, r_val = best_lag, -1e30
    for lag in range(best_lag - 6, best_lag + 7):
        acc = 0.0
        for j in range(len(a)):
            acc += a[j] * chk[2 * (s0 + j + lag)]
        if acc > r_val:
            r_val = acc
            r_lag = lag
    return r_lag


def build_from_spec(spec_path: Path, out_bgm: Path, out_mix: Path | None, reanalyze_out: Path | None) -> None:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    base_dir = spec_path.parent
    fps = float(spec.get("fps", 30.0))
    total_sec = float(spec.get("duration_sec", 60.0))
    n_total = int(round(total_sec * SR))
    target_lufs = float(spec.get("target_lufs", -14.0))
    ceil_db = float(spec.get("ceiling_dbtp", -1.6))
    source_path = (base_dir / spec["source_bgm"]).resolve() if not Path(spec["source_bgm"]).is_absolute() else Path(spec["source_bgm"])
    inv = 1.0 / 32768.0

    # Assemble 1 or more segments with equal-power beat-aligned crossfades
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

        pad_before = min(xfade, src_start) if idx > 0 else 0.0
        pcm = decode_48k_s16(source_path, start_sec=src_start - pad_before, dur_sec=seg_dur + pad_before + 0.05, audio_filter=af)
        if len(segments) == 1 and out_start == 0.0 and not af:
            single_segment_ref = pcm

        out_sample_start = int(round((out_start - pad_before) * SR))
        n_xfade = int(round(xfade * SR))
        n_seg = int(round((seg_dur + pad_before) * SR))
        max_avail = min(n_seg, len(pcm) // 2)

        for s in range(max_avail):
            dst = out_sample_start + s
            if dst < 0 or dst >= n_total:
                continue
            w_in = 1.0
            if n_xfade > 0 and s < n_xfade:
                # Equal-power crossfade: sin/cos preserves constant perceived loudness across splice
                theta = (s / n_xfade) * (math.pi * 0.5)
                w_in = math.sin(theta)
                w_prev = math.cos(theta)
                bgm[2 * dst] *= w_prev
                bgm[2 * dst + 1] *= w_prev
            elif idx > 0 and s >= n_xfade:
                bgm[2 * dst] = 0.0
                bgm[2 * dst + 1] = 0.0
            bgm[2 * dst] += pcm[2 * s] * inv * gain_lin * w_in
            bgm[2 * dst + 1] += pcm[2 * s + 1] * inv * gain_lin * w_in

    # Apply smooth dynamic ducking windows and fade-in / fade-out
    ducks = spec.get("ducks", [])
    fade_in = float(spec.get("fade_in_sec", 0.10))
    fade_out_start = float(spec.get("fade_out_start_sec", max(0.0, total_sec - 1.8)))
    block = 48
    n_blocks = n_total // block
    for b in range(n_blocks):
        sec = (b + 0.5) * block / SR
        db = 0.0
        for d in ducks:
            db += smooth_dip_db(sec, float(d["start_sec"]), float(d["end_sec"]), float(d["depth_db"]), float(d.get("ramp_sec", 0.08)))
        g = 10.0 ** (db / 20.0)
        if fade_in > 0 and sec < fade_in:
            g *= 0.5 * (1.0 - math.cos(math.pi * sec / fade_in))
        if fade_out_start < total_sec and sec > fade_out_start:
            u = min(1.0, (sec - fade_out_start) / (total_sec - fade_out_start))
            g *= 0.5 * (1.0 + math.cos(math.pi * u))
        base = b * block * 2
        for k in range(block * 2):
            bgm[base + k] *= g

    # Calibrate BGM-only WAV cleanly
    encode_wav_s16(out_bgm, bgm, ceil_db=ceil_db)
    m0 = measure_ebur128(out_bgm)
    bgm_target = target_lufs - (0.3 if spec.get("sfx") else 0.0)
    if abs(m0["integrated_lufs"] - bgm_target) > 0.15:
        mk = 10.0 ** ((bgm_target - m0["integrated_lufs"]) / 20.0)
        for i in range(len(bgm)):
            bgm[i] *= mk
        encode_wav_s16(out_bgm, bgm, ceil_db=ceil_db)
        m0 = measure_ebur128(out_bgm)
    print(f"BGM master {out_bgm}: I={m0['integrated_lufs']:.2f} LUFS, LRA={m0['lra_lu']:.2f} LU, TP={m0['true_peak_dbtp']:.2f} dBTP")

    if single_segment_ref is not None:
        lag = verify_zero_offset(single_segment_ref, out_bgm)
        print(f"Zero-offset verification (48kHz xcorr): {lag} samples ({lag / SR * 1000:.3f} ms)")
        if lag != 0:
            raise RuntimeError(f"Non-zero waveform offset detected: {lag} samples")

    if reanalyze_out is not None:
        analyzer = Path(__file__).with_name("analyze_beats.py")
        subprocess.run(
            [sys.executable, str(analyzer), str(out_bgm), "--fps", str(fps), "--out", str(reanalyze_out)],
            check=True,
        )

    # Mix SFX cues if requested
    if out_mix is not None:
        mix = array("f", bgm)
        sfx_cache: dict[Path, array] = {}
        sfx_list = spec.get("sfx", [])
        for cue in sfx_list:
            sfx_p = (base_dir / cue["file"]).resolve() if not Path(cue["file"]).is_absolute() else Path(cue["file"])
            if sfx_p not in sfx_cache:
                sfx_cache[sfx_p] = decode_48k_s16(sfx_p)
            wav = sfx_cache[sfx_p]
            start_sample = int(round((float(cue["frame"]) / fps) * SR))
            vol = float(cue.get("volume", 0.45))
            base = start_sample * 2
            if base < 0:
                continue
            limit = min(len(wav), len(mix) - base)
            for k in range(limit):
                mix[base + k] += wav[k] * inv * vol

        encode_wav_s16(out_mix, mix, ceil_db=ceil_db)
        mm = measure_ebur128(out_mix)
        if abs(mm["integrated_lufs"] - target_lufs) > 0.2:
            mk = 10.0 ** ((target_lufs - mm["integrated_lufs"]) / 20.0)
            for i in range(len(mix)):
                mix[i] *= mk
            encode_wav_s16(out_mix, mix, ceil_db=ceil_db)
            mm = measure_ebur128(out_mix)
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

    parser.error("Provide either --audit-points or --spec")


if __name__ == "__main__":
    main()
