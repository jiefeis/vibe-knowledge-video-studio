"""Check selected Remotion sources, resolved timeline data and/or a rendered H.264 video.

A source check needs Node and the studio's locally installed TypeScript compiler.
Computed timelines must export their resolved data to --timeline-json. No episode
code is executed. See references/craft-guide.md for schemas and manual checks.
"""

from __future__ import annotations

import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import re
import subprocess
import sys

from master_audio import measure_ebur128
from media_probe import probe_media, video_info


def ratio(value):
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise argparse.ArgumentTypeError("expected a number or ratio with a nonzero denominator") from error


def term_matches(term: str, text: str) -> bool:
    if re.fullmatch(r"[A-Za-z0-9_+-]+", term):
        return re.search(rf"(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9])", text) is not None
    return term in text


def check_tsc(studio: Path) -> None:
    compiler = studio / "node_modules/typescript/bin/tsc"
    if not compiler.is_file():
        raise ValueError(f"TypeScript missing in {studio}. Run npm ci in the studio first.")
    if subprocess.run(["node", str(compiler), "--noEmit"], cwd=studio).returncode:
        raise ValueError("tsc --noEmit failed")
    print("[PASS] tsc --noEmit")


def scan_source(root: Path, studio: Path, read_timeline: bool) -> dict:
    files = sorted(p.relative_to(root).as_posix() for p in root.rglob("*")
                   if p.suffix in (".ts", ".tsx") and p.is_file() and "node_modules" not in p.parts)
    if not files:
        raise ValueError(f"no .ts/.tsx files in {root}")
    if not (studio / "node_modules/typescript").is_dir():
        raise ValueError(f"Install studio dependencies with npm ci or set --studio ({studio})")
    data = dict(studio=str(studio), root=str(root), files=files, readTimeline=read_timeline)
    result = subprocess.run(["node", str(Path(__file__).with_name("inspect_source.cjs"))],
                            input=json.dumps(data), text=True, encoding="utf-8", capture_output=True)
    if result.returncode:
        raise ValueError(f"source inspection failed: {result.stderr.strip()}")
    scan = json.loads(result.stdout)
    print(f"Inspected {len(files)} TypeScript files")
    for note in scan["reviews"]:
        print(f"[REVIEW] {note}")
    return scan


def frame(item, *names):
    for name in names:
        if name in item:
            value = item[name]
            if type(value) is int and value >= 0:
                return value
            break
    raise ValueError(f"expected nonnegative integer {names[0]} in {item!r}")


def span(item):
    if isinstance(item, list) and len(item) == 2:
        item = dict(start=item[0], end=item[1])
    if not isinstance(item, dict):
        raise ValueError(f"bad timeline entry {item!r}")
    a = frame(item, "from", "start", "startFrame")
    b = frame(item, "to", "end", "endFrame")
    if a >= b:
        raise ValueError(f"invalid half-open interval [{a},{b})")
    return a, b


def caption_text(cap):
    parts = cap.get("segments", [cap])
    if not isinstance(parts, list) or not all(isinstance(p, dict) and isinstance(p.get("text"), str) for p in parts):
        raise ValueError("each caption or segment must have literal text")
    text = "".join(p["text"] for p in parts)
    if not text.strip():
        raise ValueError("empty caption")
    return text


def rules_from(data, errors):
    if not isinstance(data, list):
        raise ValueError("T3 rules must be an array")
    for item in data:
        if not isinstance(item, dict):
            raise ValueError("invalid T3 rule")
        evidence = frame(item, "evidenceFrame", "evidence_frame")
        naming = frame(item, "firstNamedFrame", "firstNameFrame", "first_named_frame")
        tokens = item.get("tokens", [])
        files = item.get("forbidden_files", [])
        if not isinstance(tokens, list) or not isinstance(files, list):
            raise ValueError("tokens and forbidden_files must be arrays")
        if "term" in item:
            tokens = [item["term"], *tokens]
        if not tokens or not all(isinstance(t, str) and t.strip() for t in tokens + files):
            raise ValueError("T3 rules need a term or tokens; use non-empty strings")
        if naming <= evidence:
            errors.append(f"T3 '{tokens[0]}': firstNamedFrame {naming} must follow evidenceFrame {evidence}")
        yield naming, sorted(set(tokens)), [f.replace("\\", "/") for f in files]


def check_timeline(data, strings, extra_rules, args, fps, total, errors):
    if not isinstance(data, dict):
        raise ValueError("timeline must be an object")
    declared = Fraction(str(data["fps"])) if "fps" in data else None
    if declared is not None and (declared <= 0 or (fps is not None and declared != fps)):
        raise ValueError(f"invalid or conflicting timeline fps: {declared} (expected {fps})")
    fps = fps or declared or Fraction(30)
    rules = [*rules_from(data.get("T3_CONCEPTS", []), errors), *rules_from(extra_rules, errors)]
    banned = [term.strip() for term in args.banned_terms.split(",") if term.strip()]
    for rel, source in strings.items():
        for term in banned:
            if term_matches(term, source):
                errors.append(f"{rel}: banned term '{term}' in string or JSX")
        for naming, tokens, files in rules:
            if rel in files or Path(rel).name in files:
                for token in tokens:
                    if term_matches(token, source):
                        errors.append(f"{rel}: '{token}' forbidden before F{naming}")
    for name in {f for _, _, files in rules for f in files}:
        if name not in strings and not any(Path(f).name == name for f in strings):
            errors.append(f"T3 forbidden_files: {name} not found in --episode-src")
    windows = data.get("TRANSITION_WINDOWS", [])
    if not isinstance(windows, list):
        raise ValueError("TRANSITION_WINDOWS must be an array")
    windows = [span(item) for item in windows]
    if total is not None:
        if any(end > total for _, end in windows):
            errors.append(f"transition outside {total} video frames")
        if any(naming >= total for naming, _, _ in rules):
            errors.append(f"T3 naming outside {total} video frames")
    if "CAPTIONS" not in data:
        if args.timeline_json or rules:
            errors.append("required CAPTIONS missing; supply --timeline-json")
        print("[SKIP] No CAPTIONS checked. Use --timeline-json for computed data.")
        return
    captions = data["CAPTIONS"]
    if not isinstance(captions, list):
        raise ValueError("CAPTIONS must be an array")
    minimum = math.ceil(fps * args.min_seconds)
    for i, cap in enumerate(captions, 1):
        if not isinstance(cap, dict):
            raise ValueError(f"invalid caption #{i}")
        a, b = span(cap)
        text = caption_text(cap)
        if total is not None and b > total:
            errors.append(f"Caption #{i} ends outside {total} video frames")
        if len(text) > args.max_chars:
            errors.append(f"Caption #{i} exceeds {args.max_chars} chars ({len(text)})")
        if b - a < minimum:
            errors.append(f"Caption #{i} dwell {b-a}f < {minimum}f")
        for start, end in windows:
            overlap = min(b, end) - max(a, start)
            if overlap > 0:
                errors.append(f"Caption #{i} overlaps [{start},{end}) by {overlap}f")
        for term in banned:
            if term_matches(term, text):
                errors.append(f"Caption #{i}: banned term '{term}'")
        for naming, tokens, _ in rules:
            for token in tokens:
                if a < naming and term_matches(token, text):
                    errors.append(f"Caption #{i}: '{token}' at F{a} before F{naming}")
    print(f"Checked {len(captions)} captions, {len(windows)} transition windows, {len(rules)} T3 rules at {fps} fps")


def check_media(path, args, errors):
    video, tracks = probe_media(path, count=True)
    total, fps, size = video_info(video, count=True)
    print(f"Video: {video['codec_name']} {size[0]}x{size[1]}, {fps} fps, {total} decoded frames")
    if video["codec_name"] != "h264":
        errors.append("expected H.264")
    if size != (args.width, args.height):
        errors.append(f"expected {args.width}x{args.height}")
    if str(video.get("nb_frames", "")).isdecimal() and int(video["nb_frames"]) != total:
        errors.append(f"decoded {total} frames, container reports {video['nb_frames']}")
    if not total or (args.expected_frames is not None and total != args.expected_frames):
        errors.append(f"frame count {total} (expected {args.expected_frames or 'a positive count'})")
    if args.fps is not None and fps != args.fps:
        errors.append(f"expected {args.fps} fps, found {fps}")
    if args.audio == "silent":
        if tracks:
            errors.append("expected a video without an audio track")
        return fps, total
    if len(tracks) != 1:
        errors.append(f"expected one audio track, found {len(tracks)}")
        return fps, total
    audio = tracks[0]
    if audio["codec_name"] != "aac" or audio.get("channels") != 2 or audio.get("sample_rate") != "48000":
        errors.append("expected 48 kHz stereo AAC")
    if not str(audio.get("nb_read_frames", "")).isdecimal() or int(audio["nb_read_frames"]) < 1:
        errors.append("audio track has no decoded frames")
    for key in ("start_time", "duration"):
        if key not in audio or key not in video:
            print(f"[SKIP] Missing {key}; check sync against the rendered clip")
        elif abs(float(audio[key]) - float(video[key])) > max(1 / fps, 1024 / 48000):
            errors.append(f"audio/video {key} mismatch: {audio[key]} vs {video[key]}")
    m = measure_ebur128(path)
    print(f"Audio: {m['integrated_lufs']:.1f} LUFS, {m['true_peak_dbtp']:.1f} dBTP, LRA {m['lra_lu']:.1f} LU")
    if args.audio == "master":
        if not -15.5 <= m["integrated_lufs"] <= -12.5:
            errors.append("integrated loudness outside -14 ± 1.5 LUFS")
        if m["true_peak_dbtp"] > -1:
            errors.append("true peak exceeds -1 dBTP")
    else:
        print("[INFO] Reference audio levels measured only. Compare the locked mix separately.")
    return fps, total


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--studio", type=Path, help="Run the installed tsc --noEmit in this directory")
    p.add_argument("--episode-src", type=Path, help="Inspect TS/TSX and top-level timeline.ts")
    p.add_argument("--timeline-json", type=Path, help="Use resolved JSON instead of timeline.ts")
    p.add_argument("--banned-terms", default="", help="Comma-separated terms")
    p.add_argument("--t3-spec", type=Path, help="JSON array of naming rules")
    p.add_argument("--fps", type=ratio, help="Require this rate (default: video fps, JSON fps or 30)")
    p.add_argument("--min-seconds", type=ratio, default=Fraction(3), help="Minimum caption dwell")
    p.add_argument("--max-chars", type=int, default=15)
    p.add_argument("--video", type=Path)
    p.add_argument("--expected-frames", type=int, help="Exact decoded frame count")
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--audio", choices=["master", "reference", "silent"], default="master")
    args = p.parse_args()
    timeline = args.episode_src or args.timeline_json
    if not (args.video or args.studio or timeline):
        p.error("select --studio, --episode-src, --timeline-json or --video")
    if not args.video and (args.expected_frames is not None or args.audio != "master"):
        p.error("--expected-frames and --audio require --video")
    if not timeline and (args.banned_terms or args.t3_spec):
        p.error("--banned-terms and --t3-spec require --episode-src or --timeline-json")
    if args.min_seconds < 0 or args.max_chars < 1 or (args.fps is not None and args.fps <= 0):
        p.error("invalid caption limit or frame rate")
    errors = []
    try:
        if args.studio:
            check_tsc(args.studio.resolve())
        fps, total = check_media(args.video.resolve(), args, errors) if args.video else (args.fps, None)
        if timeline:
            data, strings, extra, declared = {}, {}, [], []
            if args.episode_src:
                studio = args.studio or Path(__file__).resolve().parents[3] / "studio"
                scan = scan_source(args.episode_src.resolve(), studio.resolve(), not args.timeline_json)
                errors.extend(scan["errors"])
                data, strings, declared = scan["timeline"], scan["strings"], scan["declared"]
            if args.timeline_json:
                data = json.loads(args.timeline_json.read_text(encoding="utf-8-sig"))
                # A resolved export replaces the whole source timeline. Never silently
                # discard transition or concept checks when only captions were exported.
                if isinstance(data, dict):
                    missing = sorted(set(declared) - data.keys())
                    if missing:
                        errors.append("--timeline-json missing declared arrays: " + ", ".join(missing))
            if args.t3_spec:
                extra = json.loads(args.t3_spec.read_text(encoding="utf-8-sig"))
            check_timeline(data, strings, extra, args, fps, total, errors)
    except (OSError, ValueError, TypeError, KeyError, ZeroDivisionError) as error:
        errors.append(str(error))
    if errors:
        for e in errors:
            print(f"[FAIL] {e}", file=sys.stderr)
        return 1
    print("[PASS] No blocking errors in the checks run. Review any SKIP and REVIEW messages.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
