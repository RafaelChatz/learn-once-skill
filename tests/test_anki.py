"""Tests for the flashcards skill's script, against Anki's real engine in throwaway collections.

Run: uv run --no-project --with anki python tests/test_anki.py
Never contacts the user's Anki: the script is pointed at a fake AnkiConnect started here.
"""
import base64, json, os, re, subprocess, sys, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from anki.collection import Collection
from anki.import_export_pb2 import ImportCsvRequest

SCRIPT = os.environ.get("ANKI_SCRIPT", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugins/learn-once/skills/flashcards/scripts/anki.py"))


class FakeAnkiConnect:
    def __init__(self, folder):
        self.col = Collection(str(Path(folder) / "test.anki2"))
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                try:
                    if self.path == "/api/v1":
                        reply = {"result": getattr(outer, q["method"].replace(".", "_"))(**q["params"])}
                    else:
                        reply = {"result": getattr(outer, q["action"])(**q["params"]), "error": None}
                except Exception as e:
                    reply = {"result": None, "error": repr(e)}
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(reply).encode())

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.col.close()

    def _note(self, p):
        n = self.col.new_note(self.col.models.by_name(p["modelName"]))
        for k, v in p["fields"].items():
            n[k] = v
        n.tags = p["tags"]
        return n

    def modelNames(self): return [m.name for m in self.col.models.all_names_and_ids()]
    def deckNames(self): return [d.name for d in self.col.decks.all_names_and_ids()]
    def getTags(self): return self.col.tags.all()
    def createDeck(self, deck): return self.col.decks.id(deck)
    def findNotes(self, query): return list(self.col.find_notes(query))
    def storeMediaFile(self, filename, data): return self.col.media.write_data(filename, base64.b64decode(data))

    def canAddNotesWithErrorDetail(self, notes):
        bad = {"canAdd": False, "error": "duplicate or empty"}
        return [bad if self._note(n).fields_check() else {"canAdd": True} for n in notes]

    def addNote(self, note):
        n = self._note(note)
        self.col.add_note(n, self.col.decks.id(note["deckName"]))
        return n.id

    def notesInfo(self, notes):
        out = []
        for i in notes:
            try:
                n = self.col.get_note(i)
            except Exception:
                out.append({})
                continue
            out.append({"noteId": i, "modelName": n.note_type()["name"], "tags": n.tags,
                        "cards": list(n.card_ids()), "fields": {k: {"value": v} for k, v in n.items()}})
        return out

    def getDeckConfig(self, deck):
        return self.col.decks.config_dict_for_deck_id(self.col.decks.id_for_name(deck))

    def saveDeckConfig(self, config):
        self.saves = getattr(self, "saves", 0) + 1
        self.col.decks.update_config(config)
        return True

    def cloneDeckConfigId(self, name, cloneFrom):
        return self.col.decks.add_config_returning_id(name, self.col.decks.get_config(cloneFrom))

    def setDeckConfigId(self, decks, configId):
        for d in decks:
            self.col.decks.set_config_id_for_deck_dict(self.col.decks.by_name(d), configId)
        return True

    def collection_get(self): return {"scheduler": "fsrs" if self.col.get_config("fsrs", False) else "sm2"}
    def findCards(self, query): return list(self.col.find_cards(query))
    def addTags(self, notes, tags): self.col.tags.bulk_add(notes, tags)

    def scheduling_repositionNewCards(self, cardIds, startingFrom):
        out = self.col.sched.reposition_new_cards([int(c) for c in cardIds], startingFrom, 1, False, False)
        return {"changedCount": out.count}

    def cardsInfo(self, cards, fields):
        found = [self.col.get_card(c) for c in cards]
        return [{"note": c.nid, "type": c.type, "due": c.due, "interval": c.ivl, "lapses": c.lapses,
                 "deckName": self.col.decks.name(c.did)} for c in found]

    def getDecks(self, cards):
        out = {}
        for c in cards:
            out.setdefault(self.col.decks.name(self.col.get_card(c).did), []).append(c)
        return out

    def changeDeck(self, cards, deck): self.col.set_deck(cards, self.col.decks.id(deck))
    def areSuspended(self, cards): return [self.col.get_card(c).queue == -1 for c in cards]
    def suspend(self, cards): self.col.sched.suspend_cards(cards)
    def unsuspend(self, cards): self.col.sched.unsuspend_cards(cards)
    def removeTags(self, notes, tags): self.col.tags.bulk_remove(notes, tags)
    def sync(self): raise Exception("sync: auth not configured")

    def updateNoteFields(self, note):
        n = self.col.get_note(note["id"])
        for k, v in note["fields"].items():
            n[k] = v
        self.col.update_note(n)


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.anki = FakeAnkiConnect(tmp.name)
        self.addCleanup(self.anki.close)
        self.col = self.anki.col

    def run_script(self, *args, url=None):
        env = dict(os.environ, ANKI_CONNECT_URL=url or self.anki.url, XDG_DATA_HOME=str(self.dir), PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run([sys.executable, SCRIPT, *map(str, args)], env=env, capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout + r.stderr

    def write(self, name, data):
        path = self.dir / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def cards(self, *cards):
        return self.write("cards.json", {"deck": "Test", "tags": ["t"], "cards": list(cards)})

    def add(self, *cards):
        code, out = self.run_script("add", self.cards(*cards))
        self.assertEqual(code, 0, out)
        return out

    def only(self, query):
        ids = self.col.find_notes(query)
        self.assertEqual(len(ids), 1)
        return self.col.get_note(ids[0])

    MIXED = [
        {"front": "Why `SET`?", "back": "Because", "extra": "Use `SET LOCAL`.\nAlways.", "tags": ["pooling"]},
        {"type": "cloze", "text": "{{c1::`String::valueOf`}} and `List<{{c2::String}}>`"},
        {"type": "cloze", "text": "Mean: {{c1::\\(\\frac{a}{b_{2}}\\)}} when a < b"},
        {"type": "typed", "front": "psql: list tables?", "back": "\\dt"},
        {"type": "reversed", "front": "el problema", "back": "the problem"},
        {"front": "Prints?\n```java\nList<String> a;\nif (x && y) {{ }}\n```\nJava 21", "back": "**Nothing**"},
    ]

    def test_add_all_types(self):
        self.add(*self.MIXED)
        self.assertEqual(self.col.note_count(), 6)
        self.assertEqual(self.col.card_count(), 8)
        self.assertIn("Test", self.anki.deckNames())
        self.assertEqual(sorted(self.only("Because").tags), ["pooling", "t"])

    def test_formatting(self):
        self.add(*self.MIXED)
        self.assertIn("List&lt;String&gt; a;\nif (x &amp;&amp; y)", self.only("Prints")["Front"])
        self.assertIn("<b>Nothing</b>", self.only("Prints")["Back"])
        self.assertIn("<hr>", self.only("Because")["Back"])
        cards = [self.col.get_card(i) for i in self.col.find_cards("valueOf")]
        self.assertTrue(all("valueOf</code></span>" in c.answer() for c in cards))
        self.assertIn(r"\(\frac{a}{b_{2} }\)</span> when a &lt; b", self.col.get_card(self.col.find_cards("Mean")[0]).answer())

    def test_links(self):
        self.add({"front": "Video?", "back": "b", "extra": "[Talk <1>, 4:12](https://youtu.be/abc?t=252&x=1), **bold**"},
                 {"type": "cloze", "text": "Linked {{c1::[docs](https://a.b/c::d)}} here"},
                 {"front": "Page?", "back": "b", "extra": "[Tutorial](obsidian://open?vault=My%20vault&file=SQL%2FA) [T](anytype://object?objectId=a&spaceId=b.c)"},
                 {"front": "Not links", "back": "`[a](https://b.c)` [x](javascript:alert) a[i](j)"})
        self.assertIn('<a href="https://youtu.be/abc?t=252&amp;x=1">Talk &lt;1&gt;, 4:12</a>, <b>bold</b>', self.only("Video")["Back"])
        self.assertIn('<a href="https://a.b/c%3A%3Ad">docs</a></span> here', self.col.get_card(self.col.find_cards("Linked")[0]).answer())
        page = self.only("Page")["Back"]
        self.assertIn('<a href="obsidian://open?vault=My%20vault&amp;file=SQL%2FA">Tutorial</a>', page)
        self.assertIn('<a href="anytype://object?objectId=a&amp;spaceId=b.c">T</a>', page)
        self.assertNotIn("<a ", self.only('"Not links"')["Back"])

    def test_duplicates_refused(self):
        self.add(*self.MIXED)
        code, out = self.run_script("add", self.cards(*self.MIXED))
        self.assertEqual(code, 1, out)
        self.assertEqual(self.col.note_count(), 6)

    def test_check_adds_nothing(self):
        code, out = self.run_script("check", self.cards(*self.MIXED))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.col.note_count(), 0)
        self.assertNotIn("Test", self.anki.deckNames())

    def test_export_matches_add(self):
        self.add(*self.MIXED)
        out = self.dir / "out.txt"
        self.assertEqual(self.run_script("export", self.dir / "cards.json", out)[0], 0)
        other = Collection(str(self.dir / "other.anki2"))
        self.addCleanup(other.close)
        other.import_csv(ImportCsvRequest(path=str(out), metadata=other.get_csv_metadata(str(out), None)))
        content = lambda c: sorted((tuple(n.fields), tuple(sorted(n.tags))) for n in map(c.get_note, c.find_notes("")))
        self.assertEqual(content(other), content(self.col))

    def test_bad_cards_are_errors(self):
        bad = [
            {"type": "cloze", "text": "no gap"}, {"type": "cloze", "text": "{{c1::a::b::c}}"},
            {"type": "cloze", "text": "{{c1::open"}, {"front": "q", "back": ""}, {"type": "nope"},
            {"type": "typed", "front": "a", "back": "b", "extra": "c"}, {"front": "t", "back": "b", "tags": ["two words"]},
            {"type": "reversed", "front": "a", "back": "b", "extra": "c"}, {"front": "![](/nope/x.png)", "back": "b"},
            {"front": "q", "back": "b", "typo": "x"},
        ]
        for card in bad:
            with self.subTest(card=card):
                code, out = self.run_script("add", self.cards({"front": "fine", "back": "fine"}, card))
                self.assertEqual(code, 1)
                self.assertIn("card 2: ERROR", out)
        self.assertEqual(self.col.note_count(), 0)

    def test_weak_cards_get_warnings(self):
        for card, text in [
            ({"front": "Is it good?", "back": "x"}, "yes/no"),
            ({"front": "Which?", "back": "- a\n- b\n- c"}, "list"),
            ({"front": "Why?", "back": "word " * 30}, "30 words"),
        ]:
            with self.subTest(text=text):
                code, out = self.run_script("check", self.cards(card))
                self.assertEqual(code, 0, out)
                self.assertIn(text, out)

    def test_media_and_speech(self):
        (self.dir / "heart pic.png").write_bytes(b"\x89PNG\r\n\x1a\nfake")
        (self.dir / "perro.mp3").write_bytes(b"ID3fake")
        self.add({"front": f"Organ?\n![]({self.dir}/heart pic.png)", "back": "heart"},
                 {"front": f"Listen [sound:{self.dir}/perro.mp3]", "back": "dog"},
                 {"front": "[anki:tts lang=es_ES]el gato[/anki:tts]", "back": "cat"})
        self.assertEqual(sorted(f.split("-")[0] for f in os.listdir(self.col.media.dir())), ["heart", "perro"])
        self.assertFalse(self.col.media.check().missing)
        tags = lambda q: self.col.get_card(self.col.find_cards(q)[0]).question_av_tags()
        self.assertTrue(tags("Listen")[0].filename.startswith("perro-"))
        self.assertEqual(tags("gato")[0].lang, "es_ES")
        code, _ = self.run_script("export", self.dir / "cards.json", self.dir / "o.txt")
        self.assertEqual(code, 1)
        self.assertFalse((self.dir / "o.txt").exists())

    def test_update(self):
        (self.dir / "a.png").write_bytes(b"\x89PNG\r\n\x1a\nfake")
        self.add({"front": f"Old question\n![]({self.dir}/a.png)", "back": "old answer"})
        note = self.only("Old")
        image = re.search(r'src="([^"]+)"', note["Front"])[1]
        fixes = self.write("fixes.json", {"updates": [
            {"id": note.id, "front": f"New `x<y`\n![]({image})", "back": "new", "extra": "why"}]})
        self.assertEqual(self.run_script("update", fixes)[0], 0)
        self.assertIn("Old", self.col.get_note(note.id)["Front"], "a preview must not change anything")
        code, out = self.run_script("update", fixes, "--apply")
        self.assertEqual(code, 0, out)
        new = self.col.get_note(note.id)
        self.assertIn("<code>x&lt;y</code>", new["Front"])
        self.assertIn(image, new["Front"])
        self.assertEqual(new.tags, ["t"])
        backup, = self.dir.glob("fixes.json.before-*")
        self.assertIn("old answer", backup.read_text(encoding="utf-8"))

    def test_update_refuses_mistakes(self):
        self.add({"front": "Keep me", "back": "b"})
        i = self.only("Keep").id
        for updates in ([{"id": i, "type": "cloze", "text": "{{c1::a}}"}], [{"id": 123, "front": "a", "back": "b"}],
                        [{"id": i, "front": "x", "back": "y"}, {"id": i, "front": "z", "back": "y"}],
                        [{"id": i, "front": "x", "back": "y", "tags": ["z"]}], []):
            with self.subTest(updates=updates):
                self.assertEqual(self.run_script("update", self.write("f.json", {"updates": updates}), "--apply")[0], 1)
        self.assertEqual(self.col.get_note(i)["Front"], "Keep me")

    def test_find_show_decks(self):
        self.add({"front": "Findable", "back": "b"})
        i = str(self.only("Findable").id)
        self.assertIn(i, self.run_script("find", "Findable")[1])
        shown = self.run_script("show", i)[1]
        self.assertIn("Front: Findable", shown)
        self.assertIn("deck: Test | tags: t", shown)
        self.assertIn("Test", self.run_script("decks")[1])

    def test_find_shows_pictures(self):
        picture = Path(self.enterContext(tempfile.TemporaryDirectory())) / "flag-gr.png"
        picture.write_bytes(b"\x89PNG picture")
        self.add({"front": f"![]({picture})", "back": "Greece"})
        self.assertRegex(self.run_script("find", "Greece")[1], r"\[picture: flag-gr-\w+\.png\] \| Greece")

    def option(self, deck, *path):
        value = self.anki.getDeckConfig(deck)
        for key in path:
            value = value[key]
        return value

    def test_settings_change_and_undo(self):
        self.col.decks.id("Spanish")
        before = self.anki.getDeckConfig("Spanish")
        change = ["set", "Spanish", "new-per-day=10", "retention=85", "learning-steps=30s 10m 1h", "relearning-steps=15m",
                  "max-interval=365", "bury=on", "leech-threshold=6", "leech-action=suspend", "reviews-per-day=300"]
        code, out = self.run_script(*change)
        self.assertEqual(code, 0, out)
        self.assertIn("new-per-day: 20 -> 10", out)
        self.assertIn("used by: Default, Spanish", out)
        self.assertIn("until FSRS is turned on", out)
        self.assertEqual(self.anki.getDeckConfig("Spanish"), before, "a preview must not change anything")
        code, out = self.run_script(*change, "--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.option("Spanish", "new", "perDay"), 10)
        self.assertAlmostEqual(self.option("Spanish", "desiredRetention"), 0.85, 4)
        self.assertEqual(self.option("Spanish", "new", "delays"), [0.5, 10, 60])
        self.assertTrue(self.option("Spanish", "new", "bury") and self.option("Spanish", "buryInterdayLearning"))
        self.assertEqual(self.option("Spanish", "lapse", "leechAction"), 0)
        shown = self.run_script("settings", "Spanish")[1]
        for text in ("learning-steps: 30s 10m 1h", "retention: 85%", "bury: on", "max-interval: 365 days", "FSRS: off"):
            self.assertIn(text, shown)
        # An unrelated change made since must survive the undo.
        self.col.decks.update_config({**self.anki.getDeckConfig("Spanish"), "maxTaken": 45})
        backup = re.search(r"undo (\S+\.json)", out)[1]
        self.assertEqual(self.run_script("undo", backup)[0], 0)
        self.assertEqual(self.option("Spanish", "new", "perDay"), 10, "a preview must not change anything")
        code, out = self.run_script("undo", backup, "--apply")
        self.assertEqual(code, 0, out)
        after = self.anki.getDeckConfig("Spanish")
        self.assertEqual({**after, "mod": 0, "usn": 0}, {**before, "mod": 0, "usn": 0, "maxTaken": 45})

    def test_settings_warnings(self):
        for pair, text in [("new-per-day=50", "500 reviews"), ("retention=98", "below 97%"), ("retention=0.75", "below 80%"),
                           ("reviews-per-day=20", "hide due cards"), ("max-interval=30", "maximum interval"),
                           ("leech-threshold=2", "leech threshold")]:
            with self.subTest(pair=pair):
                self.assertIn(text, self.run_script("set", "Default", pair)[1])
        self.col.set_config("fsrs", True)
        self.assertIn("a day or more", self.run_script("set", "Default", "learning-steps=10m 1d")[1])
        self.assertNotIn("until FSRS", self.run_script("set", "Default", "retention=88")[1])
        self.assertIn("FSRS: on", self.run_script("settings", "Default")[1])

    def test_bad_settings_refused(self):
        for args in (["Default", "new-per-day=-5"], ["Default", "new-per-day=ten"], ["Default", "retention=100"],
                     ["Default", "retention=5"], ["Default", "retention=nan"], ["Default", "learning-steps=10"],
                     ["Default", "learning-steps="], ["Default", "learning-steps=0m"], ["Default", "bury=maybe"],
                     ["Default", "typo=1"], ["Default", "bury=on", "bury=off"], ["Missing", "bury=on"], ["Default"]):
            with self.subTest(args=args):
                code, out = self.run_script("set", *args, "--apply")
                self.assertEqual(code, 1, out)
                self.assertNotIn("Traceback", out)
        self.assertEqual(self.run_script("undo", self.write("x.json", {"deck": "Default"}), "--apply")[0], 1)
        self.assertEqual(self.run_script("set", "Default", "new-per-day=20", "--apply")[0], 0)
        self.assertFalse(hasattr(self.anki, "saves"))

    def test_own_preset(self):
        self.col.decks.id("Spanish")
        self.run_script("preset", "Spanish", "Languages")
        self.assertEqual(self.option("Spanish", "name"), "Default", "a preview must not change anything")
        code, out = self.run_script("preset", "Spanish", "Languages", "--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.run_script("set", "Spanish", "new-per-day=5", "--apply")[0], 0)
        self.assertEqual((self.option("Spanish", "new", "perDay"), self.option("Default", "new", "perDay")), (5, 20))
        self.assertEqual(self.run_script("preset", "Spanish", "Default", "--apply")[0], 0)
        self.assertEqual(self.option("Spanish", "id"), 1)

    def studied(self, deck):
        return set(self.queue(deck))

    def queue(self, deck):
        """Fronts of the cards Anki shows when this deck is opened, in order."""
        self.col.decks.select(self.col.decks.id_for_name(deck))
        queued = self.col.sched.get_queued_cards(fetch_limit=100).cards
        return [self.col.get_card(q.card.id).note().fields[0] for q in queued]

    def test_subjects_stay_apart(self):
        path = self.write("cards.json", {"deck": "SQL::Postgres", "cards": [
            {"front": "pg", "back": "1"}, {"deck": "SQL", "front": "join", "back": "2"},
            {"deck": "Java", "front": "java", "back": "3"}, {"deck": "Spanish", "front": "hola", "back": "4"}]})
        code, out = self.run_script("add", path)
        self.assertEqual(code, 0, out)
        self.assertIn("SQL::Postgres (1), SQL (1), Java (1), Spanish (1)", out)
        self.assertEqual(self.studied("SQL"), {"pg", "join"})
        self.assertEqual(self.studied("SQL::Postgres"), {"pg"})
        self.assertEqual(self.studied("Java"), {"java"})
        self.assertEqual(self.studied("Spanish"), {"hola"})

    def test_deck_names(self):
        self.col.decks.id("SQL::Postgres")
        code, out = self.run_script("check", self.cards({"deck": "postgres", "front": "a", "back": "b"}))
        self.assertIn("Did you mean 'SQL::Postgres'", out)
        for bad in ("", "SQL::", "::x", "SQL:: x", 5):
            with self.subTest(bad=bad):
                self.assertEqual(self.run_script("add", self.cards({"deck": bad, "front": "a", "back": "b"}))[0], 1)
        self.assertEqual(self.col.note_count(), 0)

    def test_move(self):
        self.add({"type": "reversed", "front": "Misfiled", "back": "b"})
        i = self.only("Misfiled").id
        self.assertIn("2 cards: 'Test' -> 'SQL::Postgres'", self.run_script("move", "SQL::Postgres", i)[1])
        self.assertEqual(len(self.col.find_cards("deck:Test")), 2, "a preview must not change anything")
        self.assertEqual(self.run_script("move", "SQL::Postgres", i, "--apply")[0], 0)
        self.assertEqual(len(self.col.find_cards("deck:SQL::Postgres")), 2)
        self.assertEqual(self.run_script("move", "SQL::", i, "--apply")[0], 1)
        self.assertEqual(self.run_script("move", "SQL", 123, "--apply")[0], 1)

    def test_order_puts_basics_first(self):
        card = lambda front, *tags, **kw: {"front": front, "back": "b", "tags": list(tags), **kw}
        self.add(card("adv", "level::3-advanced"), card("mid", "level::2-intermediate"), card("bug"),
                 card("basic1", "level::1-basic"), card("basic2", "level::1-basic"),
                 card("sub-adv", "level::3-advanced", deck="Test::Sub"), card("sub-basic", "level::1-basic", deck="Test::Sub"),
                 card("other", "level::3-advanced", deck="Other"))
        first = self.queue("Test")
        self.assertEqual(first, ["adv", "mid", "bug", "basic1", "basic2", "sub-adv", "sub-basic"])
        code, out = self.run_script("order", "Test")
        self.assertEqual(code, 0, out)
        self.assertIn("no level (1), then 1-basic (2), then 2-intermediate (1), then 3-advanced (1)", out)
        self.assertEqual(self.queue("Test"), first, "a preview must not change anything")
        code, out = self.run_script("order", "Test", "--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.queue("Test"), ["bug", "basic1", "basic2", "mid", "adv", "sub-basic", "sub-adv"])
        self.assertIn("Nothing to change", self.run_script("order", "Test", "--apply")[1])

    def test_order_leaves_studied_and_suspended_cards(self):
        self.add({"front": "studied", "back": "b", "tags": ["level::3-advanced"]},
                 {"front": "held", "back": "b", "tags": ["level::3-advanced"]},
                 {"front": "adv", "back": "b", "tags": ["level::3-advanced"]},
                 {"type": "reversed", "front": "basic", "back": "b2", "tags": ["level::1-basic"]})
        get = lambda q: self.col.get_card(self.col.find_cards(q)[0])
        self.col.sched.set_due_date([get("studied").id], "5")
        self.col.sched.suspend_cards([get("held").id])
        before = [(get(q).due, get(q).type, get(q).queue) for q in ("studied", "held")]
        code, out = self.run_script("order", "Test", "--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual([(get(q).due, get(q).type, get(q).queue) for q in ("studied", "held")], before)
        self.assertLess(get("basic").due, get("adv").due)

    def test_overview(self):
        self.col.decks.id("C_1")
        self.col.decks.id("CX1")
        self.add(*[{"deck": "C_1", "front": f"{i}", "back": "b", "tags": [topic, level]} for i, (topic, level) in enumerate(
            [("java::classes", "level::1-basic")] * 3 + [("java::threads", "level::3-advanced")] * 2)],
            {"deck": "CX1", "front": "elsewhere", "back": "b"})
        cards = [self.col.get_card(c) for c in self.col.find_cards("tag:java::threads")]
        self.col.sched.set_due_date([cards[0].id], "40")
        known = self.col.get_card(cards[0].id)
        known.lapses = 3
        self.col.update_card(known)
        code, out = self.run_script("overview", "C_1")
        self.assertEqual(code, 0, out)
        table = {line.split()[0]: line.split()[1:] for line in out.splitlines()}
        self.assertEqual(table["cards"], ["1-basic", "3-advanced", "new", "learning", "young", "known", "struggling"])
        self.assertEqual(table["ALL"], ["5", "3", "2", "4", "0", "0", "1", "1"])
        self.assertEqual(table["java::threads"], ["2", "0", "2", "1", "0", "0", "1", "1"])
        self.assertEqual(self.run_script("overview", "Missing")[0], 1)

    def test_tag_and_untag(self):
        self.add({"front": "Taggable", "back": "b"})
        i = self.only("Taggable").id
        self.assertEqual(self.run_script("tag", "java::threads", i)[0], 0)
        self.assertEqual(sorted(self.col.get_note(i).tags), ["java::threads", "t"])
        self.assertEqual(self.run_script("untag", "t", i)[0], 0)
        self.assertEqual(self.col.get_note(i).tags, ["java::threads"])
        for args in (("two words", i), ("java::", i), ("x", 123)):
            self.assertEqual(self.run_script("tag", *args)[0], 1)

    def test_unsuspend(self):
        self.add({"type": "reversed", "front": "Hard one", "back": "b", "tags": ["leech", "keep"]})
        note = self.only("Hard")
        self.col.sched.suspend_cards(note.card_ids()[:1])
        code, out = self.run_script("unsuspend", note.id)
        self.assertEqual(code, 0, out)
        self.assertIn("1 of 2", out)
        self.assertFalse(any(self.anki.areSuspended(note.card_ids())))
        self.assertEqual(sorted(self.col.get_note(note.id).tags), ["keep", "t"])

    def test_suspend(self):
        self.add({"type": "reversed", "front": "Later", "back": "b"})
        note = self.only("Later")
        code, out = self.run_script("suspend", note.id)
        self.assertEqual(code, 0, out)
        self.assertTrue(all(self.anki.areSuspended(note.card_ids())))
        self.assertIn(f"unsuspend {note.id}", out)

    def test_check_reports_tags_and_hints(self):
        self.add({"front": "x", "back": "y", "tags": ["java::threads"]})
        out = self.run_script("check", self.cards(
            {"front": "a", "back": "b", "tags": ["java::thread", "level::1-basic"]},
            {"type": "cloze", "text": "{{c1::fui::ir}} y {{c2::voy::ir}}", "tags": ["Java::Threads"]},
            {"front": "c", "back": "d", "tags": ["level::1-basic"]}))[1]
        self.assertIn("New tags: java::thread (did you mean java::threads?), level::1-basic\n", out)
        self.assertIn("Hints on the front: card 2 'ir', card 2 'ir'", out)
        self.assertIn("No topic tag such as java::threads on card 3\n", out)

    def test_sync_without_login(self):
        code, out = self.run_script("sync")
        self.assertEqual(code, 1)
        self.assertIn("log in", out)

    def test_anki_closed(self):
        code, out = self.run_script("add", self.cards({"front": "a", "back": "b"}), url="http://127.0.0.1:1")
        self.assertEqual(code, 1)
        self.assertIn("You need to open the Anki app to continue.", out)
        self.assertNotIn("Traceback", out)

    def test_check_without_anki_still_finds_mistakes(self):
        code, out = self.run_script("check", self.cards({"front": "a", "back": "b"}), url="http://127.0.0.1:1")
        self.assertEqual(code, 0, out)
        self.assertIn("No mistakes in 1 notes", out)
        self.assertIn("weren't compared", out)
        code, out = self.run_script("check", self.cards({"front": "", "back": "b"}), url="http://127.0.0.1:1")
        self.assertEqual(code, 1)
        self.assertIn("front is empty", out)

    def test_help(self):
        code, out = self.run_script("--help")
        self.assertEqual(code, 0)
        for command in ("decks", "find", "show", "check", "add", "export", "update", "move", "order", "overview",
                        "settings", "set", "undo", "preset", "tag", "untag", "suspend", "unsuspend", "sync"):
            self.assertRegex(out, rf"(?m)\b{command} ", command)


if __name__ == "__main__":
    unittest.main()
