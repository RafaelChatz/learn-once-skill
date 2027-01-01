"""Tests for study.py (what to make, and the to-do list) in a temporary folder. About 40 seconds.

Run: python3 tests/test_study.py
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile, time, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "plugins/learn-once/skills"
sys.path.insert(0, str(ROOT / "tools"))
from share import SHARED


class Study(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.install("flashcards", "second-brain")

    def install(self, *names):
        shutil.rmtree(self.dir / "skills", ignore_errors=True)
        for n in names:
            (self.dir / "skills" / n / "scripts").mkdir(parents=True)
            (self.dir / "skills" / n / "SKILL.md").touch()
            shutil.copy(SKILLS / "flashcards/scripts/study.py", self.dir / "skills" / n / "scripts")
        self.script = self.dir / "skills" / names[0] / "scripts/study.py"

    def start(self, *words, **more):
        return subprocess.Popen([sys.executable, "-B", self.script, *map(str, words)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, env={**os.environ, "XDG_DATA_HOME": str(self.dir / "data"), "CLAUDE_CONFIG_DIR": str(self.dir / "claude")})

    def good(self, *words, text=""):
        p = self.start(*words)
        out, err = p.communicate(text)
        self.assertEqual((p.returncode, err), (0, ""), out + err)
        return out

    def bad(self, message, *words, text=""):
        p = self.start(*words)
        out, err = p.communicate(text)
        self.assertEqual(p.returncode, 1, out + err)
        self.assertIn(message, err)

    def make(self, *where):
        return re.search(r"Make: (.*)", self.good("status", *where))[1]

    def test_choices(self):
        self.assertEqual(self.make("Java", "java::threads"), "tutorial and cards")
        self.good("make", "cards", "Java", "java::threads")
        self.assertEqual(self.make("java", "Java::Threads"), "only cards (remembered for java::threads)")
        self.assertEqual(self.make("Java", "java::threads::locks"), "only cards (remembered for java::threads)")
        self.assertEqual(self.make("Java", "java::classes"), "tutorial and cards")
        self.good("make", "tutorial", "SQL")
        self.assertEqual(self.make("SQL::Postgres", "postgres::locking"), "only a tutorial (remembered for SQL)")
        self.assertEqual(self.make("SQLite"), "tutorial and cards")
        self.assertIn("  java::threads: only cards", self.good("status"))

    def test_the_latest_choice_wins(self):
        self.good("make", "cards", "Java", "java::threads")
        self.good("make", "cards", "Java::Quarkus")
        self.good("make", "tutorial", "Javascript")
        out = self.good("make", "both", "Java")
        self.assertIn("replaces java::threads: only cards", out)
        self.assertIn("replaces Java::Quarkus: only cards", out)
        self.assertEqual(self.make("Java", "java::threads"), "tutorial and cards (remembered for Java)")
        self.assertEqual(self.make("Javascript"), "only a tutorial (remembered for Javascript)")
        self.good("make", "cards")
        self.assertEqual(self.make("Java", "java::threads"), "only cards (remembered for everything)")
        self.good("make", "both", "Java", "java::threads")
        self.assertEqual(self.make("Java", "java::threads"), "tutorial and cards (remembered for java::threads)")
        self.assertEqual(self.make("Java"), "only cards (remembered for everything)")

    def test_one_skill_alone(self):
        self.install("flashcards")
        out = self.good("status", "Java")
        self.assertIn("The skill for tutorials isn't installed.", out)
        self.assertNotIn("Make:", out)
        self.good("make", "tutorial", "Java")
        self.assertIn("but Java is set to only a tutorial", self.good("status", "Java"))
        self.install("second-brain")
        self.assertNotIn("isn't installed", self.good("status", "Java"))

    def test_plan_and_finish(self):
        self.good("plan", "Java", "-", text="Classes | java::classes | start here\n\nThreads | java::threads\nStreams\n")
        self.good("add", "Joins", "SQL", "sql::joins")
        out = self.good("status", "Java", "java::threads")
        self.assertIn("On the list for this topic:\n  #2 Threads", out)
        self.assertIn("To do for Java: 3. Next: #1 Classes  [java::classes]", out)
        self.assertIn("Still to do for #1 Classes: cards", self.good("done", 1, "tutorial"))
        self.bad("waiting for: cards", "done", 1, "tutorial")
        self.assertIn("Next: #2 Threads  [java::threads]\n2 left for Java", self.good("done", 1, "cards"))
        self.good("first", 3)
        self.assertIn("Next: #3 Streams", self.good("status", "java"))
        self.good("make", "cards", "Java")
        self.assertIn("Done: Streams", self.good("done", 3, "cards"))  # only cards were wanted
        self.assertIn("Nothing left for Java.", self.good("done", 2))
        self.assertEqual(self.good("todo", "Java"), "Nothing on the list for Java.\n")
        self.assertIn("#1 Classes", self.good("todo", "--all"))

    def test_a_plan_for_only_cards(self):
        self.good("plan", "Geography", "-", "--make", "cards", text="Flags 1 | geography::flags\n")
        self.assertIn("Done: Flags 1", self.good("done", 1, "cards"))
        self.assertIn("tutorial and cards", self.good("status", "Geography", "geography::flags"))  # not a lasting choice

    def test_both_skills_share_one_lesson(self):
        flashcards = self.script
        second_brain = self.dir / "skills/second-brain/scripts/study.py"
        self.good("add", "Threads", "Java", "java::threads")
        self.script = second_brain
        self.good("done", 1, "tutorial")
        self.script = flashcards
        self.assertIn("#1 Threads  [java::threads]  tutorial saved, still to do: cards", self.good("status", "Java"))
        self.assertIn("Done: Threads", self.good("done", 1, "cards"))
        self.script = second_brain
        self.assertEqual(self.good("done", 1, "tutorial"), "Already done: Threads\n")

    def test_list(self):
        self.assertEqual(self.good("todo"), "The list is empty.\n")
        self.good("add", "Ask about  exams")
        self.assertIn("Already on the list: #1", self.good("add", "ask about exams"))
        self.good("add", "Indexes", "SQL::Postgres", "--note", "https://example.com/a?b=1", "--make", "tutorial", "--first")
        self.assertEqual(self.good("todo"), "SQL::Postgres\n  #2 Indexes  only a tutorial\n       https://example.com/a?b=1\nOther\n  #1 Ask about exams\n")
        self.assertIn("#2", self.good("todo", "sql"))
        self.assertIn("Taken off", self.good("drop", 2))
        self.assertNotIn("Indexes", self.good("todo"))
        self.assertIn("Back on the list", self.good("reopen", 2))
        self.bad("no number 9", "done", 9)
        self.bad("such as java::threads", "add", "x", "Java", "threads")

    def test_the_note_can_change(self):
        self.good("add", "Maps", "Java", "java::collections", "--note", "include: HashMap")
        self.assertIn("include: HashMap, TreeMap", self.good("note", 1, "include: HashMap, TreeMap"))
        self.assertEqual(self.good("todo").count("include:"), 1)
        self.assertIn("#1 Maps and sets", self.good("note", 1, "include: HashSet", "--title", "Maps  and sets"))
        self.assertIn("#1 Maps and sets", self.good("note", 1, "include: HashMap"))
        self.bad("no number 9", "note", 9, "x")

    def test_combining_lessons(self):
        self.good("source", "Book", "Java")
        self.good("add", "Maps", "Java", "java::collections", "--note", "include: HashMap", "--source", "Book", "--part", "ch. 1")
        self.good("add", "Sets", "Java", "--note", "include: HashSet", "--source", "Book", "--part", "ch. 2", "--make", "cards")
        self.good("add", "Virtual threads", "Java")
        self.good("explains", 2, "hashing")
        out = self.good("merge", 1, 2, 3, "--title", "Maps and more")
        self.assertIn("#1 Maps and more  [java::collections]  tutorial and cards\n     from: Book (ch. 1; ch. 2)\n     include: HashMap; HashSet; Virtual threads", out)
        self.assertIn("hashing: explained in #1", self.good("where", "hashing"))
        self.assertIn("To do for Java: 1.", self.good("status", "Java"))
        self.assertIn("(now in #1)", self.good("todo", "--all"))
        self.assertIn("Back on the list: #2 Sets", self.good("reopen", 2))
        self.bad("two different", "merge", 1, 1)
        self.bad("#3 is dropped", "merge", 1, 3)
        self.bad("no number 9", "merge", 1, 9)
        (self.dir / "cards.json").write_text("{}")
        self.good("draft", 2, self.dir / "cards.json")
        self.bad("#2 has a draft", "merge", 1, 2)

    def test_combining_without_notes(self):
        for t in ("Joins", "Left join"):
            self.good("add", t, "SQL")
        self.assertIn("#1 Joins\n     include: Left join", self.good("merge", 1, 2))

    def test_what_builds_on_what(self):
        for title, subject in (("Kubernetes", "DevOps"), ("Docker", "DevOps"), ("Sharing GPUs", "AI"), ("Zorbel", "Unknown"), ("Joins", "SQL"), ("Unions", "SQL")):
            self.good("add", title, subject)
        self.assertIn("#1 Kubernetes  after #2 Docker", self.good("needs", 1, 2))
        self.good("needs", 3, 1)
        self.bad("in a circle", "needs", 2, 3)
        self.assertNotIn("after", self.good("todo", "DevOps").split("Docker\n")[-1])
        self.assertIn("Next: #2 Docker", self.good("status"))
        out = self.good("recommend")
        self.assertTrue(out.startswith("1. #2 Docker\n     why: 2 more on the list build on it\n2. #5 Joins\n     why: nothing"), out)
        self.assertNotIn("Unions", out)
        self.assertIn("3 can be started now, 2 come after another lesson, 1 unknown", out)
        self.assertIn("2. #6 Unions", self.good("recommend", "SQL"))
        self.good("first", 6)
        self.assertIn("1. #6 Unions\n     why: the user put it first", self.good("recommend"))
        self.assertIn("Next: #1 Kubernetes", self.good("done", 2))
        self.assertIn("goes on after Docker", self.good("recommend", "DevOps"))
        self.good("needs", 1, 5)
        self.good("needs", 1, 5, "--remove")
        self.assertNotIn("after #5", self.good("todo"))
        self.assertIn("Nothing to recommend: the list is empty", self.good("recommend", "Spanish"))

    def test_combining_keeps_the_order(self):
        for t in "ABCD":
            self.good("add", t, "X")
        self.good("needs", 2, 1)
        self.good("needs", 3, 2)
        self.bad("in a circle", "merge", 1, 3)  # B is between them
        self.assertIn("after #4 D", self.good("needs", 1, 4))
        self.good("merge", 1, 2)
        self.assertIn("#3 C  after #1 A", self.good("todo"))
        self.assertIn("#1 A  after #4 D", self.good("todo"))

    def test_drafts(self):
        cards = self.dir / "cards.json"
        cards.write_text("[1]")
        self.good("add", "Threads: cards", "Java", "java::threads", "--make", "cards", "--draft", cards)
        cards.unlink()
        out = self.good("status")
        self.assertIn("Written but not saved yet:", out)
        self.assertEqual(Path(re.search(r"draft: (.*)", out)[1]).read_text(), "[1]")
        self.good("done", 1)
        self.assertNotIn("draft", self.good("status") + self.good("todo", "--all"))
        self.bad("No such file", "add", "Other", "--draft", cards)
        self.assertNotIn("Other", self.good("todo"))  # all or nothing

    def test_both_halves_can_wait(self):
        page, cards = self.dir / "page.md", self.dir / "cards.json"
        page.write_text("# Threads")
        self.good("add", "Threads", "Java", "java::threads")
        self.good("draft", 1, page)
        for text in ("[1]", "[2]"):  # the newer cards replace the older ones, not the page
            cards.write_text(text)
            self.good("draft", 1, cards)
        out = self.good("status")
        waiting = out.partition("not saved yet:")[2].partition("To do")[0]
        self.assertEqual(waiting.count("draft: "), 2)
        self.assertEqual(Path(re.search(r"tutorial draft: (.*)", waiting)[1]).read_text(), "# Threads")
        self.assertEqual(Path(re.search(r"cards draft: (.*)", waiting)[1]).read_text(), "[2]")
        self.good("done", 1, "tutorial")
        out = self.good("status")
        self.assertNotIn("tutorial draft", out)
        self.assertIn("cards draft", out)
        self.assertIn("Done: Threads", self.good("done", 1, "cards"))
        self.assertNotIn("draft", self.good("status"))

    def test_a_book_goes_on_where_it_stopped(self):
        book = self.dir / "ddia.pdf"
        book.touch()
        self.assertIn("goes on at: the beginning", self.good("source", "DDIA", "SQL", "--at", book))
        self.good("plan", "SQL", "-", "--source", "ddia", text="Storage | sql::storage | ch. 3, p. 69-84\nColumns | sql::columns | ch. 3, p. 84-103\n")
        self.good("source", "DDIA", "--next", "ch. 3, p. 84")
        out = self.good("status", "SQL")
        self.assertIn(f"Sources in use:\n  DDIA  [SQL]  goes on at: ch. 3, p. 84\n     {book}\n", out)
        self.assertIn("Next: #1 Storage  [sql::storage]\n     from: DDIA (ch. 3, p. 69-84)", out)
        self.assertIn("DDIA goes on at: ch. 3, p. 84", self.good("done", 1))
        self.assertNotIn("DDIA", self.good("status", "Java"))
        self.assertIn("already known as DDIA", self.good("source", "Another name", "--at", book))
        book.unlink()
        self.assertIn("this file is gone", self.good("sources"))
        self.assertIn("finished", self.good("source", "DDIA", "--finished"))
        self.assertEqual(self.good("sources"), "No sources.\n")
        self.assertIn("DDIA", self.good("sources", "--all"))
        self.assertIn("goes on at: ch. 5", self.good("source", "DDIA", "--next", "ch. 5"))
        self.bad("No source 'Other'", "plan", "SQL", "-", "--source", "Other", text="A | sql::a\n")

    def test_a_link_is_given_once(self):
        out = self.good("add", "Threads", "Java", "java::threads", "--source", "Threads talk", "--at", "https://youtu.be/dQw4w9WgXcQ?si=abc&t=30", "--part", "0:00-12:30")
        self.assertIn("from: Threads talk (0:00-12:30)", out)
        self.good("source", "Threads talk", "--next", "12:30")
        for link in ("https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PL1&index=2", "https://m.youtube.com/watch?app=desktop&v=dQw4w9WgXcQ", "https://www.youtube.com/live/dQw4w9WgXcQ?feature=share"):
            self.assertIn("already known as Threads talk", self.good("source", "Other name", "--at", link))
        self.assertIn("goes on at: 12:30\n     https://www.youtube.com/watch?v=dQw4w9WgXcQ\n", self.good("status", "Java"))
        self.assertIn("from: Threads talk", self.good("add", "More threads", "Java", "--at", "https://youtu.be/dQw4w9WgXcQ"))
        self.good("source", "Course", "--at", "https://www.youtube.com/playlist?list=PL1&si=x")
        self.assertIn("playlist?list=PL1\n", self.good("sources"))
        self.good("source", "Article", "--at", "https://example.com/a?id=3&utm_source=x&utm_medium=y#part")
        self.assertIn("https://example.com/a?id=3#part\n", self.good("sources"))
        self.good("source", "Threads talk", "--finished")
        self.assertIn("Threads talk is at: https://www.youtube.com/watch?v=dQw4w9WgXcQ", self.good("status", "Java"))
        self.assertIn("The note has a link", self.good("add", "Loom", "Java", "--note", "see https://example.com"))
        self.bad("Give its file or address", "add", "Locks", "Java", "--source", "Unknown book")
        self.assertNotIn("Locks", self.good("todo"))

    def test_the_guide_describes_the_whole_database(self):
        self.good("status")
        guide = (SKILLS / "flashcards/references/database.md").read_text()
        rows = {r.split("`")[1]: r for r in guide.splitlines() if r.startswith("| `")}
        with sqlite3.connect(self.dir / "data/study-skills/study.db") as db:
            tables = [t for t, in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
            self.assertEqual(sorted(tables), sorted(rows))
            for t in tables:
                for column in db.execute(f"PRAGMA table_info({t})"):
                    self.assertIn(f"`{column[1]}`", rows[t].split("|", 2)[2], t)

    def test_one_lesson_from_two_sources(self):
        self.good("add", "Isolation", "SQL", "sql::isolation")
        self.good("source", "DDIA")
        self.good("source", "Talk", "--at", "https://youtu.be/x?t=1")
        self.good("use", 1, "DDIA", "ch. 7")
        self.good("use", 1, "https://youtu.be/x?t=1", "4:30-9:00")
        self.assertIn("from: DDIA (ch. 7) + Talk (4:30-9:00)", self.good("use", 1, "ddia", "ch. 7"))
        self.bad("No source", "use", 1, "Blog")
        self.assertIn("from: Talk (9:00-12:00)", self.good("add", "Locks", "SQL", "sql::locks", "--source", "talk", "--part", "9:00-12:00"))
        self.bad("No source", "add", "Other", "--source", "Blog")
        self.assertNotIn("Other", self.good("todo"))

    def gather(self):
        """Lesson 1 with three points from a talk, and a reel that says two things about it."""
        self.good("add", "Isolation", "SQL", "sql::isolation", "--source", "Talk", "--at", "https://youtu.be/dQw4w9WgXcQ", "--part", "0:00-12:00")
        self.good("source", "Reel", "--at", "https://www.instagram.com/dev.tips/reel/AbC-1/?igsh=x")
        self.good("points", 1, "-", "--source", "Talk", text="- Read committed takes a new snapshot for every statement @@ 3:20\n2. A || B is true @@ 4:00\n\nRepeatable read takes its snapshot at BEGIN @@ 5:00\n")

    def test_the_same_from_two_sources(self):
        self.gather()
        new = "In read committed, each statement gets its own snapshot\nWrite skew needs serializable\nJava strings are immutable\n"
        out = self.good("compare", "-", text=new)
        self.assertIn("like point 1 of #1 Isolation", out.split("\n2. ")[0])
        self.assertNotIn("like point", out.split("\n2. ")[1])
        self.assertIn("3. Java strings are immutable\n     new", out)
        self.assertNotIn("Java strings", self.good("lesson", 1))
        self.good("same", 1, "Reel")
        self.good("same", 3, "Reel", "--differs", "at the first query")
        self.good("points", 1, "-", "--source", "Reel", text="Write skew needs serializable")
        out = self.good("lesson", 1)
        self.assertIn("prepared: 4 points, 0 checked\n     from: Talk (0:00-12:00) + Reel", out)
        self.assertIn("Talk (3:20), Reel; NOT CHECKED", out)
        self.assertIn("A || B is true", out)
        self.assertIn("but Reel says: at the first query", out)
        self.assertIn("Only in Talk: 2\nOnly in Reel: 4\n", out)
        self.assertIn("Known: point 4", self.good("points", 1, "-", "--source", "Talk", text="write skew needs SERIALIZABLE!"))
        self.assertNotIn("Only in Reel", self.good("lesson", 1))
        self.bad("There is no point 9", "same", 9, "Reel")
        self.bad("No source", "points", 1, "-", "--source", "Blog", text="x")
        self.bad("No points in it", "points", 1, "-", text="\n")

    def test_points_are_checked(self):
        self.gather()
        self.good("verified", 1, "https://www.postgresql.org/docs/")
        out = self.good("verified", 3, "https://www.postgresql.org/docs/", "--text", "Repeatable read takes its snapshot at the first query")
        self.assertIn("3. Repeatable read takes its snapshot at the first query\n     checked: https://www.postgresql.org/docs/\n     but Talk (5:00) says: Repeatable read takes its snapshot at BEGIN", out)
        self.good("same", 3, "Reel", "--differs", "at the first query")
        self.assertNotIn("but Reel", self.good("same", 3, "Reel"))  # it was right, so now it agrees
        self.assertIn("3 points, 2 checked", self.good("todo"))
        self.bad("Say where", "verified", 2, " ")
        self.good("add", "Locks", "SQL")
        self.assertIn("#2 Locks", self.good("point", 2, "--lesson", 2))
        self.assertIn("from: Talk (4:00)", self.good("lesson", 2))
        self.good("point", 2, "--remove")
        self.assertIn("No points gathered", self.good("lesson", 2))

    def test_new_points_for_a_finished_lesson(self):
        self.gather()
        self.good("done", 1)
        self.assertNotIn("New points", self.good("status", "SQL"))
        self.good("points", 1, "-", "--source", "Reel", text="Write skew needs serializable")
        out = self.good("status", "SQL")
        self.assertIn("New points for finished lessons:\n  #1 Isolation", out)
        self.assertIn("1 new points to add", out)
        self.assertIn("4. Write skew needs serializable  [new]", self.good("lesson", 1))
        self.assertIn("Added to the finished lesson Isolation: 1", self.good("done", 1))
        self.assertNotIn("New points", self.good("status", "SQL"))
        self.assertIn("Already done", self.good("done", 1))

    def test_points_move_with_their_lesson(self):
        self.gather()
        self.good("add", "Locks", "SQL")
        self.good("points", 2, "-", "--source", "Reel", text="Row locks end at commit")
        self.good("merge", 2, 1)
        out = self.good("lesson", 2)
        self.assertIn("Row locks end at commit", out)
        self.assertIn("Read committed takes", out)
        self.good("drop", 2)
        self.assertIn("new", self.good("compare", "-", text="Row locks end at commit"))
        self.bad("off the list", "points", 2, "-", text="x")

    def test_kept_material(self):
        self.gather()
        file, picture = self.dir / "post.md", self.dir / "a.png"
        file.write_text("The caption says write skew")
        picture.write_bytes(b"\x89PNG")
        self.assertIn("Kept as material 1: Reel", self.good("keep", "Reel", file, picture))
        self.assertIn("exactly the same as material 1, Reel", self.good("keep", "Talk", file, picture))
        self.assertIn("Kept as material 1", self.good("keep", "Reel", file, picture))
        self.good("keep", "Talk", "-", "--part", "0:00-12:00", text="Everything said")
        picture.unlink()
        kept = re.search(r"!\[\]\((.*)\)", self.good("material", 1))[1]
        self.assertEqual(Path(kept).read_bytes(), b"\x89PNG")
        self.assertEqual(self.good("material", "Talk").count("\n"), 1)
        self.good("material", 2, "-o", self.dir / "out.md")
        self.assertEqual((self.dir / "out.md").read_text(), "Everything said\n")
        self.assertIn("2. Talk (0:00-12:00): 2 words", self.good("lesson", 1))
        out = self.good("where", "write skew")
        self.assertIn("also in kept material 1: Reel", out)
        (self.dir / "x.pdf").write_bytes(b"%PDF\xff\xfe")
        self.bad("Turn it into text first", "keep", "Talk", self.dir / "x.pdf")
        self.bad("nothing in it", "keep", "Talk", "-", text=" ")
        self.bad("no material 7", "material", 7)

    def test_known_links(self):
        self.gather()
        out = self.good("known", "https://youtube.com/shorts/dQw4w9WgXcQ", "https://instagram.com/p/AbC-1", "https://www.instagram.com/reel/abc-1/", "https://instagram.com/Dev.Tips?hl=en")
        self.assertIn("Talk: #1 Isolation  [sql::isolation] (open)", out)
        self.assertIn("Reel: no lesson yet", out)
        self.assertEqual(out.count("new: "), 2)  # capitals matter in the code of a post
        self.good("source", "Dev Tips", "--at", "https://www.instagram.com/Dev.Tips/?hl=en")
        self.assertIn("known", self.good("known", "http://instagram.com/dev.tips/"))

    def test_checking_and_feedback(self):
        self.good("add", "Isolation", "SQL::Postgres", "postgres::isolation")
        self.bad("isn't finished", "checked", 1)
        self.good("done", 1)
        self.assertIn("not checked yet", self.good("made", "SQL"))
        self.good("checked", 1)
        self.assertRegex(self.good("made"), r"checked 20\d\d-")
        self.good("feedback", "card 3 is vague", "SQL::Postgres", "postgres::isolation")
        self.good("feedback", "shorter answers", "--always")
        out = self.good("status", "SQL")
        self.assertIn("always wants:\n  feedback 2: shorter answers", out)
        self.assertIn("deal with:\n  feedback 1: card 3 is vague  [postgres::isolation]", out)
        self.assertIn("card 3", self.good("status", "SQL::Postgres", "postgres::isolation"))
        self.assertNotIn("card 3", self.good("status", "SQL::Postgres", "postgres::locking"))
        out = self.good("status", "Java", "java::threads")
        self.assertIn("shorter answers", out)
        self.assertNotIn("card 3", out)
        self.good("handled", 1)
        self.assertNotIn("card 3", self.good("made"))
        self.bad("no feedback 9", "handled", 9)

    def test_a_list_from_the_first_version_is_kept(self):
        self.good("status")
        file = self.dir / "data/study-skills/study.db"
        with sqlite3.connect(file) as db:
            db.executescript("DROP TABLE source; DROP TABLE used; DROP TABLE feedback; DROP TABLE idea; DROP TABLE mention; DROP TABLE need; DROP TABLE material; DROP TABLE point; DROP TABLE said; DROP TABLE clearer; DROP TABLE agreed; DROP TABLE switch;"
                             "ALTER TABLE todo DROP COLUMN checked; ALTER TABLE todo DROP COLUMN tidied; ALTER TABLE todo DROP COLUMN saved; PRAGMA user_version = 1;"
                             "INSERT INTO todo (title, subject, place) VALUES ('Old lesson', 'Java', 1);")
        self.good("source", "DDIA")
        self.assertIn("Old lesson", self.good("todo"))
        self.good("done", 1)
        self.assertIn("not checked yet", self.good("made"))

    def test_one_place_for_every_idea(self):
        for title, topic in (("Maps", "java::collections"), ("Hashing", "java::hashing")):
            self.good("add", title, "Java", topic)
        self.assertIn("Not noted yet what it explains: explains 1", self.good("done", 1))
        self.good("explains", 1, "HashMap", "hash code")
        self.assertIn("explained in #1 Maps", self.good("where", "hash maps"))
        self.assertIn("similar: hash code", self.good("where", "hash"))
        self.assertIn("cap: not explained yet\n", self.good("where", "cap"))
        out = self.good("explains", 2, "Hash Code", "bucket")
        self.assertIn("Not changed. hash code: explained in #1 Maps  [java::collections]; also used in #2 Hashing", out)
        self.assertIn("hash code: explained in #2 Hashing  [java::hashing]; also used in #1 Maps", self.good("explains", 2, "hash code", "--move"))
        self.good("explains", 2, "bucket", "--remove")
        self.assertIn("bucket: not explained yet", self.good("where", "bucket"))
        self.assertNotIn("Not noted", self.good("done", 2))
        self.bad("no name", "where", "::")
        self.bad("no number 9", "explains", 9, "x")

    def test_names_of_ideas(self):
        self.good("add", "Languages", "Computer Science")
        self.good("explains", 1, "C++", "C#", "σύσταση", "stack (memory)")
        self.assertIn("C#: explained", self.good("where", "c#"))
        self.assertIn("C: not explained yet\n", self.good("where", "C"))
        self.assertIn("σύσταση: explained", self.good("where", "ΣΥΣΤΑΣΗ"))
        self.assertIn("similar: stack (memory)", self.good("where", "stack"))

    def test_overlaps(self):
        self.good("add", "Maps", "Java")
        self.good("explains", 1, "HashMap", "index")
        self.assertIn("Overlap: HashMap: explained in #1 Maps", self.good("add", "Caches", "System Design", "--note", "include: hash maps, CDN"))
        self.assertNotIn("Overlap", self.good("note", 2, "include: escape, CDN"))
        self.good("note", 2, "include: HashMap")
        self.good("done", 1)
        self.good("add", "Trees", "SQL")
        self.good("explains", 3, "B-tree index", "HashMap")
        out = self.good("overlaps")
        for text in ("Similar names", "B-tree index: explained in #3", "HashMap: explained in #1 Maps  [Java]; also used in #3 Trees", "#2 Caches  [System Design]: HashMap is in #1", "Lessons compared: 1 new"):
            self.assertIn(text, out)
        self.good("tidied")
        self.good("drop", 2)
        self.assertIn("No overlaps found.\nLessons compared: 0", self.good("overlaps"))
        self.assertIn("Similar names", self.good("overlaps", "--all"))

    def test_time_to_tidy(self):
        for n in range(1, 9):
            self.good("add", f"Lesson {n}", "Java")
            self.good("explains", n, f"idea{n}x")
            self.assertNotIn("Time to tidy", self.good("status"))
            self.good("done", n)
        self.assertIn("Time to tidy: 8 lessons", self.good("status", "Spanish"))
        self.assertIn("Tidied: 8 lessons", self.good("tidied"))
        self.assertNotIn("Time to tidy", self.good("status"))

    def test_a_dropped_lesson_explains_nothing(self):
        self.good("add", "Old", "Java")
        self.good("explains", 1, "HashMap")
        self.good("drop", 1)
        self.assertIn("not explained yet", self.good("where", "HashMap"))
        self.good("add", "New", "Java")
        self.assertIn("HashMap: explained in #2 New", self.good("explains", 2, "HashMap"))

    def test_a_bad_plan_adds_nothing(self):
        self.bad("such as java::threads", "plan", "Java", "-", text="One | java::one\nTwo | nonsense\n")
        self.bad("empty", "plan", "Java", "-", text="\n")
        self.assertEqual(self.good("todo"), "The list is empty.\n")

    def test_a_plan_is_compared_with_what_is_there(self):
        self.good("plan", "AI", "-", text="Agent files: login rules | ai::files | include: login\nAgent files: threat map | ai::files\nAgent files: design | ai::files\n")
        self.good("add", "Storing passwords", "Security", "security::passwords")
        self.good("explains", 4, "password hashing")
        self.good("done", 4)
        self.good("drop", 3)
        self.good("add", "Flags 1", "Geography")
        before = self.good("todo", "--all")
        out = self.good("plan", "Web", "-", "--check", text="Shop: login | web::shop | include: password hashing\nShop: how it should look: design | web::shop\nShop: taxes | web::shop\nShop: login page | web::shop\n")
        first, second, third, fourth = re.split(r"\n\d\. ", out)
        self.assertIn("on the list: #1 Agent files: login rules", first)
        self.assertIn("finished: #4 Storing passwords", first)
        self.assertIn("password hashing: explained in #4", first)
        self.assertIn("dropped by the user: #3 Agent files: design", second)
        self.assertIn("nothing like it", third)
        self.assertIn("like lesson 1 of this plan: Shop: login", fourth)
        self.assertNotIn("Flags", out)
        self.assertNotIn("Not searched", out)  # neither script is there in this test
        (self.dir / "skills/flashcards/scripts/anki.py").write_text("import sys\nsys.exit('You need to open the Anki app to continue.')")
        (self.dir / "skills/second-brain/scripts/brain.py").write_text("import sys\nprint('Taxes in the EU  [Law, law::taxes, 2026-01-02]\\n    id: Law/Taxes in the EU.md\\n1 found' if sys.argv[1:] == ['find', 'taxe'] else '0 found')")
        out = self.good("plan", "Web", "-", "--check", text="Shop: taxes | web::shop\nShop: delivery | web::shop\n")
        self.assertIn("tutorials with 'taxe': 1\n       Taxes in the EU  [Law, law::taxes, 2026-01-02]\n2. Shop: delivery\n     nothing like it", out)
        self.assertIn("Not searched: cards (You need to open the Anki app to continue.)", out)
        self.assertEqual(self.good("todo", "--all"), before)
        for out in (self.good("plan", "Web", "-", text="Login rules | web::shop\n"), self.good("add", "Shop: rules for the login", "Web", "web::shop")):  # also without --check
            self.assertIn("Similar: on the list: #1 Agent files: login rules", out)
            self.assertIn("drop ", out)

    def test_the_names_a_lesson_must_include_are_searched_too(self):
        (self.dir / "skills/flashcards/scripts/anki.py").write_text("import sys\nprint('- [1] ' + sys.argv[2])")
        (self.dir / "skills/second-brain/scripts/brain.py").write_text("import sys\nprint(sys.argv[2] + '  [Web, web::x, 2026-01-02]')")
        out = self.good("plan", "Web", "-", "--check", text="AI input | web::x | include: SQL injection, cross-site scripting (XSS), no more: a cause. Not this, or that\n")
        self.assertIn('- [1] "input" OR w:ai OR "SQL injection" OR "cross-site scripting" OR w:XSS', out)  # 'ai' is also in 'Jamaica'
        self.assertIn("tutorials with 'input' or 'SQL injection' or 'cross-site scripting' or 'XSS'", out)
        self.assertNotIn("Not this", out)
        self.assertIn("SQL injection", self.good("add", "Holes", "Web", "web::x", "--note", "include: SQL injection"))
        self.assertNotIn("p. 3", self.good("plan", "Web", "-", "--source", "Book", "--check", text="Taxes | web::x | include: p. 3\n"))  # a place in the source

    def test_a_lesson_that_is_half_done(self):
        self.good("add", "Classes", "Java", "java::classes")
        self.good("add", "Sets", "Java", "java::sets")
        self.good("done", 1, "tutorial")
        self.assertIn("#1 Classes  [java::classes]  tutorial saved, still to do: cards", self.good("todo"))
        self.bad("#1 is half done: its tutorial is saved", "merge", 2, 1)
        self.bad("waiting for: cards", "done", 1, "tutorial")
        self.assertIn("Done: Classes", self.good("done", 1, "cards"))
        self.assertNotIn("only cards", self.good("made"))  # both were made
        self.assertIn("Still to do for #1 Classes: tutorial", (self.good("reopen", 1), self.good("done", 1, "cards"))[1])

    def test_a_plan_takes_the_place_of_a_whole_subject(self):
        self.good("add", "Docker", "DevOps::Docker")
        self.good("add", "Kubernetes", "DevOps::Kubernetes", "--note", "include: pods. Only link: images are in #1, not #12")
        self.good("needs", 2, 1)
        self.good("use", 1, (self.good("source", "Docs", "--at", "https://docs.docker.com"), "Docs")[1])
        self.good("plan", "DevOps::Docker", "-", text="Images | docker::images\nCompose | docker::compose\n")
        out = self.good("drop", 1, "--into", 3, 4)
        self.assertIn("#2 Kubernetes  after #3 Images, #4 Compose", out)
        self.assertIn("The note of #2 Kubernetes  [DevOps::Kubernetes] still names #1", out)
        self.assertEqual(self.good("todo", "DevOps::Docker").count("from: Docs"), 2)
        self.assertIn("(now in #3, #4)", self.good("todo", "--all"))
        self.assertLess(self.good("todo").index("#4 Compose"), self.good("todo").index("#2 Kubernetes"))  # in the place of Docker
        self.assertNotIn("Docs", self.good("use", 3, "Docs", "--remove"))
        self.bad("#3 doesn't use 'Docs'", "use", 3, "Docs", "--remove")
        self.assertIn("Nothing has to come before #2 Kubernetes", self.good("drop", 3))
        self.bad("other lessons that are on the list", "drop", 2, "--into", 3)
        self.good("add", "Half", "DevOps")
        self.good("done", 5, "cards")
        self.bad("#5 is partly made", "drop", 5, "--into", 4)
        self.good("drop", 5)
        self.good("merge", 4, 2)
        self.good("add", "Clusters", "DevOps", "--note", "Only link: #2")
        self.good("drop", 4, "--into", 6)

    def test_a_new_subject_is_named(self):
        self.assertNotIn("New subject", self.good("add", "Docker", "DevOps::Docker"))  # the first of all
        self.assertIn("New subject: Docker. Does it belong to DevOps::Docker?", self.good("add", "Compose", "Docker"))
        self.assertIn("New subject: Git. The others: DevOps::Docker, Docker", self.good("add", "Worktrees", "Git", "git::worktrees"))
        self.assertNotIn("New subject", self.good("add", "Rebase", "git", "git::rebase"))

    def test_numbers_in_notes_follow_a_merge(self):
        for t in ("One", "Two", "Three"):
            self.good("add", t, "Web")
        self.good("note", 3, "include: x. Only link: y is #2, z is #21")
        self.assertIn("In the note of #3 Three  [Web]: #2 is now #1", self.good("merge", 1, 2))
        self.assertIn("y is #1, z is #21", self.good("todo"))

    def test_a_new_note_says_what_got_lost(self):
        self.good("add", "Maps", "Java", "java::maps", "--note", "include: HashMap, tree maps (sorted). See the docs")
        out = self.good("note", 1, "include: HashMap")
        self.assertIn("No longer in the note: tree maps. Not meant? Put it back with: note 1 'tree maps' --also", out)
        self.assertIn("include: HashMap, tree maps", self.good("note", 1, "tree maps", "--also"))
        self.assertNotIn("No longer", self.good("note", 1, "include: TreeMap, tree maps, Hash Map. More"))
        self.assertIn("include: TreeMap, tree maps, Hash Map, LinkedHashMap. More", self.good("note", 1, "LinkedHashMap", "--also"))
        self.good("add", "Servers", "Web", "--note", "include: Deno. More")
        self.assertIn("include: Deno, Node.js. More", self.good("note", 2, "Node.js", "--also"))
        self.assertIn("LinkedHashMap. More. Only link: sets", self.good("note", 1, "Only link: sets. Not here", "--also"))
        self.assertIn("no `include:` any more", self.good("note", 1, "TreeMap, tree maps, Hash Map, LinkedHashMap"))

    def test_first_takes_along_what_it_needs(self):
        for t in ("Flags", "Embeddings", "RAG", "Scaling RAG"):
            self.good("add", t, "AI")
        self.good("needs", 4, 3)
        self.good("needs", 3, 2)
        self.assertRegex(self.good("first", 4), r"Next: #2 .*\nThen: #3 .*\nThen: #4 ")
        self.assertIn("Next: #2 Embeddings", self.good("status"))
        self.good("drop", 1)
        self.bad("isn't on the list any more", "first", 1)

    def test_lessons_of_one_topic_are_recommended_in_order(self):
        self.good("plan", "AI", "-", text="Files: base | ai::files\nFiles: login | ai::files\nRAG | ai::rag\n")
        self.good("add", "Later", "AI", "ai::x")
        self.good("needs", 4, 2)
        out = self.good("recommend", "AI")
        self.assertIn("#1 Files: base", out)
        self.assertNotIn("#2 Files: login  [", out)

    def test_a_goal_counts_only_for_its_topic(self):
        self.good("plan", "AI", "-", "--goal", "what to write", text="One | ai::files\n")
        self.good("feedback", "shorter answers", "--always")
        out = self.good("status", "AI")
        self.assertIn("The user always wants:\n  feedback 2: shorter answers\nOnly for lessons of that topic or subject:\n  feedback 1: Goal: what to write", out)
        self.assertNotIn("Goal", self.good("status", "AI", "ai::gpus"))

    def test_pages_that_were_looked_up_do_not_crowd_the_status(self):
        self.good("add", "Holes", "Web", "web::x")
        self.good("source", "OWASP", "Web", "--at", "https://owasp.org")
        self.good("source", "A reel", "Web")
        self.assertIn("OWASP", self.good("status", "Web").split("To do")[0])  # not used yet
        self.good("use", 1, "OWASP")
        self.good("use", 1, "A reel")
        out = self.good("status", "Web")
        self.assertNotIn("Sources in use", out)
        self.assertIn("OWASP is at: https://owasp.org", out)
        self.assertNotIn("A reel is at", out)
        self.good("source", "OWASP", "--next", "page 3")
        self.assertIn("OWASP  [Web]  goes on at: page 3", self.good("status", "Web"))

    def test_inspect(self):
        self.assertIn("nothing odd found", self.good("inspect"))
        self.good("plan", "Web", "-", "--goal", "what it is, how to avoid it, how to test it", text="Input | web::holes | include: SQL injection, scripting (XSS), no checks\nLogin | web::holes | include: a, b; c, d. More: e, f, g\n")
        self.good("add", "Docker", "DevOps::Docker", "--note", "a whole subject: make a plan")
        self.good("add", "tumble", "Unknown", "--note", "unknown: perhaps #1")
        self.good("add", "No tag", "Java")
        self.good("add", "Login pages for shops", "Shop", "shop::x", "--note", "include: login pages. Only link: #2, #5")
        self.good("add", "Pages for login", "Shop", "shop::y", "--note", "include: x")
        self.good("add", "Greek words", "Greek", "greek::vocabulary", "--note", "include: " + ", ".join("abcdefghijk"))
        self.good("drop", 5)
        self.good("source", "Unused", "Web", "--at", "https://example.com/x")
        before = self.good("todo", "--all")
        out = self.good("inspect")
        for part in ("#2 Login  [web::holes]: 4 pieces, and the goal", "whole subject", "#3 Docker", "#4 tumble  [Unknown], since", "#6 Login pages for shops  [shop::x]: #5 No tag",
                     "#6 Login pages for shops  [shop::x]: #2 Login", "#7 Pages for login  [shop::y]\n    #6 Login pages for shops", "#8 Greek words  [greek::vocabulary]: 11 pieces", "no lesson uses:\n  Unused"):
            self.assertIn(part, out)
        self.assertNotIn("#1 Input  [web::holes]: ", out)
        self.assertNotIn("Damaged", out)
        self.good("add", "Greek words 2", "Greek", "greek::vocabulary", "--note", "include: k, words")
        self.assertNotIn("#9 Greek words 2", self.good("inspect"))
        self.good("drop", 9)
        before = self.good("todo", "--all")
        self.assertEqual(self.good("todo", "--all"), before)
        self.assertIn("aren't made yet. Do one first", self.good("lesson", 6))
        with sqlite3.connect(self.dir / "data/study-skills/study.db") as db:
            db.execute("INSERT INTO used VALUES (99, 1, '')")
        db.close()
        self.assertIn("used: 1 rows point to a todo that isn't there", self.good("inspect"))

    def test_a_backup_every_day(self):
        self.good("add", "One", "Java")
        folder = self.dir / "data/study-skills/backup"
        self.assertFalse(folder.exists())  # there was nothing to keep yet
        self.good("add", "Two", "Java")
        copy, = folder.iterdir()
        with sqlite3.connect(copy) as db:
            self.assertEqual(db.execute("SELECT title FROM todo").fetchall(), [("One",)])
        db.close()
        for n in range(10, 20):
            shutil.copy(copy, folder / f"study-2025-01-{n}.db")
        copy.unlink()
        self.good("status")
        self.assertEqual(len(list(folder.iterdir())), 7)
        self.assertTrue(copy.exists())

    def test_a_slow_search_does_not_keep_others_away(self):
        (self.dir / "skills/flashcards/scripts/anki.py").write_text("import time\ntime.sleep(3)")
        self.good("add", "One", "Java")
        slow = self.start("add", "Two", "Java")
        time.sleep(1)
        start = time.time()
        self.good("status")
        self.assertLess(time.time() - start, 1.5)
        self.assertEqual(slow.communicate()[1], "")
        self.assertIn("Two", self.good("todo"))

    def test_the_goal_of_a_plan_is_shown_with_each_lesson(self):
        self.bad("the same topic", "plan", "AI", "-", "--goal", "x", text="One | ai::one\nTwo | ai::two\n")
        self.assertEqual(self.good("todo"), "The list is empty.\n")
        self.good("plan", "AI", "-", "--goal", "what to write in each file", text="One | ai::files\nTwo | ai::files\n")
        self.good("done", 1)
        self.assertIn("The user always wants:\n  feedback 1: Goal: what to write in each file", self.good("status", "AI", "ai::files"))
        self.assertNotIn("Goal", self.good("status", "Java"))

    def test_what_made_things_clear(self):
        note = lambda way, text, *rest: self.good("clearer", way, text, *rest)
        self.assertIn("Nothing noted yet", self.good("clearer"))
        note("everyday", "collision: post boxes", "Java", "java::collections")
        note("everyday", "bucket: drawers", "Java", "java::collections")
        self.assertNotIn("pattern", note("everyday", "load factor: a full drawer", "Java", "java::collections"))  # one topic only
        self.assertIn("a hint, not a rule", self.good("status", "Java"))
        self.assertNotIn("Ask the user once", self.good("status", "Java"))
        self.assertIn("That is a pattern now", note("everyday", "lock: one key", "Java", "java::threads"))
        self.assertIn("agree everyday 'Java'", self.good("status", "Java"))
        self.assertNotIn("everyday", self.good("status", "Spanish"))
        self.good("agree", "everyday", "Java")
        self.assertIn("How to explain, agreed with the user:\n  everyday", self.good("status", "Java::Quarkus"))
        self.assertNotIn("Ask the user once", self.good("status", "Java"))
        self.assertNotIn("everyday", self.good("status", "Spanish"))

    def test_a_way_that_stops_helping_or_is_not_wanted(self):
        for topic in ("java::a", "java::b", "java::c"):
            self.good("clearer", "table", f"about {topic}", "Java", topic)
        self.good("agree", "table", "Java")
        self.good("clearer", "table", "first", "Java", "java::d", "--not")
        self.assertNotIn("Ask whether to stop", self.good("status", "Java"))
        self.good("clearer", "table", "second", "Java", "java::e", "--not")
        self.assertIn("Ask whether to stop", self.good("status", "Java"))
        self.good("agree", "table", "Java", "--no")
        self.assertNotIn("Ask the user once", self.good("status", "Java"))
        self.assertIn("Not wanted in Java: table", self.good("clearer"))
        self.good("agree", "table", "Java", "--forget")
        self.assertNotIn("Not wanted", self.good("clearer"))
        self.good("clearer", "--remove", 1)
        self.bad("no note 1", "clearer", "--remove", 1)
        self.bad("Say what was unclear", "clearer", "table")

    def test_features_can_be_switched_off(self):
        self.assertNotIn("Switched off", self.good("status"))
        for n in range(1, 9):
            self.good("add", f"Lesson {n}", "Java")
            self.good("explains", n, f"idea{n}x")
            self.good("done", n)
        self.good("clearer", "everyday", "a: b", "Java", "java::a")
        self.assertIn("Time to tidy", self.good("status"))
        self.good("switch", "tidy", "off")
        self.good("switch", "explaining", "off")
        self.good("switch", "gather", "off")
        out = self.good("status", "Java")
        self.assertNotIn("Time to tidy", out)
        self.assertNotIn("everyday", out)
        self.assertIn("Switched off by the user:\n  explaining", out)
        self.assertIn("Not noted", self.good("clearer", "table", "x", "Java"))
        self.assertIn("read it only when the lesson is made", self.good("known", "https://example.org/a"))
        self.assertIn("off  tidy", self.good("switch"))
        self.good("switch", "tidy", "on")
        self.assertIn("Time to tidy", self.good("status"))
        self.assertIn("tidy is on", self.good("switch", "tidy"))

    def test_the_user_chooses_the_lesson_size(self):
        self.assertNotIn("Lesson size", self.good("status", "Java"))
        self.assertIn("Lesson size: normal", self.good("switch"))
        self.assertIn("Lesson size: small", self.good("switch", "size", "small"))
        self.assertIn("chosen by the user: small", self.good("status", "Java"))
        self.assertIn("Lesson size: small", self.good("switch", "size"))
        self.bad("size can be small, normal, large", "switch", "size", "off")
        self.bad("tidy can be on, off", "switch", "tidy", "large")
        self.assertIn("Lesson size: small", self.good("switch"))
        self.assertIn("on   tidy", self.good("switch"))
        self.assertIn("chosen by the user: large", (self.good("switch", "size", "large"), self.good("status"))[1])
        self.good("switch", "size", "normal")
        self.assertNotIn("Lesson size", self.good("status"))

    def test_offers_leave_the_rest_of_the_file_alone(self):
        file = self.dir / "claude/CLAUDE.md"
        self.assertIn("off  offers", self.good("switch"))
        self.good("switch", "offers", "off")
        self.assertFalse(file.exists())
        self.good("switch", "offers", "on")
        self.good("switch", "offers", "off")
        self.assertFalse(file.exists())
        for mine in ("# Mine\n", "# Mine\r\n\r\nΚαλημέρα\r\n"):
            file.write_bytes(mine.encode())
            file.chmod(0o600)
            self.good("switch", "offers", "on")
            once = file.read_bytes()
            self.good("switch", "offers", "on")
            self.assertEqual(file.read_bytes(), once)
            self.assertTrue(once.startswith(mine.encode()))
            self.assertIn("on   offers", self.good("switch"))
            self.good("switch", "offers", "off")
            self.assertEqual(file.read_bytes().decode().split(), mine.split())
            self.assertEqual(file.stat().st_mode & 0o777, 0o600)
        real = self.dir / "dotfiles.md"
        real.write_text("Linked\n")
        file.unlink()
        file.symlink_to(real)
        self.good("switch", "offers", "on")
        self.assertTrue(file.is_symlink())
        self.assertIn("study skills", real.read_text())
        real.write_text(real.read_text().replace("<!-- study skills: end -->", ""))
        self.bad("Remove it by hand", "switch", "offers", "off")

    def test_many_sessions_at_once(self):
        running = [self.start("add", f"Lesson {n}", "Java") for n in range(12)]
        self.assertEqual([p.wait() for p in running], [0] * 12)
        for p in running:
            p.communicate()
        self.assertIn("To do for Java: 12", self.good("status", "Java"))

    def test_newer_or_broken_database(self):
        self.good("status")
        file = self.dir / "data/study-skills/study.db"
        with sqlite3.connect(file) as db:
            db.execute("PRAGMA user_version = 99")
        self.bad("Update both", "status")
        file.write_bytes(b"not a database, and long enough to be noticed" * 50)
        self.bad("can't be opened", "status")

    def test_both_skills_have_the_same_shared_files(self):
        for name in SHARED:
            self.assertEqual((SKILLS / "flashcards" / name).read_bytes(), (SKILLS / "second-brain" / name).read_bytes(), name)

    def test_main_plugin_leaves_youtube_and_instagram_alone(self):
        """Fetching from them belongs in the add-on, plugins/learn-once-links."""
        for file in SKILLS.glob("*/scripts/*"):
            if file.is_file():
                text = file.read_text()
                for word in ("yt-dlp", "yt_dlp", "instaloader", "cdninstagram", "timedtext"):
                    self.assertNotIn(word, text, file)
                self.assertFalse("urlopen" in text and ("youtube" in text or "instagram" in text), file)
        for file in SKILLS.glob("*/references/*.md"):
            for word in ("youtube.py", "instagram.py"):
                self.assertNotIn(word, file.read_text(), file)


if __name__ == "__main__":
    unittest.main()
