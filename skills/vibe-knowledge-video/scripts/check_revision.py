"""Check two same-timeline renders. Only decoded video inside --allow START:END may change.

Frames are zero-based, END exclusive. No ranges means an exact comparison.
For short films, compare the primary video and at most one locked audio track.
Lossy re-encoding can change pixels outside the edit. Compare lossless intermediates
or review the reported intervals. This is not a visual quality score.
"""

import argparse
from fractions import Fraction
from pathlib import Path

from media_probe import probe_media, run_tool


def interval(raw):
    try:
        a, b = map(int, raw.split(":"))
        if 0 <= a < b:
            return a, b
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("expected START:END with 0 <= START < END")


def ranges(frames):
    spans = []
    for frame in frames:
        if spans and spans[-1][1] == frame:
            spans[-1][1] += 1
        else:
            spans.append([frame, frame + 1])
    return " ".join(f"[{a},{b})" for a, b in spans) or "none"


def fingerprint(path):
    video, audio = probe_media(path)
    if len(audio) > 1:
        raise ValueError("select one audio track before comparing")
    fields = ("width", "height", "pix_fmt", "sample_aspect_ratio", "color_range",
              "color_space", "color_primaries", "color_transfer", "chroma_location")
    image = {key: video.get(key) for key in fields}
    image["rotation"] = next((d["rotation"] for d in video.get("side_data_list", []) if "rotation" in d), 0)
    sound = [(s["sample_rate"], s["channels"], s.get("channel_layout")) for s in audio]
    # Preserve PTS. Fixed-size PCM blocks remove differences in codec packet boundaries.
    report = run_tool([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-copyts", "-i", str(path),
        "-map", f"0:{video['index']}", "-map", "0:a:0?", "-fps_mode:v", "passthrough",
        "-enc_time_base:v", "demux", "-c:v", "rawvideo",
        "-af", "asetnsamples=n=4096:p=0", "-c:a", "pcm_f32le",
        "-f", "framehash", "-hash", "sha256", "-",
    ])
    bases = {}
    frames, samples = [], []
    for line in report.splitlines():
        if line.startswith("#tb "):
            key, ratio = line[4:].split(":")
            bases[key] = Fraction(ratio.strip())
        elif line and not line.startswith("#"):
            key, _, pts, duration, _, digest = map(str.strip, line.split(","))
            row = (int(pts) * bases[key], int(duration) * bases[key], digest)
            (frames if key == "0" else samples).append(row)
    if not frames or (audio and not samples):
        raise ValueError(f"empty decoded stream in {path}")
    return image, frames, (sound, samples)


def compare(before, after, allowed):
    base, left, old_audio = fingerprint(before)
    new, right, new_audio = fingerprint(after)
    if base != new:
        raise ValueError("display metadata changed: " + ", ".join(k for k in base if base[k] != new[k]))
    if len(left) != len(right):
        raise ValueError(f"frame count changed: {len(left)} -> {len(right)}")
    if any(end > len(left) for _, end in allowed):
        raise ValueError(f"allowed range exceeds {len(left)} frames")
    changed = []
    for i, (a, b) in enumerate(zip(left, right)):
        if a[:2] != b[:2]:
            raise ValueError(f"PTS or duration changed at F{i}")
        if a[2] != b[2]:
            changed.append(i)
    print(f"Changed decoded video frames ({len(changed)}/{len(left)}): {ranges(changed)}")
    outside = [i for i in changed if not any(start <= i < end for start, end in allowed)]
    if allowed and not changed:
        print("[REVIEW] No decoded picture change. Confirm the intended revision was exported.")
    if old_audio != new_audio:
        raise ValueError("locked audio changed (format, timing or decoded PCM)")
    if outside:
        raise ValueError(f"outside allowed frames: {ranges(outside)}")
    print("[PASS] Locked frames and timing match. Audio " + ("matches." if old_audio[0] else "absent in both."))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--allow", type=interval, action="append", default=[], metavar="START:END")
    args = parser.parse_args()
    try:
        compare(args.before.resolve(), args.after.resolve(), args.allow)
    except (OSError, ValueError, KeyError, ZeroDivisionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
