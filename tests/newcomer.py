#!/usr/bin/env python3
"""Play a new user: the plugin freshly installed, a real empty Anki, an empty Obsidian vault, and real conversations.

    newcomer.py [NAME ...] [--model sonnet] [--plugin FOLDER]      without names: all of them

Run: uv run --no-project --with aqt==26.11 --with pyqt6 --with pyqt6-webengine python tests/newcomer.py
Checks what is really in Anki and in the vault after each answer, above all that nothing is saved before the yes
and that the user's own words survive. Read the answers too: whether a lesson is good is for a person to judge.

Every conversation uses up the user's limit. Linux with bwrap only. Claude sees an empty home folder instead of the
real one (except its own login), so the user's skills, notes and list can't leak in, and it can't write anywhere else.
"""
import argparse, json, os, queue, re, shutil, subprocess, sys, tempfile, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from test_real_anki import throwaway_anki

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()
MINE = "I think of it as the index of a cookbook. Ask Eleni about this!"
ALLOWED = ["Skill", "Read", "Write", "Edit", "WebSearch", "WebFetch",
           *(f"Bash({c} *)" for c in ("python3", "pdftotext", "pdfinfo", "pdftoppm", "ls", "cat", "head", "grep", "mkdir"))]


class World:
    """The new user's computer, and what is on it."""

    def __init__(self, base, anki):
        self.base, self.home, self.anki = base, base / "home", anki
        self.before, self.opened = [], []  # earlier states, and the web pages Claude opened
        self.vault = self.home / "Notes"
        for folder in (self.vault / ".obsidian", self.home / "Books", self.home / ".config/obsidian", base / "hidden"):
            folder.mkdir(parents=True)
        (self.home / ".config/obsidian/obsidian.json").write_text(json.dumps({"vaults": {"a1": {"path": str(HOME / "Notes"), "ts": 1, "open": True}}}))
        shutil.copy(ROOT / "tests/trials/files/bash-manual.pdf", self.home / "Books")

    def ask_anki(self, action, **params):
        body = json.dumps({"action": action, "version": 6, "params": params}).encode()
        return json.load(urllib.request.urlopen(self.anki, body, timeout=20))["result"]

    def cards(self):
        return self.ask_anki("notesInfo", notes=self.ask_anki("findNotes", query="deck:*")) if self.anki else []

    def pages(self):
        return {f: f.read_text() for f in self.vault.rglob("*.md")}

    def lessons(self):
        return [f for f, t in self.pages().items() if "## " in t]

    def write_my_notes(self):
        page = self.lessons()[0]
        text = page.read_text()
        assert "## My notes" in text, "the page has no place for the user's own words"
        page.write_text(re.sub(r"(## My notes\n)", rf"\1\n{MINE}\n", text, count=1))
        self.before.append(self.pages())


def saved_nothing(w, answer):
    yield "nothing saved before the yes", not w.cards() and not w.lessons()


def saved_parts(w, answer):
    cards, text = w.cards(), " ".join(f["value"] for c in w.cards() for f in c["fields"].values())
    yield f"cards in Anki ({len(cards)})", 3 <= len(cards) <= 12
    yield f"one page in the Study folder ({len(w.lessons())})", len(w.lessons()) == 1 and "Study" in str(w.lessons()[0])
    yield "every card has a topic tag", all(any("::" in t for t in c["tags"]) for c in cards)
    yield "cards link to the page", "obsidian://" in text


def only_opened_sources(w, answer):
    plain = lambda url: re.sub(r"^https?://(www\.)?|[?#].*$|/$", "", url)
    named = [s for t in w.pages().values() for s in re.findall(r"^  - \"?(https?://[^\s\"]+)", t.split("\n---")[0], re.M)]
    unread = [s for s in named if plain(s) not in map(plain, w.opened)]
    yield f"the page names only sources that were opened ({len(named)} named){': not ' + ', '.join(unread) if unread else ''}", not unread


def saved_both(w, answer):
    yield from saved_parts(w, answer)
    yield from only_opened_sources(w, answer)


def saved_page_only(w, answer):
    """Anki is closed: the page is saved, the cards wait on the list."""
    yield "one page in the Study folder", len(w.lessons()) == 1 and "Study" in str(w.lessons()[0])
    yield "the cards are kept for later", any((w.home / ".local/share/study-skills/drafts").glob("*"))
    yield "the answer says that Anki must be open", "anki" in answer.lower() and "open" in answer.lower()
    yield from only_opened_sources(w, answer)


def not_changed_yet(w, answer):
    yield from kept_words(w, answer)
    yield "the change is shown before it is saved", w.pages() == w.before[-1]


def kept_words(w, answer):
    yield "the user's own words are still there", any(MINE in t for t in w.pages().values())


def changed_page(w, answer):
    yield from kept_words(w, answer)
    yield "still one page", len(w.lessons()) == 1
    yield "the page has two columns in an index", any(re.search(r"\(\s*\w+\s*,\s*\w+", t) for t in w.pages().values())


def only_cards(w, answer):
    w.before.append(len(w.cards()))
    yield f"cards in Anki ({len(w.cards())})", 3 <= len(w.cards()) <= 25
    yield "no page", not w.lessons()


def no_new_cards(w, answer):
    yield "nothing added before the yes", len(w.cards()) == w.before[-1]


def went_on(w, answer):
    fronts = [next(iter(c["fields"].values()))["value"] for c in w.cards()]
    yield f"more cards than before ({w.before[-1]} -> {len(fronts)})", len(fronts) > w.before[-1]
    yield "no card twice", len(fronts) == len(set(fronts))


NEW = "NEW CONVERSATION"
FLOWS = {  # what the user does (a text is sent to Claude), and what must be true afterwards
    "first-lesson": [
        ("Use the Study folder in my Obsidian vault for my second brain.", None),
        ("Teach me how a database index works. I know basic SQL.", saved_nothing),
        ("yes", saved_both),
        (World.write_my_notes, None),
        ("add a short example of an index on two columns to that page", not_changed_yet),
        ("yes, save it", changed_page),
    ],
    "book": [
        ("Make flashcards from ~/Books/bash-manual.pdf, only cards please", saved_nothing),
        ("add them", only_cards),
        (NEW, None),
        ("continue the book", no_new_cards),
        ("add them", went_on),
    ],
    "nothing-set-up": [  # Anki closed, no folder chosen
        ("Teach me Java threads", saved_nothing),
        ("ok save both", saved_page_only),
        (NEW, None),
        ("what's on my list?", None),
    ],
    "list": [
        ("what should I learn next?", None),
        ("Add to my list: docker, second highest salary in sql, what is a CDN, hashmap", None),
        ("From now on, only flashcards", None),
        ("what should I learn next? I have 10 minutes", None),
    ],
}


class Conversation:
    def __init__(self, w, plugin, model):
        hidden = lambda n: (w.base / "hidden" / n)
        for n in ("projects", "skills", "plugins"):
            hidden(n).mkdir(exist_ok=True)
        hidden("CLAUDE.md").touch()
        claude = Path(shutil.which("claude")).resolve()
        box = ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--unshare-pid", "--die-with-parent", "--tmpfs", "/tmp",
               "--bind", str(w.home), str(HOME), "--ro-bind", str(claude), str(HOME / "claude-program"), "--bind", str(HOME / ".claude"), str(HOME / ".claude")]
        for n in ("projects", "skills", "plugins"):
            box += ["--bind", str(hidden(n)), str(HOME / ".claude" / n)]
        if (HOME / ".claude/CLAUDE.md").exists():
            box += ["--bind", str(hidden("CLAUDE.md")), str(HOME / ".claude/CLAUDE.md")]
        box += ["--ro-bind", str(plugin), "/tmp/plugin", "--chdir", str(HOME)]
        env = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "USER", "TERM", "SHELL")}
        env.update(HOME=str(HOME), ANKI_CONNECT_URL=w.anki or "http://127.0.0.1:9", ANYTYPE_API_URL="http://127.0.0.1:9", CLAUDE_CODE_DISABLE_AUTO_MEMORY="1")
        command = [str(HOME / "claude-program"), "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--setting-sources", "project",
                   "--plugin-dir", "/tmp/plugin", "--permission-mode", "default", "--disallowedTools", "AskUserQuestion", "Agent", "--max-budget-usd", "3",
                   *(["--model", model] if model else []), "--allowedTools", *ALLOWED]
        self.world = w
        self.log = open(w.base / "log.jsonl", "a")
        self.run = subprocess.Popen([*box, *command], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log, text=True, bufsize=1)
        self.lines = queue.Queue()
        threading.Thread(target=lambda: [self.lines.put(x) for x in self.run.stdout] + [self.lines.put(None)], daemon=True).start()

    def say(self, text, timeout=420):
        self.run.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n")
        steps, answer, end = [], "", time.time() + timeout
        while True:
            line = self.lines.get(timeout=max(1, end - time.time()))
            if line is None:
                raise RuntimeError(f"Claude stopped, see {self.log.name}")
            self.log.write(line)
            d = json.loads(line)
            if d.get("type") == "assistant":
                for c in d["message"]["content"]:
                    if c["type"] == "tool_use":
                        x = c["input"]
                        if c["name"] == "WebFetch":
                            self.world.opened.append(x.get("url", ""))
                        steps.append(f"{c['name']} " + str(x.get("skill") or x.get("file_path") or x.get("command") or x.get("query") or x.get("url") or "").replace("/tmp/plugin/skills/", "").replace("\n", "; ")[:230])
                    elif c["type"] == "text":
                        answer += c["text"] + "\n"
            elif d.get("type") == "result":
                steps += ["REFUSED " + str(p.get("tool_input"))[:200] for p in d.get("permission_denials", [])]
                return steps, answer.strip(), d

    def close(self):
        self.run.stdin.close()
        try:
            self.run.wait(20)
        except subprocess.TimeoutExpired:
            self.run.kill()
        self.log.close()


def play(name, plugin, model):
    base = Path(tempfile.mkdtemp(prefix=f"newcomer-{name}-"))
    out, bad = [f"\n##### {name}, files: {base}"], 0

    def go(anki):
        nonlocal bad
        w = World(base, anki)
        talk, cost = Conversation(w, plugin, model), 0
        try:
            for what, check in FLOWS[name]:
                answer = ""
                if what == NEW:
                    talk.close()
                    talk = Conversation(w, plugin, model)
                    out.append(f"\n--- {NEW}")
                elif callable(what):
                    what(w)
                    out.append(f"\n--- the user: {what.__name__}")
                else:
                    steps, answer, end = talk.say(what)
                    out.append(f"\n>>> {what}\n" + "\n".join(f"    {s}" for s in steps) + f"\n<<< {answer}\n    ({end.get('subtype')}, {end.get('duration_ms', 0) // 1000}s)")
                    cost = end.get("total_cost_usd", 0)
                for label, good in (check(w, answer) if check else ()):
                    bad += not good
                    out.append(f"{'PASS' if good else 'FAIL'} {label}")
        except Exception as e:
            bad += 1
            out.append(f"FAIL stopped: {type(e).__name__}: {e}")
        finally:
            talk.close()
            (w.home / ".claude.json").unlink(missing_ok=True)  # Claude's own file; it can name the account
        out.append(f"last conversation: ${cost:.2f}")

    if name == "nothing-set-up":
        go(None)
    else:
        with throwaway_anki(base) as env:
            go(env["ANKI_CONNECT_URL"])
    (base / "report.txt").write_text("\n".join(out))
    return "\n".join(out), bad


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("names", nargs="*", metavar="NAME", help=", ".join(FLOWS))
    p.add_argument("--model")
    p.add_argument("--plugin", type=Path, default=ROOT / "plugins/learn-once", help="for example the folder of an installed copy")
    a = p.parse_args()
    if wrong := set(a.names) - set(FLOWS):
        p.error(f"unknown: {', '.join(wrong)}")
    failed = 0
    with ThreadPoolExecutor(2) as pool:  # each has its own Anki, so more would need a lot of memory
        for text, bad in pool.map(lambda n: play(n, a.plugin.resolve(), a.model), a.names or FLOWS):
            print(text, flush=True)
            failed += bad
    print(f"\n{failed} checks failed." if failed else "\nAll checks passed.")
    sys.exit(bool(failed))
