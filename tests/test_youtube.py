"""Tests for the add-on's YouTube script, with a fake yt-dlp and ffmpeg. No network, a few seconds.

Run: python3 tests/test_youtube.py
Real videos: python3 tests/test_youtube.py live   (needs yt-dlp, and ffmpeg for the picture)
"""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = os.environ.get("YOUTUBE_SCRIPT", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugins/learn-once-links/skills/study-links/scripts/youtube.py"))
ID = "abcdefghij_"
URL = f"https://www.youtube.com/watch?v={ID}"

FAKE_YT_DLP = f"""#!{sys.executable}
import json, os, sys
here = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
open(here + "/calls", "a").write(json.dumps(args) + "\\n")
if os.path.exists(here + "/error"):
    sys.exit("WARNING: noise\\nERROR: [youtube] " + open(here + "/error").read())
if "--flat-playlist" in args:
    print(json.dumps({{"title": "Course", "entries": [{{"id": "{ID}", "title": "One", "duration": 65}}, {{"id": "bbbbbbbbbbb", "title": "Gone", "duration": None}}]}}))
elif "-J" in args:
    print(open(here + "/info").read())
else:
    track = args[args.index("--sub-langs") + 1].replace("\\\\", "")
    open(args[args.index("-o") + 1] + "." + track + ".json3", "w").write(open(here + "/captions").read())
"""
FAKE_FFMPEG = f"""#!{sys.executable}
import sys
open(sys.argv[-1], "w").write(" ".join(sys.argv[1:]))
"""


def event(at, text):
    return {"tStartMs": at * 1000, "segs": [{"utf8": text}]}


def track(*names):
    return {n: [{"ext": "json3"}] for n in names}


class Youtube(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.tool("yt-dlp", FAKE_YT_DLP)
        self.tool("ffmpeg", FAKE_FFMPEG)
        self.info()
        self.captions(event(0, "Hello there."), {"tStartMs": 1000, "segs": [{"utf8": "\n"}]}, {"tStartMs": 0, "id": 1},
                      event(5, "Welcome."), event(35, "This is part one."), event(36, "More of it."), event(70, "Part\n two."))

    def tool(self, name, code):
        (self.dir / name).write_text(code)
        (self.dir / name).chmod(0o755)

    def info(self, **changes):
        base = {"id": ID, "title": "A talk", "channel": "Someone", "upload_date": "20240131", "duration": 100, "language": "en-US",
                "subtitles": {}, "automatic_captions": track("en-orig", "en", "es"), "description": "Correction: 2, not 3",
                "chapters": [{"start_time": 0, "end_time": 60, "title": "Intro"}, {"start_time": 60, "end_time": 100, "title": "Core"}]}
        (self.dir / "info").write_text(json.dumps(base | changes))

    def captions(self, *events):
        (self.dir / "captions").write_text(json.dumps({"events": events}))

    def run_script(self, *args, path=None):
        done = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True,
                              env={**os.environ, "PATH": path or str(self.dir)})
        self.assertNotIn("Traceback", done.stderr)
        return done.returncode, done.stdout + done.stderr

    def good(self, *args):
        code, out = self.run_script(*args)
        self.assertEqual(code, 0, out)
        return out

    def bad(self, expected, *args, **more):
        code, out = self.run_script(*args, **more)
        self.assertEqual(code, 1, out)
        self.assertIn(expected, out)

    def calls(self):
        return [json.loads(line) for line in (self.dir / "calls").read_text().splitlines()]

    def test_info(self):
        out = self.good("info", URL)
        for text in ("# A talk", "Channel: Someone", "Published: 2024-01-31", "Length: 1:40", "2. 1:00-1:40 Core",
                     "Captions by people: none", "Automatic captions: yes", "Correction: 2, not 3"):
            self.assertIn(text, out)

    def test_addresses(self):
        for url in (ID, f"https://youtu.be/{ID}?t=5", f"youtube.com/watch?v={ID}&list=PL1&index=2", f"https://m.youtube.com/shorts/{ID}",
                    f"https://www.youtube.com/live/{ID}?si=x", f"https://music.youtube.com/watch?v={ID}"):
            self.good("info", url)
            self.assertEqual(self.calls()[-1][-2:], ["--", URL])
        done = len(self.calls())
        for url in ("https://example.com/watch?v=" + ID, "https://youtube.com.evil.com/watch?v=" + ID, "--exec=ls", "https://www.youtube.com/@someone", ""):
            code, _ = self.run_script("info", url)
            self.assertNotEqual(code, 0, url)
        self.bad("playlist", "info", "https://www.youtube.com/playlist?list=PL1")
        self.assertEqual(len(self.calls()), done)

    def test_transcript(self):
        out = self.good("transcript", URL)
        self.assertIn("Captions: en-orig, automatic", out)
        self.assertIn("## 1. Intro\n\n[0:00] Hello there. Welcome.\n\n[0:35] This is part one. More of it.\n\n## 2. Core\n\n[1:10] Part two.", out)

    def test_unpunctuated_captions_still_get_paragraphs(self):
        self.info(chapters=None)
        self.captions(*[event(i * 10, f"word{i}") for i in range(10)])
        out = self.good("transcript", URL)
        self.assertIn("[0:00] word0", out)
        self.assertIn("\n[1:00] word6", out)

    def test_part_of_a_video(self):
        out = self.good("transcript", URL, "--chapter", "2")
        self.assertIn("Part two.", out)
        self.assertNotIn("Hello", out)
        out = self.good("transcript", URL, "--from", "0:30", "--to", "1:00")
        self.assertIn("part one", out)
        self.assertNotIn("Hello", out)
        self.assertNotIn("Part two", out)
        self.assertNotIn("Hello", self.good("transcript", URL, "--from", "60"))
        self.bad("No chapter 3", "transcript", URL, "--chapter", "3")
        self.bad("No chapter 0", "transcript", URL, "--chapter", "0")
        self.bad("before", "transcript", URL, "--from", "50", "--to", "10")
        self.bad("Not a time", "transcript", URL, "--from", "soon")
        self.bad("not both", "transcript", URL, "--chapter", "1", "--to", "9")
        self.bad("Nothing is said", "transcript", URL, "--from", "90")

    def test_choice_of_captions(self):
        def used(*args):
            return next(l for l in self.good("transcript", URL, *args).splitlines() if l.startswith("Captions:"))
        self.info(subtitles=track("en-GB", "fr", "live_chat") | {"live_chat": [{"ext": "json"}]})
        self.assertEqual(used(), "Captions: en-GB, written by people")
        self.assertEqual(used("--lang", "fr"), "Captions: fr, written by people")
        self.assertEqual(used("--lang", "es"), "Captions: es, machine translated")
        self.info(subtitles=track("fr"))
        self.assertEqual(used(), "Captions: en-orig, automatic")
        self.info(language=None, automatic_captions=track("en", "es-orig", "es"))
        self.assertEqual(used(), "Captions: es-orig, automatic")
        self.info(language=None, automatic_captions={}, subtitles=track("de"))
        self.assertEqual(used(), "Captions: de, written by people")
        self.info(language=None, automatic_captions={}, subtitles=track("de", "it"))
        self.bad("--lang: de, it", "transcript", URL)
        self.bad("No captions in ja", "transcript", URL, "--lang", "ja")
        self.info(automatic_captions={})
        self.bad("no captions", "transcript", URL)

    def test_output_file(self):
        target = self.dir / "out.md"
        self.assertIn("Wrote", self.good("transcript", URL, "-o", str(target)))
        self.assertIn("Part two.", target.read_text())

    def test_list(self):
        out = self.good("list", f"{URL}&list=PL_1-a")
        self.assertIn("1. One (1:05) https://youtu.be/" + ID, out)
        self.assertIn("2. Gone (?)", out)
        self.bad("Not a YouTube playlist", "list", URL)

    def test_frame(self):
        self.info(formats=[{"vcodec": "none", "url": "sound"}, {"vcodec": "vp9", "height": 2160, "url": "huge"},
                           {"vcodec": "vp9", "height": 1080, "protocol": "m3u8_native", "url": "stream"},
                           {"vcodec": "vp9", "height": 1080, "protocol": "https", "url": "best"}, {"vcodec": "vp9", "height": 360, "url": "small"}])
        out = self.good("frame", URL, "0:09", "1:15", "-d", str(self.dir / "pics"))
        self.assertIn(f"{ID}-1m15s.png", out)
        self.assertIn("-ss 75 -i best", (self.dir / "pics" / f"{ID}-1m15s.png").read_text())
        self.bad("only 1:40 long", "frame", URL, "9:00")
        (self.dir / "ffmpeg").unlink()
        self.bad("ffmpeg isn't installed", "frame", URL, "0:09")

    def test_problems_are_explained(self):
        self.info(live_status="is_live")
        self.bad("live stream", "info", URL)
        (self.dir / "error").write_text("This video is unavailable")
        code, out = self.run_script("info", URL)
        self.assertEqual(code, 1)
        self.assertIn("This video is unavailable", out)
        self.assertNotIn("noise", out)
        self.bad("yt-dlp isn't installed", "info", URL, path="/nonexistent")


class Live(unittest.TestCase):
    """Against YouTube itself: says whether it still works, not whether the script is right."""
    def run_script(self, *args):
        done = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_captions_by_people(self):
        out = self.run_script("transcript", "aircAruvnKk", "--chapter", "3")
        self.assertIn("written by people", out)
        self.assertIn("neuron", out)

    def test_automatic_captions(self):
        out = self.run_script("transcript", "KbkLQM5LARs")
        self.assertIn("automatic", out)
        self.assertIn("isolation", out)

    def test_playlist(self):
        self.assertIn("youtu.be/aircAruvnKk", self.run_script("list", "https://www.youtube.com/playlist?list=PLZHQObOWTQDNU6R1_67000Dx_ZCJB-3pi"))

    def test_frame(self):
        path = self.run_script("frame", "KbkLQM5LARs", "3:20").split()[-1]
        self.assertGreater(os.path.getsize(path), 50_000)


if __name__ == "__main__":
    live = sys.argv[1:] == ["live"]
    unittest.main(argv=sys.argv[:1], defaultTest="Live" if live else "Youtube")
