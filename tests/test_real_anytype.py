"""Tests for brain.py against the real Anytype engine, offline and in a throwaway account (see anytype_engine.py).

Run: uv run --no-project --with grpcio-tools python tests/test_real_anytype.py
Needs Anytype installed. The first run downloads the engine's interface files.
"""
import json, re, time, unittest, urllib.error, urllib.request
from pathlib import Path

from anytype_engine import Engine
from test_brain import PAGE, Base

RICH = """---
title: Everything
subject: SQL
topic: sql::all
sources:
  - https://example.com/a_b_c/d*e*(f_g)?b=1&c=2#x-y~z
  - Some book, ch. 3
---
Start with **bold**, *italic*, `a|b`, a_b_c, 2 * 3 * 4, 5 < 6 && 7, [site](https://example.com/x_y?a=1&b=2) and \\[brackets].

## List

1. First
2. Second
   - nested `code`
   - other
     1. deep
     2. deeper
3. Third

- [ ] Try
- [x] Done

## Table

| Level | Dirty `a\\|b` |
|---|---|
| Read committed | **No** |
| Other |  |

## Code

```sql
SELECT * FROM t -- a < b && c

## not a heading
WHERE x = '\\n';
```

> A quote
> on two lines

> [!question]- Why *this*?
> Because `x`.
> Second line.
>
> - one
>   - two
> - three
>
> ```sql
> SELECT 1;
>
>   -- end
> ```

> [!tip] Short title
> Text with **bold**.

> [!warning] Alone

```mermaid
graph TD
  A["x < y"] --> B
```

$$
\\sum_{i=1}^n x_i
$$

Energy: $E = mc^2$ and $\\frac{a_1}{b_2} * x_3$

---

### Deeper

End.

## Check yourself

- Why?

## My notes

Own words, *mine*.
"""


class Anytype(Base):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine()
        cls.spaces = [cls.engine.new_space(f"Study {n}") for n in range(len(unittest.defaultTestLoader.getTestCaseNames(cls)))]
        cls.key = None  # Anytype accepts only 10 connection requests per run, so the tests share a key

    @classmethod
    def tearDownClass(cls):
        cls.engine.close()

    def setUp(self):
        super().setUp()
        self.env["ANYTYPE_API_URL"] = self.engine.url
        key = self.dir / "config/second-brain-skill/anytype-key"
        if self.key:
            key.parent.mkdir(parents=True)
            key.write_text(self.key)
        else:
            self.connect(*self.spaces)
            type(self).key = key.read_text()
        if len(self.spaces) > 1:
            self.bad("Choose one space", "use", "anytype")
        self.space = self.spaces[0]
        type(self).spaces = self.spaces[1:]
        self.good("use", "anytype", self.space)

    def connect(self, *spaces, write=True):
        self.engine.events.clear()
        self.good("connect")
        name, code = self.engine.approve(spaces, write)
        self.assertEqual(name, "Second Brain skill")
        return self.good("connect", code)

    def create(self, page):
        out = self.good("save", page, "--apply")
        time.sleep(0.5)
        return re.search(r"id: (\S+)", out)[1]

    def api(self, method, path, body=None):
        key = (self.dir / "config/second-brain-skill/anytype-key").read_text()
        r = urllib.request.Request(f"{self.engine.url}/v2/spaces/{self.space}{path}", json.dumps(body).encode() if body else None,
                                   {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, method=method)
        try:
            with urllib.request.urlopen(r) as reply:
                return json.load(reply)
        except urllib.error.HTTPError as e:
            raise AssertionError(e.read().decode())

    def test_connection(self):
        self.connect(self.space)
        self.assertIn("will go to Study", self.good("use", "anytype"))
        key = self.dir / "config/second-brain-skill/anytype-key"
        self.assertEqual(key.stat().st_mode & 0o777, 0o600)
        self.assertFalse((key.parent / "pairing").exists())
        out = self.good("status")
        self.assertIn("connected", out)
        self.assertEqual(out.count("Anytype space:"), 1)  # only the space that was allowed
        self.assertNotIn(key.read_text(), out)
        self.engine.events.clear()
        self.good("connect")
        self.bad("earlier request", "connect")
        self.bad("press Allow first", "connect", "0000")
        code = self.engine.approve([self.space])[1]
        self.bad("typed again", "connect", "0000" if code != "0000" else "1111")
        self.good("connect", code)
        key.write_text("wrong")
        self.bad("Run `connect` again", "list")

    def test_read_only_key(self):
        self.engine.events.clear()
        self.good("connect")
        self.bad('to "Read and write"', "connect", self.engine.approve([self.space], write=False)[1])
        self.assertIn("connected", self.good("status"))  # the earlier key still works

    def test_create_and_find(self):
        page = self.page()
        self.assertIn("0 found", self.good("list"))
        out = self.good("save", page)
        self.assertIn('adds a page type "Tutorial"', out)
        self.assertNotIn("econd_brain", str(self.api("GET", "/types")))
        id = self.create(page)
        self.assertIn(f"Isolation levels  [SQL::Postgres, postgres::isolation", self.good("list", "SQL"))
        self.assertIn("0 found", self.good("list", "Java"))
        self.assertIn("1 found", self.good("find", "isolation"))
        self.bad("already exists", "save", page, "--apply")
        self.assertEqual(self.good("link", id).strip(), f"anytype://object?objectId={id}&spaceId={self.space}")

    def test_nothing_is_lost(self):
        id = self.create(self.page(RICH))
        copy = self.copy(id).read_text()
        self.assertEqual(copy.split("title: ")[1], RICH.split("title: ")[1])
        self.assertIn("No changes", self.good("save", self.dir / "copy.md", "--apply"))

    def test_update_changes_only_that_section(self):
        id = self.create(self.page(RICH))
        before = self.api("GET", f"/objects/{id}")["blocks"]
        for n, (old, new, count) in enumerate([("Third", "Third, *changed*", 6), ("Start with", "Begin with", 1), ("| Other |  |", "| Other | x |", 1), ("End.", "Fin.\n\n## Added\n\nNew", 2)]):
            copy = self.edit(self.copy(id), old, new)
            expected = copy.read_text().split("title: ")[1]
            self.good("save", copy, "--apply")
            self.assertEqual(self.copy(id).read_text().split("title: ")[1], expected)
        after = {b["id"] for b in self.api("GET", f"/objects/{id}")["blocks"]}
        kept = [b for b in before if b["id"] in after]
        self.assertTrue(any("mine" in b.get("text", "") for b in kept))
        self.assertTrue(any(b["type"] == "code" for b in kept))

    def test_refusals(self):
        id = self.create(self.page(RICH))
        copy = self.edit(self.copy(id), "Third", "3rd")
        self.api("PATCH", f"/objects/{id}", {"ops": [{"op": "insert_blocks", "markdown": "Typed by the user"}]})
        self.bad("has changed since", "save", copy, "--apply")
        self.bad("belongs to the user", "save", self.edit(self.copy(id), "Typed by the user", "x"), "--apply")
        other = self.api("POST", "/objects", {"type": "page", "name": "Diary", "markdown": "private"})["id"]
        self.bad("left alone", "show", other)
        self.bad("No such page", "show", "../../x")

    def test_what_only_anytype_can_edit_is_kept(self):
        id = self.create(self.page(RICH))
        blocks = self.api("GET", f"/objects/{id}")["blocks"]
        anchor = next(b["id"] for b in blocks if b.get("text") == "Deeper")
        self.api("PATCH", f"/objects/{id}", {"ops": [{"op": "insert_blocks", "after": anchor, "blocks": [{"type": "toggle_heading_3", "text": "Hidden"}, {"relative_indent": 1, "type": "paragraph", "text": "inside"}]}]})
        self.assertIn("<!-- anytype:toggle_heading_3", self.copy(id).read_text())
        self.good("save", self.edit(self.copy(id), "Third", "3rd"), "--apply")
        self.assertIn("inside", str(self.api("GET", f"/objects/{id}")["blocks"]))
        self.bad("only Anytype can edit", "save", self.edit(self.copy(id), "End.", "Fin."))

    def test_links_between_pages(self):
        first = self.create(self.page(title="Transactions"))
        id = self.create(self.page(PAGE.format(title="Second", subject="SQL").replace("See [[Transactions]]", "See [[transactions|this]] and [[Nothing here]]")))
        text = self.copy(id).read_text()
        self.assertIn(f"See [this](anytype://object?objectId={first}) and Nothing here.", text)
        for _ in range(30):  # Anytype adds backlinks some seconds later
            rows = self.api("POST", "/search", {"type": "second_brain_tutorial", "fields": ["name", "backlinks"]})["data"]
            if any(r["properties"].get("backlinks") for r in rows):
                break
            time.sleep(0.5)
        self.assertEqual({r["id"]: r["properties"].get("backlinks") or [] for r in rows}, {first: [id], id: []})
        self.assertIn("[[not a link]]", text)
        self.assertIn("No changes", self.good("save", self.dir / "copy.md", "--apply"))

    def test_the_page_type(self):
        self.create(self.page())
        self.create(self.page(PAGE.format(title="Second", subject="Java")))
        views = self.api("GET", "/types/second_brain_tutorial")["blocks"][0]["views"]
        self.assertEqual([v["name"] for v in views], ["By subject", "All"])
        self.assertEqual([c["property"] for c in views[0]["columns"] if not c.get("hidden")], ["name", "study_topic"])
        options = self.api("GET", "/properties/study_subject/options")["data"]
        self.assertEqual({o["name"] for o in options}, {"SQL::Postgres", "Java"})
        self.assertIn("1 found", self.good("list", "java"))

    def test_folded_answers_and_callouts(self):
        page = "---\ntitle: F\nsubject: SQL\ntopic: a::b\n---\n"
        id = self.create(self.page(page + "> [!question]- Why?\n> See [[#Part]].\n> 1. a\n>    - b\n\n## Part\n\n> [!tip]\n> Text\n"))
        blocks = self.api("GET", f"/objects/{id}")["blocks"]
        self.assertEqual([(b.get("indent", 0), b["type"], b["text"]) for b in blocks],
                         [(0, "toggle", "Why?"), (1, "paragraph", "See *Part*."), (1, "numbered_list_item", "a"), (2, "bulleted_list_item", "b"),
                          (0, "heading_2", "Part"), (0, "callout", "**Tip**"), (1, "paragraph", "Text")])
        self.good("save", self.edit(self.copy(id), "> Text", "> New\n\n> [!warning] Two\n\nThree"), "--apply")
        self.assertIn("> [!tip] Tip\n> New\n\n> [!warning] Two\n\nThree\n", self.copy(id).read_text())
        self.bad("only have text, lists and code", "check", self.page(page + "> [!tip] T\n> | a |\n> |---|\n"))

    def test_sources(self):
        id = self.create(self.page())
        blocks = self.api("GET", f"/objects/{id}")["blocks"]
        texts = [b.get("text") for b in blocks]
        self.assertLess(texts.index("Sources"), texts.index("My notes"))
        self.good("save", self.edit(self.copy(id), "sources:\n", "sources:\n  - https://example.com/new_(page)\n  - A book, ch. 2\n"), "--apply")
        copy = self.copy(id).read_text()
        self.assertIn("sources:\n  - https://example.com/new_(page)\n  - A book, ch. 2\n  - ", copy)
        self.assertNotIn("## Sources", copy)
        kept = {b["id"] for b in self.api("GET", f"/objects/{id}")["blocks"]}
        self.assertEqual([b["id"] in kept for b in blocks if b.get("text") in ("Sources", "My notes")], [False, True])
        self.bad("remove that section", "check", self.edit(self.copy(id), "## My notes", "## Sources\n\n- x\n\n## My notes"))

    def test_any_list_indent_works(self):
        lists = "- a\n    - b\n    - c\n        1. d\n        2. e\n- f\n\n    ```sh\n    if x\n      y\n    ```\n\n1. g\n"
        id = self.create(self.page(f"---\ntitle: L\nsubject: SQL\ntopic: a::b\n---\n{lists}"))
        blocks = self.api("GET", f"/objects/{id}")["blocks"]
        self.assertEqual([(b.get("indent", 0), b["text"]) for b in blocks],
                         [(0, "a"), (1, "b"), (1, "c"), (2, "d"), (2, "e"), (0, "f"), (1, "if x\n  y"), (0, "g")])
        self.assertIn("No changes", self.good("save", self.copy(id)))
        self.bad("deep inside a list", "check", self.page(f"---\ntitle: M\nsubject: SQL\ntopic: a::b\n---\n- a\n  - b\n\n    ```\n    x\n    ```\n"))

    def test_a_real_tutorial(self):
        draft = self.page(re.sub(r"\[\[#(.*?)\]\]", r"*\1*", (Path(__file__).with_name("drafts") / "isolation-levels.md").read_text()))
        self.assertEqual(draft.read_text().count("> [!question]- "), 4)
        copy = self.copy(self.create(draft))
        spaces = lambda path: re.sub(r" +", " ", path.read_text().split("title: ")[1])
        self.assertEqual(spaces(copy), spaces(draft))

    def test_rename_and_move(self):
        id = self.create(self.page(RICH))
        copy = self.edit(self.edit(self.copy(id), "title: Everything", "title: All"), "subject: SQL", "subject: SQL::Postgres")
        out = self.good("save", copy, "--apply")
        self.assertIn("changed: title", out)
        self.assertIn("title: All\nsubject: SQL::Postgres\n", self.copy(id).read_text())


if __name__ == "__main__":
    unittest.main(defaultTest="Anytype")
