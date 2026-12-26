"""Tests for brain.py with Obsidian folders. No network, no apps, a few seconds.

Run: python3 tests/test_brain.py
"""
import json, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = os.environ.get("BRAIN_SCRIPT", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugins/learn-once/skills/second-brain/scripts/brain.py"))
PAGE = """---
title: {title}
subject: {subject}
topic: postgres::isolation
sources:
  - "Postgres manual: 13.2"
  - https://youtu.be/abc?t=5
---
In short: **isolation** decides what you see. See [[Transactions]].

## Example

```sql
## not a heading [[not a link]]
SELECT 1;
```

## Check yourself

- What?

## My notes

In your own words:
"""


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.env = {**os.environ, "XDG_CONFIG_HOME": str(self.dir / "config"), "XDG_DATA_HOME": str(self.dir / "data"), "HOME": str(self.dir),
                    "ANYTYPE_API_URL": "http://127.0.0.1:1", "PYTHONDONTWRITEBYTECODE": "1"}

    def run_script(self, *args):
        done = subprocess.run([sys.executable, SCRIPT, *map(str, args)], capture_output=True, text=True, env=self.env, stdin=subprocess.DEVNULL)
        self.assertNotIn("Traceback", done.stderr)
        return done.returncode, done.stdout + done.stderr

    def good(self, *args):
        code, out = self.run_script(*args)
        self.assertEqual(code, 0, out)
        return out

    def bad(self, expected, *args):
        code, out = self.run_script(*args)
        self.assertEqual(code, 1, out)
        self.assertIn(expected, out)

    def page(self, text=None, title="Isolation levels", subject="SQL::Postgres", name="page.md"):
        path = self.dir / name
        path.write_text(text or PAGE.format(title=title, subject=subject))
        return path

    def copy(self, id):
        path = self.dir / "copy.md"
        self.good("show", id, "-o", path)
        return path

    def edit(self, path, old, new):
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new))
        return path


class Obsidian(Base):
    ID = "SQL/Postgres/Isolation levels.md"

    def setUp(self):
        super().setUp()
        self.vault = self.dir / "My vault"
        (self.vault / ".obsidian").mkdir(parents=True)
        self.root = self.vault / "Study"
        self.root.mkdir()
        self.good("use", "obsidian", self.root)
        self.file = self.root / self.ID

    def test_nothing_chosen(self):
        (self.dir / "config/second-brain-skill/config.json").unlink()
        self.bad("status", "list")
        self.assertIn("No place chosen", self.good("status"))

    def test_status_finds_vaults(self):
        for where in ("config/obsidian", ".var/app/md.obsidian.Obsidian/config/obsidian"):
            (self.dir / where).mkdir(parents=True)
            (self.dir / where / "obsidian.json").write_text(json.dumps({"vaults": {"a": {"path": str(self.vault)}, "b": {"path": "/gone"}}}))
        out = self.good("status")
        self.assertEqual(out.count(f"  {self.vault}\n"), 1)
        self.assertNotIn("/gone", out)

    def test_use(self):
        self.bad("doesn't exist", "use", "obsidian", self.dir / "nope")
        (self.dir / "plain").mkdir()
        self.assertIn("isn't an Obsidian vault", self.good("use", "obsidian", self.dir / "plain"))

    def test_create(self):
        page = self.page()
        self.assertIn("Preview only", self.good("save", page))
        self.assertFalse(self.file.exists())
        out = self.good("save", page, "--apply")
        self.assertIn("obsidian://open?vault=My%20vault&file=Study%2FSQL%2FPostgres%2FIsolation%20levels", out)
        text = self.file.read_text()
        self.assertRegex(text, r'^---\nsubject: SQL/Postgres\ntopic: postgres/isolation\nsources:\n  - "Postgres manual: 13.2"\n'
                               r'  - https://youtu.be/abc\?t=5\ntags:\n  - postgres/isolation\nupdated: \d{4}-\d\d-\d\d\n---\nIn short')
        self.assertTrue(text.endswith(PAGE.split("---\n", 2)[2]))
        self.assertEqual([p.name for p in self.file.parent.iterdir()], ["Isolation levels.md"])
        self.bad("already exists", "save", page, "--apply")
        self.bad("already exists", "save", self.page(title="isolation LEVELS", subject="Java"), "--apply")

    def test_update_keeps_what_the_user_added(self):
        self.good("save", self.page(), "--apply")
        text = self.file.read_text().replace("tags:\n", "aliases: [iso]\nrating:\n  stars: 5\ntags:\n  - mine\n").replace("In your own words:", "In your own words: like a photo")
        self.file.write_text(text)
        copy = self.edit(self.copy(self.ID), "SELECT 1;", "SELECT 2;")
        out = self.good("save", copy)
        self.assertIn("changed: ## Example", out)
        self.assertNotIn("My notes", out)
        self.assertNotIn("SELECT 2", self.file.read_text())
        out = self.good("save", copy, "--apply")
        new = self.file.read_text()
        for kept in ("aliases:\n  - iso\n", "rating:\n  stars: 5\n", "  - mine\n", "like a photo", "SELECT 2;"):
            self.assertIn(kept, new)
        old = Path(re.search(r"old version is in (.*)", out)[1])
        self.assertIn("SELECT 1;", old.read_text())
        self.assertIn("No changes", self.good("save", self.copy(self.ID), "--apply"))

    def test_update_refuses_to_lose_work(self):
        self.good("save", self.page(), "--apply")
        copy = self.edit(self.copy(self.ID), "SELECT 1", "SELECT 2")
        self.file.write_text(self.file.read_text() + "\nWritten meanwhile\n")
        self.bad("has changed since", "save", copy, "--apply")
        self.assertIn("Written meanwhile", self.file.read_text())
        copy = self.edit(self.copy(self.ID), "Written meanwhile", "")
        self.bad("belongs to the user", "save", copy, "--apply")
        self.good("save", copy, "--apply", "--my-notes")
        self.assertNotIn("meanwhile", self.file.read_text())
        self.bad("in Obsidian", "save", self.edit(self.copy(self.ID), "title: Iso", "title: New iso"), "--apply")

    def test_my_notes_with_smaller_headings(self):
        self.good("save", self.page(PAGE.format(title="A", subject="SQL") + "\n### Later\n\nMine too\n"), "--apply")
        self.bad("belongs to the user", "save", self.edit(self.copy("SQL/A.md"), "Mine too", "Gone"))

    def test_other_notes_are_left_alone(self):
        (self.root / "Diary.md").write_text("secret isolation")
        self.assertIn("0 found", self.good("list"))
        self.assertIn("Diary", self.good("find", "ISOLATION"))
        copy = self.copy("Diary.md")
        copy.write_text(copy.read_text().replace("---\nsecret", "subject: SQL\ntopic: a::b\n---\nsecret more"))
        self.bad("left alone", "save", copy, "--apply")
        self.bad("No such note", "show", "../../page.md")
        self.bad("No such note", "show", "/etc/passwd")

    def test_list_by_subject(self):
        for title, subject in (("A", "SQL"), ("B", "SQL::Postgres"), ("C", "SQLite"), ("D", "Java")):
            self.good("save", self.page(title=title, subject=subject), "--apply")
        out = self.good("list", "sql")
        self.assertIn("2 found", out)
        self.assertIn("4 found", self.good("list"))

    def test_check(self):
        out = self.good("check", self.page())
        self.assertIn("no page yet for: Transactions (Obsidian", out)
        self.assertNotIn("not a link", out)
        for change, message in ((("title: Isolation levels", "title: a/b"), "title can't"), (("title: Isolation levels\n", ""), "title is missing"),
                                (("SQL::Postgres", "SQL::"), "subject must"), (("SQL::Postgres", "../x"), "subject must"), (("SQL::Postgres", "..::x"), "subject must"),
                                (("postgres::isolation", "isolation"), "topic must"), (("SELECT 1;\n```", "SELECT 1;"), "isn't closed"),
                                (("## Example", "# Example"), "use ##")):
            self.bad(message, "check", self.edit(self.page(), *change))
        out = self.good("check", self.page("---\ntitle: A\nsubject: SQL\ntopic: a::b\n---\nhi\n\n#### x\n" + "word " * 1600))
        for text in ("own words", "Check yourself", "no sources", "long for one", "below ###"):
            self.assertIn(text, out)

    def test_links(self):
        self.good("save", self.page(title="Transactions"), "--apply")
        path = self.root / "SQL/Postgres/Transactions.md"
        path.write_text(path.read_text().replace("tags:", "aliases: [ACID]\ntags:"))
        (self.vault / "plan.png").write_bytes(b"")
        start = "In short: **isolation**"
        out = self.good("check", self.edit(self.page(), start, "[[ACID]] ![[plan.png|300]] ![[lost.png]] [[#Example]] [[#Gone]] [[Node.js]]\n\n"
                                           "| a | b |\n|---|---|\n| [[Transactions\\|t]] | [[Nope\\|n]] |\n\n" + start))
        self.assertIn("write [[Transactions|ACID]] instead of [[ACID]]", out)
        self.assertIn("aren't in the vault: lost.png\n", out)
        self.assertIn("no section on this page called: Gone\n", out)
        self.assertIn("no page yet for: Node.js, Nope (", out)
        self.bad("needs a backslash", "check", self.edit(self.page(), start, "| a |\n|---|\n| [[Transactions|t]] |\n\n" + start))
        self.assertIn("Transactions", self.good("find", "acid"))

    def test_table_needs_an_empty_line(self):
        start, table = "In short: **isolation**", "| a | b |\n|---|---|\n| 1 | 2 |\n\n"
        self.bad("empty line above", "check", self.edit(self.page(), start, "Look:\n" + table + start))
        self.good("check", self.edit(self.page(), start, "Look:\n\n" + table + start))
        self.good("check", self.edit(self.page(), start, table + start))

    def test_other_names_can_be_changed(self):
        page = self.edit(self.page(), "sources:", "aliases:\n  - iso\nsources:")
        self.good("save", page, "--apply")
        self.assertIn("changed: aliases", self.good("save", self.edit(self.copy(self.ID), "  - iso\n", "  - iso\n  - levels\n"), "--apply"))
        self.assertIn("aliases:\n  - iso\n  - levels\n", self.file.read_text())

    def test_page_moved_in_obsidian(self):
        self.good("save", self.page(), "--apply")
        self.assertNotIn("in the folder", self.good("list"))
        (self.root / "Java").mkdir()
        self.file.rename(self.root / "Java/Isolation levels.md")
        self.assertIn("in the folder Java, but its subject says SQL::Postgres", self.good("list"))
        id = "Java/Isolation levels.md"
        self.bad("Rename or move", "save", self.edit(self.copy(id), "subject: SQL::Postgres", "subject: Go"), "--apply")
        self.good("save", self.edit(self.copy(id), "subject: SQL::Postgres", "subject: Java"), "--apply")
        self.assertIn("subject: Java\n", (self.root / id).read_text())
        self.assertNotIn("in the folder", self.good("list"))

    def test_the_users_own_subject_property(self):
        (self.root / "Essay.md").write_text("---\nsubject: Maths\n---\nmine")
        self.assertIn("0 found", self.good("list"))
        self.bad("left alone", "save", self.edit(self.copy("Essay.md"), "subject: Maths", "subject: Maths\ntopic: a::b"))

    def test_overview(self):
        path = self.root / "Tutorials.base"
        self.assertIn("Preview only", self.good("overview"))
        self.assertFalse(path.exists())
        self.good("overview", "--apply")
        self.assertIn('    - "file.inFolder(\\"Study\\")"\n', path.read_text())
        self.bad("already exists", "overview", "--apply")
        self.good("use", "obsidian", self.vault)
        self.good("overview", "--apply")
        self.assertNotIn("inFolder", (self.vault / "Tutorials.base").read_text())

    def test_windows_line_ends_and_odd_values(self):
        self.good("save", self.page(title="Año: no".replace(":", ""), subject="Spanish"), "--apply")
        path = self.root / "Spanish/Año no.md"
        path.write_bytes(path.read_text().replace("\n", "\r\n").encode())
        self.assertIn("subject: Spanish\n", self.good("show", "Spanish/Año no.md"))

    def test_anytype_closed(self):
        self.bad("You need to open the Anytype app to continue.", "connect")
        self.bad("no connection waiting", "connect", "1234")
        self.bad("own terminal", "connect", "--paste")


if __name__ == "__main__":
    unittest.main()
