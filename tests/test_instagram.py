"""Tests for the skill's Instagram script, with fake programs and a fake network. A few seconds, nothing leaves the computer.

Run: python3 tests/test_instagram.py
The shape of the data comes from the real code of yt-dlp 2026.12.12 and Instaloader 4.16.1. Real links weren't tried: Instagram is blocked on this computer.
"""
import json, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = os.environ.get("INSTAGRAM_SCRIPT", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills/flashcards/scripts/instagram.py"))
# runs the script with a network that only exists here
START = """import io, os, runpy, socket, sys, urllib.request
address = os.environ["FAKE_ADDRESS"]
def look(*a, **k):
    if not address:
        raise socket.gaierror("no such name")
    return [(2, 1, 6, "", (address, 443))]
socket.getaddrinfo = look
urllib.request.urlopen = lambda r, timeout: io.BytesIO(b"picture of " + r.full_url.encode())
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""
FAKE = f"""#!{sys.executable}
import json, os, pathlib, sys
here, name, args = pathlib.Path(__file__).parent, pathlib.Path(__file__).name, sys.argv[1:]
open(here / "calls", "a").write(json.dumps([name, *args]) + "\\n")
if (here / "error").exists():
    sys.exit("WARNING: noise\\n" + (here / "error").read_text())
after = lambda word: args[args.index(word) + 1]
if name == "yt-dlp" and "-J" in args:
    print((here / "info").read_text())
elif name == "yt-dlp":
    open(after("-o").replace("%(playlist_index|1)s", "2").replace("%(ext)s", "mp4"), "w").write("film")
elif name == "instaloader":
    for post in json.loads((here / "posts").read_text()):
        open(after("--dirname-pattern") + "/" + post["code"] + ".json", "w").write(json.dumps({{"node": post, "instaloader": {{"node_type": "Post"}}}}))
    open(after("--dirname-pattern") + "/nasa.json", "w").write(json.dumps({{"node": {{}}, "instaloader": {{"node_type": "Profile"}}}}))
elif name.startswith("whisper"):
    if (here / "no-cuda").exists() and "cpu" not in args:
        sys.exit(print("RuntimeError: Library libcublas.so.12 is not found", file=sys.stderr))
    open(after("--output_dir") + "/x.json", "w").write((here / "speech").read_text())
else:
    open(args[-1], "w").write("frame")
"""
PIC = lambda n: {"formats": [], "thumbnails": [{"url": f"https://scontent.cdninstagram.com/{n}_s", "width": 320}, {"url": f"https://scontent.cdninstagram.com/{n}_big", "width": 1080}]}


class Instagram(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        for name in ("yt-dlp", "instaloader", "whisper-ctranslate2", "ffmpeg"):
            (self.dir / name).write_text(FAKE)
            (self.dir / name).chmod(0o755)
        self.info({"_type": "playlist", "channel": "dev.tips", "timestamp": 1766700000, "description": "5 facts\n1. x", "entries": [PIC(1), {"formats": [{"url": "x"}], "duration": 12.5}]})

    def info(self, data):
        (self.dir / "info").write_text(json.dumps(data))

    def start(self, *words, address="157.240.0.1", path=None):
        env = {**os.environ, "PATH": path or f"{self.dir}:/usr/bin:/bin", "FAKE_ADDRESS": address, "TMPDIR": str(self.dir)}
        return subprocess.run([sys.executable, "-B", "-c", START, SCRIPT, *map(str, words)], capture_output=True, text=True, env=env)

    def good(self, *words, **more):
        r = self.start(*words, **more)
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        return r.stdout

    def bad(self, message, *words, **more):
        r = self.start(*words, **more)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(message, r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def calls(self):
        file = self.dir / "calls"
        return [json.loads(x) for x in file.read_text().splitlines()] if file.exists() else []

    def test_post_with_pictures_and_video(self):
        out = self.good("post", "https://www.instagram.com/dev.tips/reel/ABC-1_x/?igsh=q", "-d", self.dir / "out")
        self.assertIn("post by dev.tips", out)
        self.assertIn("Published: 2025-12-25", out)
        self.assertIn("5 facts\n1. x", out)
        self.assertIn("Video: part 2 (0:12)", out)
        self.assertEqual((self.dir / "out/ABC-1_x-01.jpg").read_text(), "picture of https://scontent.cdninstagram.com/1_big")
        self.assertIn("5 facts", (self.dir / "out/ABC-1_x.md").read_text())
        self.assertEqual(self.calls()[0][-1], "https://www.instagram.com/p/ABC-1_x/")
        out = self.good("post", "instagram.com/p/ABC-1_x", "--video", "-d", self.dir / "out")
        self.assertIn("out/ABC-1_x-2.mp4", out)
        self.assertFalse([c for c in self.calls() if any("cookie" in x or "login" in x for x in c)])

    def test_one_picture_and_no_caption(self):
        self.info({"channel": "a", **PIC(1)})
        self.assertIn("(no caption)", self.good("post", "https://instagram.com/p/A"))
        self.info({"channel": "a", "thumbnails": [{"url": "https://evil.example/1"}]})
        self.assertIn("couldn't be fetched: 1 (The picture isn't on Instagram's own", self.good("post", "https://instagram.com/p/A"))

    def test_account(self):
        (self.dir / "posts").write_text(json.dumps([
            {"code": "OLD", "taken_at_timestamp": 1700000000, "caption": "pinned", "__typename": "GraphSidecar"},
            {"code": "NEW", "date": 1766700000, "edge_media_to_caption": {"edges": [{"node": {"text": "hello\nyou"}}]}, "__typename": "GraphVideo"}]))
        for name in ("https://www.instagram.com/Dev.Tips/?hl=en", "@dev.tips"):
            out = self.good("account", name, "--count", 5)
            self.assertIn("1. 2025-12-25, video, https://www.instagram.com/p/NEW/\n   hello you\n2. 2023-11-14, several pictures, https://www.instagram.com/p/OLD/", out)
            self.assertEqual(self.calls()[-1][-1], "dev.tips")
        (self.dir / "posts").write_text("[]")
        self.bad("didn't show the posts of dev.tips", "account", "@dev.tips")

    def test_blocked_or_offline(self):
        for address in ("0.0.0.0", "127.0.0.1", "::"):
            self.bad("Instagram is blocked on this computer", "post", "https://instagram.com/p/A", address=address)
            self.bad("Instagram is blocked on this computer", "account", "@a", address=address)
        self.bad("can't be found: no internet", "post", "https://instagram.com/p/A", address="")
        self.assertEqual(self.calls(), [])

    def test_refused(self):
        (self.dir / "error").write_text("ERROR: [Instagram] A: You have exceeded the rate-limit; please report this issue on ...")
        self.bad("exceeded the rate-limit\nIt may be private", "post", "https://instagram.com/p/A")
        self.bad("didn't show the posts", "account", "@a")

    def test_addresses(self):
        self.bad("Not an Instagram address", "post", "https://example.com/p/A")
        self.bad("Not an Instagram address", "post", "https://instagram.com.example.com/p/A")
        self.bad("Use `account`", "post", "https://instagram.com/nasa")
        self.bad("Use `post`", "account", "https://instagram.com/p/A")
        self.bad("share link", "post", "https://www.instagram.com/share/reel/A")
        self.bad("Stories", "post", "https://www.instagram.com/stories/nasa/1")
        self.bad("Not a post or an account", "account", "https://www.instagram.com/explore/")
        self.bad("Not a post or an account", "account", "--", "--login")
        self.assertEqual(self.calls(), [])

    def test_missing_programs(self):
        for name, words in (("yt-dlp", ["post", "https://instagram.com/p/A"]), ("instaloader", ["account", "@a"]), ("whisper-ctranslate2", ["speech", __file__]), ("ffmpeg", ["frame", __file__, "0:01"])):
            self.bad(f"{name} isn't installed", *words, path="/nonexistent")

    def test_saved_video(self):
        film = self.dir / "film.mp4"
        film.write_text("film")
        (self.dir / "speech").write_text(json.dumps({"language": "en", "segments": [{"start": 0, "text": " Hello  there."}, {"start": 65.5, "text": "Two."}, {"start": 70, "text": " "}]}))
        out = self.good("speech", film, "--lang", "en", address="0.0.0.0")
        self.assertIn("Language: en", out)
        self.assertTrue(out.endswith("[0:00] Hello there.\n[1:05] Two.\n"))
        self.assertIn("Wrote", self.good("speech", film, "-o", self.dir / "said.md"))
        self.assertRegex(self.good("frame", film, "1:05", "-d", self.dir, address="0.0.0.0"), r"1:05  .*film-1m05s.png")
        (self.dir / "no-cuda").touch()
        self.assertIn("Hello there.", self.good("speech", film))
        (self.dir / "speech").write_text('{"segments": []}')
        self.bad("Nobody speaks", "speech", film)
        self.bad("No such file", "speech", self.dir / "gone.mp4")


if __name__ == "__main__":
    unittest.main()
