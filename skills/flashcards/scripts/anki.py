#!/usr/bin/env python3
"""Check, add, export and edit flashcards, and change deck options. Standard library only; see SKILL.md."""
import base64
import csv
import difflib
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

URL = os.environ.get("ANKI_CONNECT_URL", "http://127.0.0.1:8765")
# type -> (note type, first input key, second input key, Anki field names)
TYPES = {
    "basic": ("Basic", "front", "back", ("Front", "Back")),
    "reversed": ("Basic (and reversed card)", "front", "back", ("Front", "Back")),
    "typed": ("Basic (type in the answer)", "front", "back", ("Front", "Back")),
    "cloze": ("Cloze", "text", "extra", ("Text", "Back Extra")),
}
CLOZE = re.compile(r"\{\{c\d+::(.*?)\}\}", re.S)
CLOZE_START = re.compile(r"\{\{c\d+::")
LITERAL = re.compile(
    r"```[^\n`]*\n(?P<block>.*?)\n?```|`(?P<code>[^`\n]+)`|(?P<math>\\\(.*?\\\)|\\\[.*?\\\])"
    r"|!\[[^\]\n]*\]\((?P<image>[^)\n]+)\)|\[sound:(?P<sound>[^\]\n]+)\]"
    r"|\[(?P<label>[^\]\n`]+)\]\((?P<link>(?:https?|obsidian|anytype)://[^\s()<>\"]+)\)", re.S
)
MEDIA = {}  # name in Anki -> local path, filled by to_html


class Unreachable(Exception):
    pass


def call(action, timeout=30, **params):
    body = json.dumps({"action": action, "version": 6, "params": params}).encode()
    request = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            reply = json.load(response)
    except (urllib.error.URLError, OSError, ValueError) as e:
        slow = isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError)
        raise Unreachable("Anki isn't answering. Close any open window in it and try again." if slow else
                          "You need to open the Anki app to continue.\n(If it is open, the AnkiConnect add-on, code 2055492159, is missing. "
                          f"Tried {URL}: {e})")
    if reply.get("error"):
        raise RuntimeError(reply["error"])
    return reply["result"]


def media_name(ref, known):
    """Return the name a media file will have in Anki. `known` holds names the note already uses."""
    if ref in known:
        return ref
    path = os.path.expanduser(ref.strip())
    if not os.path.isfile(path):
        raise ValueError(f"no such media file: {ref} (use the path of a local file)")
    with open(path, "rb") as f:
        digest = hashlib.sha1(f.read()).hexdigest()[:8]
    stem, ext = os.path.splitext(os.path.basename(path))
    name = f"{re.sub(r'[^A-Za-z0-9_-]+', '-', stem).strip('-_') or 'file'}-{digest}{ext.lower()}"
    MEDIA[name] = path
    return name


def to_html(text, known=()):
    """Convert light markdown to HTML, keeping code, maths, media, links and cloze markers intact."""
    kept = []

    def keep(m):
        if m["image"] or m["sound"]:
            name = media_name(m["image"] or m["sound"], known)
            kept.append(f'<img src="{html.escape(name)}">' if m["image"] else f"[sound:{name}]")
            return f"\0{len(kept) - 1}\0"
        if m["link"]:
            link = html.escape(m["link"].replace("::", "%3A%3A").replace("}}", "%7D%7D"))
            kept.append(f'<a href="{link}">{html.escape(m["label"], quote=False)}</a>')
            return f"\0{len(kept) - 1}\0"
        raw = next(g for g in (m["block"], m["code"], m["math"]) if g is not None)
        out = html.escape(raw, quote=False)
        if not CLOZE_START.search(raw):
            # Otherwise Anki would read these as cloze syntax when inside a deletion.
            if m["math"]:
                out = re.sub(r"\}(?=\})", "} ", out)
            else:
                out = out.replace("::", "&#58;&#58;").replace("}}", "&#125;&#125;")
        if m["block"] is not None:
            out = f'<pre style="text-align:left"><code>{out}</code></pre>'
        elif m["code"] is not None:
            out = f"<code>{out}</code>"
        kept.append(out)
        return f"\0{len(kept) - 1}\0"

    text = LITERAL.sub(keep, text.replace("\0", "").strip())
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\n?(\0\d+\0)\n?", lambda m: m[1] if kept[int(m[1].strip("\0"))].startswith("<pre") else m[0], text)
    text = text.replace("\n", "<br>")
    return re.sub(r"\0(\d+)\0", lambda m: kept[int(m[1])], text)


def words(text):
    return len(re.sub(r"```.*?```", " ", text, flags=re.S).split())


def deck_error(name):
    if not isinstance(name, str) or not all(part and part == part.strip() for part in name.strip().split("::")):
        return "deck must be a name such as Spanish or SQL::Postgres"
    return None


def review(card, known=()):
    """Return (errors, warnings) for one card."""
    kind = card.get("type", "basic")
    if kind not in TYPES:
        return [f"unknown type {kind!r}; use one of {', '.join(TYPES)}"], []
    _, first, second, _ = TYPES[kind]
    allowed = {"type", "deck", "tags", "extra", first, second}
    errors = [f"unknown key {k!r}" for k in card if k not in allowed]
    for key in (first, second, "extra"):
        if not isinstance(card.get(key, ""), str):
            return errors + [f"{key} must be text"], []
    required = [first] if kind == "cloze" else [first, second]
    errors += [f"{k} is empty" for k in required if not card.get(k, "").strip()]
    if "deck" in card and deck_error(card["deck"]):
        errors.append(deck_error(card["deck"]))
    tags = card.get("tags", [])
    if not isinstance(tags, list) or any(not isinstance(t, str) or not t or re.search(r"\s", t) for t in tags):
        errors.append("tags must be a list of words without spaces")
    if errors:
        return errors, []
    try:
        for key in (first, second, "extra"):
            to_html(card.get(key, ""), known)
    except (ValueError, OSError) as e:
        return [str(e)], []

    warnings = []
    front = card[first]
    if kind == "cloze":
        rendered = to_html(front, known)
        gaps = CLOZE.findall(rendered)
        if not gaps:
            errors.append("no {{c1::...}} deletion found")
        if len(gaps) != len(CLOZE_START.findall(rendered)):
            errors.append("a deletion is nested or not closed")
        for gap in gaps:
            answer, *hint = gap.split("::")
            if len(hint) > 1:
                errors.append("a deletion has too many '::'; put code in backticks inside the deletion")
            elif hint:
                warnings.append(f"hint: {hint[0]!r}")
            if not answer.strip():
                errors.append("a deletion is empty")
            elif words(re.sub(r"<[^>]+>", "", answer)) > 8:
                warnings.append("long deletion; hide only the key words")
        if len(gaps) > 3:
            warnings.append(f"{len(gaps)} deletions; consider separate notes")
        return errors, warnings

    back = card[second]
    if words(back) > 25:
        warnings.append(f"answer is {words(back)} words; split it or move detail to extra")
    if len(re.findall(r"^\s*(?:[-*•]|\d+[.)])\s", back, re.M)) > 2:
        warnings.append("answer is a list; one card per item is easier to remember")
    if front.count("?") > 1 and "`" not in front:
        warnings.append("more than one question")
    if re.match(r"(is|are|was|were|do|does|did|can|could|should|will|has|have)\b", front.strip(), re.I) and " or " not in front:
        warnings.append("looks like a yes/no question, which can be guessed")
    if kind == "typed" and ("\n" in back.strip() or re.search(r"[`*]|\\[(\[]|!\[|\[sound:", back)):
        warnings.append("typed answers are compared as plain text; formatting may never match")
    if kind == "typed" and card.get("extra"):
        errors.append("extra would become part of the typed answer; put it on the front or drop it")
    if kind == "reversed" and card.get("extra"):
        errors.append("extra would show in the reversed question; drop it or use two basic cards")
    return errors, warnings


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        sys.exit(f"Can't read {path}: {e}")
    if not isinstance(data, dict) or deck_error(data.get("deck")):
        sys.exit('The file must be an object with a "deck", such as "Spanish" or "SQL::Postgres".')
    cards = data.get("cards")
    if not isinstance(cards, list) or not cards or not all(isinstance(c, dict) for c in cards):
        sys.exit('"cards" must be a non-empty list of objects.')
    shared = data.get("tags", [])
    if not isinstance(shared, list) or any(not isinstance(t, str) or not t or re.search(r"\s", t) for t in shared):
        sys.exit('"tags" must be a list of words without spaces.')
    return data["deck"].strip(), shared, cards


def build(deck, shared, card, known=()):
    model, first, second, names = TYPES[card.get("type", "basic")]
    values = [to_html(card[first], known), to_html(card.get(second, ""), known)]
    if model == "Basic" and card.get("extra", "").strip():
        values[1] += f'<hr><div style="font-size:0.8em">{to_html(card["extra"], known)}</div>'
    return {
        "deckName": card.get("deck", deck).strip(),
        "modelName": model,
        "fields": dict(zip(names, values)),
        "tags": list(dict.fromkeys(shared + card.get("tags", []))),
    }


def validate(deck, shared, cards):
    """Print problems and return the notes, or None if any card has an error."""
    failed, notes, seen, hints, untagged = False, [], {}, [], []
    for i, card in enumerate(cards, 1):
        errors, warnings = review(card)
        if not errors:
            note = build(deck, shared, card)
            key = (note["modelName"], next(iter(note["fields"].values())))
            if key in seen:
                errors.append(f"same front as card {seen[key]}")
            seen.setdefault(key, i)
            notes.append(note)
            if not any("::" in t and not re.match(r"(level|book)::", t, re.I) for t in note["tags"]):
                untagged.append(str(i))
        for e in errors:
            print(f"card {i}: ERROR {e}")
        for w in warnings:
            if w.startswith("hint: "):
                hints.append(f"card {i} {w[6:]}")
            else:
                print(f"card {i}: warning: {w}")
        failed = failed or bool(errors)
    if hints:
        print(f"Hints on the front: {', '.join(hints)}")
    if untagged:
        print(f"No topic tag such as java::threads on card {', '.join(untagged)}")
    return None if failed else notes


def by_deck(notes):
    counts = {}
    for n in notes:
        counts[n["deckName"]] = counts.get(n["deckName"], 0) + 1
    return ", ".join(f"{deck} ({count})" for deck, count in counts.items()) or "no deck"


def preflight(notes):
    """Ask Anki which notes it would refuse, without adding any. Returns {index: reason}."""
    missing = {n["modelName"] for n in notes} - set(call("modelNames"))
    if missing:
        raise RuntimeError(f"Anki has no note type named {', '.join(sorted(missing))}. Use another card type.")
    decks = call("deckNames")
    for deck in dict.fromkeys(n["deckName"] for n in notes):
        if deck not in decks:
            similar = [d for d in decks if d.lower().split("::")[-1] == deck.lower().split("::")[-1]]
            print(f"Deck {deck!r} doesn't exist yet; add will create it."
                  + (f" Did you mean {' or '.join(map(repr, similar))}?" if similar else ""))
    existing = {t.lower(): t for t in call("getTags")}
    fresh = [t for t in dict.fromkeys(t for n in notes for t in n["tags"]) if t.lower() not in existing]
    for i, tag in enumerate(fresh):
        close = difflib.get_close_matches(tag.lower(), [t for t in existing if not re.match(r"(level|book)::", t)], 1, 0.85)
        fresh[i] = tag + (f" (did you mean {existing[close[0]]}?)" if close and not re.match(r"(level|book)::", tag, re.I) else "")
    if fresh:
        print(f"New tags: {', '.join(fresh)}")
    # A deck that doesn't exist can't be probed, so borrow any existing one.
    probe = [dict(n, deckName=n["deckName"] if n["deckName"] in decks else decks[0]) for n in notes]
    results = call("canAddNotesWithErrorDetail", notes=probe)
    return {i: r.get("error", "refused") for i, r in enumerate(results, 1) if not r["canAdd"]}


def upload_media():
    for name, path in MEDIA.items():
        with open(path, "rb") as f:
            call("storeMediaFile", filename=name, data=base64.b64encode(f.read()).decode())


def fetch(ids):
    """Return {id: note} for existing notes, stopping if any is missing."""
    found = {n["noteId"]: n for n in call("notesInfo", notes=ids) if n}
    missing = [str(i) for i in ids if i not in found]
    if missing:
        sys.exit(f"No note with id {', '.join(missing)}. Nothing was changed.")
    return found


def update(path, apply):
    try:
        with open(path, encoding="utf-8") as f:
            entries = json.load(f)["updates"]
        ids = [e["id"] for e in entries]
    except (OSError, ValueError, KeyError, TypeError) as e:
        sys.exit(f'{path} must be an object with "updates", each with an "id" ({e!r}).')
    if not ids or any(type(i) is not int for i in ids) or len(set(ids)) != len(ids):
        sys.exit("Each update needs its own whole-number id.")

    old, new, failed = fetch(ids), {}, False
    for entry in entries:
        note_id = entry["id"]
        card = {k: v for k, v in entry.items() if k != "id"}
        before = {k: v["value"] for k, v in old[note_id]["fields"].items()}
        text = " ".join(before.values())
        known = {html.unescape(n) for n in re.findall(r"""<img[^>]*?src=["']?([^"'>]+)""", text)}
        known |= set(re.findall(r"\[sound:([^\]]+)\]", text))
        errors, warnings = review(card, known)
        if "tags" in card or "deck" in card:
            errors.append("update doesn't change tags or decks; leave them out (use move for decks)")
        model = TYPES.get(card.get("type", "basic"), [None])[0]
        if model and model != old[note_id]["modelName"]:
            errors.append(f"the note is of type {old[note_id]['modelName']!r}, not {model!r}")
        print(f"note {note_id}")
        for e in errors:
            print(f"  ERROR {e}")
        for w in warnings:
            print(f"  warning: {w}")
        if errors:
            failed = True
            continue
        new[note_id] = build("", [], card, known)["fields"]
        for field, value in new[note_id].items():
            if value != before.get(field):
                print(f"  {field} before: {before.get(field)}\n  {field} after:  {value}")
        lost = [n for n in known if n not in " ".join(html.unescape(v) for v in new[note_id].values())]
        if lost:
            print(f"  warning: drops media {', '.join(sorted(lost))}")
    if failed:
        sys.exit("Fix the errors above. Nothing was changed.")
    if not apply:
        print("Preview only, nothing was changed. Run again with --apply to make these edits.")
        return

    backup = f"{path}.before-{time.strftime('%Y%m%d-%H%M%S')}.json"
    with open(backup, "x", encoding="utf-8") as f:
        json.dump(list(old.values()), f, ensure_ascii=False, indent=1)
    print(f"Old text saved to {backup}")
    upload_media()
    for note_id, fields in new.items():
        call("updateNoteFields", note={"id": note_id, "fields": fields})
        print(f"Updated {note_id}.")


def parse_whole(low, high):
    def parse(text):
        if not text.isdigit() or not low <= int(text) <= high:
            raise ValueError(f"must be a whole number from {low} to {high}")
        return int(text)
    return parse


def parse_retention(text):
    try:
        value = float(text.rstrip("%"))
    except ValueError:
        value = 0
    value = value / 100 if value > 1 else value
    if not 0.7 <= value <= 0.99:
        raise ValueError("must be from 70 to 99 (percent)")
    return round(value, 4)


def parse_steps(text):
    if text == "none":
        return []
    units = {"s": 1 / 60, "m": 1, "h": 60, "d": 1440}
    found = [re.fullmatch(r"(\d+(?:\.\d+)?)([smhd])", part) for part in text.split()]
    if not found or not all(found) or any(float(m[1]) == 0 for m in found):
        raise ValueError('must look like "1m 10m" (s, m, h or d), or none')
    return [float(m[1]) * units[m[2]] for m in found]


def parse_choice(**choices):
    def parse(text):
        if text not in choices:
            raise ValueError(f"must be {' or '.join(choices)}")
        return choices[text]
    return parse


def show_steps(steps):
    def one(minutes):
        for unit, size in (("d", 1440), ("h", 60), ("m", 1)):
            if minutes >= size and minutes % size == 0:
                return f"{minutes / size:g}{unit}"
        return f"{minutes * 60:g}s"
    return " ".join(map(one, steps)) or "none"


# name -> (where it is stored in the preset, parser, formatter)
SETTINGS = {
    "new-per-day": (["new.perDay"], parse_whole(0, 9999), str),
    "reviews-per-day": (["rev.perDay"], parse_whole(0, 9999), str),
    "retention": (["desiredRetention"], parse_retention, lambda v: f"{v * 100:g}%"),
    "learning-steps": (["new.delays"], parse_steps, show_steps),
    "relearning-steps": (["lapse.delays"], parse_steps, show_steps),
    "max-interval": (["rev.maxIvl"], parse_whole(1, 36500), lambda v: f"{v} days"),
    "bury": (["new.bury", "rev.bury", "buryInterdayLearning"], parse_choice(on=True, off=False),
             lambda v: "on" if v else "off"),
    "leech-threshold": (["lapse.leechFails"], parse_whole(1, 99), str),
    "leech-action": (["lapse.leechAction"], parse_choice(suspend=0, tag=1), lambda v: "tag" if v else "suspend"),
}


def dig(config, path):
    """Return (dict, key) for a dotted path, stopping if this Anki doesn't have that option."""
    *groups, key = path.split(".")
    for group in groups:
        config = config.get(group, {})
    if key not in config:
        raise RuntimeError(f"This version of Anki has no option {path}.")
    return config, key


def get_option(config, path):
    group, key = dig(config, path)
    return group[key]


def deck_presets():
    """Return {deck: preset}, leaving out filtered decks, which have none."""
    presets = {d: call("getDeckConfig", deck=d) for d in call("deckNames")}
    return {d: c for d, c in presets.items() if c and not c.get("dyn")}


def preset_of(deck, presets):
    if deck not in presets:
        sys.exit(f"No deck {deck!r} with options. Decks: {', '.join(presets)}")
    return presets[deck]


def call_v1(method, **params):
    """Use the add-on's newer interface, for the few things the older one lacks."""
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    request = urllib.request.Request(URL.rstrip("/") + "/api/v1", body, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            reply = json.load(response)
    except (OSError, ValueError) as e:
        raise RuntimeError(f"AnkiConnect didn't accept {method} ({e}). Updating the add-on may help.")
    if not isinstance(reply, dict) or reply.get("error") or not isinstance(reply.get("result"), dict):
        error = reply.get("error") if isinstance(reply, dict) else reply
        detail = error.get("message") if isinstance(error, dict) else error
        raise RuntimeError(f"AnkiConnect didn't accept {method} ({detail}). Updating the add-on may help.")
    return reply["result"]


def uses_fsrs():
    """True, False, or None when the add-on is too old to say."""
    try:
        return call_v1("collection.get")["scheduler"] == "fsrs"
    except (RuntimeError, KeyError):
        return None


def show_settings(deck, presets):
    config = preset_of(deck, presets)
    others = [d for d, c in presets.items() if c["id"] == config["id"] and d != deck]
    print(f"Deck {deck!r} uses preset {config['name']!r}" + (f", shared with: {', '.join(others)}" if others else ""))
    for name, (paths, _, form) in SETTINGS.items():
        values = [get_option(config, p) for p in paths]
        print(f"  {name}: {form(values[0]) if all(v == values[0] for v in values) else 'partly on'}")
    print("  FSRS:", {True: "on", False: "off (turn it on in Anki: deck options > FSRS)", None: "unknown"}[uses_fsrs()])


def option_warnings(config, changed):
    get = lambda name: get_option(config, SETTINGS[name][0][0])
    new, reviews, retention = get("new-per-day"), get("reviews-per-day"), get("retention")
    fsrs = uses_fsrs() if changed & {"retention", "learning-steps", "relearning-steps"} else None
    out = []
    if "new-per-day" in changed and new > 20:
        out.append(f"{new} new cards a day leads to roughly {new * 10} reviews a day")
    if changed & {"new-per-day", "reviews-per-day"} and reviews < new * 10:
        out.append(f"a limit of {reviews} reviews may hide due cards; allow about {new * 10} or more")
    if "retention" in changed:
        if retention >= 0.97:
            out.append("the Anki manual advises staying below 97%; the workload rises very steeply")
        elif retention > 0.92:
            out.append("above 90% the workload rises quickly")
        elif retention < 0.8:
            out.append("below 80% many cards will be forgotten")
        if fsrs is False:
            out.append("retention does nothing until FSRS is turned on in Anki")
    for name in ("learning-steps", "relearning-steps"):
        if name in changed and fsrs is not False and any(step >= 1440 for step in get(name)):
            out.append(f"{name}: steps of a day or more are not recommended with FSRS")
    if "max-interval" in changed and get("max-interval") < 180:
        out.append("a short maximum interval adds many needless reviews")
    if "leech-threshold" in changed and get("leech-threshold") < 4:
        out.append("a very low leech threshold marks normal cards as leeches")
    return out


def change_options(deck, values, apply):
    """Change options, given as {stored path: value}, in the preset a deck uses."""
    presets = deck_presets()
    config = preset_of(deck, presets)
    before = {p: get_option(config, p) for p in values}
    changed = set()
    print(f"Preset {config['name']!r}, used by: {', '.join(d for d, c in presets.items() if c['id'] == config['id'])}")
    for name, (paths, _, form) in SETTINGS.items():
        touched = [p for p in paths if p in values and values[p] != before[p]]
        if touched:
            changed.add(name)
            print(f"  {name}: {form(before[touched[0]])} -> {form(values[touched[0]])}")
        elif any(p in values for p in paths):
            print(f"  {name}: already {form(before[paths[0]])}")
    if not changed:
        print("Nothing to change.")
        return
    for path, value in values.items():
        group, key = dig(config, path)
        group[key] = value
    for warning in option_warnings(config, changed):
        print(f"  warning: {warning}")
    if not apply:
        print("Preview only, nothing was changed. Run again with --apply to make this change.")
        return

    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    folder = os.path.join(base, "flashcards-skill", "settings")
    os.makedirs(folder, exist_ok=True)
    backup = os.path.join(folder, f"{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() % 10**9:09d}.json")
    with open(backup, "x", encoding="utf-8") as f:
        json.dump({"deck": deck, "presetId": config["id"], "values": before}, f, ensure_ascii=False, indent=1)
    if call("saveDeckConfig", config=config) is False:
        raise RuntimeError("Anki refused the change. Nothing was changed.")
    now = call("getDeckConfig", deck=deck)
    wrong = [p for p, v in values.items() if get_option(now, p) != v and not (
        isinstance(v, float) and abs(get_option(now, p) - v) < 1e-4)]
    if wrong:
        raise RuntimeError(f"Anki didn't keep the new value for {', '.join(wrong)}. Check the deck options in Anki.")
    print(f"Changed. To go back: undo {backup}")


def set_options(deck, pairs, apply):
    values = {}
    for pair in pairs:
        name, _, text = pair.partition("=")
        if name not in SETTINGS:
            sys.exit(f"Unknown setting {name!r}. Use: {', '.join(SETTINGS)}")
        paths, parse, _ = SETTINGS[name]
        if paths[0] in values:
            sys.exit(f"{name} is given twice.")
        try:
            values.update(dict.fromkeys(paths, parse(text.strip())))
        except ValueError as e:
            sys.exit(f"{name} {e}.")
    change_options(deck, values, apply)


def undo_options(path, apply):
    known = {p for paths, _, _ in SETTINGS.values() for p in paths}
    try:
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        deck, preset_id, values = saved["deck"], saved["presetId"], saved["values"]
        valid = bool(values) and set(values) <= known
    except (OSError, ValueError, KeyError, TypeError):
        valid = False
    if not valid:
        sys.exit(f"{path} isn't a saved settings file.")
    if preset_of(deck, deck_presets())["id"] != preset_id:
        sys.exit(f"Deck {deck!r} uses another preset now. Nothing was changed.")
    change_options(deck, values, apply)


def use_preset(deck, name, apply):
    presets = deck_presets()
    current = preset_of(deck, presets)
    if current["name"] == name:
        print(f"Deck {deck!r} already uses preset {name!r}.")
        return
    target = next((c["id"] for c in presets.values() if c["name"] == name), None)
    print(f"Deck {deck!r}: preset {current['name']!r} -> {name!r}"
          + ("" if target else f" (new, a copy of {current['name']!r})"))
    if not apply:
        print("Preview only, nothing was changed. Run again with --apply to make this change.")
        return
    if target is None:
        target = call("cloneDeckConfigId", name=name, cloneFrom=current["id"])
        if not target:
            raise RuntimeError(f"Couldn't create preset {name!r}. An unused one may have that name; try another.")
    if call("setDeckConfigId", decks=[deck], configId=target) is False:
        raise RuntimeError("Anki refused to change the preset of the deck.")
    print("Changed.")


def move(deck, ids, apply):
    if deck_error(deck):
        sys.exit(f"{deck_error(deck)}.")
    cards = [c for note in fetch(ids).values() for c in note["cards"]]
    for old, members in call("getDecks", cards=cards).items():
        print(f"{len(members)} cards: {old!r} -> {deck!r}")
    if deck not in call("deckNames"):
        print(f"Deck {deck!r} doesn't exist yet; it will be created.")
    if not apply:
        print("Preview only, nothing was changed. Run again with --apply to move them.")
        return
    call("changeDeck", cards=cards, deck=deck)
    print("Moved.")


def level_of(tags):
    return min((t.lower().partition("::")[2] for t in tags if t.lower().startswith("level::")), default="")


def deck_cards(deck, extra=""):
    """Return (cards, {note id: tags}) for a deck and its subdecks."""
    if deck not in call("deckNames"):
        sys.exit(f"No deck {deck!r}. Use decks to see the names.")
    name = re.sub(r'([\\\\"*_])', r"\\\1", deck)
    ids = call("findCards", query=f'"deck:{name}" -deck:filtered {extra}'.strip())
    if not ids:
        return [], {}
    try:
        cards = call("cardsInfo", timeout=120, cards=ids, fields=["note", "type", "due", "interval", "lapses", "deckName"])
    except RuntimeError:  # older add-ons can't limit the fields
        cards = call("cardsInfo", timeout=120, cards=ids)
    cards = [dict(c, cardId=i) for i, c in zip(ids, cards) if c]
    notes = call("notesInfo", timeout=120, notes=list(dict.fromkeys(c["note"] for c in cards)))
    return cards, {n["noteId"]: n["tags"] for n in notes if n}


def overview(deck):
    cards, tags = deck_cards(deck)
    if not cards:
        print(f"Deck {deck!r} is empty.")
        return
    levels = sorted({level_of(t) for t in tags.values()} - {""})
    states = ["new", "learning", "young", "known", "struggling"]
    rows = {}
    for card in cards:
        note_tags = tags.get(card["note"], [])
        state = {0: "new", 1: "learning", 3: "learning"}.get(card["type"], "known" if card["interval"] >= 21 else "young")
        topics = [t for t in note_tags if not re.match(r"(level|book)::|(leech|marked)$", t, re.I)] or ["(no topic)"]
        for topic in ["ALL", *topics]:
            row = rows.setdefault(topic, dict.fromkeys(["cards", *levels, *states], 0))
            row["cards"] += 1
            row[state] += 1
            row["struggling"] += card["lapses"] >= 3
            if level_of(note_tags):
                row[level_of(note_tags)] += 1
    columns = ["cards", *levels, *states]
    width = max(map(len, rows))
    print(" " * width, *columns, sep="  ")
    for topic in sorted(rows, key=lambda t: (t != "ALL", t == "(no topic)", t.lower())):
        print(topic.ljust(width), *(str(rows[topic][c]).rjust(len(c)) for c in columns), sep="  ")
    print("A card with several tags is counted in each. Known: interval of 21 days or more."
          " Struggling: forgotten 3 times or more, whatever its state.")


def order(deck, apply):
    cards, tags = deck_cards(deck, "is:new -is:suspended -is:buried")
    groups, changes = {}, []
    for card in cards:
        groups.setdefault(card["deckName"], []).append(card)
    for name, members in sorted(groups.items()):
        members.sort(key=lambda c: (c["due"], c["cardId"]))
        wanted = sorted(members, key=lambda c: level_of(tags.get(c["note"], [])))
        counts = {}
        for card in wanted:
            level = level_of(tags.get(card["note"], [])) or "no level"
            counts[level] = counts.get(level, 0) + 1
        same = [c["note"] for c in wanted] == [c["note"] for c in members]
        print(f"{name}: " + ", then ".join(f"{level} ({n})" for level, n in counts.items()) + (" - already in order" if same else ""))
        if not same:
            changes.append((members[0]["due"], wanted))
        if call("getDeckConfig", deck=name).get("newGatherPriority", 0) not in (0, 1):
            print("  warning: this deck takes new cards at random or newest first (deck options > Display Order), so the order has little effect")
    if not changes:
        print("Nothing to change.")
        return
    if not apply:
        print("Preview only, nothing was changed. Run again with --apply to put new cards in this order.")
        return
    for start, wanted in changes:
        call_v1("scheduling.repositionNewCards", cardIds=[str(c["cardId"]) for c in wanted], startingFrom=max(0, start))
    print("New cards are now in this order. Cards already studied were not touched.")


def change_tag(command, tag, ids):
    if not tag or re.search(r"\s", tag) or not all(tag.split("::")):
        sys.exit("A tag is one word without spaces, such as java::threads.")
    fetch(ids)
    call("addTags" if command == "tag" else "removeTags", notes=ids, tags=tag)
    print(f"{'Added' if command == 'tag' else 'Removed'} {tag} on {len(ids)} notes.")


def suspend(ids):
    cards = [c for note in fetch(ids).values() for c in note["cards"]]
    call("suspend", cards=cards)
    print(f"Suspended {len(cards)} cards. To bring them back: unsuspend {' '.join(map(str, ids))}")


def unsuspend(ids):
    cards = [c for note in fetch(ids).values() for c in note["cards"]]
    waiting = [c for c, suspended in zip(cards, call("areSuspended", cards=cards)) if suspended]
    if waiting:
        call("unsuspend", cards=waiting)
    call("removeTags", notes=ids, tags="leech")
    print(f"Unsuspended {len(waiting)} of {len(cards)} cards and removed the leech tag.")


def sync():
    try:
        call("sync", timeout=300)
    except RuntimeError as e:
        if "auth" in str(e):
            sys.exit("Anki isn't logged in to AnkiWeb. Press Sync in Anki once and log in.")
        raise
    print("Sync finished. If Anki shows a question about uploading or downloading, answer it there.")


HELP = """usage: anki.py COMMAND ...
Works with the open Anki app through the AnkiConnect add-on. Needs only Python 3.

Look (changes nothing):
  decks                       decks and tags in use
  find QUERY                  any Anki search; note ids, at most 100
  show ID...                  all fields, deck and tags of notes
  check FILE                  look for mistakes in a card file; without Anki it can't see duplicates
  overview DECK               cards per topic and level, and how they are going
  settings DECK               the study settings of a deck

New cards:
  add FILE                    add the cards; creates decks that are missing
  export FILE OUT             text file for File > Import; works without Anki

Change (a preview, until you add --apply):
  update FILE                 reword notes; keeps the old text in a file
  move DECK ID...             move notes to a deck
  order DECK                  put new cards in order, basic before advanced
  set DECK NAME=VALUE...      change study settings
  undo FILE                   take back a change made with `set`
  preset DECK NAME            give a deck its own group of settings

Change at once:
  tag TAG ID...   untag TAG ID...   suspend ID...   unsuspend ID...
  sync                        with AnkiWeb; changes the user's other devices

Examples:
  anki.py find 'deck:Java tag:java::threads'
  anki.py set 'Spanish' new-per-day=10 bury=on --apply"""


def main(args):
    if args and args[0] in ("-h", "--help", "help"):
        return print(HELP)
    counts = {"decks": [1], "find": [2], "check": [2], "add": [2], "export": [3], "update": [2],
              "settings": [2], "overview": [2], "order": [2], "undo": [2], "preset": [3], "sync": [1]}
    apply = args[-1:] == ["--apply"]
    if apply:
        args = args[:-1]
    many = {"show": 2, "suspend": 2, "unsuspend": 2, "set": 3, "move": 3, "tag": 3, "untag": 3}
    if (not args or len(args) not in counts.get(args[0], range(many.get(args[0], 1000), 1000))
            or apply and args[0] not in ("update", "set", "undo", "preset", "move", "order")
            or args[0] in ("show", "suspend", "unsuspend") and not all(a.isdigit() for a in args[1:])
            or args[0] in ("move", "tag", "untag") and not all(a.isdigit() for a in args[2:])):
        sys.exit(f"wrong use of `{args[0]}`; see: anki.py --help" if args and args[0] in {**counts, **many} else HELP)
    command = args[0]

    if command == "settings":
        return show_settings(args[1], deck_presets())
    if command == "set":
        return set_options(args[1], args[2:], apply)
    if command == "undo":
        return undo_options(args[1], apply)
    if command == "preset":
        return use_preset(args[1], args[2], apply)
    if command == "overview":
        return overview(args[1])
    if command == "order":
        return order(args[1], apply)
    if command in ("tag", "untag"):
        return change_tag(command, args[1], [int(a) for a in args[2:]])
    if command == "move":
        return move(args[1], [int(a) for a in args[2:]], apply)
    if command == "suspend":
        return suspend([int(a) for a in args[1:]])
    if command == "unsuspend":
        return unsuspend([int(a) for a in args[1:]])
    if command == "sync":
        return sync()
    if command == "show":
        for note_id, note in fetch([int(a) for a in args[1:]]).items():
            decks = ", ".join(call("getDecks", cards=note["cards"]))
            print(f"note {note_id} | {note['modelName']} | deck: {decks} | tags: {' '.join(note['tags']) or 'none'}")
            for name, field in note["fields"].items():
                print(f"  {name}: {field['value']}")
        return
    if command == "update":
        return update(args[1], apply)

    if command == "decks":
        print("Decks:", ", ".join(call("deckNames")))
        print("Tags:", ", ".join(call("getTags")) or "none")
        return
    if command == "find":
        ids = call("findNotes", query=args[1])
        print(f"{len(ids)} notes" + (", first 100 shown" if len(ids) > 100 else ""))
        for note in call("notesInfo", notes=ids[:100]) if ids else []:
            pictures = [re.sub(r"""<img[^>]*?src=["']?([^"'>]+)[^>]*>""", r" [picture: \1] ", f["value"]) for f in note["fields"].values()]
            fields = [html.unescape(re.sub(r"<[^>]+>", " ", f)) for f in pictures]
            print(f"- [{note['noteId']}] {' | '.join(' '.join(f.split())[:150] for f in fields if f.strip())}")
        return

    deck, shared, cards = load(args[1])
    notes = validate(deck, shared, cards)
    if notes is None:
        sys.exit("Fix the errors above. Nothing was added.")

    if command == "export":
        if MEDIA:
            sys.exit("Images and audio can't go into an export file. Open Anki and use add instead.")
        with open(args[2], "w", encoding="utf-8", newline="") as f:
            f.write("#separator:tab\n#html:true\n#notetype column:1\n#deck column:2\n#tags column:3\n")
            rows = csv.writer(f, delimiter="\t", lineterminator="\n")
            for n in notes:
                rows.writerow([n["modelName"], n["deckName"], " ".join(n["tags"]), *n["fields"].values()])
        print(f"Wrote {len(notes)} notes to {args[2]}. In Anki: File > Import.")
        return

    try:
        refused = preflight(notes)
    except Unreachable:
        if command != "check":
            raise
        print(f"No mistakes in {len(notes)} notes: {by_deck(notes)}. Nothing was added.\n"
              "Anki can't be reached, so they weren't compared with what is in it: duplicates, and names of decks and tags.")
        return
    accepted = [n for i, n in enumerate(notes, 1) if i not in refused]
    for i, reason in refused.items():
        print(f"card {i}: Anki would refuse it: {reason}")
    if command == "check":
        print(f"{len(accepted)} of {len(notes)} notes can be added: {by_deck(accepted)}. Nothing was added.")
        sys.exit(1 if refused else 0)

    added, failed = [], len(refused)
    for name in dict.fromkeys(n["deckName"] for n in accepted):
        call("createDeck", deck=name)
    if accepted:
        upload_media()
    for i, note in enumerate(notes, 1):
        if i in refused:
            continue
        try:
            call("addNote", note=note)
            added.append(note)
        except RuntimeError as e:
            failed += 1
            print(f"card {i}: not added: {e}")
        except Unreachable:
            print(f"Lost the connection at card {i}; {len(added)} notes were added before it.")
            raise
    print(f"Added {len(added)} of {len(notes)} notes: {by_deck(added)}.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (Unreachable, RuntimeError) as e:
        sys.exit(str(e))
