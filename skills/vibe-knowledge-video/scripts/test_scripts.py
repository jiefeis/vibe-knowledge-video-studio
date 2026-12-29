"""Run with python test_scripts.py after npm ci in studio. Uses disposable fixtures only."""

from array import array
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave

try:
    from PIL import Image
except ImportError:
    Image = None

import master_audio as audio
from media_probe import video_info

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


class Cases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        logs = redirect_stdout(io.StringIO())
        logs.__enter__()
        self.addCleanup(logs.__exit__, None, None, None)

    def cli(self, script, *args, ok=False):
        result = subprocess.run([sys.executable, HERE / script, *args], capture_output=True,
                                encoding="utf-8", errors="replace")
        log = result.stdout + result.stderr
        self.assertNotIn("Traceback", log)
        self.assertEqual(result.returncode == 0, ok, log)
        return log

    def audit(self, *args, **kwargs):
        return self.cli("track1_audit.py", *args, **kwargs)


class Source(Cases):
    def test_nothing_selected(self):
        self.assertNotIn("PASSED", self.audit())
        self.audit("--expected-frames", "2")
        self.audit("--banned-terms", "RAG")
        self.audit("--episode-src", self.d, "--fps", "0/0")

    def test_static_source(self):
        (self.d / "scenes").mkdir()
        file = self.d / "scenes" / "Scene.tsx"
        file.write_text("""
          const url = "https://example.com"; // Math.random()
          const DRAG = interpolate(frame, [0, 30], [0, 1], {easing});
          const label = "setTimeout()"; /* Easing.sine */
        """, encoding="utf-8")
        args = ("--episode-src", self.d, "--banned-terms", "RAG")
        self.assertIn("SKIP", self.audit(*args, ok=True))
        file.write_text("""
          const a = interpolate(localFrame, [0, 1], [0, 3]);
          const b = Easing.sine;
          const element = <path pathLength={1} strokeDashoffset={a} />;
          const label = "RAG系统";
          setTimeout(() => Math.random(), 2);
        """, encoding="utf-8")
        text = self.audit(*args)
        for flag in ("scenes/Scene.tsx", "Math.random", "setTimeout", "Easing.sine",
                     "strokeDasharray", "linear", "RAG"):
            self.assertIn(flag, text)

    def test_teaching_css_is_not_running_css(self):
        file = self.d / "Lesson.tsx"
        args = ("--episode-src", self.d)
        file.write_text("""
          const example = <code>{".line { transition: color 1s }"}</code>;
          const text = <pre>{"@keyframes slide {}"}</pre>;
          const staticLabel = <div style={{transition:"none",animation:"none"}} />;
          const event = {transition: "fade"};
          const reset = <style>{".title {animation: none; transition: none !important}"}</style>;
        """, encoding="utf-8")
        self.audit(*args, ok=True)
        for snippet in [
            '<div style={{animation:"spin 1s linear infinite"}} />',
            '<div style={{transition:"color 180ms"}} />',
            '<div style={{animation:`spin ${seconds}s linear`}} />',
            '<style>{".line { animation: spin 1s }"}</style>',
            '<style>{`@keyframes slide {}`}</style>',
        ]:
            with self.subTest(snippet=snippet):
                file.write_text("const scene = " + snippet, encoding="utf-8")
                self.assertIn("CSS", self.audit(*args))

    def test_resolved_timeline_preserves_declared_checks(self):
        (self.d / "timeline.ts").write_text("""
          export const CAPTIONS=build();
          export const TRANSITION_WINDOWS=[[30,34]];
          export const T3_CONCEPTS=[{term:"force",evidenceFrame:45,firstNamedFrame:46}];
        """, encoding="utf-8")
        file = self.d / "resolved.json"
        args = ("--episode-src", self.d, "--timeline-json", file)
        data = {"CAPTIONS": [{"from": 0, "to": 90, "text": "force"}]}
        file.write_text(json.dumps(data))
        result = self.audit(*args)
        for name in ("T3_CONCEPTS", "TRANSITION_WINDOWS"):
            self.assertIn(name, result)
        data.update(TRANSITION_WINDOWS=[[30, 34]], T3_CONCEPTS=[
            dict(term="force", evidenceFrame=45, firstNamedFrame=46)])
        file.write_text(json.dumps(data))
        result = self.audit(*args)
        self.assertIn("overlaps", result)
        self.assertIn("before F46", result)
        data["CAPTIONS"][0].update({"from": 46, "to": 136})
        file.write_text(json.dumps(data))
        self.audit(*args, ok=True)

    def test_json_rate_and_unknown_source(self):
        file = self.d / "resolved.json"
        file.write_text('{"fps":24,"CAPTIONS":[{"from":0,"to":72,"text":"ok"}]}', encoding="utf-8")
        self.audit("--timeline-json", file, ok=True)
        self.audit("--timeline-json", file, "--fps", "30")
        self.audit("--timeline-json", file, "--banned-terms", "ok")
        rules = self.d / "t3.json"
        rules.write_text('[{"term":"Z","evidence_frame":0,"first_named_frame":1,"forbidden_files":["missing.tsx"]}]')
        self.assertIn("missing.tsx", self.audit("--timeline-json", file, "--t3-spec", rules))

    def test_timeline(self):
        file = self.d / "timeline.ts"
        args = ("--episode-src", self.d)
        file.write_text("""
          export const TRANSITION_WINDOWS = [{from: 100, to: 110}] as const;
          export const T3_CONCEPTS = [{term: '拐点', evidenceFrame: 200, firstNamedFrame: 150}];
          export const CAPTIONS = [
            {from: 10, to: 105, segments: [{text: '前段'}, {text: '重叠窗'}]},
            {from: 120, to: 180, text: '停留太短'},
          ] as const;
        """, encoding="utf-8")
        result = self.audit(*args)
        for flag in ("overlaps", "5f", "60f", "90f", "evidence"):
            self.assertIn(flag, result)

    def test_timing_at_24fps_and_early_term(self):
        file = self.d / "timeline.ts"
        file.write_text("""
          export const TRANSITION_WINDOWS = [[72,78]];
          export const CAPTIONS = [{from:0,to:72,segments:[{text:'A'},{text:'B'}]}];
        """, encoding="utf-8")
        args = ("--episode-src", self.d, "--fps", "24")
        self.audit(*args, ok=True)
        self.assertIn("exceeds", self.audit(*args, "--max-chars", "1"))
        with file.open("a", encoding="utf-8") as f:
            f.write("export const T3_CONCEPTS = [{term:'AB',evidenceFrame:8, firstNamedFrame:9}];")
        self.assertIn("AB", self.audit(*args))

    def test_computed_data_never_silently_dropped(self):
        file = self.d / "timeline.ts"
        file.write_text("""export const CAPTIONS=[
          {from:0,to:90,text:'readable'}, {from:90,to:last,text:makeText()}
        ];""", encoding="utf-8")
        self.assertIn("CAPTIONS", self.audit("--episode-src", self.d))
        expanded = self.d / "export.json"
        expanded.write_text('{"CAPTIONS":[{"from":0,"to":90,"text":"ok"}]}', encoding="utf-8")
        self.audit("--episode-src", self.d, "--timeline-json", expanded, ok=True)
        rules = self.d / "t3.json"
        rules.write_text('[{"term":"ok","evidence_frame":0,"first_named_frame":1}]', encoding="utf-8")
        self.assertIn("ok", self.audit("--timeline-json", expanded, "--t3-spec", rules))
        expanded.write_text('{"CAPTIONS":[{"from":0,"to":-1,"text":"bad"}]}', encoding="utf-8")
        self.audit("--timeline-json", expanded)


class Audio(Cases):
    def setUp(self):
        super().setUp()
        self.src = self.d / "input.wav"
        self.cue = self.d / "cue.wav"
        self.spec = self.d / "spec.json"
        self.bgm, self.mix = self.d / "bgm.wav", self.d / "mix.wav"
        for dst, name in [(self.src, "glockenspiel_chime"), (self.cue, "wood_tap")]:
            shutil.copyfile(ROOT / "assets" / "sfx" / (name + ".wav"), dst)
        self.write_spec()

    def write_spec(self, **options):
        data = dict(source_bgm=self.src.name, fps=30, duration_sec=0.7,
                    sfx=[{"file": self.cue.name, "frame": 6}])
        self.spec.write_text(json.dumps({**data, **options}), encoding="utf-8")

    def test_output_aliases(self):
        original = {p: p.read_bytes() for p in [self.src, self.cue, self.spec]}
        for paths in [(self.cue, None, None), (self.bgm, self.spec, None),
                      (self.bgm, self.mix, self.src), (self.bgm, self.mix, self.mix)]:
            with self.subTest(paths=paths), self.assertRaisesRegex(ValueError, "distinct"):
                audio.build_from_spec(self.spec, *paths)
        for p, prev in original.items():
            self.assertEqual(p.read_bytes(), prev)

    def test_failed_build_preserves_outputs(self):
        self.bgm.write_bytes(b"before")
        self.mix.write_bytes(b"previous")
        self.cue.unlink()
        with self.assertRaises(ValueError):
            audio.build_from_spec(self.spec, self.bgm, self.mix, None)
        self.assertEqual(self.bgm.read_bytes(), b"before")
        self.assertEqual(self.mix.read_bytes(), b"previous")
        self.write_spec(duration_sec=3, sfx=[])
        with self.assertRaises(ValueError):
            audio.build_from_spec(self.spec, self.bgm, None, None)

    def test_late_failure_leaves_existing_master_and_grid(self):
        # The clip is measurable, but too short for a steady beat estimate.
        self.write_spec(duration_sec=0.5, sfx=[])
        grid = self.d / "old.json"
        grid.write_bytes(b"saved grid")
        self.bgm.write_bytes(b"saved master")
        with self.assertRaisesRegex(ValueError, "pulse"):
            audio.build_from_spec(self.spec, self.bgm, None, grid)
        self.assertEqual(self.bgm.read_bytes(), b"saved master")
        self.assertEqual(grid.read_bytes(), b"saved grid")

    def test_right_only_lag_and_silence(self):
        pcm = array("h", [0]) * (2 * audio.SR)
        rng = random.Random(2)
        for n in range(1, len(pcm), 2):
            pcm[n] = rng.randrange(-6000, 6000)
        with wave.open(str(self.src), "wb") as f:
            f.setparams((2, 2, audio.SR, 0, "NONE", ""))
            if sys.byteorder != "little":
                pcm.byteswap()
            f.writeframes(pcm.tobytes())
        ref = audio.decode_48k_s16(self.src)
        self.assertEqual(audio.verify_zero_offset(ref, self.src, 1), 0)
        self.assertEqual(audio.verify_zero_offset(ref[10:], self.src, 1), 5)
        self.assertIsNone(audio.verify_zero_offset(array("h", [0]) * len(ref), self.src, 1))
        self.assertIsNone(audio.verify_zero_offset(ref, self.src, 0.05))

    def test_eof_and_calibration(self):
        self.write_spec(duration_sec=1.0003125, fade_in_sec=0.05, fade_out_start_sec=0.7,
                        segments=[dict(src_start_sec=0, out_start_sec=0, duration_sec=0.5),
                                  dict(src_start_sec=0, out_start_sec=0.5, duration_sec=0.5003125, crossfade_sec=0.05)])
        audio.build_from_spec(self.spec, self.bgm, self.mix, None)
        pcm = audio.decode_48k_s16(self.bgm)
        self.assertEqual(len(pcm), 2 * 48015)
        self.assertLess(max(abs(x) for x in pcm[-40:]), 200)
        stats = audio.measure_ebur128(self.mix)
        self.assertLessEqual(stats["true_peak_dbtp"], -1.6)
        self.assertAlmostEqual(stats["integrated_lufs"], -14.0, delta=1.5)


class Media(Cases):
    def make_video(self, name, vf="null", audio_filter=None, fps=24):
        path = self.d / name
        sound = ["-f", "lavfi", "-i", audio_filter] if audio_filter else []
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
                        f"color=s=64x96:r={fps}:d=1", *sound, "-vf", vf,
                        "-c:v", "ffv1", "-c:a", "pcm_s16le", path], check=True)
        return path

    @unittest.skipIf(Image is None, "contact sheets require Pillow")
    def test_light_pairs(self):
        clip = self.d / "light.mp4"
        subprocess.run([
            "ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
            "color=red:s=64x96:r=24:d=1,drawbox=color=lime:t=fill:enable='gte(n,12)'",
            "-c:v", "libx264", clip,
        ], check=True)
        args = (clip, "--frames", "23,0,23", "--cols", "2", "--tile-width", "64")
        plain, pairs, guides = (self.d / name for name in ("plain.png", "pairs.png", "guides.png"))
        self.cli("make_contact_sheet.py", *args, "--out", plain, ok=True)
        self.cli("make_contact_sheet.py", *args, "--out", pairs, "--light-pairs", ok=True)
        self.cli("make_contact_sheet.py", *args, "--out", guides, "--guides", "--light-pairs", ok=True)
        with Image.open(plain) as base, Image.open(pairs) as study, Image.open(guides) as marked:
            self.assertEqual(base.width, study.width)
            # Three tiles in two rows, including a repeated frame and a blank slot.
            extra = 96 + 4  # Gray tile plus gap in each row.
            self.assertEqual(study.height - base.height, 2 * extra)
            original_row = (base.height + 4) // 2
            for index, channel in enumerate([1, 0, 1]):
                row, col = divmod(index, 2)
                x, y = col * 68, (row + 1) * original_row - extra
                rgb = base.getpixel((x + 32, y + 48))
                self.assertGreater(rgb[channel], 200)
                y += row * extra
                self.assertEqual(study.getpixel((x + 32, y + 48)), rgb)
                value = round(sum(v * w for v, w in zip(rgb, (0.2126, 0.7152, 0.0722))))
                self.assertEqual(study.getpixel((x + 32, y + extra + 48)), (value,) * 3)
                # The overlay is for the color view only.
                color = (x, y, x + 64, y + 96)
                gray = (x, y + extra, x + 64, y + extra + 96)
                self.assertNotEqual(marked.crop(color).tobytes(), study.crop(color).tobytes())
                self.assertEqual(marked.crop(gray).tobytes(), study.crop(gray).tobytes())

    @unittest.skipIf(Image is None, "contact sheets require Pillow")
    def test_long_contact_sheet(self):
        clip, out = self.d / "long.mp4", self.d / "sheet.png"
        subprocess.run([
            "ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
            "color=red:s=64x96:r=30:d=6.5,drawbox=color=blue:t=fill:enable='eq(n,194)'",
            "-c:v", "libx264", clip,
        ], check=True)
        self.cli("make_contact_sheet.py", clip, "--auto", "190", "--cols", "19",
                 "--tile-width", "64", "--out", out, ok=True)
        with Image.open(out) as sheet:
            self.assertGreater(sheet.getpixel((sheet.width - 32, sheet.height - 48))[2], 200)

    def test_media(self):
        self.assertEqual(video_info(dict(width=4, height=8, avg_frame_rate="0/0", r_frame_rate="24/1"))[1], 24)
        bad = self.make_video("mono.mkv", audio_filter="anoisesrc=r=48000:a=0.24:s=3:d=1")
        log = self.audit("--video", bad, "--width", "64", "--height", "96", "--expected-frames", "24")
        for word in ("AAC", "stereo", "H.264"):
            self.assertIn(word, log)

    def test_silent_clip_and_locked_captions(self):
        movie = self.d / "silent.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
                        "color=s=64x96:r=24:d=1", "-c:v", "libx264", movie], check=True)
        args = ("--video", movie, "--width", "64", "--height", "96", "--audio", "silent")
        self.audit(*args, "--expected-frames", "24", ok=True)
        self.audit(*args, "--expected-frames", "23")
        self.audit(*args, "--fps", "30")
        file = self.d / "timing.json"
        file.write_text('{"CAPTIONS":[{"from":0,"to":25,"text":"ok"}]}')
        self.assertIn("outside", self.audit(*args, "--min-seconds", "1", "--timeline-json", file))

    def test_revision_each_requested_window(self):
        old = self.make_video("base.mkv")
        new = self.make_video("first-only.mkv", "drawbox=w=24:h=24:c=white:t=fill:enable='eq(n,5)'")
        args = ("check_revision.py", old, new)
        windows = ("--allow", "3:6", "--allow", "6:8")
        self.assertIn("[6,8)", self.cli(*args, *windows, ok=True))
        self.assertIn("[6,8)", self.cli(*args, *windows, "--require-each"))
        self.assertIn("allow", self.cli(*args, "--require-each"))
        report = self.cli(*args, "--allow", "6:8", "--require-each")
        self.assertIn("outside allowed frames: [5,6)", report)
        self.assertIn("No decoded picture change in [6,8)", report)
        self.cli(*args, "--allow", "5:6", "--require-each", ok=True)
        both = self.make_video("both.mkv", "drawbox=w=24:h=24:c=white:t=fill:enable='between(n,5,6)'")
        self.cli("check_revision.py", old, both, *windows, "--require-each", ok=True)

    def test_revision(self):
        base = self.make_video("base.mkv")
        edit = self.make_video("edit.mkv", "drawbox=w=24:h=24:c=white:t=fill:enable='between(n,5,9)'")
        sound = self.make_video("audio.mkv", audio_filter="anullsrc=r=48000:d=1")
        def check(*args, **kwargs):
            return self.cli("check_revision.py", base, *args, **kwargs)
        self.assertIn("[5,10)", check(edit, "--allow", "5:10", ok=True))
        self.assertIn("[9,10)", check(edit, "--allow", "5:9"))
        self.assertIn("audio", check(sound))
        altered = self.make_video("other.mkv", audio_filter="anoisesrc=r=48000:s=4:d=1")
        self.assertIn("audio", self.cli("check_revision.py", sound, altered))
        shifted = self.make_video("pts.mkv", "setpts=PTS+1")
        self.assertIn("PTS", check(shifted))
        self.assertIn("frame count", check(self.make_video("short.mkv", fps=20)))
        check(base, "--allow", "0:25")


if __name__ == "__main__":
    unittest.main(verbosity=2)
