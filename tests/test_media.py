"""Tests for the script that reads saved videos, with fake programs. A few seconds, nothing leaves the computer.

Run: python3 tests/test_media.py
"""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = os.environ.get("MEDIA_SCRIPT", str(Path(__file__).resolve().parents[1] / "plugins/learn-once/skills/flashcards/scripts/media.py"))
FAKE = f"""#!{sys.executable}
import pathlib, sys
here, name, args = pathlib.Path(__file__).parent, pathlib.Path(__file__).name, sys.argv[1:]
if name.startswith("whisper"):
    if (here / "no-cuda").exists() and "cpu" not in args:
        sys.exit(print("RuntimeError: Library libcublas.so.12 is not found", file=sys.stderr))
    open(args[args.index("--output_dir") + 1] + "/x.json", "w").write((here / "speech").read_text())
else:
    open(args[-1], "w").write("frame")
"""


class Media(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        for name in ("whisper-ctranslate2", "ffmpeg"):
            (self.dir / name).write_text(FAKE)
            (self.dir / name).chmod(0o755)

    def start(self, *words, path=None):
        env = {**os.environ, "PATH": path or f"{self.dir}:/usr/bin:/bin", "TMPDIR": str(self.dir)}
        return subprocess.run([sys.executable, "-B", SCRIPT, *map(str, words)], capture_output=True, text=True, env=env)

    def good(self, *words, **more):
        r = self.start(*words, **more)
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        return r.stdout

    def bad(self, message, *words, **more):
        r = self.start(*words, **more)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(message, r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_missing_programs(self):
        self.bad("whisper-ctranslate2 isn't installed", "speech", __file__, path="/nonexistent")
        self.bad("ffmpeg isn't installed", "frame", __file__, "0:01", path="/nonexistent")

    def test_saved_video(self):
        film = self.dir / "film.mp4"
        film.write_text("film")
        (self.dir / "speech").write_text(json.dumps({"language": "en", "segments": [{"start": 0, "text": " Hello  there."}, {"start": 65.5, "text": "Two."}, {"start": 70, "text": " "}]}))
        out = self.good("speech", film, "--lang", "en")
        self.assertIn("Language: en", out)
        self.assertTrue(out.endswith("[0:00] Hello there.\n[1:05] Two.\n"))
        self.assertIn("Wrote", self.good("speech", film, "-o", self.dir / "said.md"))
        self.assertRegex(self.good("frame", film, "1:05", "-d", self.dir), r"1:05  .*film-1m05s.png")
        (self.dir / "no-cuda").touch()
        self.assertIn("Hello there.", self.good("speech", film))
        (self.dir / "speech").write_text('{"segments": []}')
        self.bad("Nobody speaks", "speech", film)
        self.bad("No such file", "speech", self.dir / "gone.mp4")
        self.bad("Not a time", "frame", film, "soon")


if __name__ == "__main__":
    unittest.main()
