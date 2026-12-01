"""Build a PNG contact sheet from zero-based video frame numbers."""

import argparse
import json
import subprocess
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def frame_specs(value):
    frames = []
    for spec in value.split(","):
        number, _, label = spec.partition(":")
        try:
            frame = int(number)
        except ValueError:
            raise argparse.ArgumentTypeError(
                f"invalid frame specification {spec!r}. Use FRAME or FRAME:LABEL."
            ) from None
        frames.append((frame, label.strip()))
    return frames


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
    return result.stdout


def probe_video(video):
    probe = [
        "ffprobe", "-v", "error", "-select_streams", "V:0", "-of", "json",
        "-show_entries",
        "stream=width,height,avg_frame_rate,r_frame_rate,nb_frames,nb_read_frames"
        ":stream_side_data=rotation",
    ]
    for options, count_key in (([], "nb_frames"), (["-count_frames"], "nb_read_frames")):
        streams = json.loads(run_tool([*probe, *options, str(video)]))["streams"]
        if not streams:
            raise ValueError("input contains no video stream")
        stream = streams[0]
        count_text = stream.get(count_key, "")
        total_frames = int(count_text) if count_text.isdecimal() else 0
        if total_frames:
            break
    else:
        raise ValueError("input video contains no decodable frames")

    for key in ("avg_frame_rate", "r_frame_rate"):
        rate = stream.get(key, "0/0")
        if rate not in ("0/0", "N/A") and Fraction(rate) > 0:
            fps = Fraction(rate)
            break
    else:
        raise ValueError("could not determine a positive video frame rate")

    width, height = stream["width"], stream["height"]
    for data in stream.get("side_data_list", []):
        if int(data.get("rotation", 0)) % 180 == 90:
            width, height = height, width
            break

    return total_frames, fps, (width, height)


def extract_frames(video, frame_numbers, tile_width, work_dir):
    selection = "+".join(f"eq(n\\,{frame})" for frame in frame_numbers)
    # Reading the filter from a file avoids Windows command-line length limits.
    (work_dir / "filter.txt").write_text(
        f"select={selection},scale={tile_width}:-1:flags=lanczos:reset_sar=1",
        encoding="ascii",
    )
    run_tool([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-xerror",
        "-i", str(video), "-map", "0:V:0", "-/filter:v", "filter.txt",
        "-fps_mode", "passthrough", "-frames:v", str(len(frame_numbers)),
        "-pix_fmt", "rgb24", "-start_number", "0", "frame-%d.png",
    ], cwd=work_dir)

    files = {}
    for index, frame in enumerate(frame_numbers):
        path = work_dir / f"frame-{index}.png"
        if not path.is_file():
            raise ValueError(f"could not decode requested frame {frame}")
        files[frame] = path
    return files


def load_font(size):
    folder = Path(r"C:\Windows\Fonts")
    for name in ("msyh.ttc", "simhei.ttf", "simsun.ttc", "arial.ttf"):
        try:
            return ImageFont.truetype(str(folder / name), size)
        except OSError:
            continue
    return ImageFont.load_default()


def dashed_line(draw, x, y, length, color, *, vertical=False):
    for offset in range(0, length, 10):
        end = min(offset + 5, length - 1)
        if vertical:
            draw.line((x, y + offset, x, y + end), fill=color)
        else:
            draw.line((x + offset, y, x + end, y), fill=color)


def draw_guides(tile, source_size, font):
    width, height = tile.size
    source_width, source_height = source_size
    draw = ImageDraw.Draw(tile, "RGBA")
    inset_x = min(round(72 * width / source_width), (width - 1) // 2)
    inset_y = min(round(72 * height / source_height), (height - 1) // 2)
    margin = (238, 238, 238, 108)
    for y in (inset_y, height - 1 - inset_y):
        dashed_line(draw, inset_x, y, width - 2 * inset_x, margin)
    for x in (inset_x, width - 1 - inset_x):
        dashed_line(draw, x, inset_y, height - 2 * inset_y, margin, vertical=True)

    subtitle_y = min(round(height * 0.78), height - 1)
    dashed_line(draw, 0, subtitle_y, width, (255, 88, 82, 176))

    ruler_width = max(1, round(width * 0.35))
    left = (width - ruler_width) // 2
    right = left + ruler_width - 1
    y = min(inset_y + 11, height - 1)
    ruler = (255, 222, 154, 224)
    draw.line((left, y, right, y), fill=ruler)
    for x in (left, right):
        draw.line((x, y - 3, x, y + 3), fill=ruler)
    draw.text((width // 2, y + 5), "35%", font=font, fill=ruler, anchor="mt")


def build_sheet(frames, files, fps, source_size, cols, guides):
    with Image.open(next(iter(files.values()))) as first:
        width, height = first.size
    font_size = max(8, min(20, width // 24))
    font = load_font(font_size)
    guide_font = load_font(max(8, font_size - 6)) if guides else None
    bar_height = font_size + 14
    gap = 4
    cols = min(cols, len(frames))
    rows = (len(frames) + cols - 1) // cols
    cell_height = height + bar_height
    sheet = Image.new(
        "RGB", (cols * (width + gap) - gap, rows * (cell_height + gap) - gap),
        "#111010",
    )

    for index, (frame, label) in enumerate(frames):
        row, col = divmod(index, cols)
        x, y = col * (width + gap), row * (cell_height + gap)
        with Image.open(files[frame]) as decoded:
            tile = decoded.convert("RGB")
        if tile.size != (width, height):
            raise ValueError(f"frame {frame} changed dimensions within the video")
        if guide_font is not None:
            draw_guides(tile, source_size, guide_font)

        bar = Image.new("RGB", (width, bar_height), "#242120")
        # shortcut: seconds use frame / fps for Remotion CFR renders, use PTS for VFR input.
        title = f"f={frame} ({float(frame / fps):.2f}s)"
        if label:
            title += f"  {label}"
        if not isinstance(font, ImageFont.FreeTypeFont):
            title = title.encode("latin-1", "replace").decode("latin-1")
        ImageDraw.Draw(bar).text(
            (8, bar_height // 2), title, font=font, fill="#f5f0e8", anchor="lm",
        )
        sheet.paste(bar, (x, y))
        sheet.paste(tile, (x, y + bar_height))

    return sheet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--frames", type=frame_specs, metavar="FRAME[:LABEL],...")
    parser.add_argument("--auto", type=positive_int, default=12, metavar="N")
    parser.add_argument("--cols", type=positive_int, default=4)
    parser.add_argument("--tile-width", type=positive_int, default=480)
    parser.add_argument("--guides", action="store_true")
    args = parser.parse_args()

    try:
        video = args.video.resolve()
        out = args.out.parent.resolve() / args.out.name
        if not video.is_file():
            raise ValueError(f"input video does not exist. {video}")
        if video.stat().st_size == 0:
            raise ValueError(f"input video is empty. {video}")
        if out.exists() and out.samefile(video):
            raise ValueError("--out must be a different file from the input video")

        total, fps, source_size = probe_video(video)
        frames = args.frames
        if frames is None:
            count = min(args.auto, total)
            steps = max(1, count - 1)
            frames = [(round(i * (total - 1) / steps), "") for i in range(count)]

        for frame, _ in frames:
            if not 0 <= frame < total:
                raise ValueError(
                    f"frame {frame} is out of range. Valid frames are 0 through "
                    f"{total - 1} ({total} total)."
                )

        frame_numbers = sorted({frame for frame, _ in frames})
        out.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix="contact-sheet-", dir=out.parent) as temp:
            work_dir = Path(temp)
            files = extract_frames(video, frame_numbers, args.tile_width, work_dir)
            sheet = build_sheet(frames, files, fps, source_size, args.cols, args.guides)
            staged = work_dir / "sheet.png"
            sheet.save(staged)
            staged.replace(out)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print(f"Wrote {out} ({len(frames)} tiles, {sheet.width}x{sheet.height})")


if __name__ == "__main__":
    main()
