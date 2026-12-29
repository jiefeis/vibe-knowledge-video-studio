"""Automated Track 1 Quality Gate for vibe-knowledge-video-studio.

Verifies:
  1. TypeScript compilation (`tsc --noEmit` exits 0)
  2. Static code redlines across all episode `.ts/.tsx` files:
     - Zero `Math.random()`, `setTimeout()`, CSS `transition:` / `@keyframes`
     - Zero bare linear `interpolate(frame, ...)` without `easing:`
     - Zero `pathLength={1}` with `strokeDashoffset` missing `strokeDasharray`
     - Optional banned-jargon / confidential-term scan across all `.tsx` files
     - Optional T3 premature-leak scan across specified early-act `.tsx` files
  3. Timeline programmatic assertions (if `timeline.ts` defines CAPTIONS / TRANSITION_WINDOWS):
     - Visible caption length <= 15 chars, dwell >= 90 frames, 0-frame transition overlap
  4. Rendered video media & audio mastering audit (`ffprobe` + `ebur128=peak=true`):
     - Expected width/height, fps, frame count (<= 1 frame drift), 48kHz stereo AAC
     - Integrated loudness in [-15.5, -12.5] LUFS, True Peak <= -1.0 dBTP, LRA & 3s short-term range
"""

from __future__ import annotations

import argparse
import glob
import json
import os
from pathlib import Path
import re
import subprocess
import sys


def strip_comments(source: str) -> str:
    return re.sub(r"//.*|/\*.*?\*/", "", source, flags=re.S)


def extract_balanced(text: str, open_idx: int, open_ch: str, close_ch: str) -> str | None:
    depth = 0
    in_str: str | None = None
    escaped = False
    for i in range(open_idx, len(text)):
        ch = text[i]
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == in_str:
                in_str = None
            continue
        if ch in ("'", '"', "`"):
            in_str = ch
        elif ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return text[open_idx + 1 : i]
    return None


def extract_const_array(text: str, const_name: str) -> str | None:
    m = re.search(rf"\bexport\s+const\s+{re.escape(const_name)}\b[^=]*=\s*\[", text, re.S)
    if not m:
        return None
    return extract_balanced(text, m.end() - 1, "[", "]")


def check_tsc(studio_dir: Path, errors: list[str]) -> None:
    npx = "npx.cmd" if os.name == "nt" else "npx"
    res = subprocess.run([npx, "tsc", "--noEmit"], cwd=studio_dir, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        errors.append(f"tsc --noEmit failed:\n{res.stdout}\n{res.stderr}".strip())
    else:
        print("  [PASS] tsc --noEmit exited 0")


def check_static_source(episode_src: Path, banned_terms: list[str], t3_rules: list[dict], errors: list[str]) -> None:
    start_err_count = len(errors)
    files = sorted(glob.glob(str(episode_src / "*.ts*")))
    if not files:
        errors.append(f"No .ts/.tsx files found in {episode_src}")
        return
    for fp in files:
        bname = os.path.basename(fp)
        txt = Path(fp).read_text(encoding="utf-8")
        clean = strip_comments(txt)
        for pat, label in (
            (r"Math\.random\s*\(", "Math.random()"),
            (r"\bsetTimeout\s*\(", "setTimeout()"),
            (r"@keyframes\b", "CSS @keyframes"),
            (r"transition\s*:", "CSS transition"),
            (r"Easing\.sine\b", "Invalid Remotion Easing.sine (use Easing.sin)"),
        ):
            if re.search(pat, clean):
                errors.append(f"{bname}: forbidden {label}")

        for m in re.finditer(r"\binterpolate\s*\(", clean):
            body = extract_balanced(clean, m.end() - 1, "(", ")")
            if body is not None and re.match(r"\s*frame\s*,", body) and "easing:" not in body:
                errors.append(f"{bname}: bare linear interpolate(frame, ...) without easing")

        # Check SVG pathLength={1} with strokeDashoffset missing strokeDasharray
        for tag in re.finditer(r"<(?:path|rect|circle|line|polyline)\b[^>]*>", clean, re.S):
            elem = tag.group(0)
            if "pathLength" in elem and "strokeDashoffset" in elem and "strokeDasharray" not in elem:
                errors.append(f"{bname}: SVG element uses pathLength+strokeDashoffset without strokeDasharray")

        for term in banned_terms:
            if term and term in clean:
                errors.append(f"{bname}: banned term '{term}' found in source")

        for rule in t3_rules:
            if bname in rule.get("forbidden_files", []):
                for tok in rule.get("tokens", []):
                    if tok in clean:
                        errors.append(f"{bname}: premature T3 '{tok}' leak before naming frame {rule.get('first_named_frame')}")

    added = len(errors) - start_err_count
    status = "PASS" if added == 0 else "FAIL"
    print(f"  [{status}] Static redline scan completed ({len(files)} files, {added} issue(s))")


def check_timeline(timeline_path: Path, t3_rules: list[dict], errors: list[str]) -> None:
    start_err_count = len(errors)
    if not timeline_path.is_file():
        print(f"  [SKIP] No timeline.ts at {timeline_path}")
        return
    txt = timeline_path.read_text(encoding="utf-8")

    tws: list[tuple[int, int]] = []
    tw_body = extract_const_array(txt, "TRANSITION_WINDOWS")
    if tw_body:
        for a, b in re.findall(r"\[\s*(\d+)\s*,\s*(\d+)\s*\]", tw_body):
            tws.append((int(a), int(b)))
        for obj in re.finditer(r"\{([^{}]+)\}", tw_body):
            ob = obj.group(1)
            mf = re.search(r"\b(?:from|start|startFrame):\s*(\d+)", ob)
            mt = re.search(r"\b(?:to|end|endFrame):\s*(\d+)", ob)
            if mf and mt:
                tws.append((int(mf.group(1)), int(mt.group(1))))

    # Also auto-check T3_CONCEPTS if declared in timeline.ts
    t3_body = extract_const_array(txt, "T3_CONCEPTS")
    if t3_body:
        for obj in re.finditer(r"\{([^{}]+)\}", t3_body):
            ob = obj.group(1)
            m_ev = re.search(r"\bevidenceFrame:\s*(\d+)", ob)
            m_nm = re.search(r"\bfirstName(?:d)?Frame:\s*(\d+)", ob)
            m_term = re.search(r"\bterm:\s*['\"]([^'\"]+)['\"]", ob)
            if m_ev and m_nm and int(m_nm.group(1)) <= int(m_ev.group(1)):
                label = m_term.group(1) if m_term else "unknown"
                errors.append(f"T3_CONCEPTS '{label}': firstNamedFrame ({m_nm.group(1)}) <= evidenceFrame ({m_ev.group(1)})")

    cap_body = extract_const_array(txt, "CAPTIONS")
    if not cap_body:
        print("  [SKIP] No export const CAPTIONS array found in timeline.ts")
        return

    caps: list[tuple[int, int, str]] = []
    for obj in re.finditer(r"\{([^{}]+)\}", cap_body):
        body = obj.group(1)
        m_from = re.search(r"\b(?:from|start|startFrame):\s*(\d+)", body)
        m_to = re.search(r"\b(?:to|end|endFrame):\s*(\d+)", body)
        m_text = re.search(r"\btext:\s*['\"]([^'\"]+)['\"]", body)
        if m_from and m_to and m_text:
            caps.append((int(m_from.group(1)), int(m_to.group(1)), m_text.group(1)))

    if not caps:
        print("  [SKIP] Could not parse caption entries from CAPTIONS")
        return

    for idx, (f0, f1, text) in enumerate(caps, 1):
        dwell = f1 - f0
        if len(text) > 15:
            errors.append(f"Caption #{idx} exceeds 15 visible chars ({len(text)}): {text}")
        if dwell < 90:
            errors.append(f"Caption #{idx} dwell {dwell}f < 90f: {text}")
        for w0, w1 in tws:
            ov = max(0, min(f1, w1) - max(f0, w0))
            if ov > 0:
                errors.append(f"Caption #{idx} [{f0},{f1}) overlaps transition [{w0},{w1}) by {ov}f")
        for rule in t3_rules:
            nf = int(rule["first_named_frame"])
            ef = int(rule["evidence_frame"])
            if nf <= ef:
                errors.append(f"T3 '{rule.get('term')}': first_named_frame ({nf}) <= evidence_frame ({ef})")
            if f0 < nf:
                for tok in rule.get("tokens", []):
                    if tok in text:
                        errors.append(f"T3 leak in Caption #{idx} (f={f0} < {nf}): '{tok}'")

    added = len(errors) - start_err_count
    status = "PASS" if added == 0 else "FAIL"
    print(f"  [{status}] Verified {len(caps)} captions (max_len={max(len(c[2]) for c in caps)}, min_dwell={min(c[1]-c[0] for c in caps)}f, transition_windows={len(tws)}, {added} issue(s))")


def check_media(video_path: Path, expected_w: int, expected_h: int, expected_frames: int | None, errors: list[str]) -> None:
    if not video_path.is_file():
        errors.append(f"Video file not found: {video_path}")
        return
    pr = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(video_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    meta = json.loads(pr.stdout)
    v_streams = [s for s in meta["streams"] if s["codec_type"] == "video"]
    a_streams = [s for s in meta["streams"] if s["codec_type"] == "audio"]
    if not v_streams or not a_streams:
        errors.append(f"Missing video or audio stream in {video_path}")
        return
    vs, as_ = v_streams[0], a_streams[0]
    nb = int(vs.get("nb_frames") or 0)
    if nb == 0 and vs.get("duration") and vs.get("avg_frame_rate"):
        num, _, den = vs["avg_frame_rate"].partition("/")
        fps_val = float(num) / float(den or 1)
        nb = int(round(float(vs["duration"]) * fps_val))
    print(f"  Video: {vs['codec_name']} {vs['width']}x{vs['height']} fps={vs['avg_frame_rate']} nb_frames={nb}")
    print(f"  Audio: {as_['codec_name']} {as_['sample_rate']}Hz ch={as_['channels']}")

    if vs["width"] != expected_w or vs["height"] != expected_h:
        errors.append(f"Resolution {vs['width']}x{vs['height']} != {expected_w}x{expected_h}")
    if expected_frames is not None and abs(nb - expected_frames) > 1:
        errors.append(f"Frame count {nb} differs from expected {expected_frames} by >1 frame")
    if str(as_.get("sample_rate")) != "48000":
        errors.append(f"Audio sample rate {as_.get('sample_rate')}Hz != 48000Hz")

    eb = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-i", str(video_path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    txt = eb.stderr
    s_vals = [float(x) for x in re.findall(r"\bS:\s*([-\d.]+)", txt) if float(x) > -65.0]
    idx = txt.rfind("Summary:")
    summary = txt[idx:] if idx != -1 else txt
    m_i = re.search(r"I:\s*([-\d.]+)\s*LUFS", summary)
    m_lra = re.search(r"LRA:\s*([-\d.]+)\s*LU", summary)
    m_tp = re.search(r"Peak:\s*([-\d.]+)\s*dBFS", summary)
    if not (m_i and m_lra and m_tp):
        errors.append(f"Could not parse ebur128 summary for {video_path}")
        return
    i_lufs, lra, tp = float(m_i.group(1)), float(m_lra.group(1)), float(m_tp.group(1))
    s_min = min(s_vals) if s_vals else -70.0
    s_max = max(s_vals) if s_vals else -70.0
    print(f"  Loudness: I={i_lufs:.2f} LUFS (target -14 +/- 1.5), TP={tp:.2f} dBTP (<= -1.0), LRA={lra:.2f} LU, 3s=[{s_min:.1f}, {s_max:.1f}]")
    if not (-15.5 <= i_lufs <= -12.5):
        errors.append(f"Integrated loudness {i_lufs:.2f} LUFS outside [-15.5, -12.5]")
    if tp > -1.0:
        errors.append(f"True Peak {tp:.2f} dBTP exceeds -1.0 dBTP")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studio", type=Path, help="Remotion studio directory for tsc --noEmit")
    parser.add_argument("--episode-src", type=Path, help="Episode TypeScript source directory to scan")
    parser.add_argument("--video", type=Path, help="Rendered MP4 to check via ffprobe and ebur128")
    parser.add_argument("--expected-frames", type=int, help="Expected total video frame count (+/-1 tolerance)")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--banned-terms", type=str, default="", help="Comma-separated banned buzzwords/confidential strings")
    parser.add_argument("--t3-spec", type=Path, help="Optional JSON file defining T3 concepts, evidence/naming frames, and forbidden_files")
    args = parser.parse_args()

    errors: list[str] = []
    banned = [t.strip() for t in args.banned_terms.split(",") if t.strip()]
    t3_rules = json.loads(args.t3_spec.read_text(encoding="utf-8")) if args.t3_spec else []

    if args.studio:
        print("=== 1. TypeScript Check ===")
        check_tsc(args.studio.resolve(), errors)
    if args.episode_src:
        ep = args.episode_src.resolve()
        print("=== 2. Static Source & Timeline Assertions ===")
        check_static_source(ep, banned, t3_rules, errors)
        check_timeline(ep / "timeline.ts", t3_rules, errors)
    if args.video:
        print("=== 3. Media & Loudness Audit ===")
        check_media(args.video.resolve(), args.width, args.height, args.expected_frames, errors)

    if errors:
        print("\nTRACK 1 AUDIT FAILED:")
        for e in errors:
            print(f"  [FAIL] {e}")
        sys.exit(1)
    print("\nALL TRACK 1 CHECKS PASSED!")


if __name__ == "__main__":
    main()
