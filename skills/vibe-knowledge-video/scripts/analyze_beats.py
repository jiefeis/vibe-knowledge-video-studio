"""Estimate a steady beat grid from the first audio stream of a local media file."""

import argparse
from array import array
import json
import math
from pathlib import Path
from statistics import mean, median
import subprocess
import sys
import tempfile

try:
    import numpy as np
except ImportError:
    np = None

RATE = 22_050
HOP = 220
LOW_GROUP = 44
HOP_SEC = HOP / RATE
MIN_BPM = 65
MAX_BPM = 180


def decode(path, audio_filter=None):
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin",
        "-i", str(path), "-map", "0:a:0",
    ]
    if audio_filter:
        cmd.extend(["-af", audio_filter])
    cmd.extend(["-ac", "1", "-ar", str(RATE), "-c:a", "pcm_s16le", "-f", "s16le", "pipe:1"])
    return subprocess.run(cmd, capture_output=True, check=True).stdout


def band_levels(pcm):
    pcm = pcm[:len(pcm) // (2 * HOP) * (2 * HOP)]
    # Averaging 44 adjacent samples suppresses treble before measuring bass RMS.
    if np is not None:
        samples = np.frombuffer(pcm, dtype="<i2").astype(np.float64)
        blocks = samples.reshape(-1, HOP // LOW_GROUP, LOW_GROUP)
        bass = blocks.mean(axis=2)
        low = np.sqrt((bass ** 2).mean(axis=1))
        full = np.sqrt((blocks ** 2).mean(axis=(1, 2)))
        return low.tolist(), full.tolist()

    samples = array("h", pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    low, full = [], []
    for start in range(0, len(samples), HOP):
        block = samples[start:start + HOP]
        bass = [mean(block[i:i + LOW_GROUP]) for i in range(0, HOP, LOW_GROUP)]
        low.append(math.sqrt(mean(value * value for value in bass)))
        full.append(math.sqrt(mean(value * value for value in block)))
    return low, full


def onset_strength(low, full):
    low = [max(0, b - a) for a, b in zip([0, *low], low)]
    full = [max(0, b - a) for a, b in zip([0, *full], full)]
    full_peak = max(full, default=0)
    if full_peak == 0:
        raise ValueError("No audible onsets found")
    low_peak = max(max(low), 0.05 * full_peak)
    return [0.6 * a / low_peak + 0.4 * b / full_peak for a, b in zip(low, full)]


def beat_period(onsets):
    smoothed = [
        left + 2 * center + right
        for left, center, right in zip([0, *onsets], onsets, [*onsets[1:], 0])
    ]
    baseline = mean(smoothed)
    centered = [value - baseline for value in smoothed]
    energy = sum(value * value for value in centered)
    fastest = round(60 / (MAX_BPM * HOP_SEC))
    slowest = min(round(60 / (MIN_BPM * HOP_SEC)), len(centered) // 2 - 1)
    if not energy or slowest < fastest:
        raise ValueError("Audio is too short or has no recurring pulse")

    def correlation(lag):
        return sum(a * b for a, b in zip(centered, centered[lag:])) / energy

    scores = {lag: correlation(lag) for lag in range(fastest - 1, slowest + 2)}
    lag = max(range(fastest, slowest + 1), key=scores.__getitem__)
    if scores[lag] < 0.18:
        raise ValueError("No stable pulse found between 65 and 180 BPM")

    # Prefer the faster pulse only if it has nearly as much evidence as its double.
    half_lags = range(max(fastest, lag // 2), (lag + 1) // 2 + 1)
    half = max(half_lags, key=scores.__getitem__, default=lag)
    if scores[half] >= 0.9 * scores[lag]:
        lag = half

    def refine(lag):
        left, center, right = (correlation(lag + offset) for offset in (-1, 0, 1))
        curvature = left - 2 * center + right
        offset = 0.5 * (left - right) / curvature if curvature < 0 else 0
        return lag + min(0.5, max(-0.5, offset))

    period = refine(lag)
    # A four-beat lag reduces error from rounding to the 10 ms analysis blocks.
    four_beats = round(4 * period)
    if 2 * (four_beats + 2) < len(centered):
        long_lag = max(range(four_beats - 2, four_beats + 3), key=correlation)
        if correlation(long_lag) >= 0.5 * scores[lag]:
            period = refine(long_lag) / 4
    return min(60 / (MIN_BPM * HOP_SEC), max(60 / (MAX_BPM * HOP_SEC), period))


def track_beats(onsets, period, full_levels):
    bins = round(period)
    votes = [0.0] * bins
    for index, strength in enumerate(onsets):
        votes[round(index * bins / period) % bins] += strength
    phase = max(
        range(bins),
        key=lambda i: votes[i - 1] + 2 * votes[i] + votes[(i + 1) % bins],
    )
    predicted = phase * period / bins
    radius = round(0.15 * period)
    if period - predicted <= radius:
        predicted -= period

    cutoff = 0.04 * max(onsets)
    beats, strengths = [], []
    last_supported = 0
    while predicted < len(onsets):
        center = round(predicted)
        window = range(max(0, center - radius), min(len(onsets), center + radius + 1))
        peak = max(window, key=onsets.__getitem__)
        if onsets[peak] >= cutoff:
            beats.append(peak * HOP_SEC)
            # Compare energy across the hit so block alignment does not create fake accents.
            hit = full_levels[max(0, peak - radius):peak + radius + 1]
            strengths.append(sum(level * level for level in hit))
            last_supported = len(beats)
            predicted += 0.35 * (peak - predicted)
        elif beats:
            beats.append(predicted * HOP_SEC)
            strengths.append(0.0)
        predicted += period

    if sum(value > 0 for value in strengths) < 3:
        raise ValueError("Fewer than three beats align with the pulse")
    return beats[:last_supported], strengths[:last_supported]


def beat_data(path, fps, beats_per_bar):
    pcm = decode(path)
    duration = round(len(pcm) / (2 * RATE), 3)
    try:
        low, full = band_levels(pcm)
        onsets = onset_strength(low, full)
        period = beat_period(onsets)
        beats, strengths = track_beats(onsets, period, full)
    except ValueError:
        # Full-mix bass pads can mask drum transients; retry with a 1.2 kHz high-pass view.
        hp_pcm = decode(path, audio_filter="highpass=f=1200")
        low, full = band_levels(hp_pcm)
        onsets = onset_strength(low, full)
        period = beat_period(onsets)
        beats, strengths = track_beats(onsets, period, full)

    bar_start = 0
    # shortcut: infers accents from intensity, use reviewed markers for ambiguous meters.
    if len(beats) >= 2 * beats_per_bar:
        bars = [mean(strengths[i::beats_per_bar]) for i in range(beats_per_bar)]
        strongest = max(range(beats_per_bar), key=bars.__getitem__)
        if bars[strongest] > 1.1 * bars[0]:
            bar_start = strongest
    accent_floor = max(1.2 * median(strengths), 0.2 * max(strengths))
    accents = [beat for beat, strength in zip(beats, strengths) if strength >= accent_floor]

    data = {
        "input": str(path),
        "duration_sec": duration,
        "fps": fps,
        "total_frames": round(duration * fps),
        "bpm": round(60 / (period * HOP_SEC), 3),
        "beats_per_bar": beats_per_bar,
    }
    for name, marks in (
        ("beats", beats),
        ("downbeats", beats[bar_start::beats_per_bar]),
        ("accents", accents),
    ):
        seconds = [round(mark, 3) for mark in marks]
        data[f"{name}_sec"] = seconds
        data[f"{name}_frame"] = [round(mark * fps) for mark in seconds]
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--fps", type=float, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--beats-per-bar", type=int, default=4)
    args = parser.parse_args()
    if not math.isfinite(args.fps) or args.fps <= 0 or args.beats_per_bar < 1:
        parser.error("--fps and --beats-per-bar must be positive")

    path, output = args.input.resolve(), args.out.resolve()
    if not path.is_file() or path == output:
        parser.error("Pass an existing local input file and a different output path")

    try:
        data = beat_data(path, args.fps, args.beats_per_bar)
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as handle:
            pending = Path(handle.name)
        try:
            pending.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            pending.replace(output)
        finally:
            pending.unlink(missing_ok=True)
    except subprocess.CalledProcessError as error:
        parser.error(error.stderr.decode("utf-8", errors="replace").strip())
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"{data['bpm']:.3f} BPM, {len(data['beats_sec'])} beats -> {output}")


if __name__ == "__main__":
    main()
