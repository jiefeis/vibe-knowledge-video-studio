"""Shared FFmpeg text output and video metadata. No imaging libraries required."""

import json
import subprocess
from fractions import Fraction


def run_tool(command, *, cwd=None):
    try:
        result = subprocess.run(
            command, cwd=cwd, check=True, capture_output=True,
            encoding="utf-8", errors="replace",
        )
    except FileNotFoundError:
        raise ValueError(f"{command[0]} could not be launched. Check PATH.") from None
    except subprocess.CalledProcessError as error:
        detail = error.stderr.strip() or f"exit code {error.returncode}"
        raise ValueError(f"{command[0]} failed. {detail}") from None
    # Callers request error-level logging. Some decoders still exit zero on a damaged frame.
    if result.stderr.strip():
        raise ValueError(f"{command[0]} reported: {result.stderr.strip()}")
    return result.stdout


def probe_media(video, *, count=False):
    """Select a real video, not an attached cover. Count decoded frames on request."""
    opts = ["-count_frames"] if count else []
    streams = json.loads(run_tool([
        "ffprobe", "-v", "error", *opts, "-show_streams", "-of", "json", str(video),
    ]))["streams"]
    videos = [s for s in streams if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")]
    if not videos:
        raise ValueError(f"no video stream in {video}")
    if len(videos) > 1 or any(s["codec_type"] == "subtitle" for s in streams):
        print("[SKIP] Check secondary video and embedded subtitle tracks separately.")
    audio = [s for s in streams if s["codec_type"] == "audio"]
    return videos[0], audio


def video_info(stream, *, count=False):
    key = "nb_read_frames" if count else "nb_frames"
    n = str(stream.get(key, ""))
    total = int(n) if n.isdecimal() else 0
    for key in ("avg_frame_rate", "r_frame_rate"):
        try:
            fps = Fraction(stream.get(key, "0"))
        except (ValueError, ZeroDivisionError, TypeError):
            continue
        if fps > 0:
            break
    else:
        raise ValueError("could not determine a positive video frame rate")

    width, height = stream["width"], stream["height"]
    for data in stream.get("side_data_list", []):
        if int(data.get("rotation", 0)) % 180 == 90:
            width, height = height, width
            break
    return total, fps, (width, height)
