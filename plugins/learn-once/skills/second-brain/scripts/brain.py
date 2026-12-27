#!/usr/bin/env python3
"""Keep study tutorials in Obsidian or Anytype. Needs only Python 3.

Every change is previewed first and made only with --apply. Nothing is ever deleted.
"""
import argparse, datetime, difflib, getpass, hashlib, itertools, json, os, re, sys, tempfile, urllib.error, urllib.request
from pathlib import Path
from urllib.parse import quote

API = os.environ.get("ANYTYPE_API_URL", "http://127.0.0.1:31009")
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or "~/.config").expanduser() / "second-brain-skill"
DATA = Path(os.environ.get("XDG_DATA_HOME") or "~/.local/share").expanduser() / "second-brain-skill"
TYPE = "second_brain_tutorial"
NEW = "?create_missing_options=true"  # Anytype may add a new Study subject to its list
MINE = "## My notes"
SOURCES = "## Sources"  # only on Anytype pages, where a property doesn't show links one can click
NAME = r"[^\\/:*?\"<>|#^\[\]\n]+"  # what Obsidian allows in file names and links
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")
LINK = re.compile(rf"\[\[({NAME})(?:#[^\]|\\\n]*)?(?:\\?\|([^\]\n]*))?\]\]")  # [[Title#Part|label]]; in tables [[Title\|label]]
FOLD = re.compile(r"> ?\[!(\w+)\]([-+]?) *(.*)")  # > [!tip] Title, or > [!question]- Folded
ICONS = {"tip": "💡", "warning": "⚠️", "example": "🧪", "important": "❗", "question": "❓", "note": "📝"}  # of callouts in Anytype
FILES = re.compile(r"(?i)\.(png|jpe?g|gif|svg|webp|avif|bmp|pdf|mp3|m4a|wav|ogg|mp4|webm|mkv|mov|canvas|base)$")
OVERVIEW = """filters:
  and:%s
    - "!note.subject.isEmpty()"
    - "!note.topic.isEmpty()"
properties:
  file.name:
    displayName: Page
  note.topic:
    displayName: Topic
  note.updated:
    displayName: Updated
views:
  - type: table
    name: By subject
    groupBy:
      property: note.subject
      direction: ASC
    order: [file.name, topic, updated]
    sort:
      - property: topic
        direction: ASC
  - type: table
    name: Last changed
    order: [file.name, subject, updated]
    sort:
      - property: updated
        direction: DESC
"""


class Problem(Exception):
    pass


# ---------------------------------------------------------------- notes

class Note:
    def __init__(self, title="", subject="", topic="", sources=(), body="", id=None, base=None, tags=(), extra="", updated="", aliases=()):
        self.title, self.subject, self.topic, self.sources, self.body = title, subject, topic, list(sources), body
        self.id, self.base, self.tags, self.extra, self.updated = id, base, list(tags), extra, updated
        self.aliases, self.hint = list(aliases), ""


def unquote_yaml(value):
    value = value.strip()
    if len(value) > 1 and value[0] == value[-1] == '"':
        try:
            return json.loads(value)
        except ValueError:
            return value[1:-1]
    if len(value) > 1 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    return value


def quote_yaml(value):
    plain = re.fullmatch(r"[\w(][^\n]*", value) and not re.search(r":(\s|$)|\s#|\s$", value) \
        and not re.fullmatch(r"(?i)true|false|yes|no|on|off|null|[\d.,:_+-]+", value)
    return value if plain else json.dumps(value, ensure_ascii=False)


def parse(text):
    """Split a Markdown file into its properties and body. Unknown properties are kept word for word."""
    text = text.replace("\r\n", "\n")
    note = Note(body=text)
    m = re.match(r"---[ \t]*\n(.*?\n)?---[ \t]*(?:\n|$)", text, re.S)
    if not m:
        return note
    note.body = text[m.end():]
    extra = []
    for block in re.findall(r"^\S.*\n(?:(?:[ \t]+.*|- .*|[ \t]*)\n)*", m[1] or "", re.M):
        key, _, rest = block.partition(":")
        first, _, more = rest.partition("\n")
        if key in ("sources", "tags", "aliases"):
            items = re.findall(r"^\s*- (.*)$", more, re.M)
            if first.strip().startswith("["):
                items = [i for i in first.strip().strip("[]").split(",") if i.strip()]
            elif first.strip():
                items = [first]
            setattr(note, key, [unquote_yaml(i) for i in items])
            if not items and key == "aliases":
                extra.append(block)
        elif key in ("subject", "topic"):  # Obsidian pages say SQL/Postgres, Anki decks SQL::Postgres
            setattr(note, key, unquote_yaml(first).replace("/", "::"))
        elif key in ("title", "id", "base", "updated"):
            setattr(note, key, unquote_yaml(first))
        else:
            extra.append(block)
    note.extra = "".join(extra)
    return note


def render(note, working=False):
    """The Markdown file for a note. A working copy also says which note it is and what it is based on."""
    out = ["---"]
    fields = ["id", "base", "title"] if working else []
    for key in fields + ["subject", "topic"]:
        if getattr(note, key):
            value = getattr(note, key)
            if key in ("subject", "topic") and not working:
                value = value.replace("::", "/")  # Obsidian shows SQL::Postgres as a web link that goes nowhere
            out.append(f"{key}: {quote_yaml(value)}")
    for key in ["aliases", "sources"] + ([] if working else ["tags"]):
        if getattr(note, key):
            out += [f"{key}:"] + [f"  - {quote_yaml(v)}" for v in getattr(note, key)]
    if note.updated and not working:
        out.append(f"updated: {note.updated}")
    if note.extra and not working:
        out.append(note.extra.rstrip("\n"))
    return "\n".join(out) + "\n---\n" + note.body.strip("\n") + "\n"


def outside_code(body, change):
    """Apply `change` to the text of a body, but not to code blocks or `code`."""
    out, fence, buffer = [], None, []

    def flush():
        parts = re.split(r"(`+[^`\n]+?`+)", "\n".join(buffer))
        out.append("".join(p if i % 2 else change(p) for i, p in enumerate(parts)))
        buffer.clear()

    for line in body.split("\n"):
        m = FENCE.match(line)
        if fence is None and m:
            if buffer:
                flush()
            fence = m[1]
            out.append(line)
        elif fence is not None:
            out.append(line)
            if m and m[1].startswith(fence) and not line.strip().strip(fence[0]):
                fence = None
        else:
            buffer.append(line)
    if buffer:
        flush()
    return "\n".join(out)


def sections(body):
    """Split a body before every heading. The first part, which may be empty, has no heading."""
    parts, fence = [[]], None
    for line in body.strip("\n").split("\n"):
        m = FENCE.match(line)
        if m and fence is None:
            fence = m[1]
        elif m and m[1].startswith(fence) and not line.strip().strip(fence[0]):
            fence = None
        elif fence is None and re.match(r"#{1,6} ", line):
            parts.append([])
        parts[-1].append(line.rstrip())
    return ["\n".join(p).strip("\n") for p in parts]


def heading(section):
    first = section.split("\n")[0]
    return first if re.match(r"#{1,6} ", first) else "(beginning)"


def my_notes(body):
    """The part of the page that belongs to the user."""
    found, inside = [], False
    for part in sections(body):
        if re.match(r"#{1,2} ", part):
            inside = heading(part).strip().lower() == MINE.lower()
        if inside:
            found.append(part)
    return "\n\n".join(found)


def links(body):
    found = []
    outside_code(body, lambda t: found.extend(m[1].strip() for m in LINK.finditer(t)) or t)
    return found


def subject_parts(subject):
    parts = subject.split("::")
    if not all(p and p == p.strip() and re.fullmatch(NAME, p) and not p.startswith(".") for p in parts):
        raise Problem("subject must be a name such as Spanish or SQL::Postgres, the same as the Anki deck")
    return parts


def review(note, titles, place):
    """Return (errors, warnings)."""
    errors, warnings, app = [], [], place.name
    if not note.title:
        errors.append("title is missing")
    elif not re.fullmatch(NAME, note.title) or note.title.startswith(".") or note.title != note.title.strip() or len(note.title) > 120:
        errors.append('title can\'t start with a dot, be longer than 120 characters or contain \\ / : * ? " < > | # ^ [ ]')
    try:
        subject_parts(note.subject)
    except Problem as e:
        errors.append(str(e))
    if not re.fullmatch(r"[^\s:/]+(::[^\s:/]+)+", note.topic):
        errors.append("topic must look like postgres::isolation, the same as the Anki tag")
    if not note.body.strip():
        errors.append("the page is empty")
    heads = [heading(s) for s in sections(note.body)]
    if any(h.startswith("# ") for h in heads):
        errors.append("use ## for sections; the title is already the main heading")
    if any(h.startswith("####") for h in heads):
        warnings.append("headings below ### are hard to follow, and Anytype turns them into ###")
    fences = [m[1][0] for m in map(FENCE.match, note.body.split("\n")) if m]
    if len(fences) % 2:
        errors.append("a code block isn't closed")
    if MINE.lower() not in [h.strip().lower() for h in heads]:
        warnings.append(f'no "{MINE}" section for the user\'s own words')
    if "## check yourself" not in [h.strip().lower() for h in heads]:
        warnings.append('no "## Check yourself" section')
    if not note.sources:
        warnings.append("no sources: say on the page and to the user that it wasn't checked against one")
    elif any(s.startswith("http") for s in note.sources):
        warnings.append("sources: keep only the ones you opened for this page or got from the user")
    words = len(re.sub(r"```.*?```", "", note.body, flags=re.S).split())
    if words > 1500:
        warnings.append(f"{words} words is long for one sitting; consider two pages")
    if app == "anytype" and re.search(r"^ {4,}(```|~~~)", reindent(note.body), re.M):
        errors.append("Anytype misreads code blocks deep inside a list; put the code after the list")
    if app == "anytype" and note.aliases:
        warnings.append("other names (aliases) are only kept in Obsidian")
    if app == "anytype":
        try:
            pieces(note.body)
        except Problem as e:
            errors.append(str(e))
        if note.sources and SOURCES.lower() in [h.strip().lower() for h in heads]:
            errors.append(f'the skill makes the "{SOURCES}" section from the sources at the top; remove that section')
        pictures = []
        outside_code(note.body, lambda t: pictures.extend(re.findall(r"!\[[^\]\n]*\]\(", t)) or t)
        if pictures:
            warnings.append("pictures become plain links in Anytype; the user can paste them into the page")
    if app == "obsidian":
        rows = []
        outside_code(note.body, lambda t: rows.extend(line for line in t.split("\n") if line.lstrip().startswith("|")) or t)
        if any(re.search(r"\[\[[^\]\n]*[^\\\]]\|[^\]\n]*\]\]", row) for row in rows):
            errors.append("inside a table, a link with its own text needs a backslash: [[Title\\|text]]")
        lines = note.body.split("\n")
        table = [i for i in range(2, len(lines)) if re.fullmatch(r"\s*\|?(\s*:?-+:?\s*\|)+(\s*:?-+:?\s*)?", lines[i]) and "|" in lines[i - 1]]
        if any(lines[i - 2].strip(" >") for i in table):
            errors.append("a table needs an empty line above it, or Obsidian shows it as plain text")
    heads = [h.lstrip("# ").lower() for h in heads]
    own = []
    outside_code(note.body, lambda t: own.extend(re.findall(r"\[\[#([^\]|\\\n^]+)", t)) or t)
    if lost := sorted({h for h in own if h.strip().lower() not in heads}):
        warnings.append("no section on this page called: " + ", ".join(lost))
    missing = sorted({t for t in links(note.body) if t.lower() not in titles and t.lower() != note.title.lower()})
    if files := [t for t in missing if FILES.search(t)]:
        warnings.append("these files aren't in the vault: " + ", ".join(files) if app == "obsidian" else "Anytype pages can't show these files: " + ", ".join(files))
        missing = [t for t in missing if t not in files]
    if app == "obsidian" and missing:
        others = {a.lower(): n.title for n in place.all() for a in n.aliases}
        for t in [t for t in missing if t.lower() in others]:
            warnings.append(f"Obsidian doesn't link by other names; write [[{others[t.lower()]}|{t}]] instead of [[{t}]]")
            missing.remove(t)
    if missing:
        warnings.append("no page yet for: " + ", ".join(missing)
                        + (" (will be plain text)" if app == "anytype" else " (Obsidian shows these as links to pages not yet written)"))
    return errors, warnings


# ---------------------------------------------------------------- files of the skill itself

def write_private(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
        f.write(text)


def config():
    try:
        return json.loads((CONFIG / "config.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def back_up(note):
    folder = DATA / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    path = folder / f"{stamp} {note.title}.md"
    path.write_text(render(note, working=True), encoding="utf-8")
    return path


# ---------------------------------------------------------------- Obsidian

def known_vaults():
    home = Path.home()
    places = [CONFIG.parent / "obsidian", home / ".config/obsidian", home / "snap/obsidian/current/.config/obsidian",
              home / ".var/app/md.obsidian.Obsidian/config/obsidian", home / "Library/Application Support/obsidian"]
    if os.environ.get("APPDATA"):
        places.append(Path(os.environ["APPDATA"]) / "obsidian")
    found = []
    for place in places:
        try:
            vaults = json.loads((place / "obsidian.json").read_text(encoding="utf-8")).get("vaults", {})
        except (OSError, ValueError):
            continue
        found += [v["path"] for v in vaults.values() if os.path.isdir(v.get("path", "")) and v["path"] not in found]
    return found


class Obsidian:
    name = "obsidian"

    def __init__(self, folder):
        self.root = Path(folder)
        if not self.root.is_dir():
            raise Problem(f"The folder {folder} doesn't exist any more. Choose one with: use obsidian FOLDER")
        self.vault = next((p for p in [self.root, *self.root.parents] if (p / ".obsidian").is_dir()), None)

    def files(self, folder=None, wanted=lambda name: name.endswith(".md")):
        for where, folders, names in os.walk(folder or self.root):
            folders[:] = sorted(f for f in folders if not f.startswith("."))
            yield from (Path(where) / n for n in sorted(names) if wanted(n))

    def path(self, id):
        path = (self.root / id).resolve()
        if self.root.resolve() not in path.parents or path.suffix != ".md" or not path.is_file():
            raise Problem(f"No such note: {id}. Use `list` or `find` to get the id.")
        return path

    def read(self, id):
        path = self.path(id)
        raw = path.read_bytes()
        note = parse(raw.decode("utf-8-sig"))
        note.id, note.title, note.base = id, path.stem, hashlib.sha1(raw).hexdigest()[:12]
        return note

    def all(self):
        for path in self.files():
            try:
                yield self.read(path.relative_to(self.root).as_posix())
            except (UnicodeDecodeError, Problem):
                continue

    def list(self):
        found = [n for n in self.all() if n.subject and n.topic]
        for n in found:
            folder = "::".join(Path(n.id).parent.parts)
            if folder != n.subject:
                n.hint = f"in the folder {folder or '(top)'}, but its subject says {n.subject}"
        return found

    def titles(self):
        found = {p.name.lower(): p for p in self.files(self.vault, FILES.search)}
        return found | {p.stem.lower(): p for p in self.files(self.vault)}

    def find(self, text):
        return [n for n in self.all() if text.lower() in f"{n.title}\n{' '.join(n.aliases)}\n{n.subject}\n{n.topic}\n{n.body}".lower()]

    def write(self, path, note):
        note.updated = datetime.date.today().isoformat()
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".second-brain-", suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as f:
                f.write(render(note))
            os.chmod(temporary, path.stat().st_mode & 0o777 if path.exists() else 0o644)
            os.replace(temporary, path)
        except BaseException:
            os.unlink(temporary)
            raise

    def target(self, note):
        return self.root.joinpath(*subject_parts(note.subject), note.title + ".md")

    def place(self, note):
        return str(self.target(note))

    def create(self, note):
        path = self.target(note)
        if path.exists():
            raise Problem(f"{path} already exists")
        note.tags = [note.topic.replace("::", "/")]
        self.write(path, note)
        return path.relative_to(self.root).as_posix()

    def blocked(self, note, old):
        if not (old.subject and old.topic):
            raise Problem("That note isn't one of the skill's tutorials (it has no subject and topic), so it is left alone.")
        moved = note.subject != old.subject and self.target(note).resolve() != self.path(note.id)  # the subject may follow the folder
        if note.title != old.title or moved:
            raise Problem("Rename or move the note in Obsidian, so that links to it keep working. Then run `show` again.")

    def update(self, note, old):
        gone, new = old.topic.replace("::", "/"), note.topic.replace("::", "/")
        note.tags = [t for t in old.tags if t != gone or t == new]
        note.tags += [] if new in note.tags else [new]
        note.extra = old.extra
        self.write(self.path(note.id), note)

    def overview(self, apply):
        path = self.root / "Tutorials.base"
        if path.exists():
            raise Problem(f"{path} already exists. The user can change it in Obsidian.")
        folder = "" if self.vault in (None, self.root) else self.root.relative_to(self.vault).as_posix()
        text = OVERVIEW % ("\n    - " + json.dumps(f"file.inFolder({json.dumps(folder, ensure_ascii=False)})", ensure_ascii=False) if folder else "")
        print(f"A table of all tutorials by subject, which Obsidian keeps up to date.\nPlace: {path}")
        if apply:
            path.write_text(text, encoding="utf-8")
        print("Saved." if apply else "Preview only. Add --apply to save.")

    def link(self, id):
        path = self.path(id)
        vault = self.vault or self.root
        inside = path.relative_to(vault.resolve()).with_suffix("").as_posix()
        return f"obsidian://open?vault={quote(vault.name, safe='')}&file={quote(inside, safe='')}"


# ---------------------------------------------------------------- Anytype

def request(method, path, body=None, key=None, **headers):
    headers = {"Content-Type": "application/json", "Anytype-Version": "2025-11-08", **{k.replace("_", "-"): v for k, v in headers.items()}}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    data = None if body is None else json.dumps(body).encode()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never send the key through a proxy
    try:
        with opener.open(urllib.request.Request(API + path, data=data, headers=headers, method=method), timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", "replace")
        try:
            reply = json.loads(text)
            message = "; ".join([reply.get("message", "")] + [i.get("message", "") for i in reply.get("issues") or []])
        except (ValueError, AttributeError):
            message = text
        if e.code == 401:
            message = "Anytype doesn't accept the saved key. Run `connect` again."
        elif e.code == 403:
            message += "\nThe key may be read only or limited to other spaces. Run `connect` again and choose the space with read and write access."
        elif e.code in (404, 410) and path.startswith("/v2/") and "not_found" not in text:
            message = "You need to update Anytype to continue. This version is too old for the skill."
        elif e.code == 412:
            message = "The page was changed at the same moment. Run `show` again."
        raise Problem(f"Anytype: {message[:700]}")
    except (urllib.error.URLError, OSError) as e:
        raise Problem(f"You need to open the Anytype app to continue.\n(Tried {API}: {getattr(e, 'reason', e)})")


def saved_key():
    try:
        return (CONFIG / "anytype-key").read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        raise Problem("Not connected to Anytype yet. Run `connect`.")


LISTS = {"bulleted_list_item": "- ", "numbered_list_item": "1. ", "checkbox": "- [ ] "}
FOLDS = {"toggle", "callout"}
PLAIN = {"paragraph", "heading_1", "heading_2", "heading_3", "heading_4", "quote", "code", "divider", "table", *LISTS}


def block_groups(blocks):
    """Group each outer block with the ones nested in it."""
    groups = []
    for b in blocks:
        if b.get("indent", 0) and groups:
            groups[-1].append(b)
        else:
            groups.append([b])
    return groups


def block_text(b, number):
    kind, text = b.get("type"), b.get("text", "")
    text = re.sub(r"\]\((https?|anytype)://[^)\s]*\)", lambda m: m[0].replace("\\&", "&"), text)  # Anytype escapes & in links
    if kind == "code":
        ticks = "`" * max([3] + [len(t) + 1 for t in re.findall(r"`{3,}", text)])
        return f"{ticks}{b.get('language') or ''}\n{text}\n{ticks}"
    if kind == "embed":
        return f"```mermaid\n{text}\n```" if b.get("processor") == "mermaid" else f"$$\n{text}\n$$"
    if kind == "table":
        cell = lambda c: (c if isinstance(c, str) else "" if c is None else c.get("text", "") if isinstance(c, dict) else str(c)).replace("|", "\\|").replace("\n", " ")
        rows = [[cell(c) for c in r.get("cells", [])] for r in b.get("rows", [])]
        width = max([len(b.get("columns", []))] + [len(r) for r in rows])
        rows = [r + [""] * (width - len(r)) for r in rows] or [[""] * width]
        lines = ["| " + " | ".join(r) + " |" for r in rows]
        return "\n".join([lines[0], "|" + "---|" * width] + lines[1:])
    if kind == "divider":
        return "---"
    if kind == "quote":
        return "\n".join(("> " + line).rstrip() for line in text.split("\n"))
    if kind.startswith("heading_"):
        return "#" * int(kind[-1]) + " " + text
    if kind == "numbered_list_item":
        return f"{number}. {text}"
    if kind == "checkbox":
        return f"- [{'x' if b.get('checked') else ' '}] {text}"
    return LISTS.get(kind, "") + text


def fold_text(b, inside):
    """A toggle or callout, with the blocks inside it, as an Obsidian callout."""
    title, _, more = b.get("text", "").partition("\n")
    if b["type"] == "toggle":
        first = f"[!question]- {title}"
    else:
        icon = (b.get("icon") or {}).get("emoji", "").rstrip("\ufe0f")
        kind = next((k for k, v in ICONS.items() if v.rstrip("\ufe0f") == icon), "note")
        first = f"[!{kind}] " + re.sub(r"^\*\*(.+)\*\*$", r"\1", title)
    body = "\n\n".join(t for t in (more, blocks_to_markdown(inside)) if t)
    return "\n".join(("> " + line).rstrip() for line in [first] + (body.split("\n") if body else []))


def blocks_to_markdown(blocks):
    out, numbers, hidden, before, widths = [], {}, None, None, {}
    for i, b in enumerate(blocks):
        level, kind = b.get("indent", 0), b.get("type")
        if hidden is not None and level > hidden:
            continue
        hidden = None
        numbers = {k: v for k, v in numbers.items() if k < level or k == level and kind == "numbered_list_item"}
        numbers[level] = numbers.get(level, 0) + 1 if kind == "numbered_list_item" else 0
        if kind in PLAIN:
            text = block_text(b, numbers[level])
        elif kind in FOLDS and not level:
            inside = list(itertools.takewhile(lambda c: c.get("indent", 0), blocks[i + 1:]))
            text, hidden = fold_text(b, [{**c, "indent": c["indent"] - 1} for c in inside]), level
        elif kind == "equation" or kind == "embed" and b.get("processor") in ("mermaid", "latex", None) and not level:
            text = block_text({**b, "type": "embed"}, 0)
        else:
            text, hidden = f"<!-- anytype:{kind} (only visible in Anytype) -->", level
        margin = " " * sum(widths.get(k, 2) for k in range(level))
        widths[level] = len(f"{numbers[level]}. ") if kind == "numbered_list_item" else 2
        text = "\n".join(margin + line if line else "" for line in text.split("\n"))
        if out and not (kind in LISTS and before and before[0] in LISTS and (before[1] != level or before[0] == kind)):
            out.append("")
        out.append(text)
        before = kind, level
    return "\n".join(out)


def reindent(body):
    """Indent nested list items by exactly the width of the marker above. Anytype misreads other indents."""
    out, stack, fence, shift = [], [], None, 0
    for line in body.split("\n"):
        text = line.lstrip(" ")
        indent, m = len(line) - len(text), re.match(r"\s*(`{3,}|~{3,})", line)
        if fence is not None:
            out.append(" " * max(0, indent + shift) + text if text else "")
            if m and m[1].startswith(fence) and not text.strip().strip(fence[0]):
                fence = None
            continue
        item = re.match(r"(?:[-*+]|\d+[.)]) +", text)
        if text and not indent and not item:
            stack = []
        if text:
            while stack and stack[-1][0] >= indent:
                stack.pop()
        new = stack[-1][1] + stack[-1][2] if stack else 0 if item else indent
        if item:
            stack.append((indent, new, 2 if text[0] in "-*+" else len(re.match(r"\d+", text)[0]) + 2))
        if m:
            fence, shift = m[1], new - indent
        out.append(" " * new + text if text else "")
    return "\n".join(out)


def pieces(body):
    """Split a body into plain Markdown, which Anytype reads itself, and blocks that it only takes ready-made."""
    out, plain, lines, i = [], [], body.split("\n"), 0

    def add(blocks):
        text = "\n".join(plain).strip("\n")
        plain.clear()
        out.extend([text] if text else [])
        out.append(blocks)

    while i < len(lines):
        line, start = lines[i], i
        i += 1
        if m := FENCE.match(line):
            while i < len(lines) and not (lines[i].strip().startswith(m[1]) and not lines[i].strip().strip(m[1][0])):
                i += 1
            i += 1
            if line.strip().strip("`~").strip().lower() == "mermaid":
                add([{"type": "embed", "processor": "mermaid", "text": "\n".join(lines[start + 1:i - 1])}])
            else:
                plain += lines[start:i]
        elif line.strip() == "$$" and "$$" in (rest := [t.strip() for t in lines[i:]]):
            i += rest.index("$$") + 1
            add([{"type": "equation", "text": "\n".join(lines[start + 1:i - 1])}])
        elif m := re.fullmatch(r"\$\$(.+)\$\$", line.strip()):
            add([{"type": "equation", "text": m[1].strip()}])
        elif m := FOLD.match(line):
            while i < len(lines) and lines[i].startswith(">"):
                i += 1
            kind, title = m[1].lower(), m[3].strip()
            if m[2]:
                block = {"type": "toggle", "text": title or kind.capitalize()}
            else:
                block = {"type": "callout", "text": f"**{(title or kind.capitalize()).replace('**', '')}**",
                         "icon": {"format": "emoji", "emoji": ICONS.get(kind, ICONS["note"])}}
            add([block] + simple_blocks("\n".join(re.sub("^> ?", "", t) for t in lines[start + 1:i])))
        else:
            plain.append(line)
    add([])
    return [p for p in out if p]


def simple_blocks(text):
    """Blocks for what stands inside a folded answer or a callout: text, lists and code."""
    found, stack, fence, new = [], [], None, True
    for line in reindent(text).split("\n"):
        words, indent = line.strip(), len(line) - len(line.lstrip(" "))
        m = FENCE.match(line.lstrip(" "))
        if fence is not None:
            if m and m[1].startswith(fence) and not words.strip(fence[0]):
                fence, new = None, True
            else:
                code.append(line[min(indent, margin):])
                found[-1]["text"] = "\n".join(code)
            continue
        if not words:
            new = True
            continue
        while stack and indent < stack[-1]:
            stack.pop()
        item = re.match(r"([-*+]|\d+[.)]) +(?:\[([ xX])\] +)?", words)
        if m:
            fence, margin, code, language = m[1], indent, [], words.strip("`~").strip()
            found.append({"type": "code", "text": "", "relative_indent": len(stack) + 1, **({"language": language} if language else {})})
        elif re.match(r"#{1,6} |>|\||(-{3,}|\*{3,}|_{3,}|\$\$)$", words):
            raise Problem("inside a folded answer or callout, Anytype pages can only have text, lists and code; "
                          f"move this out of it: {words[:60]}")
        elif item:
            kind = "checkbox" if item[2] else "bulleted_list_item" if item[1] in "-*+" else "numbered_list_item"
            found.append({"type": kind, "text": words[item.end():], "relative_indent": len(stack) + 1})
            if item[2]:
                found[-1]["checked"] = item[2] != " "
            stack.append(indent + 1)
            new = False
        elif new or found[-1]["type"] == "code":
            found.append({"type": "paragraph", "text": words, "relative_indent": len(stack) + 1})
            new = False
        else:
            found[-1]["text"] += "\n" + words
    return found


def with_sources(body, sources, ready=""):
    """The body with its sources as a section before the user's own notes."""
    if not sources:
        return body
    links = [f"[{s}]({s.replace('(', '%28').replace(')', '%29')})" if re.fullmatch(r"https?://\S+", s) else s for s in sources]
    parts = sections(body)
    place = next((i for i, p in enumerate(parts) if heading(p).strip().lower() == MINE.lower()), len(parts))
    parts.insert(place, ready or f"{SOURCES}\n\n" + "\n".join(f"- {t}" for t in links))
    return "\n\n".join(p for p in parts if p)


def split_sources(body):
    """Return the body without its list of sources, the sources, and that section as it was."""
    parts = sections(body)
    for i, part in enumerate(parts):
        lines = [t for t in part.split("\n")[1:] if t]
        if heading(part).strip().lower() == SOURCES.lower() and lines and all(t.startswith("- ") for t in lines):
            found = [re.sub(r"^\[(https?://.*)\]\(\S*\)$", r"\1", t[2:]) for t in lines]
            return "\n\n".join(p for p in parts[:i] + parts[i + 1:] if p), [re.sub(r"\\([^A-Za-z0-9\s])", r"\1", t) for t in found], part
    return body, [], ""


def insert(body, **where):
    """The edits that put a body in one place. The last piece goes first, because each lands right after the anchor."""
    return [{"op": "insert_blocks", "markdown" if isinstance(p, str) else "blocks": p, **where} for p in reversed(pieces(body))]


class Anytype:
    name = "anytype"

    def __init__(self, space):
        self.space, self.key, self.base = space, saved_key(), f"/v2/spaces/{space}"

    def call(self, method, path, body=None, **headers):
        return request(method, self.base + path, body, self.key, **headers)

    def has_type(self):
        return any(t["key"] == TYPE for t in self.pages("GET", "/types"))

    def pages(self, method, path, body=None):
        found = []
        while True:
            reply = self.call(method, f"{path}?limit=500&offset={len(found)}", body)
            found += reply["data"]
            if not reply.get("has_more") or not reply["data"]:
                return found

    def rows(self, **query):
        if not self.has_type():
            return []
        fields = ["name", "study_subject", "study_topic", "last_modified_date"]
        out = []
        for row in self.pages("POST", "/search", {"type": TYPE, "fields": fields, **query}):
            p = row.get("properties", {})
            out.append(Note(row.get("name") or p.get("name") or "", (p.get("study_subject") or [""])[0], p.get("study_topic") or "",
                            id=row["id"], updated=(p.get("last_modified_date") or "")[:10]))
        return out

    def list(self):
        return sorted(self.rows(), key=lambda n: (n.subject, n.title))

    def titles(self):
        return {n.title.lower(): n.id for n in self.rows()}

    def find(self, text):
        return self.rows(query=text)

    def load(self, id):
        if not re.fullmatch(r"[A-Za-z0-9._-]+", id):
            raise Problem(f"No such page: {id}. Use `list` or `find` to get the id.")
        page = self.call("GET", f"/objects/{id}")
        if page.get("type") != TYPE:
            raise Problem("That page isn't one of the skill's tutorials, so it is left alone.")
        return page

    def note(self, page):
        p = page["properties"]
        body, sources, _ = split_sources(blocks_to_markdown(page.get("blocks") or []))
        note = Note(p.get("name") or "", (p.get("study_subject") or [""])[0], p.get("study_topic") or "", sources, body, page["id"])
        note.base = hashlib.sha1(json.dumps([note.title, note.subject, note.topic, note.sources, note.body]).encode()).hexdigest()[:12]
        return note

    def read(self, id):
        return self.note(self.load(id))

    def resolve(self, body, titles):
        """Turn [[Title]] into a link to the page, or into plain text when there is no such page."""
        def swap(m):
            name, label = m[1].strip(), (m[2] or m[1]).strip()
            return f"[{label}](anytype://object?objectId={titles[name.lower()]})" if name.lower() in titles else label  # with a space id, Anytype shows no backlink

        def text(t):
            t = re.sub(r"\[\[#([^\]|\\\n]+)(?:\\?\|([^\]\n]*))?\]\]", lambda m: m[2] or f"*{m[1].strip()}*", t)  # no links to a section
            return LINK.sub(swap, t)
        return reindent(outside_code(body, text))

    def place(self, note):
        new = "" if self.has_type() else ' (adds a page type "Tutorial" with the fields Study subject and Study topic)'
        return f"Anytype, subject {note.subject}{new}"

    def properties(self, note):
        return {"study_subject": [note.subject], "study_topic": note.topic}

    def add_type(self):
        self.call("POST", "/types", {
            "api_key": TYPE, "name": "Tutorial", "plural_name": "Tutorials", "layout": "basic", "icon": {"format": "emoji", "emoji": "📖"},
            "property_definitions": [{"name": "Study subject", "format": "select", "section": "featured"},
                                     {"name": "Study topic", "format": "text", "section": "featured"},
                                     {"property": "backlinks", "section": "featured"}]})
        hidden = {k: {"hidden": True} for k in ("created_date", "creator", "last_modified_by", "links")}
        self.call("PATCH", f"/types/{TYPE}", {"ops": [
            {"op": "update_view", "columns": hidden},
            {"op": "insert_view", "name": "By subject", "position": "first", "copy_from": "default", "set": {"type": "kanban", "group_by": "study_subject"},
             "columns": {k: {"hidden": True} for k in ("last_modified_date", "study_subject", "backlinks")}}]})

    def create(self, note):
        if not self.has_type():
            self.add_type()
        ops = insert(with_sources(self.resolve(note.body, self.titles()), note.sources), position="first")
        id = self.call("POST", f"/objects{NEW}", {"type": TYPE, "name": note.title, "properties": self.properties(note)})["id"]
        try:
            self.call("PATCH", f"/objects/{id}", {"ops": ops})
        except Problem as e:
            raise Problem(f"{e}\nAn empty page called \"{note.title}\" was left in Anytype. Ask the user to delete it before trying again.")
        return id

    def blocked(self, note, old):
        self.edits(note, old)

    def edits(self, note, old):
        """Edits for the sections that changed. The rest of the page isn't touched."""
        page = self.load(note.id)
        if self.note(page).base != old.base:
            raise Problem("The page was changed at the same moment. Run `show` again.")
        groups = [[]]
        for group in block_groups(page.get("blocks") or []):
            if group[0]["type"].startswith("heading_"):
                groups.append([])
            groups[-1].append(group)
        before = [blocks_to_markdown([b for g in part for b in g]) for part in groups]
        ready = split_sources("\n\n".join(before))[2] if note.sources == old.sources else ""
        after = sections(with_sources(self.resolve(note.body, self.titles()), note.sources, ready))
        ops = []
        for what, a, b, c, d in difflib.SequenceMatcher(None, before, after, autojunk=False).get_opcodes():
            if what == "equal":
                continue
            text = "\n\n".join(s for s in after[c:d] if s)
            if "<!-- anytype:" in "".join(before[a:b]) + text:
                raise Problem(f"The section \"{heading((before[a:b] or [text])[0])}\" contains something only Anytype can edit, such as an image. "
                              "Leave that section as it is, or let the user edit it in Anytype.")
            if text:
                anchor = next((part[-1][0]["id"] for part in reversed(groups[:a]) if part), None)
                ops += insert(text, **({"after": anchor} if anchor else {"position": "first"}))
            ops += [{"op": "delete_block", "id": g[0]["id"], "recursive": True} for part in groups[a:b] for g in part]
        fields = {k: v for k, v in {"name": note.title, **self.properties(note)}.items()
                  if v != {"name": old.title, **self.properties(old)}[k]}
        if fields:
            ops.append({"op": "set_properties", "set": fields})
        return ops, page.get("etag")

    def update(self, note, old):
        ops, etag = self.edits(note, old)
        if ops:
            self.call("PATCH", f"/objects/{note.id}{NEW}", {"ops": ops}, **({"If_Match": f'"{etag}"'} if etag else {}))

    def link(self, id):
        return f"anytype://object?objectId={id}&spaceId={self.space}"


# ---------------------------------------------------------------- commands

def store():
    chosen = config()
    if chosen.get("app") == "obsidian":
        return Obsidian(chosen["folder"])
    if chosen.get("app") == "anytype":
        return Anytype(chosen["space"])
    raise Problem("No place for the notes has been chosen yet. Run `status` to see the options.")


def spaces():
    return request("GET", "/v2/spaces?limit=500&ids=full", key=saved_key())["data"]


def show_status():
    chosen = config()
    if chosen.get("app") == "obsidian":
        print(f"Notes go to Obsidian: {chosen['folder']}")
    elif chosen.get("app") == "anytype":
        print(f"Notes go to Anytype, space {chosen.get('name') or chosen['space']}")
    else:
        print("No place chosen yet.")
    vaults = known_vaults()
    print("\nObsidian vaults on this computer:" if vaults else "\nObsidian: no vaults found (any folder can be used)")
    for v in vaults:
        print(f"  {v}")
    try:
        for s in spaces():
            print(f"\nAnytype space: {s['name'] or '(no name)'}  {s['id']}", end="")
        print("\nAnytype: connected")
    except Problem as e:
        print(f"\nAnytype: {e}")


def connect(code, paste):
    pending = CONFIG / "pairing"
    if paste:
        if not sys.stdin.isatty():
            raise Problem("The user must run this one in their own terminal, so that the key stays out of the chat.")
        key = getpass.getpass("Anytype key (not shown while pasting): ").strip()
    elif code:
        if not pending.exists():
            raise Problem("There is no connection waiting for a code. Run `connect` first.")
        if not re.fullmatch(r"\d{4}", code):
            raise Problem("The code from Anytype has 4 digits")
        try:
            key = request("POST", "/v1/auth/api_keys", {"challenge_id": pending.read_text(), "code": code})["api_key"]
        except Problem as e:
            raise Problem(f"{e}\nThe user must press Allow first. A code works for 5 minutes and can be typed again if it was wrong.")
    else:
        try:
            reply = request("POST", "/v1/auth/challenges", {"app_name": "Second Brain skill"})
        except Problem as e:
            raise Problem(f"{e}\nIf Anytype is open, it may still show an earlier request: answer that one, or wait 3 minutes. "
                          "After Deny, or many tries, Anytype must be restarted first.")
        write_private(pending, reply["challenge_id"])
        print("Anytype now asks the user for permission. In Anytype they should:\n"
              "1. tick the space (channel) for the tutorials\n"
              "2. change Access from \"Read only\" to \"Read and write\"\n"
              "3. press Allow; after Deny, Anytype must be restarted before it asks again\n"
              "4. tell you the 4-digit code\n"
              "Then run: connect CODE")
        return
    if (request("GET", "/v2/auth/whoami", key=key).get("grant") or {}).get("permission") == "read":
        pending.unlink(missing_ok=True)
        raise Problem('This access is read only, so nothing could be saved. Run `connect` again; in Anytype\'s window, change Access from "Read only" to "Read and write".')
    write_private(CONFIG / "anytype-key", key)
    pending.unlink(missing_ok=True)
    print("Connected to Anytype. Spaces this skill may use:")
    for s in spaces():
        print(f"  {s['name'] or '(no name)'}  {s['id']}")
    print("Next: use anytype SPACE-ID")


def use(app, place):
    if app == "obsidian":
        if not place:
            raise Problem("Say which folder: use obsidian FOLDER")
        folder = Path(place).expanduser().resolve()
        if not folder.is_dir():
            raise Problem(f"The folder {folder} doesn't exist. Create it first, or choose a vault from `status`.")
        chosen = {"app": app, "folder": str(folder)}
        if not Obsidian(folder).vault:
            print("This folder isn't an Obsidian vault yet. In Obsidian: Open folder as vault.")
    else:
        found = spaces()
        match = [s for s in found if place in (s["id"], s["name"])] if place else found
        if len(match) != 1:
            raise Problem("Choose one space: use anytype SPACE-ID\n" + "\n".join(f"  {s['name'] or '(no name)'}  {s['id']}" for s in found))
        chosen = {"app": app, "space": match[0]["id"], "name": match[0]["name"]}
    write_private(CONFIG / "config.json", json.dumps(chosen, indent=1, ensure_ascii=False))
    print(f"Tutorials will go to {chosen.get('folder') or chosen['name'] or 'the space ' + chosen['space']}. Nothing was written there yet.")


def show_rows(notes):
    for n in notes:
        print(f"{n.title}  [{n.subject or 'no subject'}, {n.topic or 'no topic'}{', ' + n.updated if n.updated else ''}]\n    id: {n.id}" + (f"\n    {n.hint}" if n.hint else ""))
    print(f"{len(notes)} found")


def check(path, place):
    note = parse(Path(path).expanduser().read_text(encoding="utf-8-sig"))
    titles = place.titles()
    errors, warnings = review(note, titles, place)
    if not note.id and note.title.lower() in titles:
        errors.append(f'a page called "{note.title}" already exists; get it with `find` and `show`, then change that copy')
    for e in errors:
        print(f"ERROR: {e}")
    for w in warnings:
        print(f"warning: {w}")
    return note, not errors


def save(path, apply, mine):
    place = store()
    note, good = check(path, place)
    if not good:
        raise Problem("Nothing was saved.")
    if not note.id:
        print(f"New page: {note.title}\nPlace: {place.place(note)}")
        if apply:
            note.id = place.create(note)
            print(f"Saved. id: {note.id}\nLink: {place.link(note.id)}")
        else:
            print("Preview only. Add --apply to save.")
        return
    old = place.read(note.id)
    if note.base != old.base:
        raise Problem("The page has changed since you read it. Run `show` again and repeat the change on the new copy.")
    if my_notes(note.body) != my_notes(old.body) and my_notes(old.body) and not mine:
        raise Problem(f'"{MINE}" belongs to the user and must stay as it is. Use --my-notes only if they asked for a change there.')
    place.blocked(note, old)
    before, after = sections(old.body), sections(note.body)
    changes = []
    for what, a, b, c, d in difflib.SequenceMatcher(None, before, after, autojunk=False).get_opcodes():
        if what != "equal":
            gone, new = [heading(s) for s in before[a:b] if s], [heading(s) for s in after[c:d] if s]
            changes += [f"  changed: {h}" for h in new if h in gone] + [f"  new:     {h}" for h in new if h not in gone] \
                + [f"  removed: {h}" for h in gone if h not in new]
    changes += [f"  changed: {k}" for k in ("title", "subject", "topic", "aliases", "sources") if getattr(note, k) != getattr(old, k)]
    if not changes:
        print("No changes.")
        return
    print("\n".join([f"Changes to {old.title}:"] + changes))
    if apply:
        kept = back_up(old)
        place.update(note, old)
        print(f"Saved. The old version is in {kept}")
    else:
        print("Preview only. Add --apply to save.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status", help="where tutorials go, and what is available; run it first")
    p = commands.add_parser("connect", help="connect to Anytype; Anytype asks the user for permission")
    p.add_argument("code", nargs="?", help="the 4-digit code Anytype shows")
    p.add_argument("--paste", action="store_true", help="paste a key made in Anytype's settings instead")
    p = commands.add_parser("use", help="choose where tutorials go")
    p.add_argument("app", choices=["obsidian", "anytype"])
    p.add_argument("place", nargs="?", help="a folder in the vault, or the id or name of an Anytype space")
    p = commands.add_parser("list", help="all tutorials")
    p.add_argument("subject", nargs="?", help="only this subject and its parts")
    commands.add_parser("find", help="search the tutorials").add_argument("text")
    p = commands.add_parser("show", help="a copy of a page, ready to change and save")
    p.add_argument("id")
    p.add_argument("-o", "--output", help="write to this file instead of the screen")
    commands.add_parser("check", help="look for mistakes; saves nothing").add_argument("file")
    p = commands.add_parser("save", help="preview a new or changed tutorial; --apply saves it")
    p.add_argument("file")
    p.add_argument("--apply", action="store_true")
    p.add_argument("--my-notes", action="store_true", help='allow changes to the user\'s own "My notes" section')
    commands.add_parser("overview", help="Obsidian: add a table of all tutorials; --apply saves it").add_argument("--apply", action="store_true")
    commands.add_parser("link", help="a link that opens the page, for Anki cards").add_argument("id")
    a = parser.parse_args()
    try:
        if a.command == "status":
            show_status()
        elif a.command == "connect":
            connect(a.code, a.paste)
        elif a.command == "use":
            use(a.app, a.place)
        elif a.command == "list":
            s = a.subject
            show_rows([n for n in store().list() if not s or n.subject.lower() == s.lower() or n.subject.lower().startswith(s.lower() + "::")])
        elif a.command == "find":
            show_rows(store().find(a.text))
        elif a.command == "show":
            text = render(store().read(a.id), working=True)
            if a.output:
                Path(a.output).expanduser().write_text(text, encoding="utf-8")
                print(f"Wrote {a.output}")
            else:
                print(text, end="")
        elif a.command == "check":
            if check(a.file, store())[1]:
                print("Looks fine. Nothing was saved.")
            else:
                return 1
        elif a.command == "save":
            save(a.file, a.apply, a.my_notes)
        elif a.command == "overview":
            place = store()
            if place.name != "obsidian":
                raise Problem("Anytype needs no overview: Tutorials in its sidebar lists them all, with the view By subject.")
            place.overview(a.apply)
        else:
            print(store().link(a.id))
    except (Problem, OSError, UnicodeDecodeError) as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
