"""Minimal self-checks for track1_audit.py and master_audio.py (stdlib only, no private assets)."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile

import master_audio
import track1_audit


def test_track1_parser_edge_cases() -> None:
    # 1) strip_comments must preserve https:// inside strings while removing trailing // comments
    src = 'const url = "https://example.com"; // comment with Math.random()\nconst x = Math.random();'
    cleaned = track1_audit.strip_comments(src)
    assert "https://example.com" in cleaned and "Math.random()" in cleaned

    # 2) ASCII banned term word boundary: RAG must not flag DRAG, must flag RAG系统
    assert not track1_audit.term_matches("RAG", "const DRAG = 1;")
    assert track1_audit.term_matches("RAG", "const label = 'RAG系统';")

    with tempfile.TemporaryDirectory() as tmp:
        ep = Path(tmp)
        (ep / "scenes").mkdir()
        (ep / "scenes" / "Bad.tsx").write_text(
            'const u = "https://ok.dev";\n'
            'const a = interpolate(localFrame, [0, 30], [0, 1]);\n'
            'const b = interpolate(frame, [0, 30], [0, 1], {easing});\n'
            'const c = Easing.sine;\n'
            'const s = "<path pathLength={1} strokeDashoffset={a} />";\n',
            encoding="utf-8",
        )
        (ep / "timeline.ts").write_text(
            "export const TRANSITION_WINDOWS = [{from: 100, to: 110}] as const;\n"
            "export const T3_CONCEPTS = [{term: '拐点', evidenceFrame: 200, firstNamedFrame: 150}] as const;\n"
            "export const CAPTIONS = [\n"
            "  {from: 10, to: 105, segments: [{text: '前段'}, {text: '重叠窗'}]},\n"
            "  {from: 120, to: 180, text: '停留太短'},\n"
            "] as const;\n",
            encoding="utf-8",
        )
        errs: list[str] = []
        track1_audit.check_static_source(ep, ["RAG"], [], errs)
        track1_audit.check_timeline(ep / "timeline.ts", [], errs)
        joined = "\n".join(errs)
        assert "scenes/Bad.tsx: bare linear interpolate" in joined, joined
        assert "Easing.sine" in joined, joined
        assert "without strokeDasharray" in joined, joined
        assert "overlaps transition [100,110) by 5f" in joined, joined
        assert "dwell 60f < 90f" in joined, joined
        assert "firstNamedFrame (150) <= evidenceFrame (200)" in joined, joined
        assert len(errs) == 6, f"Expected 6 exact errors (shorthand {{easing}} must pass), got {len(errs)}:\n{joined}"


def test_master_audio_edge_cases() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    sample_wav = repo_root / "assets" / "sfx" / "glockenspiel_chime.wav"
    assert sample_wav.is_file(), f"Expected repo SFX sample at {sample_wav}"

    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        # Duration whose 48kHz sample count is NOT divisible by 48 (480015 % 48 == 15) tests EOF fade-out fix.
        spec_path = td / "spec.json"
        out_bgm = td / "bgm.wav"
        out_mix = td / "mix.wav"
        spec = {
            "source_bgm": str(sample_wav),
            "fps": 30,
            "duration_sec": 1.0003125,
            "target_lufs": -14.0,
            "ceiling_dbtp": -1.6,
            "fade_in_sec": 0.05,
            "fade_out_start_sec": 0.7,
            "segments": [
                {"src_start_sec": 0.0, "out_start_sec": 0.0, "duration_sec": 0.5},
                {"src_start_sec": 0.0, "out_start_sec": 0.5, "duration_sec": 0.5003125, "crossfade_sec": 0.05},
            ],
            "sfx": [{"file": str(sample_wav), "frame": 6, "volume": 0.35}],
        }
        spec_path.write_text(json.dumps(spec), encoding="utf-8")
        master_audio.build_from_spec(spec_path, out_bgm, out_mix, None)
        pcm = master_audio.decode_48k_s16(out_bgm)
        # Final 20 stereo samples must be near-zero after fade-out (no partial-block EOF click!)
        tail_peak = max(abs(x) for x in pcm[-40:])
        assert tail_peak < 200, f"EOF fade-out click detected: tail_peak={tail_peak}"
        stats = master_audio.measure_ebur128(out_mix)
        assert stats["true_peak_dbtp"] <= -1.0, stats


if __name__ == "__main__":
    test_track1_parser_edge_cases()
    test_master_audio_edge_cases()
    print("ALL PONYTAIL SELF-TESTS PASSED!")
