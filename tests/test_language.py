"""Tests for the skill's dictionary script with saved answers. About two seconds, no network.

Run: python3 tests/test_language.py
The real sites: python3 tests/test_language.py live
"""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = os.environ.get("LANGUAGE_SCRIPT", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugins/learn-once/skills/flashcards/scripts/language.py"))
LIVE = "live" in sys.argv[1:]
START = """import io, json, os, runpy, sys, urllib.error, urllib.request
answers = json.loads(os.environ["ANSWERS"])
def get(request, timeout):
    print(request.full_url, file=open(os.environ["CALLS"], "a"))
    for part, text in answers.items():
        if part in request.full_url:
            if text == "error":
                raise urllib.error.HTTPError(request.full_url, 500, "x", {}, None)
            return io.BytesIO(text.encode())
    raise urllib.error.HTTPError(request.full_url, 404, "x", {}, None)
urllib.request.urlopen = get
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""
# the same tags as on the real page, 2026-12-26
MANO = """<h2 id="English">English</h2><ol><li>a stone</li></ol><h2 data-mw="" id="Spanish">Spanish</h2>
<span class="IPA nowrap">/ˈmano/</span><span class="IPA">-ano</span><h4 id="Noun_29">Noun</h4><p><span class="headword-line"><strong>mano</strong> <span class="gender"><abbr>f</abbr></span> (<i>plural</i> <b><a>manos</a></b>)</span><link rel="x"/></p>
<ol><li><span>(</span>anatomy<span>)</span> <a>hand</a><dl><dd><div>Lávate las manos. <span>Wash</span></div></dd></dl></li><li>skill &amp; talent<ul><li>quote</li></ul><ol><li>luck<br/> too</li></ol></li></ol>
<h4 id="Derived">Derived terms</h4><ul><li>manotazo</li></ul><h2 id="Tagalog">Tagalog</h2><h3>Noun</h3><ol><li>rooster</li></ol>"""


class Language(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def run_it(self, answers, *words):
        env = {**os.environ, "ANSWERS": json.dumps(answers), "CALLS": str(self.dir / "calls"), "XDG_CACHE_HOME": str(self.dir)}
        command = [sys.executable, "-B", SCRIPT] if answers is None else [sys.executable, "-B", "-c", START, SCRIPT]
        r = subprocess.run([*command, *words], capture_output=True, text=True, env=env)
        self.assertNotIn("Traceback", r.stderr)
        return r.returncode, r.stdout + r.stderr

    @unittest.skipIf(LIVE, "only the real sites")
    def test_word(self):
        code, out = self.run_it({"/mano": MANO}, "word", "mano", "nada", "--lang", "es")
        self.assertEqual(code, 0)
        self.assertIn("mano (Spanish)  sounds: /ˈmano/\n  Noun: mano f (plural manos)\n     - (anatomy) hand\n     - skill & talent\n        - luck too\n", out)
        for wrong in ("stone", "Lávate", "quote", "manotazo", "rooster"):
            self.assertNotIn(wrong, out)
        self.assertIn("nada: not found as Spanish.", out)
        self.assertIn("not found as Italian (it exists in: es, en)", self.run_it({"/mano": MANO}, "word", "mano", "--lang", "it")[1])
        self.assertEqual(self.run_it({"/mano": "error"}, "word", "mano", "--lang", "es")[0], 1)

    @unittest.skipIf(LIVE, "only the real sites")
    def test_sentences(self):
        data = {"data": [{"id": 7, "text": "Tengo sed.", "owner": "Ana", "license": "CC BY 2.0 FR", "translations": [{"lang": "ell", "text": "Διψάω."}, {"lang": "eng", "text": "I'm thirsty."}]}]}
        self.assertEqual(self.run_it({"tatoeba": json.dumps(data)}, "sentences", "tengo", "--lang", "es", "--to", "el")[1], "- Tengo sed. → Διψάω.  (Tatoeba 7, Ana, CC BY 2.0 FR)\n")
        self.assertIn("No sentences by native", self.run_it({"tatoeba": '{"data": []}'}, "sentences", "xyz", "--lang", "es")[1])
        self.assertIn("couldn't be read", self.run_it({"tatoeba": "<html>"}, "sentences", "xyz", "--lang", "es")[1])

    @unittest.skipIf(LIVE, "only the real sites")
    def test_rank(self):
        for _ in range(2):
            self.assertEqual(self.run_it({"es_50k": "de 9\nqué 8\n"}, "rank", "Qué", "zzz", "--lang", "es")[1], "Qué: 2\nzzz: not among the 50,000 most frequent forms\n")
        self.assertEqual(len((self.dir / "calls").read_text().splitlines()), 1)  # the list is kept
        self.assertIn("No frequency list", self.run_it({}, "rank", "a", "--lang", "la")[1])

    @unittest.skipUnless(LIVE, "needs the internet: add live")
    def test_live(self):
        self.assertRegex(self.run_it(None, "word", "problema", "--lang", "es")[1], r"Noun: problema m \(plural problemas\)\n     - .*problem")
        self.assertIn("Noun: μητρώο", self.run_it(None, "word", "μητρώο", "--lang", "el")[1])
        self.assertIn("→", self.run_it(None, "sentences", "tengo ganas de", "--lang", "es")[1])
        self.assertRegex(self.run_it(None, "rank", "mano", "--lang", "es")[1], r"^mano: \d+\n$")


if __name__ == "__main__":
    unittest.main(argv=[a for a in sys.argv if a != "live"])
