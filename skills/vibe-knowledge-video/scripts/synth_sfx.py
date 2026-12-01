"""Synthesize short museum-style effects as mono PCM WAV files."""

import argparse
import math
import os
import random
import struct
import wave

RATE = 44_100
KALIMBA_FREQUENCIES = (523.25, 587.33, 659.25, 783.99, 880.00, 1046.50)


def ring(t, frequency, decay):
    return math.sin(math.tau * frequency * t) * math.exp(-decay * t)


def write_sound(directory, name, duration, level, sound):
    count = round(duration * RATE)
    samples = []
    for index in range(count):
        attack = min(1, index / (0.004 * RATE))
        release = min(1, (count - index - 1) / (0.032 * RATE))
        envelope = math.sin(math.pi * attack / 2) ** 2 * math.sin(math.pi * release / 2) ** 2
        samples.append(envelope * sound(index / RATE))

    peak = max(map(abs, samples))
    assert peak > 0 and 0 < level < 1 and samples[0] == samples[-1] == 0
    gain = 32767 * level / peak
    pcm = struct.pack(f"<{count}h", *(round(value * gain) for value in samples))
    with wave.open(os.path.join(directory, f"{name}.wav"), "wb") as wav:
        wav.setparams((1, 2, RATE, count, "NONE", "not compressed"))
        wav.writeframes(pcm)


def museum(directory):
    rng = random.Random(0)

    for note, frequency in enumerate(KALIMBA_FREQUENCIES, start=1):
        write_sound(
            directory, f"kalimba_{note}", 0.46, 0.46,
            lambda t: (
                ring(t, frequency, 9)
                + 0.32 * ring(t, frequency * 2, 15)
                + 0.12 * ring(t, frequency * 3.03, 28)
            ),
        )

    write_sound(
        directory, "glockenspiel_chime", 0.82, 0.48,
        lambda t: ring(t, 1046.50, 5) + 0.37 * ring(t, 2825.55, 10) + 0.12 * ring(t, 5504, 22),
    )
    write_sound(
        directory, "stamp_thud", 0.32, 0.37,
        lambda t: ring(t, 73, 22) + 0.4 * ring(t, 133, 32)
        + 0.09 * rng.uniform(-1, 1) * math.exp(-60 * t),
    )
    write_sound(
        directory, "wood_tap", 0.19, 0.34,
        lambda t: ring(t, 620, 35) + 0.45 * ring(t, 965, 60)
        + 0.16 * rng.uniform(-1, 1) * math.exp(-95 * t),
    )
    write_sound(
        directory, "flip_tick", 0.09, 0.14,
        lambda t: 0.55 * ring(t, 2600, 95) + 0.45 * rng.uniform(-1, 1) * math.exp(-125 * t),
    )

    filtered = 0.0
    whoosh_duration = 0.6

    def whoosh(t):
        nonlocal filtered
        filtered += 0.13 * (rng.uniform(-1, 1) - filtered)
        return filtered * math.sin(math.pi * t / whoosh_duration) ** 2

    write_sound(directory, "whoosh_soft", whoosh_duration, 0.24, whoosh)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--preset", choices=("museum",), default="museum")
    args = parser.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    museum(args.out_dir)
    print(f"Wrote museum WAV effects to {args.out_dir}")


if __name__ == "__main__":
    main()
