#!/usr/bin/env python3
"""Remember what the user wants made, their to-do list, what was gathered for each lesson and from where, their feedback, how to explain things to them, and which lesson explains what. Needs only Python 3.

The flashcards and second-brain skills share this file and one SQLite database. Nothing is ever deleted from the list.
"""
import argparse, datetime, hashlib, math, os, re, shutil, sqlite3, subprocess, sys, unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DATA = Path(os.environ.get("XDG_DATA_HOME") or "~/.local/share").expanduser() / "study-skills"
SKILLS = Path(__file__).absolute().parents[2]
MAKE = {"both": "tutorial and cards", "cards": "only cards", "tutorial": "only a tutorial"}
TABLES = """
CREATE TABLE choice (kind TEXT, name TEXT COLLATE NOCASE, subject TEXT COLLATE NOCASE, make TEXT NOT NULL, changed TEXT, PRIMARY KEY (kind, name));
CREATE TABLE todo (id INTEGER PRIMARY KEY, title TEXT NOT NULL COLLATE NOCASE, subject TEXT NOT NULL DEFAULT '' COLLATE NOCASE,
  topic TEXT NOT NULL DEFAULT '' COLLATE NOCASE, note TEXT NOT NULL DEFAULT '', make TEXT, draft TEXT NOT NULL DEFAULT '',
  state TEXT NOT NULL DEFAULT 'open', place REAL NOT NULL, added TEXT, finished TEXT);
"""
SOURCES = """
CREATE TABLE source (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE, place TEXT NOT NULL DEFAULT '',
  subject TEXT NOT NULL DEFAULT '' COLLATE NOCASE, next TEXT NOT NULL DEFAULT '', finished TEXT, changed TEXT);
CREATE TABLE used (lesson INTEGER NOT NULL, source INTEGER NOT NULL, part TEXT NOT NULL DEFAULT '', PRIMARY KEY (lesson, source));
CREATE TABLE feedback (id INTEGER PRIMARY KEY, text TEXT NOT NULL, subject TEXT NOT NULL DEFAULT '' COLLATE NOCASE,
  topic TEXT NOT NULL DEFAULT '' COLLATE NOCASE, always INTEGER NOT NULL DEFAULT 0, added TEXT, handled TEXT);
ALTER TABLE todo ADD COLUMN checked TEXT
"""
IDEAS = """
CREATE TABLE idea (id INTEGER PRIMARY KEY, name TEXT NOT NULL, key TEXT NOT NULL UNIQUE, lesson INTEGER NOT NULL, changed TEXT);
CREATE TABLE mention (idea INTEGER NOT NULL, lesson INTEGER NOT NULL, PRIMARY KEY (idea, lesson));
ALTER TABLE todo ADD COLUMN tidied TEXT
"""
TIDY_AFTER = 8  # new lessons before `status` suggests looking for overlaps
NEEDS = "CREATE TABLE need (lesson INTEGER NOT NULL, first INTEGER NOT NULL, PRIMARY KEY (lesson, first))"
POINTS = """
CREATE TABLE material (id INTEGER PRIMARY KEY, source INTEGER NOT NULL, part TEXT NOT NULL DEFAULT '', text TEXT NOT NULL, key TEXT NOT NULL, added TEXT, UNIQUE (source, part));
CREATE TABLE point (id INTEGER PRIMARY KEY, lesson INTEGER NOT NULL, text TEXT NOT NULL, key TEXT NOT NULL, proof TEXT NOT NULL DEFAULT '', checked TEXT, used TEXT, added TEXT);
CREATE TABLE said (point INTEGER NOT NULL, source INTEGER NOT NULL, part TEXT NOT NULL DEFAULT '', differs TEXT NOT NULL DEFAULT '', PRIMARY KEY (point, source))
"""
PICTURES = (".png", ".jpg", ".jpeg", ".webp", ".gif")
BACKUPS = 7  # days
MANY = 5  # pieces in one lesson before `inspect` calls it big; 3 when each piece needs several cards, as with a goal
ALIKE = 0.3  # how much two points must share before they are shown as possibly the same
CLEARER = """
CREATE TABLE clearer (id INTEGER PRIMARY KEY, way TEXT NOT NULL, text TEXT NOT NULL, subject TEXT NOT NULL DEFAULT '' COLLATE NOCASE,
  topic TEXT NOT NULL DEFAULT '' COLLATE NOCASE, helped INTEGER NOT NULL DEFAULT 1, added TEXT);
CREATE TABLE agreed (way TEXT NOT NULL, subject TEXT NOT NULL DEFAULT '' COLLATE NOCASE, answer TEXT NOT NULL, changed TEXT, seen INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (way, subject))
"""
WAYS = {"example-first": "an example before the rule", "rule-first": "the rule before examples", "everyday": "a comparison with everyday life",
        "known": "through something the user knows already", "simpler": "simpler words, technical terms explained", "exact": "exact technical terms",
        "steps": "small steps, none skipped", "short": "a short summary", "deeper": "more detail and reasons", "table": "a table or side-by-side comparison",
        "picture": "a picture or diagram", "try": "something to try or work out"}
ASK_AFTER = 3  # how often a way must have helped, in at least two topics, before the user is asked about it
HALVES = "ALTER TABLE todo ADD COLUMN saved TEXT NOT NULL DEFAULT ''"  # cards or tutorial: this half is made already
SWITCHES = "CREATE TABLE switch (name TEXT PRIMARY KEY, value TEXT NOT NULL, changed TEXT)"
FEATURES = {  # name: what it does, and what to do instead when it is off
    "explaining": ("remember which explanations work for the user", "note nothing about how things are explained, and don't ask about it"),
    "question": ("a small question after explaining something again", "explain again without a question at the end"),
    "tidy": ("a reminder to look for overlaps after 8 new lessons", "look for overlaps only when they ask"),
    "gather": ("read links for later right away", "save a link for later with its lesson, and read it only when the lesson is made"),
    "links": ("a link to the tutorial on each card", "no tutorial links on new cards"),
    "offers": ("offer to save something for study at the end of a coding task", ""),  # not in the database: see offers_file
}
SIZES = {  # how much the user wants in one go
    "small": "about 3-5 cards or one short page; from a book or video half the usual part",
    "normal": "about 5-10 cards or one page",
    "large": "two parts in one go, worked out one after the other; together about 10-20 cards or two pages",
}
OFFERS = ("<!-- study skills: offers -->", "<!-- study skills: end -->")
STEPS = [TABLES, SOURCES, IDEAS, NEEDS, POINTS, CLEARER, SWITCHES, HALVES]  # a database made by an older version gets the steps it is missing


class Problem(Exception):
    pass


def today():
    return datetime.date.today().isoformat()


def back_up(db):
    """Once a day, before the first change: a mistake in the list can then be taken back."""
    folder = DATA / "backup"
    target = folder / f"study-{today()}.db"
    if target.exists() or not db.execute("SELECT 1 FROM sqlite_master").fetchone():
        return
    new = folder / f"{target.name}.{os.getpid()}"
    try:
        folder.mkdir(exist_ok=True)
        copy = sqlite3.connect(new)
        with copy:
            db.backup(copy)
        copy.close()
        new.replace(target)
        for old in sorted(folder.glob("study-????-??-??.db"))[:-BACKUPS]:
            old.unlink()
    except (OSError, sqlite3.Error) as e:  # the list itself still works
        print(f"No backup of the list was made today: {e}", file=sys.stderr)


def open_database():
    DATA.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATA / "study.db", timeout=10, isolation_level=None)
    db.row_factory = sqlite3.Row
    back_up(db)
    db.execute("BEGIN IMMEDIATE")  # two sessions can't change the list at the same moment
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version > len(STEPS):
        raise Problem("The two study skills have different versions. Update both to continue.")
    for step in STEPS[version:]:
        for statement in step.split(";"):
            db.execute(statement)
    db.execute(f"PRAGMA user_version = {len(STEPS)}")
    return db


def levels(name):
    """java::threads::locks, java::threads, java"""
    parts = name.split("::")
    return ["::".join(parts[:n]) for n in range(len(parts), 0, -1)] if name else []


def check_names(subject, topic):
    if subject and not all(p and p == p.strip() for p in subject.split("::")):
        raise Problem("The subject is the Anki deck, such as Java or SQL::Postgres")
    if topic and not re.fullmatch(r"[^\s:/]+(::[^\s:/]+)+", topic):
        raise Problem("The topic is the Anki tag, such as java::threads")


# ---------------------------------------------------------------- what to make

def chosen(db, subject="", topic=""):
    """The closest choice: this topic, then its subject, then everything. Without one, both."""
    for kind, names in (("topic", levels(topic)), ("subject", levels(subject)), ("all", [""])):
        for name in names:
            if row := db.execute("SELECT * FROM choice WHERE kind = ? AND name = ?", (kind, name)).fetchone():
                return row["make"], row["name"] or "everything"
    return "both", ""


def missing_skill():
    """What can't be made because its skill isn't installed."""
    here = [n for n in ("flashcards", "second-brain") if (SKILLS / n / "SKILL.md").exists()]
    return {"flashcards": "tutorial", "second-brain": "cards"}[here[0]] if len(here) == 1 else ""


def below(kind, name, subject):
    """SQL for the narrower choices that a new choice replaces."""
    if kind == "all":
        return "kind != 'all'", ()
    inside = lambda column: f"({column} = ? OR substr({column}, 1, ?) = ? COLLATE NOCASE)"
    values = (name, len(name) + 2, name + "::")
    if kind == "topic":
        return f"kind = 'topic' AND name != ? AND {inside('name')}", (name, *values)
    return f"(kind = 'subject' AND name != ? AND {inside('name')}) OR (kind = 'topic' AND {inside('subject')})", (name, *values, *values)


def set_choice(db, make, subject, topic):
    kind, name = ("topic", topic) if topic else ("subject", subject) if subject else ("all", "")
    where, values = below(kind, name, subject)
    replaced = db.execute(f"SELECT * FROM choice WHERE {where}", values).fetchall()
    db.execute(f"DELETE FROM choice WHERE {where}", values)
    db.execute("INSERT OR REPLACE INTO choice VALUES (?, ?, ?, ?, ?)", (kind, name, subject, make, today()))
    print(f"Remembered for {name or 'everything'}: {MAKE[make]}")
    for r in replaced:
        if r["make"] != make:
            print(f"  replaces {r['name']}: {MAKE[r['make']]}")


# ---------------------------------------------------------------- the list

def find(db, id):
    row = db.execute("SELECT * FROM todo WHERE id = ?", (id,)).fetchone()
    if not row:
        raise Problem(f"There is no number {id} on the list.")
    return row


def items(db, subject="", states=("open",)):
    rows = db.execute(f"SELECT * FROM todo WHERE state IN ({','.join('?' * len(states))}) ORDER BY place, id", states).fetchall()
    return [r for r in rows if not subject or subject.lower() in [s.lower() for s in levels(r["subject"])]]


def before(db, id):
    """Lessons that must come first and aren't done yet."""
    return db.execute("SELECT t.* FROM need n JOIN todo t ON t.id = n.first WHERE n.lesson = ? AND t.state = 'open' ORDER BY t.place, t.id", (id,)).fetchall()


def can_start(db, r):
    return r["subject"].lower() != "unknown" and not before(db, r["id"])


def next_of(db, rows):
    return next((r for r in rows if can_start(db, r)), rows[0])


def put_first(db, id):
    """This one next, with the lessons it needs before it."""
    if find(db, id)["state"] != "open":
        raise Problem(f"#{id} isn't on the list any more. Put it back first: reopen {id}")
    order = [id]
    for n in order:  # grows while it runs
        order += [r["id"] for r in reversed(before(db, n)) if r["id"] not in order]
    for n in sorted(order, key=lambda n: (len(set(unlocks(db, n)) & set(order)), order.index(n))):
        db.execute("UPDATE todo SET place = (SELECT min(place) FROM todo) - 1 WHERE id = ?", (n,))
    for n, r in enumerate([r for r in items(db) if r["id"] in order]):
        print(f"{'Then' if n else 'Next'}: {line(db, r)}")


def unlocks(db, id):
    """Lessons still to do that need this one, directly or through another."""
    return [r for r, in db.execute("""WITH RECURSIVE later(id) AS (SELECT lesson FROM need WHERE first = ? UNION SELECT n.lesson FROM need n JOIN later l ON n.first = l.id)
        SELECT l.id FROM later l JOIN todo t ON t.id = l.id WHERE t.state = 'open'""", (id,))]


def check_circles(db):
    for id, in db.execute("SELECT DISTINCT lesson FROM need").fetchall():
        if id in unlocks(db, id):
            raise Problem(f"That goes in a circle: #{id} would have to come before itself.")


def needs(db, id, others, remove):
    find(db, id)
    for other in others:
        find(db, other)
        if remove:
            db.execute("DELETE FROM need WHERE lesson = ? AND first = ?", (id, other))
        else:
            db.execute("INSERT OR IGNORE INTO need VALUES (?, ?)", (id, other))
    check_circles(db)
    print(line(db, find(db, id)))


def recommend(db, subject):
    rows = items(db, subject)
    ready = [r for r in rows if can_start(db, r)]
    last = db.execute("SELECT * FROM todo WHERE state = 'done' ORDER BY finished DESC, id DESC").fetchone()
    found, begun = [], set()
    for r in ready:
        if r["topic"] and r["topic"].lower() in begun and not r["draft"] and r["place"] >= 1:
            continue  # lessons of one topic were put in order, so only the first one counts
        begun.add(r["topic"].lower())
        points, why = 0, []
        if r["draft"]:
            points, why = 100, ["written already, only not saved"]
        if r["place"] < 1:
            points += 50
            why.append("the user put it first")
        if later := unlocks(db, r["id"]):
            points += 10 * min(len(later), 4)
            why.append(f"{len(later)} more on the list build on it")
        if points_of(db, r["id"]):
            points += 5
            why.append("prepared already")
        if last and r["subject"].lower() == last["subject"].lower():
            points += 15
            why.append(f"goes on after {last['title']} ({last['finished']})")
        found.append((-points, r["place"], r["id"], r, why))
    found.sort(key=lambda f: f[:3])
    if not subject:  # the best of each subject, so that there is something to choose from
        found = list({f[3]["subject"].lower(): f for f in reversed(found)}.values())
        found.sort(key=lambda f: f[:3])
    for n, (_, _, _, r, why) in enumerate(found[:3], 1):
        print(f"{n}. {line(db, r)}\n     why: {'; '.join(why) or 'nothing has to come before it'}")
    if not found:
        print("Nothing to recommend: " + ("everything left is unclear" if rows else "the list is empty") + ".")
    unknown = [r for r in rows if r["subject"].lower() == "unknown"]
    print(f"{len(ready)} can be started now, {len(rows) - len(ready) - len(unknown)} come after another lesson" + (f", {len(unknown)} unknown" if unknown else ""))


def other_half(part):
    return "tutorial" if part == "cards" else "cards"


def line(db, r):
    text = f"#{r['id']} {r['title']}" + (f"  [{r['topic']}]" if r["topic"] else "")
    if r["saved"] and r["state"] == "open":
        text += f"  {r['saved']} saved, still to do: {other_half(r['saved'])}"
    elif r["make"]:
        text += f"  {MAKE[r['make']]}"
    text += f"  ({r['state']} {r['finished']})" if r["state"] != "open" else ""
    if r["state"] == "open" and (first := before(db, r["id"])):
        text += "  after " + ", ".join(f"#{f['id']} {f['title']}" for f in first)
    if known := points_of(db, r["id"]):
        new = [p for p in known if not p["used"]]
        if r["state"] == "open":
            text += f"  prepared: {len(known)} points, {sum(1 for p in known if p['checked'])} checked"
        elif new:
            text += f"  {len(new)} new points to add"
    if origin := [u["name"] + (f" ({u['part']})" if u["part"] else "") for u in sources_of(db, r["id"])]:
        text += f"\n     from: {' + '.join(origin)}"
    return text + (f"\n     {r['note']}" if r["note"] else "") + "".join(f"\n     {part} draft: {path}" for part, path in drafts(r).items() if r["state"] == "open")


def add(db, title, subject="", topic="", note="", make=None, first=False):
    title = " ".join(title.split())
    if not title:
        raise Problem("The title is empty.")
    check_names(subject, topic)
    same = db.execute("SELECT * FROM todo WHERE title = ? AND subject = ? AND state = 'open'", (title, subject)).fetchone()
    if same:
        print(f"Already on the list: {line(db, same)}")
        return same["id"]
    known = {r["subject"].lower(): r["subject"] for r in db.execute("SELECT DISTINCT subject FROM todo WHERE state != 'dropped' AND subject != ''")}
    low, high = db.execute("SELECT coalesce(min(place), 0), coalesce(max(place), 0) FROM todo").fetchone()
    id = db.execute("INSERT INTO todo (title, subject, topic, note, make, place, added) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (title, subject, topic, note, make, low - 1 if first else high + 1, today())).lastrowid
    print(f"Added: {line(db, find(db, id))}")
    if subject and subject.lower() not in known and known:
        same = [s for k, s in known.items() if set(k.split("::")) & set(subject.lower().split("::"))]
        print(f"  New subject: {subject}. " + (f"Does it belong to {' or '.join(same)}?" if same else f"The others: {', '.join(sorted(known.values()))}"))
    warn(db, id)
    return id


def drafts(r):
    """{cards or tutorial: its file}. The column has a line for each; a .json file holds cards."""
    return {"cards" if path.endswith(".json") else "tutorial": path for path in r["draft"].splitlines()}


def set_drafts(db, id, files):
    db.execute("UPDATE todo SET draft = ? WHERE id = ?", ("\n".join(files.values()), id))


def keep_draft(db, id, path):
    """A new draft takes the place of an older one of the same half, never of the other half."""
    row = find(db, id)
    source = Path(path).expanduser()
    if not source.is_file():
        raise Problem(f"No such file: {path}")
    folder = DATA / "drafts"
    folder.mkdir(exist_ok=True)
    target = folder / f"{id}-{datetime.datetime.now():%Y%m%d-%H%M%S-%f}{source.suffix}"
    shutil.copyfile(source, target)
    set_drafts(db, id, drafts(row) | drafts({"draft": str(target)}))
    print(f"Draft kept with #{id}: {target}")


def cores(titles):
    """The titles without a start that several of them share: 'login rules' from 'Agent files: login rules'."""
    starts = Counter(t.partition(": ")[0].casefold() for t in titles if ": " in t)
    return [t.partition(": ")[2] if starts[t.partition(": ")[0].casefold()] > 1 else t for t in titles]


def similar(new, others):
    """Others that seem to be about the same thing: [(title words, all words, row)], the most similar first."""
    title, everything = new
    count = Counter(w for _, s, _ in others for w in s)
    weight = lambda found: sum(math.log(2 + len(others) / (1 + count[w])) for w in found)
    found = []
    for t, s, row in others:
        if shared := everything & s:
            score = weight(shared) / math.sqrt(weight(everything) * weight(s))
            if score >= ALIKE or title and title <= s or t and t <= everything:
                found.append((score, row))
    return [row for _, row in sorted(found, key=lambda x: -x[0])[:3]]


def check_plan(db, lessons, notes=True):
    """For each new lesson, what there is about it already: on the list, finished, dropped, explained, or twice in the plan."""
    state = {"open": "on the list", "done": "finished", "dropped": "dropped by the user"}
    old = items(db, "", tuple(state))
    titles = cores([r["title"] for r in old] + [p[0] for p in lessons])
    known = []
    for r, core in zip(old, titles):
        named = " ".join(i["name"] for i in db.execute("SELECT name FROM idea WHERE lesson = ?", (r["id"],)))
        known.append((stems(core), stems(f"{core} {r['note']} {named}"), r))
    own = []
    for (title, _, note), core in zip(lessons, titles[len(old):]):
        own.append((stems(core), stems(f"{core} {note if notes else ''}")))
    out = []
    for n, (title, _, note) in enumerate(lessons):
        lines = [f"{state[r['state']]}: {lesson_name(r)}" + (f", {r['finished']}" if r["state"] == "done" else "") for r in similar(own[n], known)]
        text = [words(title), words(note if notes else "")]
        lines += [idea_line(db, i) for i in ideas(db) if any(has(t, i["key"]) for t in text)]
        lines += [f"like lesson {m + 1} of this plan: {lessons[m][0]}" for m in similar(own[n], [(*own[m], m) for m in range(n)])]
        out.append(lines)
    return out


def named(note):
    """The pieces to search for: only short ones, since a whole sentence is never found."""
    parts = [" ".join(re.findall(r"[\w'-]+", t)) for piece in pieces(note, short=True) for t in re.split(r" and |/", piece)]
    return list(dict.fromkeys(t for t in parts if len(t) > 1 and len(t.split()) <= 4))[:8]


def look_in_apps(lessons):
    """Cards and tutorials with the main words of each (title, note), found by the other scripts. Gives their lines, and what couldn't be searched."""
    out, missed = [[] for _ in lessons], []
    find = lambda script, search: subprocess.run([sys.executable, "-B", str(script), "find", search], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    for what, script in (("cards", SKILLS / "flashcards/scripts/anki.py"), ("tutorials", SKILLS / "second-brain/scripts/brain.py")):
        if not script.exists():
            continue
        jobs = []  # (lesson, its words, one search)
        for n, (title, note) in enumerate(lessons):
            main = list(dict.fromkeys(sorted(stems(title), key=lambda w: (-len(w), w))[:4] + named(note)))
            if what == "cards":  # a short word only as a whole word: 'ai' is also in 'Jamaica'
                searches = [" OR ".join(f"w:{w}" if len(w) <= 3 else f'"{w}"' for w in main)] if main else []
            else:  # these are found inside words too, so of the short ones only names such as XSS
                searches = main = [w for w in main if len(w) > 3 or w.isupper()]
            jobs += [(n, main, search) for search in searches]
        results = [find(script, jobs[0][2])] if jobs else []
        if results and not results[0].returncode:  # it works, so do the others side by side
            with ThreadPoolExecutor(4) as pool:
                results += pool.map(lambda job: find(script, job[2]), jobs[1:])
        if bad := next((r for r in results if r.returncode), None):
            missed.append(f"{what} ({(bad.stderr.strip().splitlines() or ['no answer'])[0]})")
        found = {}
        for (n, main, _), r in zip(jobs, results):
            if not r.returncode:
                lines = found.setdefault(n, (main, {}))[1]
                lines.update(dict.fromkeys(t.strip() for t in r.stdout.splitlines() if (t.startswith("- [") if what == "cards" else re.match(r"\S.*  \[.*\]$", t))))
        for n, (main, lines) in found.items():
            if lines:
                out[n] += [f"{what} with {' or '.join(repr(w) for w in main)}: {len(lines)}", *(f"  {t[:150]}" for t in list(lines)[:3])]
    return out, missed


def unlocked(db, work, *args):
    """Do something slow without keeping other sessions away from the list. What was changed so far is saved."""
    db.execute("COMMIT")
    try:
        return work(*args)
    finally:
        db.execute("BEGIN IMMEDIATE")


def show_similar(db, id, lines):
    """After adding: what seems to be the same, and what to do then."""
    if lines:
        print(*(f"  Similar: {t}" for t in lines), f"  If one of these is the same: drop {id}, and put what is new there (\"What is there already\" in references/session.md).", sep="\n")


def plan(db, subject, path, source="", make=None, place="", goal="", check=False):
    text = sys.stdin.read() if path == "-" else Path(path).expanduser().read_text(encoding="utf-8")
    lessons = [[p.strip() for p in t.split("|")] for t in text.splitlines() if t.strip()]
    if not lessons:
        raise Problem("The plan is empty. Write one lesson per line: Title | topic | note")
    for parts in lessons:
        if len(parts) > 3:
            raise Problem(f"Too many parts (Title | topic | note): {' | '.join(parts)}")
        parts += [""] * (3 - len(parts))
        check_names(subject, parts[1])
    if goal and len({p[1].lower() for p in lessons}) > 1:
        raise Problem("With --goal, all lessons of the plan need the same topic, or the later ones won't show it.")
    found = check_plan(db, lessons, not source)
    apps, missed = unlocked(db, look_in_apps, [(t, "" if source else p[2]) for t, p in zip(cores([p[0] for p in lessons]), lessons)])
    found = [a + b for a, b in zip(found, apps)]
    if check:
        for n, (parts, lines) in enumerate(zip(lessons, found), 1):
            print(f"{n}. {parts[0]}", *(f"     {t}" for t in lines or ["nothing like it"]), sep="\n")
        print("Nothing was added. Similar isn't the same: open what looks close (`show`) before you decide.")
        for m in missed:
            print(f"Not searched: {m}")
        return
    if source:
        source = add_source(db, source, subject, place)
    for (title, topic, note), lines in zip(lessons, found):
        id = add(db, title, subject, topic, "" if source else note, make)
        show_similar(db, id, lines)
        if source:
            use(db, id, source, note)
    if goal:
        db.execute("INSERT INTO feedback (text, subject, topic, always, added) VALUES (?, ?, ?, 1, ?)", (f"Goal: {goal.strip()}", subject, lessons[0][1], today()))
        print(f"Goal of the plan, shown with each of its lessons: {goal.strip()}")
    for m in missed:
        print(f"Not searched: {m}")


def merge(db, id, others, title):
    """Put the others into this lesson, with everything they hold. They stay in `todo --all`."""
    rows = [find(db, n) for n in dict.fromkeys([id, *others])]
    if len(rows) < 2:
        raise Problem("Name at least two different lessons.")
    for r in rows:
        if r["state"] != "open":
            raise Problem(f"#{r['id']} is {r['state']}. Only lessons that are still to do can be combined.")
        if r["draft"]:
            raise Problem(f"#{r['id']} has a draft that isn't saved yet. Save it first.")
        if r["saved"]:
            raise Problem(f"#{r['id']} is half done: its {r['saved']} is saved. Finish it first.".replace("cards is", "cards are"))
    notes, wanted = [], set()
    for r in rows:
        note = r["note"] or ("" if r["id"] == id and not title else r["title"])  # a title without a note is all there is
        notes.append(note.removeprefix("include:").strip())
        wanted.add(r["make"] or chosen(db, r["subject"], r["topic"])[0])
    first = rows[0]
    note = "; ".join(dict.fromkeys(n for n in notes if n))
    if any(r["note"].startswith("include:") or not r["note"] for r in rows):
        note = "include: " + note
    make = first["make"] if len(wanted) == 1 else "both"
    db.execute("UPDATE todo SET title = ?, note = ?, make = ? WHERE id = ?", (" ".join(title.split()) or first["title"], note, make, id))
    for r in rows[1:]:
        for u in db.execute("SELECT * FROM used WHERE lesson = ?", (r["id"],)).fetchall():
            old = db.execute("SELECT part FROM used WHERE lesson = ? AND source = ?", (id, u["source"])).fetchone()
            part = "; ".join(dict.fromkeys(p for p in (old["part"] if old else "", u["part"]) if p))
            db.execute("INSERT INTO used VALUES (?, ?, ?) ON CONFLICT DO UPDATE SET part = excluded.part", (id, u["source"], part))
        db.execute("UPDATE idea SET lesson = ? WHERE lesson = ?", (id, r["id"]))
        db.execute("UPDATE point SET lesson = ? WHERE lesson = ?", (id, r["id"]))
        db.execute("INSERT OR IGNORE INTO need SELECT ?, first FROM need WHERE lesson = ?", (id, r["id"]))
        db.execute("INSERT OR IGNORE INTO need SELECT lesson, ? FROM need WHERE first = ?", (id, r["id"]))
        db.execute("DELETE FROM need WHERE lesson = ? OR first = ? OR lesson = first", (r["id"], r["id"]))
        db.execute("INSERT OR IGNORE INTO mention SELECT idea, ? FROM mention WHERE lesson = ?", (id, r["id"]))
        db.execute("DELETE FROM mention WHERE lesson = ?", (r["id"],))
        db.execute("UPDATE todo SET state = 'dropped', finished = ?, note = ? WHERE id = ?", (today(), f"{r['note']} (now in #{id})".strip(), r["id"]))
        rename(db, r["id"], id)
    db.execute("DELETE FROM mention WHERE lesson = ? AND idea IN (SELECT id FROM idea WHERE lesson = ?)", (id, id))
    check_circles(db)
    print(f"Combined: {line(db, find(db, id))}")


def naming(db, id):
    """Lessons still to do whose note names this one, as '#46'."""
    return [r for r in items(db) if r["id"] != id and re.search(rf"(?<!\w)#{id}\b", r["note"])]


def rename(db, old, new):
    """The notes of other lessons that said #46 now say #45."""
    for r in naming(db, old):
        db.execute("UPDATE todo SET note = ? WHERE id = ?", (re.sub(rf"(?<!\w)#{old}\b", f"#{new}", r["note"]), r["id"]))
        print(f"  In the note of {lesson_name(r)}: #{old} is now #{new}")


def drop(db, id, into):
    """Take it off the list. `into`: the lessons that replace it get everything it holds, and what came after it now comes after them."""
    row, new = find(db, id), [find(db, n) for n in dict.fromkeys(into)]
    if any(r["id"] == id or r["state"] == "dropped" for r in new):
        raise Problem("--into needs other lessons that are on the list.")
    if new and (row["draft"] or row["saved"]):
        raise Problem(f"#{id} is partly made: {'a draft waits to be saved' if row['draft'] else 'one half is saved (' + row['saved'] + ')'}. Finish it first, or drop it without --into.")
    after = db.execute("SELECT t.* FROM need n JOIN todo t ON t.id = n.lesson WHERE n.first = ? AND t.state = 'open' ORDER BY t.id", (id,)).fetchall()
    if new and row["state"] == "open":
        for r in new:
            db.execute("INSERT OR IGNORE INTO used SELECT ?, source, part FROM used WHERE lesson = ?", (r["id"], id))
            db.execute("INSERT OR IGNORE INTO need SELECT lesson, ? FROM need WHERE first = ? AND lesson != ?", (r["id"], id, r["id"]))
        first = new[0]["id"]
        db.execute("INSERT OR IGNORE INTO need SELECT ?, first FROM need WHERE lesson = ? AND first != ?", (first, id, first))
        db.execute("DELETE FROM need WHERE lesson = ? OR first = ?", (id, id))
        db.execute("UPDATE point SET lesson = ? WHERE lesson = ?", (first, id))
        db.execute("UPDATE idea SET lesson = ? WHERE lesson = ?", (first, id))
        db.execute("INSERT OR IGNORE INTO mention SELECT idea, ? FROM mention WHERE lesson = ?", (first, id))
        db.execute("DELETE FROM mention WHERE lesson = ? OR lesson = ? AND idea IN (SELECT id FROM idea WHERE lesson = ?)", (id, first, first))
        check_circles(db)
        later = db.execute("SELECT min(place) FROM todo WHERE place > ?", (row["place"],)).fetchone()[0]
        moved = [r for r in new if r["place"] > row["place"] and r["state"] == "open"]
        for n, r in enumerate(sorted(moved, key=lambda r: r["place"]), 1):  # between this lesson and the one after it
            db.execute("UPDATE todo SET place = ? WHERE id = ?", (row["place"] + n * (later - row["place"]) / (len(moved) + 1), r["id"]))
        db.execute("UPDATE todo SET note = ? WHERE id = ?", (f"{row['note']} (now in {', '.join('#' + str(r['id']) for r in new)})".strip(), id))
    db.execute("UPDATE todo SET state = 'dropped', finished = ? WHERE id = ?", (today(), id))
    print(f"Taken off the list: {row['title']}")
    if len(new) == 1:
        rename(db, id, new[0]["id"])
    for r in after:
        print(f"  {line(db, find(db, r['id']))}" if new else f"  Nothing has to come before {lesson_name(r)} for this one any more. Replaced by others? reopen {id}, then drop {id} --into ID ID")
    for r in naming(db, id):
        print(f"  The note of {lesson_name(r)} still names #{id}. Correct it with: note {r['id']} '...'")


def pieces(note, short=False):
    """What a lesson must include, from 'include: SQL injection, cross-site scripting (XSS); CORS. More about it'. `short`: also what is short for it, such as XSS."""
    listed = re.split(r"\.(?:\s|$)|\n", note.partition("include:")[2].strip())[0]
    aside = lambda m: f", {m[1]}, " if short and len(m[1].split()) <= 2 and not re.search(r"[,;:]", m[1]) else " "
    parts = [t.partition(": ")[0].strip() for t in re.split(r"[,;]", re.sub(r"\(([^)]*)\)", aside, listed))]
    return list(dict.fromkeys(t for t in parts if t))


def change_note(db, id, text, title, also):
    old = find(db, id)
    text = text.strip()
    if also:
        listed, dot, rest = old["note"].partition(". ")
        if "include:" in text or re.search(r"\.(\s|$)", text) or "include:" not in listed:  # more than a few names
            text = f"{old['note'].rstrip().rstrip('.')}. {text}" if old["note"] else text
        else:
            text = f"{listed.rstrip('.')}, {text}{dot}{rest}"
    db.execute("UPDATE todo SET note = ?, title = coalesce(nullif(?, ''), title) WHERE id = ?", (text, " ".join(title.split()), id))
    print(f"Changed: {line(db, find(db, id))}")
    now = words(f"{title or old['title']} {text}")
    if gone := [t for t in pieces(old["note"]) if words(t) and not has(now, "".join(words(t)))]:
        print(f"  No longer in the note: {'; '.join(gone)}. Not meant? Put it back with: note {id} '{', '.join(gone)}' --also")
    elif "include:" in old["note"] and "include:" not in text:
        print("  The note has no `include:` any more, so its pieces won't be compared with cards and other lessons.")
    warn(db, id)


def named_open(db, r):
    """Lessons that this note names and that aren't made yet, without those that come first anyway."""
    known = {n["id"] for n in before(db, r["id"])} | set(unlocks(db, r["id"]))
    return [n for n in items(db) if n["id"] not in known and n["id"] != r["id"] and re.search(rf"(?<!\w)#{n['id']}\b", r["note"])]


def inspect(db, subject):
    """What may be wrong with the list. Changes nothing; what looks odd can be right."""
    everything, rows = items(db, "", ("open", "done", "dropped")), items(db, subject)
    gone = {r["id"]: r for r in everything if r["state"] == "dropped"}
    known = [r for r in rows if r["subject"].lower() != "unknown"]
    whole = lambda r: "a whole subject" in r["note"]
    broken = []
    for table, column, target in (("used", "lesson", "todo"), ("used", "source", "source"), ("need", "lesson", "todo"), ("need", "first", "todo"), ("idea", "lesson", "todo"), ("mention", "lesson", "todo"),
                                  ("mention", "idea", "idea"), ("point", "lesson", "todo"), ("said", "point", "point"), ("said", "source", "source"), ("material", "source", "source")):
        if n := db.execute(f"SELECT count(*) FROM {table} WHERE {column} NOT IN (SELECT id FROM {target})").fetchone()[0]:
            broken.append(f"{table}: {n} rows point to a {target} that isn't there")
    if (state := db.execute("PRAGMA integrity_check").fetchone()[0]) != "ok":
        broken.append(state)
    goals = {r["topic"].lower() for r in db.execute("SELECT topic FROM feedback WHERE always = 1 AND handled IS NULL AND text LIKE 'Goal:%' AND topic != ''")}
    big = []
    for r in known:
        n, most = len(pieces(r["note"])), 10 if "vocabulary" in r["topic"] else 3 if r["topic"].lower() in goals else MANY
        if n > most:
            big.append(f"{lesson_name(r)}: {n} pieces" + (", and the goal asks for several things about each" if most == 3 else ""))
    titles = cores([r["title"] for r in known])
    text = [(stems(t), stems(t + " " + " ".join(pieces(r["note"]))), r) for t, r in zip(titles, known)]
    pairs = [(r, o) for n, (t, e, r) in enumerate(text) for o in similar((t, e), [x for x in text[:n] if len(e & x[1]) > 1 or t == x[0]])
             if o["id"] not in {b["id"] for b in before(db, r["id"])} and re.sub(r"[\d\s]+", "", r["title"]) != re.sub(r"[\d\s]+", "", o["title"])]  # one word in common says little
    named_gone = [(r, i) for r in rows for i in gone if re.search(rf"(?<!\w)#{i}\b", r["note"])]
    used = {s for s, in db.execute("SELECT source FROM used")}
    found = (("Damaged: tell the user, and look at the backup (references/database.md)", broken),
             ("The note names a lesson that was dropped", [f"{lesson_name(r)}: #{i} {gone[i]['note'][-40:] if '(now in' in gone[i]['note'] else gone[i]['title']}" for r, i in named_gone]),
             ("The note names lessons that aren't made yet. Must one come first (needs)?", [f"{lesson_name(r)}: {', '.join('#' + str(n['id']) + ' ' + n['title'] for n in later)}" for r in known if (later := named_open(db, r))]),
             ("Perhaps too much for one lesson", big),
             ("A whole subject: before others can follow, it becomes a plan (then drop ID --into ...)", [lesson_name(r) for r in known if whole(r)]),
             ("No topic, so its cards get no tag", [lesson_name(r) for r in known if not r["topic"] and not whole(r)]),
             ("Alike. The same, or two things?", [f"{lesson_name(r)}\n    {lesson_name(o)}" for r, o in pairs]),
             ("Not clear yet: ask the user", [f"{lesson_name(r)}, since {r['added']}" for r in rows if r["subject"].lower() == "unknown"]),
             ("Sources that no lesson uses", [r["name"] for r in sources(db, subject) if r["id"] not in used]),
             ("The file of this source is gone", [r["name"] for r in sources(db, subject) if r["place"] and "://" not in r["place"] and not Path(r["place"]).exists()]))
    for title, lines in found:
        section(title + ":", lines)
    print(f"{len(rows)} lessons looked at" + (", nothing odd found." if not any(lines for _, lines in found) else ".") + " What only a reader can judge: \"Checking the whole list\" in references/session.md")


def finish(db, id, part):
    row = find(db, id)
    if row["state"] == "done":
        added = db.execute("UPDATE point SET used = ? WHERE lesson = ? AND used IS NULL", (today(), id)).rowcount
        print(f"Added to the finished lesson {row['title']}: {added} points" if added else f"Already done: {row['title']}")
        return
    left = other_half(row["saved"]) if row["saved"] else row["make"] or chosen(db, row["subject"], row["topic"])[0]
    if part and left == "both":
        db.execute("UPDATE todo SET make = 'both', saved = ? WHERE id = ?", (part, id))
        set_drafts(db, id, {p: path for p, path in drafts(row).items() if p != part})
        print(f"Still to do for #{id} {row['title']}: {other_half(part)}")
        return
    if part and part != left:
        raise Problem(f"#{id} is waiting for: {left}")
    db.execute("UPDATE todo SET state = 'done', finished = ? WHERE id = ?", (today(), id))
    db.execute("UPDATE point SET used = ? WHERE lesson = ? AND used IS NULL", (today(), id))
    print(f"Done: {row['title']}")
    if not has_ideas(db, id):
        print(f"Not noted yet what it explains: explains {id} 'IDEA' 'IDEA'  (skip it for plain facts and words)")
    for u in sources_of(db, id):
        if not u["finished"]:
            print(f"{u['name']} goes on at: {u['next'] or 'not saved'}  (change it with: source {u['name']!r} --next '...')")
    if rest := items(db, row["subject"]):
        print(f"Next: {line(db, next_of(db, rest))}\n{len(rest)} left" + (f" for {row['subject']}" if row["subject"] else ""))
    else:
        print(f"Nothing left for {row['subject']}." if row["subject"] else "The list is empty.")


# ---------------------------------------------------------------- books, videos and other sources

def find_source(db, name):
    row = db.execute("SELECT * FROM source WHERE name = ? OR (place != '' AND place = ?)", (name, full_place(name))).fetchone()
    if not row:
        raise Problem(f"No source {name!r} yet. Add it with: source {name!r} --at 'FILE or ADDRESS'")
    return row


def full_place(place):
    """One spelling for each file or address, so that the same video isn't saved twice."""
    if not re.match(r"[a-z]+://", place, re.I):
        return str(Path(place).expanduser().absolute()) if place else place
    parts = urlparse(place)
    host = re.sub(r"^(www|m|music)\.", "", parts.hostname or "")
    path = parts.path.strip("/").split("/")
    if host in ("youtu.be", "youtube.com", "youtube-nocookie.com"):
        values = parse_qs(parts.query)
        video = path[0] if host == "youtu.be" else values.get("v", [""])[0] if path[0] == "watch" else path[1] if path[0] in ("shorts", "live", "embed") and len(path) > 1 else ""
        if video:
            return f"https://www.youtube.com/watch?v={video}"
        if path[0] == "playlist" and "list" in values:
            return f"https://www.youtube.com/playlist?list={values['list'][0]}"
    if host in ("instagram.com", "instagr.am") and path[0]:
        kinds = [n for n, name in enumerate(path[:2]) if name in ("p", "reel", "reels", "tv")]
        if kinds and len(path) > kinds[0] + 1:
            return f"https://www.instagram.com/p/{path[kinds[0] + 1]}/"
        if path[0] not in ("p", "reel", "reels", "tv", "stories", "explore", "share", "s"):
            return f"https://www.instagram.com/{path[0].lower()}/"
    return re.sub(r"[?&](?=#|$)", "", re.sub(r"(?<=[?&])utm_[^&#]*&?", "", place))


def add_source(db, name, subject, place):
    """The source of a new lesson; saves it first when its file or address is given. Returns its name."""
    known = db.execute("SELECT name FROM source WHERE name = ? OR (place != '' AND place = ?)", (name, full_place(place or name))).fetchone()
    if known:
        return known["name"]
    if not place and not re.match(r"[a-z]+://", name, re.I):
        raise Problem(f"No source {name!r} yet. Give its file or address too: --at '...'")
    set_source(db, name, subject, place or name, "", False)
    return " ".join(name.split())


def sources_of(db, lesson):
    return db.execute("SELECT s.*, u.part FROM used u JOIN source s ON s.id = u.source WHERE u.lesson = ? ORDER BY u.rowid", (lesson,)).fetchall()


def source_line(r):
    text = r["name"] + (f"  [{r['subject']}]" if r["subject"] else "")
    text += f"  finished {r['finished']}" if r["finished"] else f"  goes on at: {r['next'] or 'the beginning'}"
    gone = r["place"] and "://" not in r["place"] and not Path(r["place"]).exists()
    return text + (f"\n     {r['place']}" if r["place"] else "") + ("  (this file is gone)" if gone else "")


def set_source(db, name, subject, place, next, finished):
    """Add a source, or change what is given."""
    name = " ".join(name.split())
    if not name:
        raise Problem("The name is empty.")
    check_names(subject, "")
    try:
        row = find_source(db, name)
    except Problem:
        row = db.execute("SELECT * FROM source WHERE place != '' AND place = ?", (full_place(place),)).fetchone()
        if row:
            print(f"This one is already known as {row['name']}.")
    if not row:
        id = db.execute("INSERT INTO source (name) VALUES (?)", (name,)).lastrowid
        row = db.execute("SELECT * FROM source WHERE id = ?", (id,)).fetchone()
    # a new place to continue also means that it isn't finished
    end = today() if finished else None if next else row["finished"]
    db.execute("UPDATE source SET place = ?, subject = ?, next = ?, finished = ?, changed = ? WHERE id = ?",
               (full_place(place) or row["place"], subject or row["subject"], next or row["next"], end, today(), row["id"]))
    print(source_line(db.execute("SELECT * FROM source WHERE id = ?", (row["id"],)).fetchone()))


def sources(db, subject="", everything=False):
    rows = db.execute("SELECT * FROM source ORDER BY changed DESC, id DESC").fetchall()
    return [r for r in rows if (everything or not r["finished"]) and (not subject or subject.lower() in [s.lower() for s in levels(r["subject"])])]


def use(db, id, name, part, remove=False):
    find(db, id)
    if remove:
        if not db.execute("DELETE FROM used WHERE lesson = ? AND source = ?", (id, find_source(db, name)["id"])).rowcount:
            raise Problem(f"#{id} doesn't use {name!r}.")
        print(f"  {line(db, find(db, id))}")
        return
    db.execute("INSERT INTO used VALUES (?, ?, ?) ON CONFLICT DO UPDATE SET part = excluded.part", (id, find_source(db, name)["id"], part))
    print(f"  {line(db, find(db, id))}")


# ---------------------------------------------------------------- checking what was made

def feedback_for(db, subject, topic):
    """Open feedback on this subject and its parts, and lasting wishes that apply to it."""
    low = lambda name: [n.lower() for n in levels(name)]
    out = []
    for r in db.execute("SELECT * FROM feedback WHERE handled IS NULL ORDER BY id"):
        above = (not r["subject"] or r["subject"].lower() in low(subject)) and (not r["topic"] or not topic or r["topic"].lower() in low(topic))
        inside = subject.lower() in low(r["subject"]) and (not topic or topic.lower() in low(r["topic"]))
        if not subject or above or inside:
            out.append(r)
    return out


def feedback_line(r):
    return f"feedback {r['id']}: {r['text']}" + (f"  [{r['topic'] or r['subject']}]" if r["topic"] or r["subject"] else "")


def show_feedback(db, subject, topic):
    rows = feedback_for(db, subject, topic)
    here = lambda r: covers(r["subject"], subject) and covers(r["topic"], topic)
    for title, some in (("The user always wants:", [r for r in rows if r["always"] and here(r)]),
                        ("Only for lessons of that topic or subject:", [r for r in rows if r["always"] and not here(r)]),
                        ("Feedback to deal with:", [r for r in rows if not r["always"]])):
        if some:
            print(title, *(f"  {feedback_line(r)}" for r in some), sep="\n")


def made(db, subject):
    rows = items(db, subject, ("done",))
    if not rows:
        print(f"No finished lessons{' for ' + subject if subject else ''}.")
    for r in rows:
        print(line(db, r) + f"\n     {'checked ' + r['checked'] if r['checked'] else 'not checked yet'}")
    show_feedback(db, subject, "")


# ---------------------------------------------------------------- features the user can switch on and off

def offers_file():
    """Claude Code reads this file in every session, also when no skill is loaded."""
    return (Path(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude").expanduser() / "CLAUDE.md").resolve()


def read_offers():
    """The file's text, and where our part of it starts and ends (None: it isn't there)."""
    file, (start, end) = offers_file(), OFFERS
    try:
        text = file.read_bytes().decode() if file.exists() else ""
    except (OSError, UnicodeDecodeError):
        raise Problem(f"{file} can't be read.") from None
    if start not in text and end not in text:
        return text, None
    if text.count(start) != 1 or text.count(end) != 1 or text.index(start) > text.index(end):
        raise Problem(f"The part between {start} and {end} in {file} was changed. Remove it by hand, then try again.")
    return text, (text.index(start), text.index(end) + len(end))


def switch_offers(on):
    file, (text, part) = offers_file(), read_offers()
    if bool(part) == on:
        return
    if on:
        skill = "second-brain" if missing_skill() == "cards" else "flashcards"
        lines = ("When a coding task is finished and it showed something the user didn't know or that cost time, offer in one last line to save it for study, "
                 "for example: \"Save this for study: why `git revert` is safer than `git reset` on a shared branch?\" "
                 f"If they agree, use the {skill} skill. Offer once per task, never in the middle, and not for routine work or things the user clearly knows.")
        gap = "" if not text or text.endswith("\n\n") else "\n" if text.endswith("\n") else "\n\n"
        text += f"{gap}{OFFERS[0]}\n{lines}\n{OFFERS[1]}\n"
    else:
        above, below = text[:part[0]].rstrip("\r\n"), text[part[1]:].lstrip("\r\n")
        text = above + ("\n\n" if above and below else "\n" if above else "") + below
    try:
        if not text.strip():
            file.unlink()
            return
        file.parent.mkdir(parents=True, exist_ok=True)
        new = file.with_name(file.name + ".new")
        new.write_bytes(text.encode())
        if file.exists():
            shutil.copymode(file, new)
        new.replace(file)
    except OSError as e:
        raise Problem(f"{file} can't be changed: {e.strerror}.") from None


def is_on(db, name):
    if name == "offers":
        return bool(read_offers()[1])
    row = db.execute("SELECT value FROM switch WHERE name = ?", (name,)).fetchone()
    return not row or row["value"] == "on"


def lesson_size(db):
    row = db.execute("SELECT value FROM switch WHERE name = 'size'").fetchone()
    return row["value"] if row else "normal"


def switch(db, name, value):
    if value and value not in (allowed := list(SIZES) if name == "size" else ["on", "off"]):
        raise Problem(f"{name} can be {', '.join(allowed)}.")
    if name == "size":
        if value:
            db.execute("INSERT OR REPLACE INTO switch VALUES ('size', ?, ?)", (value, today()))
        print(f"Lesson size: {lesson_size(db)} ({SIZES[lesson_size(db)]})")
        return
    if not name:
        for n, (what, _) in FEATURES.items():
            print(f"{'on ' if is_on(db, n) else 'off'}  {n}: {what}")
        print(f"Make: {MAKE[chosen(db)[0]]}  (changed with `make`)")
        print(f"Lesson size: {lesson_size(db)} ({SIZES[lesson_size(db)]})  (changed with `switch size {'|'.join(SIZES)}`)")
        return
    if value:
        if name == "offers":
            switch_offers(value == "on")
        else:
            db.execute("INSERT OR REPLACE INTO switch VALUES (?, ?, ?)", (name, value, today()))
    print(f"{name} is {'on' if is_on(db, name) else 'off'}: {FEATURES[name][0]}")
    if name == "offers" and value:
        print(f"{'Written to' if value == 'on' else 'Taken out of'} {offers_file()}. It counts from the next conversation on.")


# ---------------------------------------------------------------- how to explain things to this user

def covers(wide, narrow):
    """'' covers everything, Java covers Java::Quarkus."""
    return not wide or wide.lower() in [n.lower() for n in levels(narrow)]


def answer_for(db, way, subject):
    """The closest answer the user gave about this way: for the subject, then for everything."""
    for name in [*levels(subject), ""]:
        if row := db.execute("SELECT * FROM agreed WHERE way = ? AND subject = ?", (way, name)).fetchone():
            return row


def seen(db, way, subject):
    return [r for r in db.execute("SELECT * FROM clearer WHERE way = ? ORDER BY id", (way,)) if covers(subject, r["subject"])]


def strong(rows):
    """Often enough, in different topics, and clearly more often helpful than not."""
    good = [r for r in rows if r["helped"]]
    return len(good) >= ASK_AFTER and len({(r["subject"].lower(), r["topic"].lower()) for r in good}) >= 2 and len(good) >= 2 * (len(rows) - len(good))


def clearer_line(r):
    return f"{r['id']}. {'helped' if r['helped'] else 'did NOT help'}: {r['text']}" + (f"  [{r['topic'] or r['subject']}]" if r["topic"] or r["subject"] else "")


def show_ways(db, subject, everything=False):
    rules, tried, ask = [], [], []
    for way, meaning in WAYS.items():
        rule, rows = answer_for(db, way, subject), seen(db, way, subject)
        if rule and rule["answer"] == "yes":
            rules.append(f"{way}: {meaning}" + (f"  [{rule['subject']}]" if rule["subject"] else ""))
            later = [r for r in seen(db, way, rule["subject"]) if r["id"] > rule["seen"]]
            bad = [r for r in later if not r["helped"]]
            if len(bad) >= 2 and len(bad) > len(later) - len(bad):
                ask.append(f"{way} was agreed, but didn't help {len(bad)} times since. Ask whether to stop: agree {way} {rule['subject']!r} --no")
            if not everything:
                continue
        elif not rule and strong(rows):
            name = subject or ("" if len({r["subject"].lower() for r in rows if r["helped"]}) > 1 else rows[0]["subject"])
            ask.append(f"{way} ({meaning}) helped {sum(r['helped'] for r in rows)} times. Ask whether to do it always{' in ' + name if name else ''}: agree {way}{f' {name!r}' if name else ''}   (or --no)")
        if everything:
            tried += [clearer_line(r) + f"  ({way})" for r in rows]
        elif rows:
            good = sum(r["helped"] for r in rows)
            last = next((r["text"] for r in reversed(rows) if r["helped"]), rows[-1]["text"])
            tried.append(f"{way}: helped {good} times" + (f", not {len(rows) - good} times" if good < len(rows) else "") + f"; last: {last}")
    section("How to explain, agreed with the user:", rules)
    section("What was noted:" if everything else "What made things clear before (a hint, not a rule):", tried)
    section("Ask the user once (references/explaining.md):", ask)
    return rules or tried or ask


def agree(db, way, subject, answer):
    check_names(subject, "")
    where = f"in {subject}" if subject else "everywhere"
    if answer == "forget":
        db.execute("DELETE FROM agreed WHERE way = ? AND subject = ?", (way, subject))
        print(f"Forgotten: {way} {where}")
        return
    last = db.execute("SELECT coalesce(max(id), 0) FROM clearer").fetchone()[0]
    db.execute("INSERT OR REPLACE INTO agreed VALUES (?, ?, ?, ?, ?)", (way, subject, answer, today(), last))
    print(f"From now on {where}: {WAYS[way]}" if answer == "yes" else f"Not a rule {where}: {WAYS[way]}")


# ---------------------------------------------------------------- which lesson explains what

def words(text):
    """'Hash Maps' and 'hash map' give the same words; accents don't count."""
    plain = "".join(c for c in unicodedata.normalize("NFD", text.casefold()) if not unicodedata.combining(c))
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in re.findall(r"[\w+#]+", plain)]


def key_of(name):
    key = "".join(words(name))
    if not key:
        raise Problem("The idea has no name.")
    return key


def has(text_words, key):
    """The idea is in the text as whole words: 'HashMap' in 'the hash map', but not 'cap' in 'escape'."""
    for start in range(len(text_words)):
        run = ""
        for w in text_words[start:]:
            run += w
            if run == key:
                return True
            if not key.startswith(run):
                break
    return False


def lesson_name(r):
    return f"#{r['id']} {r['title']}" + (f"  [{r['topic'] or r['subject']}]" if r["topic"] or r["subject"] else "")


def ideas(db):
    """All ideas whose lesson wasn't dropped."""
    return db.execute("SELECT i.* FROM idea i JOIN todo t ON t.id = i.lesson WHERE t.state != 'dropped' ORDER BY i.name COLLATE NOCASE").fetchall()


def mentioned_in(db, idea):
    return db.execute("SELECT t.* FROM mention m JOIN todo t ON t.id = m.lesson WHERE m.idea = ? AND t.state != 'dropped' ORDER BY t.id", (idea,)).fetchall()


def idea_line(db, i):
    others = mentioned_in(db, i["id"])
    return f"{i['name']}: explained in {lesson_name(find(db, i['lesson']))}" + (f"; also used in {', '.join(lesson_name(r) for r in others)}" if others else "")


def explained_before(db, r):
    """Ideas in the title or note of this lesson that another lesson explains."""
    text = [words(r["title"]), words(r["note"])]
    return [i for i in ideas(db) if i["lesson"] != r["id"] and any(has(t, i["key"]) for t in text)]


def warn(db, id):
    for i in explained_before(db, find(db, id)):
        print(f"  Overlap: {idea_line(db, i)}")


def explains(db, id, names, move, remove):
    lesson = find(db, id)
    for name in (" ".join(n.split()) for n in names):
        key = key_of(name)
        old = db.execute("SELECT i.*, t.state FROM idea i JOIN todo t ON t.id = i.lesson WHERE i.key = ?", (key,)).fetchone()
        if remove:
            if not old:
                raise Problem(f"No lesson explains {name!r}.")
            if old["lesson"] == id:
                db.execute("DELETE FROM mention WHERE idea = ?", (old["id"],))
                db.execute("DELETE FROM idea WHERE id = ?", (old["id"],))
            else:
                db.execute("DELETE FROM mention WHERE idea = ? AND lesson = ?", (old["id"], id))
            print(f"Removed from {lesson_name(lesson)}: {old['name']}")
        elif not old:
            db.execute("INSERT INTO idea (name, key, lesson, changed) VALUES (?, ?, ?, ?)", (name, key, id, today()))
            print(f"{name}: explained in {lesson_name(lesson)}")
        elif old["lesson"] == id:
            print(f"{old['name']}: already noted")
        elif move or old["state"] == "dropped":
            db.execute("UPDATE idea SET lesson = ?, changed = ? WHERE id = ?", (id, today(), old["id"]))
            db.execute("DELETE FROM mention WHERE idea = ? AND lesson = ?", (old["id"], id))
            db.execute("INSERT OR IGNORE INTO mention VALUES (?, ?)", (old["id"], old["lesson"]))
            print(f"Moved. {idea_line(db, find_idea(db, key))}")
        else:
            db.execute("INSERT OR IGNORE INTO mention VALUES (?, ?)", (old["id"], id))
            print(f"Not changed. {idea_line(db, find_idea(db, key))}\n     Link to it, or make this its place with --move")


def find_idea(db, key):
    return db.execute("SELECT * FROM idea WHERE key = ?", (key,)).fetchone()


def where(db, names):
    known, waiting, gathered = ideas(db), items(db), all_points(db)
    for name in names:
        key, own = key_of(name), words(name)
        same = [i for i in known if i["key"] == key]
        near = [i for i in known if i["key"] != key and (has(words(i["name"]), key) or has(own, i["key"]))]
        later = [r for r in waiting if has(words(r["title"]), key) or has(words(r["note"]), key)]
        print(idea_line(db, same[0]) if same else f"{name}: not explained yet")
        for i in near:
            print(f"  similar: {idea_line(db, i)}")
        for r in later:
            print(f"  on the list: {lesson_name(r)}")
        section("", [f"point {p['id']} of {lesson_name(find(db, p['lesson']))}: {p['text']}" for p in gathered if has(words(p["text"]), key)])
        section("", [f"also in kept material {m['id']}: {material_name(m)}" for m in db.execute(
            "SELECT m.*, s.name FROM material m JOIN source s ON s.id = m.source WHERE instr(lower(m.text), lower(?)) ORDER BY m.id", (name,))])


def has_ideas(db, lesson):
    return db.execute("SELECT 1 FROM idea WHERE lesson = ? UNION SELECT 1 FROM mention WHERE lesson = ?", (lesson, lesson)).fetchone()


def new_lessons(db, subject=""):
    """Finished lessons with ideas that weren't compared with the others yet."""
    return [r for r in items(db, subject, ("done",)) if not r["tidied"] and has_ideas(db, r["id"])]


def section(title, lines):
    """At most 20, so that a big tidy-up stays readable."""
    if lines:
        print(*([title] if title else []), *(f"  {text}" for text in lines[:20]), sep="\n")
        if len(lines) > 20:
            print(f"  and {len(lines) - 20} more")


def overlaps(db, subject, everything):
    new = {r["id"] for r in (items(db, subject, ("done",)) if everything else new_lessons(db, subject))}
    known = ideas(db)
    text = {i["id"]: words(i["name"]) for i in known}
    twice = [(a, b) for a in known if a["lesson"] in new for b in known
             if a["lesson"] != b["lesson"] and (a["id"] < b["id"] or b["lesson"] not in new) and (has(text[b["id"]], a["key"]) or has(text[a["id"]], b["key"]))]
    shared = [i for i in known if (others := mentioned_in(db, i["id"])) and new & {i["lesson"], *(r["id"] for r in others)}]
    later = [(r, i) for r in items(db, subject) for i in explained_before(db, r)]
    section("Similar names. The same thing twice, or two things to tell apart?", [f"{idea_line(db, a)}\n    {idea_line(db, b)}" for a, b in twice])
    section("Used in several lessons. Is it explained in the best one, and do the others link to it?", [idea_line(db, i) for i in shared])
    section("On the list, but explained already:", [f"{lesson_name(r)}: {i['name']} is in {lesson_name(find(db, i['lesson']))}" for r, i in later])
    if not (twice or shared or later):
        print("No overlaps found.")
    print(f"Lessons compared: {len(new)}" + ("" if everything else " new ones. When you are done: tidied" + (f" {subject!r}" if subject else "")))


# ---------------------------------------------------------------- what was gathered for a lesson

def material_name(m):
    return m["name"] + (f" ({m['part']})" if m["part"] else "")


def keep(db, name, files, part):
    """Save the text and pictures of a source, so that the lesson can be made later without it."""
    source, texts, pictures, marks = find_source(db, name), [], [], []
    for f in files:
        path = Path(f).expanduser()
        if f != "-" and not path.is_file():
            raise Problem(f"No such file: {f}")
        if path.suffix.lower() in PICTURES:
            pictures.append(path)
            marks.append(hashlib.sha256(path.read_bytes()).hexdigest())
        else:
            try:
                texts.append(sys.stdin.read() if f == "-" else path.read_text(encoding="utf-8"))
            except UnicodeDecodeError:
                raise Problem(f"Not a text or a picture: {f}. Turn it into text first (pdftotext, or a transcript).")
    text = "\n\n".join(t.strip() for t in texts if t.strip())
    if not text and not pictures:
        raise Problem("There is nothing in it to keep.")
    key = hashlib.sha256(" ".join(words(text) + sorted(marks)).encode()).hexdigest()
    same = db.execute("SELECT m.*, s.name FROM material m JOIN source s ON s.id = m.source WHERE m.key = ? AND NOT (m.source = ? AND m.part = ?)", (key, source["id"], part)).fetchone()
    if same:
        print(f"Not kept twice: exactly the same as material {same['id']}, {material_name(same)}.")
        return
    db.execute("INSERT INTO material (source, part, text, key, added) VALUES (?, ?, ?, ?, ?) ON CONFLICT DO UPDATE SET text = excluded.text, key = excluded.key, added = excluded.added",
               (source["id"], part, text, key, today()))
    id = db.execute("SELECT id FROM material WHERE source = ? AND part = ?", (source["id"], part)).fetchone()[0]
    if pictures:
        folder = DATA / "material"
        folder.mkdir(exist_ok=True)
        for picture, mark in zip(pictures, marks):
            target = folder / f"{source['id']}-{mark[:12]}{picture.suffix.lower()}"
            shutil.copyfile(picture, target)
            text += f"\n\n![]({target})"
        db.execute("UPDATE material SET text = ? WHERE id = ?", (text.strip(), id))
    print(f"Kept as material {id}: {source['name']}{f' ({part})' if part else ''}, {len(text.split())} words" + (f", {len(pictures)} pictures" if pictures else ""))


def material(db, which, output):
    rows = db.execute("SELECT m.*, s.name FROM material m JOIN source s ON s.id = m.source ORDER BY s.name, m.id").fetchall()
    if which.isdigit():
        found = [m for m in rows if m["id"] == int(which)]
        if not found:
            raise Problem(f"There is no material {which}.")
        if output:
            Path(output).expanduser().write_text(found[0]["text"] + "\n", encoding="utf-8")
            print(f"Wrote {material_name(found[0])} to {output}")
        else:
            print(found[0]["text"])
        return
    if output:
        raise Problem("-o needs the number of the material.")
    if which:
        source = find_source(db, which)
        rows = [m for m in rows if m["source"] == source["id"]]
    for m in rows:
        print(f"{m['id']}. {material_name(m)}: {len(m['text'].split())} words, {sum(x.startswith('![](') for x in m['text'].splitlines())} pictures, kept {m['added']}")
    if not rows:
        print("Nothing kept yet.")


def points_of(db, lesson):
    return db.execute("SELECT * FROM point WHERE lesson = ? ORDER BY id", (lesson,)).fetchall()


def all_points(db):
    return db.execute("SELECT p.* FROM point p JOIN todo t ON t.id = p.lesson WHERE t.state != 'dropped' ORDER BY p.id").fetchall()


def find_point(db, id):
    row = db.execute("SELECT * FROM point WHERE id = ?", (id,)).fetchone()
    if not row:
        raise Problem(f"There is no point {id}.")
    return row


def said_by(db, point):
    return db.execute("SELECT s.name, d.* FROM said d JOIN source s ON s.id = d.source WHERE d.point = ? ORDER BY d.rowid", (point,)).fetchall()


COMMON = set("about after also because been before between both could does each every from have into just made make many more most much must need only other over same should some such than that their them then there these they this those through using very what when where which while will with without would your".split())


def stems(text):
    """The words that carry the meaning, cut short, so that 'locked' and 'locking' count as the same."""
    split = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)
    short = {w.casefold() for w in re.findall(r"\w+", split) if len(w) <= 3 and w.islower()}
    return {w[:6] for w in words(split) if w not in COMMON and w not in short}


def alike(text, others):
    """The three most similar (score, row) of [(stems, row)]. Rare words count more than common ones."""
    own = stems(text)
    count = Counter(w for s, _ in others for w in s)
    weight = lambda found: sum(math.log(2 + len(others) / (1 + count[w])) for w in found)
    scored = [(weight(own & s) / math.sqrt(weight(own) * weight(s)), row) for s, row in others if own & s]
    return sorted((x for x in scored if x[0] >= ALIKE), key=lambda x: (-x[0], x[1]["id"]))[:3]


def read_points(path):
    text = sys.stdin.read() if path == "-" else Path(path).expanduser().read_text(encoding="utf-8")
    out = []
    for raw in text.splitlines():
        if raw := re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", raw).strip():
            point, _, part = raw.partition(" @@ ")
            key_of(point)  # a point without words is refused
            out.append((" ".join(point.split()), part.strip()))
    if not out:
        raise Problem("No points in it. Write one per line: what it says @@ where in the source")
    return out


def compare(db, path):
    """What is known already about each new point. Changes nothing."""
    old = [(stems(p["text"]), p) for p in all_points(db)]
    lessons = [(stems(" ".join([r["title"], r["note"], *(i["name"] for i in db.execute("SELECT name FROM idea WHERE lesson = ?", (r["id"],)))])), r)
               for r in items(db, "", ("open", "done"))]
    for n, (text, _) in enumerate(read_points(path), 1):
        print(f"{n}. {text}")
        found = alike(text, old)
        for score, p in found:
            print(f"     like point {p['id']} of {lesson_name(find(db, p['lesson']))}: {p['text']}")
        own = stems(text)
        near = sorted(((len(own & s), -r["id"], r) for s, r in lessons if own & s and r["id"] not in [p["lesson"] for _, p in found]), key=lambda x: x[:2], reverse=True)[:2]
        for _, _, r in near:
            print(f"     perhaps for {lesson_name(r)} ({r['state']})")
        if not found and not near:
            print("     new")


def add_said(db, point, source, part, differs=""):
    db.execute("""INSERT INTO said VALUES (?, ?, ?, ?) ON CONFLICT DO UPDATE SET part = coalesce(nullif(excluded.part, ''), part),
        differs = excluded.differs""", (point, source, part, differs))


def add_points(db, id, path, name, part):
    lesson, source = find(db, id), find_source(db, name) if name else None
    if lesson["state"] == "dropped":
        raise Problem(f"#{id} is off the list. Put it back first: reopen {id}")
    if source:
        db.execute("INSERT INTO used VALUES (?, ?, ?) ON CONFLICT DO UPDATE SET part = coalesce(nullif(excluded.part, ''), part)", (id, source["id"], part))
    before_this = all_points(db)
    old = [(stems(p["text"]), p) for p in before_this]
    known = {p["key"]: p for p in before_this}
    for text, place in read_points(path):
        key = key_of(text)
        if key in known:
            p = known[key]
            print(f"Known: point {p['id']} of {lesson_name(find(db, p['lesson']))}: {p['text']}")
        else:
            new = db.execute("INSERT INTO point (lesson, text, key, added) VALUES (?, ?, ?, ?)", (id, text, key, today())).lastrowid
            p = known[key] = find_point(db, new)
            print(f"{new}. {text}")
            for _, other in alike(text, old):
                print(f"     like point {other['id']} of {lesson_name(find(db, other['lesson']))}: {other['text']}")
        if source:
            add_said(db, p["id"], source["id"], place or part)


def show_point(db, p, indent=""):
    said = said_by(db, p["id"])
    names = ", ".join(f"{s['name']}" + (f" ({s['part']})" if s["part"] else "") for s in said if not s["differs"])
    print(f"{indent}{p['id']}. {p['text']}" + ("  [new]" if not p["used"] and find(db, p["lesson"])["state"] == "done" else ""))
    print(f"{indent}     " + (f"{names}; " if names else "") + (f"checked: {p['proof']}" if p["checked"] else "NOT CHECKED"))
    for s in said:
        if s["differs"]:
            print(f"{indent}     but {s['name']}{f' ({s_part})' if (s_part := s['part']) else ''} says: {s['differs']}")


def show_lesson(db, id):
    """Everything that is ready for making this lesson."""
    r = find(db, id)
    print(line(db, r))
    known = points_of(db, id)
    if known:
        print("Points:")
        for p in known:
            show_point(db, p, "  ")
        spoken = {}
        for p in known:
            said = said_by(db, p["id"])
            if len(said) == 1:
                spoken.setdefault(said[0]["name"], []).append(str(p["id"]))
        if len({s["name"] for p in known for s in said_by(db, p["id"])}) > 1:
            for name, only in spoken.items():
                print(f"Only in {name}: {', '.join(only)}")
    else:
        print("No points gathered yet (references/gathering.md)")
    kept = db.execute("SELECT m.*, s.name FROM material m JOIN source s ON s.id = m.source WHERE m.source IN (SELECT source FROM used WHERE lesson = ?) ORDER BY m.id", (id,)).fetchall()
    section("Kept material (read it with: material NUMBER -o FILE):", [f"{m['id']}. {material_name(m)}: {len(m['text'].split())} words" for m in kept])
    text = [words(t) for t in (r["title"], r["note"], *(p["text"] for p in known))]
    if r["state"] == "open" and (later := named_open(db, r)):
        section("Its note names lessons that aren't made yet. Do one first if this can't be understood without it (needs); otherwise explain it in a sentence, without a link:", [lesson_name(n) for n in later])
    section("Explained in other lessons, so link to them:", [idea_line(db, i) for i in ideas(db) if i["lesson"] != id and any(has(t, i["key"]) for t in text)])


def change_point(db, id, text, lesson, remove):
    find_point(db, id)
    if remove:
        db.execute("DELETE FROM said WHERE point = ?", (id,))
        db.execute("DELETE FROM point WHERE id = ?", (id,))
        print(f"Removed: point {id}")
        return
    if text:
        db.execute("UPDATE point SET text = ?, key = ? WHERE id = ?", (" ".join(text.split()), key_of(text), id))
    if lesson:
        if find(db, lesson)["state"] == "dropped":
            raise Problem(f"#{lesson} is off the list.")
        db.execute("UPDATE point SET lesson = ?, used = NULL WHERE id = ?", (lesson, id))
        db.execute("INSERT OR IGNORE INTO used SELECT ?, source, part FROM said WHERE point = ?", (lesson, id))
    p = find_point(db, id)
    print(lesson_name(find(db, p["lesson"])))
    show_point(db, p, "  ")


def verified(db, id, proof, text):
    old = find_point(db, id)
    if not proof.strip():
        raise Problem("Say where it was checked, such as the address of the official documentation.")
    if text and key_of(text) != old["key"]:
        db.execute("UPDATE said SET differs = ? WHERE point = ? AND differs = ''", (old["text"], id))  # these sources had it wrong
    db.execute("UPDATE point SET text = ?, key = ?, proof = ?, checked = ? WHERE id = ?",
               (" ".join(text.split()) or old["text"], key_of(text or old["text"]), proof.strip(), today(), id))
    show_point(db, find_point(db, id))


def known(db, links):
    """Which of these links or files were used already."""
    if not is_on(db, "gather"):
        print(f"Switched off by the user: gather. For a link for later: {FEATURES['gather'][1]}.")
    for link in links:
        row = db.execute("SELECT * FROM source WHERE place != '' AND place = ?", (full_place(link),)).fetchone()
        if not row:
            print(f"new: {link}")
            continue
        lessons = db.execute("SELECT t.* FROM used u JOIN todo t ON t.id = u.lesson WHERE u.source = ? AND t.state != 'dropped'", (row["id"],)).fetchall()
        print(f"known: {link}\n     {row['name']}: " + (", ".join(f"{lesson_name(r)} ({r['state']})" for r in lessons) or "no lesson yet"))


# ---------------------------------------------------------------- what the user sees

def show_list(db, subject, everything):
    rows = items(db, subject, ("open", "done", "dropped") if everything else ("open",))
    if not rows:
        print(f"Nothing on the list for {subject}." if subject else "The list is empty.")
    for name in sorted(dict.fromkeys(r["subject"].lower() for r in rows), key=lambda name: name == "unknown"):  # these last
        group = [r for r in rows if r["subject"].lower() == name]
        print(group[0]["subject"] or "Other")
        for r in group:
            print("  " + line(db, r).replace("\n", "\n  "))


def status(db, subject, topic):
    check_names(subject, topic)
    make, why = chosen(db, subject, topic)
    missing = missing_skill()
    if missing and make != {"cards": "tutorial", "tutorial": "cards"}[missing]:
        print(f"The skill for {'tutorials' if missing == 'tutorial' else 'cards'} isn't installed" + (f", but {why} is set to {MAKE[make]}." if make == missing else "."))
    if not missing or make != "both":
        print(f"Make: {MAKE[make]}" + (f" (remembered for {why})" if why else ""))
    if not subject:
        for r in db.execute("SELECT * FROM choice WHERE kind != 'all' ORDER BY name"):
            print(f"  {r['name']}: {MAKE[r['make']]}")
    if (size := lesson_size(db)) != "normal":
        print(f"Lesson size, chosen by the user: {size} ({SIZES[size]}). See \"Lesson size\" in references/session.md")
    show_feedback(db, subject, topic)
    section("Switched off by the user:", [f"{n}: {instead}" for n, (_, instead) in FEATURES.items() if n != "offers" and not is_on(db, n)])
    if is_on(db, "explaining"):
        show_ways(db, subject)
    every = sources(db, subject)
    linked = {u for u, in db.execute("SELECT source FROM used")}
    if going := [r for r in every if r["next"] or r["id"] not in linked]:  # the others are named with their lessons
        print("Sources in use:", *(f"  {source_line(r)}" for r in going[:5]), sep="\n")
        if len(every) > len(going[:5]):
            print(f"  and {len(every) - len(going[:5])} more: see `sources`")
    rows = items(db, subject)
    if topic and (now := [r for r in rows if r["topic"].lower() == topic.lower()]):
        print("On the list for this topic:", *(f"  {line(db, r)}" for r in now), sep="\n")
    if waiting := [r for r in rows if r["draft"]]:
        print("Written but not saved yet:", *(f"  {line(db, r)}" for r in waiting), sep="\n")
    if len(new := new_lessons(db)) >= TIDY_AFTER and is_on(db, "tidy"):
        print(f"Time to tidy: {len(new)} lessons weren't compared with the others yet. Offer it after this lesson (references/tidying.md)")
    if more := [r for r in items(db, subject, ("done",)) if any(not p["used"] for p in points_of(db, r["id"]))]:
        print("New points for finished lessons:", *(f"  {line(db, r)}" for r in more), sep="\n")
    if rows:
        print(f"To do{' for ' + subject if subject else ''}: {len(rows)}. Next: {line(db, now := next_of(db, rows))}")
        for r in sources_of(db, now["id"]):
            if r["place"] and r["id"] not in [g["id"] for g in going[:5]]:
                print(f"     {r['name']} is at: {r['place']}")
        if subject and not topic and not items(db, subject, ("done",)):
            print(f"Nothing of {subject} is finished yet. Asked for {subject} as a whole (\"do the {subject} lesson\"), with only loose notes on the list? "
                  "Then plan the subject from the beginning first: \"Starting one\" in references/session.md.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name, help, *arguments):
        p = commands.add_parser(name, help=help)
        for a in arguments:
            p.add_argument(a, **({"nargs": "?", "default": ""} if a in ("subject", "topic") else {"type": int} if a == "id" else {}))
        return p

    command("status", "what to make, and what is waiting; run it first", "subject", "topic")
    command("make", "remember what to make, for a topic, a subject or everything").add_argument("what", choices=list(MAKE))
    commands.choices["make"].add_argument("subject", nargs="?", default="")
    commands.choices["make"].add_argument("topic", nargs="?", default="")
    p = command("switch", "features the user can switch on and off, and the lesson size; without a name, shows them all")
    p.add_argument("name", nargs="?", default="", choices=["", "size", *FEATURES], metavar="NAME", help="size: how much in one go; " + "; ".join(f"{n}: {w}" for n, (w, _) in FEATURES.items()))
    p.add_argument("value", nargs="?", choices=["on", "off", *SIZES])
    command("todo", "the list", "subject").add_argument("--all", action="store_true", help="also what is done or dropped")
    p = command("add", "put something on the list", "title", "subject", "topic")
    p.add_argument("--note", default="", help="a source, or what the user wants")
    p.add_argument("--make", choices=list(MAKE), help="only for this item; otherwise the remembered choice counts")
    p.add_argument("--first", action="store_true", help="before everything else")
    p.add_argument("--source", default="", help="the book, video or other source it comes from")
    p.add_argument("--at", default="", help="the file or web address of a source that isn't saved yet")
    p.add_argument("--part", default="", help="the place in that source, such as 'ch. 3, p. 61-84'")
    p.add_argument("--draft", help="a finished file that couldn't be saved yet")
    p = commands.add_parser("plan", help="add the lessons of a big subject, in order")
    p.add_argument("subject")
    p.add_argument("file", help="one lesson per line: Title | topic | note   (- reads them from the input)")
    p.add_argument("--source", default="", help="the lessons come from this source; the third part of each line is then the place in it")
    p.add_argument("--at", default="", help="the file or web address of a source that isn't saved yet")
    p.add_argument("--make", choices=list(MAKE), help="only for these lessons, such as cards when there is nothing to explain")
    p.add_argument("--check", action="store_true", help="add nothing; show what there is already about each lesson")
    p.add_argument("--goal", default="", help="what the whole plan is for; shown with each of its lessons, which share one topic")
    p = command("note", "replace the note of something on the list, such as what the lesson must include", "id", "text")
    p.add_argument("--title", default="", help="a new title as well")
    p.add_argument("--also", action="store_true", help="add this to the note instead of replacing it")
    p = command("merge", "combine lessons that are still to do; keeps their notes, sources and ideas", "id")
    p.add_argument("others", nargs="+", type=int, metavar="ID", help="these go into the first one")
    p.add_argument("--title", default="", help="a new title, if the old one doesn't cover it all")
    command("draft", "keep a finished file that couldn't be saved yet", "id", "file")
    command("done", "finished", "id").add_argument("part", nargs="?", choices=["cards", "tutorial"], help="only this part is finished")
    command("drop", "not wanted any more; stays in `todo --all`", "id").add_argument("--into", nargs="+", type=int, default=[], metavar="ID", help="these lessons replace it, and get its sources, points and place in the order")
    command("reopen", "put it back on the list", "id")
    command("first", "do this one next", "id")
    p = command("source", "add a book, video or other source, or save where it goes on", "name", "subject")
    p.add_argument("--at", default="", help="the file or web address")
    p.add_argument("--next", default="", help="where to continue, such as 'ch. 3, p. 84' or '12:40'")
    p.add_argument("--finished", action="store_true")
    command("sources", "the sources, and where each goes on", "subject").add_argument("--all", action="store_true", help="also finished ones")
    p = command("use", "a lesson uses this source; a lesson can have several", "id", "source")
    p.add_argument("part", nargs="?", default="", help="such as 'ch. 3, p. 61-84'")
    p.add_argument("--remove", action="store_true", help="it doesn't use this source after all")
    command("known", "which of these links or files were used already").add_argument("links", nargs="+", metavar="LINK")
    p = command("keep", "save the text and pictures of a source for later", "source")
    p.add_argument("files", nargs="+", metavar="FILE", help="text files and pictures; - reads text from the input")
    p.add_argument("--part", default="", help="such as 'ch. 3, p. 61-84'; the same part again replaces it")
    p = command("material", "what is kept; with a number, its text")
    p.add_argument("which", nargs="?", default="", help="a number, or a source")
    p.add_argument("-o", "--output", help="write the text to this file")
    command("compare", "what is known already about new points; changes nothing").add_argument("file", help="one point per line; - reads them from the input")
    p = command("points", "add what a source says to a lesson; says so if it is known", "id")
    p.add_argument("file", help="one point per line: what it says @@ where in the source   (- reads them from the input)")
    p.add_argument("--source", default="", help="the source that says it")
    p.add_argument("--part", default="", help="the part that was read, for lines without their own place")
    p = command("same", "a source says this point too; without --differs it agrees", "id", "source")
    p.add_argument("part", nargs="?", default="")
    p.add_argument("--differs", default="", metavar="TEXT", help="what it says differently")
    p = command("verified", "a point was checked against a reliable source", "id", "proof")
    p.add_argument("--text", default="", help="the correct version, if the sources had it wrong")
    p = command("point", "change a point", "id")
    p.add_argument("--text", default="")
    p.add_argument("--lesson", type=int, metavar="ID", help="it belongs to this lesson")
    p.add_argument("--remove", action="store_true", help="noted by mistake")
    command("lesson", "everything that is ready for making a lesson", "id")
    command("made", "finished lessons, their sources, and what was checked", "subject")
    command("checked", "a finished lesson was compared with its sources", "id")
    command("recommend", "what to do next, with reasons", "subject")
    command("inspect", "look for mistakes in the list: old numbers, missing order, lessons that are too big; changes nothing", "subject")
    p = command("needs", "this lesson comes after the others", "id")
    p.add_argument("others", nargs="+", type=int, metavar="ID", help="must be done first")
    p.add_argument("--remove", action="store_true", help="they don't have to come first")
    command("where", "which lesson explains an idea; look before you write").add_argument("ideas", nargs="+", metavar="IDEA")
    p = command("explains", "note the ideas that a lesson explains; says so if another lesson has them", "id")
    p.add_argument("ideas", nargs="+", metavar="IDEA")
    p.add_argument("--move", action="store_true", help="from now on this lesson explains them, and the old one only uses them")
    p.add_argument("--remove", action="store_true", help="noted by mistake")
    command("overlaps", "what new lessons share with the others", "subject").add_argument("--all", action="store_true", help="compare all lessons, not only new ones")
    command("tidied", "the overlaps of the new lessons are dealt with", "subject")
    command("feedback", "keep what the user says about cards or pages", "text", "subject", "topic").add_argument("--always", action="store_true", help="a lasting wish, such as shorter answers")
    p = command("clearer", "note which way of explaining made something clear; without a text, shows everything noted")
    p.add_argument("way", nargs="?", default="", metavar="WAY", choices=["", *WAYS], help="; ".join(f"{w}: {m}" for w, m in WAYS.items()))
    p.add_argument("text", nargs="?", default="", help="what was unclear, and what made it clear")
    p.add_argument("subject", nargs="?", default="")
    p.add_argument("topic", nargs="?", default="")
    p.add_argument("--not", dest="failed", action="store_true", help="this way didn't help")
    p.add_argument("--remove", type=int, metavar="NUMBER", help="take back a note")
    p = command("agree", "what the user answered: explain this way from now on, for a subject or everywhere")
    p.add_argument("way", choices=list(WAYS), metavar="WAY")
    p.add_argument("subject", nargs="?", default="")
    p.add_argument("--no", action="store_true", help="they don't want it; it isn't asked again")
    p.add_argument("--forget", action="store_true", help="as if it had never been asked")
    command("handled", "this feedback is dealt with, or no longer wanted", "id")
    a = parser.parse_args()
    db = None
    try:
        db = open_database()
        if a.command == "status":
            status(db, a.subject, a.topic)
        elif a.command == "make":
            check_names(a.subject, a.topic)
            set_choice(db, a.what, a.subject, a.topic)
        elif a.command == "switch":
            switch(db, a.name, a.value)
        elif a.command == "todo":
            show_list(db, a.subject, a.all)
        elif a.command == "add":
            check_names(a.subject, a.topic)
            apps = unlocked(db, look_in_apps, [(a.title.rpartition(": ")[2], a.note)])[0][0]
            source = add_source(db, a.source or a.at, a.subject, a.at) if a.source or a.at else ""
            before = db.execute("SELECT max(id) FROM todo").fetchone()[0] or 0
            lines = check_plan(db, [[a.title, a.topic, a.note]])[0] + apps
            id = add(db, a.title, a.subject, a.topic, a.note, a.make, a.first)
            if id > before:  # it wasn't on the list under the same name
                show_similar(db, id, lines)
            if source:
                use(db, id, source, a.part)
            elif "://" in a.note:
                print(f"  The note has a link. Save it as a source, so that it is known next time: source 'NAME' {a.subject!r} --at 'LINK', then use {id} 'NAME'")
            if a.draft:
                keep_draft(db, id, a.draft)
        elif a.command == "plan":
            plan(db, a.subject, a.file, a.source, a.make, a.at, a.goal, a.check)
        elif a.command == "note":
            change_note(db, a.id, a.text, a.title, a.also)
        elif a.command == "merge":
            merge(db, a.id, a.others, a.title)
        elif a.command == "draft":
            keep_draft(db, a.id, a.file)
        elif a.command == "done":
            finish(db, a.id, a.part)
        elif a.command == "drop":
            drop(db, a.id, a.into)
        elif a.command == "reopen":
            find(db, a.id)
            db.execute("UPDATE todo SET state = 'open', finished = NULL, saved = CASE state WHEN 'done' THEN '' ELSE saved END WHERE id = ?", (a.id,))
            print(f"Back on the list: {line(db, find(db, a.id))}")
        elif a.command == "source":
            set_source(db, a.name, a.subject, a.at, a.next, a.finished)
        elif a.command == "sources":
            rows = sources(db, a.subject, a.all)
            print(*(source_line(r) for r in rows) if rows else ["No sources."], sep="\n")
        elif a.command == "use":
            use(db, a.id, a.source, a.part, a.remove)
        elif a.command == "known":
            known(db, a.links)
        elif a.command == "keep":
            keep(db, a.source, a.files, a.part)
        elif a.command == "material":
            material(db, a.which, a.output)
        elif a.command == "compare":
            compare(db, a.file)
        elif a.command == "points":
            add_points(db, a.id, a.file, a.source, a.part)
        elif a.command == "same":
            add_said(db, find_point(db, a.id)["id"], find_source(db, a.source)["id"], a.part, a.differs)
            db.execute("INSERT OR IGNORE INTO used SELECT p.lesson, d.source, d.part FROM said d JOIN point p ON p.id = d.point WHERE p.id = ?", (a.id,))
            show_point(db, find_point(db, a.id))
        elif a.command == "verified":
            verified(db, a.id, a.proof, a.text)
        elif a.command == "point":
            change_point(db, a.id, a.text, a.lesson, a.remove)
        elif a.command == "lesson":
            show_lesson(db, a.id)
        elif a.command == "made":
            made(db, a.subject)
        elif a.command == "checked":
            if find(db, a.id)["state"] != "done":
                raise Problem(f"#{a.id} isn't finished yet.")
            db.execute("UPDATE todo SET checked = ? WHERE id = ?", (today(), a.id))
            print(f"Checked: {find(db, a.id)['title']}")
        elif a.command == "recommend":
            recommend(db, a.subject)
        elif a.command == "inspect":
            inspect(db, a.subject)
        elif a.command == "needs":
            needs(db, a.id, a.others, a.remove)
        elif a.command == "where":
            where(db, a.ideas)
        elif a.command == "explains":
            explains(db, a.id, a.ideas, a.move, a.remove)
        elif a.command == "overlaps":
            overlaps(db, a.subject, a.all)
        elif a.command == "tidied":
            new = new_lessons(db, a.subject)
            db.executemany("UPDATE todo SET tidied = ? WHERE id = ?", [(today(), r["id"]) for r in new])
            print(f"Tidied: {len(new)} lessons")
        elif a.command == "feedback":
            check_names(a.subject, a.topic)
            if not a.text.strip():
                raise Problem("The feedback is empty.")
            id = db.execute("INSERT INTO feedback (text, subject, topic, always, added) VALUES (?, ?, ?, ?, ?)",
                            (a.text.strip(), a.subject, a.topic, a.always, today())).lastrowid
            print("Kept: " + feedback_line(db.execute("SELECT * FROM feedback WHERE id = ?", (id,)).fetchone()))
        elif a.command == "clearer":
            check_names(a.subject, a.topic)
            if a.remove:
                if not db.execute("DELETE FROM clearer WHERE id = ?", (a.remove,)).rowcount:
                    raise Problem(f"There is no note {a.remove}.")
                print(f"Removed: note {a.remove}")
            elif not a.way:
                if not show_ways(db, "", True):
                    print("Nothing noted yet.")
                for r in db.execute("SELECT * FROM agreed WHERE subject != '' OR answer = 'no' ORDER BY way, subject"):
                    print(f"{'Agreed' if r['answer'] == 'yes' else 'Not wanted'}{' in ' + r['subject'] if r['subject'] else ''}: {r['way']}")
            elif not a.text.strip():
                raise Problem("Say what was unclear and what made it clear.")
            elif not is_on(db, "explaining"):
                print("Not noted: the user switched this off.")
            else:
                id = db.execute("INSERT INTO clearer (way, text, subject, topic, helped, added) VALUES (?, ?, ?, ?, ?, ?)",
                                (a.way, " ".join(a.text.split()), a.subject, a.topic, not a.failed, today())).lastrowid
                print("Noted: " + clearer_line(db.execute("SELECT * FROM clearer WHERE id = ?", (id,)).fetchone()))
                if not answer_for(db, a.way, a.subject) and strong(seen(db, a.way, a.subject)):
                    print(f"That is a pattern now. Ask the user once whether to do it always (references/explaining.md): agree {a.way} {a.subject!r}")
        elif a.command == "agree":
            agree(db, a.way, a.subject, "forget" if a.forget else "no" if a.no else "yes")
        elif a.command == "handled":
            row = db.execute("SELECT * FROM feedback WHERE id = ?", (a.id,)).fetchone()
            if not row:
                raise Problem(f"There is no feedback {a.id}.")
            db.execute("UPDATE feedback SET handled = ? WHERE id = ?", (today(), a.id))
            print(f"Dealt with: {row['text']}")
        else:
            put_first(db, a.id)
        db.execute("COMMIT")
    except sqlite3.Error as e:
        print(f"The study list can't be opened ({e}). It is in {DATA / 'study.db'}", file=sys.stderr)
        return 1
    except (Problem, OSError, UnicodeDecodeError) as e:
        print(e, file=sys.stderr)
        return 1
    finally:
        if db:
            db.close()  # without COMMIT, nothing of a failed command stays
    return 0


if __name__ == "__main__":
    sys.exit(main())
