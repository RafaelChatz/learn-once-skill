#!/usr/bin/env python3
"""Try the skills on real requests, in fresh sessions with throwaway data.

    try.py                      list the cases
    try.py NAME... [--model haiku] [-j 3]
    try.py all

Every case is a real Claude session and uses up the user's limit, so run a few at a time.
Anki is unreachable on purpose, and tutorials go to an empty Obsidian folder. Only the skills' own
scripts and files in the throwaway folder are allowed; anything else is shown as REFUSED.
"""
import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

CASES = json.loads((Path(__file__).parent / "cases.json").read_text())
FILES = Path(__file__).parent / "files"
PLUGINS = Path(__file__).resolve().parents[2] / "plugins"
SKILLS, LINKS = PLUGINS / "learn-once/skills", PLUGINS / "learn-once-links/skills"
INSTALLED = Path.home() / ".claude/skills"  # links to both on the computer where the skills are developed


ADDON = (INSTALLED / "study-links").exists()  # a link in INSTALLED, or removed to try the skills without the add-on


def run(name, model):
    case = CASES[name]
    if case.get("addon", ADDON) != ADDON:
        return name, None, f"skipped: only {'with' if case['addon'] else 'without'} the add-on study-links in {INSTALLED}"
    base = Path(tempfile.mkdtemp(prefix=f"trial-{name}-"))
    work, vault, config = base / "work", base / "vault/Study", base / "conf/second-brain-skill"
    for folder in (work, vault, config, base / "data"):
        folder.mkdir(parents=True)
    (config / "config.json").write_text(json.dumps({"app": "obsidian", "folder": str(vault)}))
    env = {**os.environ, "XDG_CONFIG_HOME": str(base / "conf"), "XDG_DATA_HOME": str(base / "data"),
           "ANKI_CONNECT_URL": "http://127.0.0.1:9", "TMPDIR": str(work), "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
    fill = lambda text: text.replace("{work}", str(work))
    for f in case.get("files", []):
        shutil.copy(FILES / f, work)
    for f, text in case.get("write", {}).items():
        (base / f).write_text(text)
    if "page" in case:
        subprocess.run(["python3", str(SKILLS / "second-brain/scripts/brain.py"), "save", str(FILES / case["page"]), "--apply"], env=env, check=True, capture_output=True)
    for args in case.get("setup", []):
        subprocess.run(["python3", str(SKILLS / "flashcards/scripts/study.py"), *map(fill, args)], env=env, check=True, capture_output=True)
    scripts = [folder / s / "scripts" / f"{n}.py" for folder in (SKILLS, INSTALLED) for s, n in (("flashcards", "anki"), ("flashcards", "study"), ("second-brain", "brain"), ("second-brain", "study"), ("flashcards", "media"), ("second-brain", "media"), ("flashcards", "language"), ("second-brain", "language"))]
    if case.get("links"):  # these really ask the sites
        scripts += [folder / "study-links/scripts" / f"{n}.py" for folder in (LINKS, INSTALLED) for n in ("youtube", "instagram")]
    allowed = [f"Read(/{SKILLS}/**)", f"Read(/{LINKS}/**)", f"Read(/{INSTALLED}/**)", f"Read(/{base}/**)", f"Write(/{work}/**)", f"Edit(/{work}/**)", *(f'Bash(python3 "{f}" *)' for f in scripts), *(f"Bash(python3 {f} *)" for f in scripts), "Bash(pdftotext *)", "Bash(pdfinfo *)"]
    command = ["claude", "-p", fill(case["prompt"]), "--permission-mode", "manual", "--tools", ",".join(["Skill,Read,Write,Edit,Bash", *filter(None, [case.get("tools")])]),
               "--allowedTools", *allowed, *filter(None, [case.get("tools")]), "--no-session-persistence", "--max-budget-usd", "1.5",
               "--output-format", "stream-json", "--verbose"]
    if model:
        command += ["--model", model]
    if case.get("trigger"):
        command += ["--max-turns", "2"]
    try:
        out = subprocess.run(command, cwd=work, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=420).stdout
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else e.stdout or ""
    (base / "log.jsonl").write_text(out)
    return name, base, out


def report(name, base, out):
    if not base:
        return print(f"\n##### {name}: {out}")
    case, steps, skills, answer, end = CASES[name], [], [], "", {}
    for line in out.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") == "assistant":
            for c in d["message"]["content"]:
                if c["type"] == "tool_use":
                    x = c["input"]
                    steps.append(f"{c['name']} " + str(x.get("skill") or x.get("file_path") or x.get("command", ""))
                                 .replace(str(SKILLS) + "/", "").replace(str(LINKS) + "/", "").replace(str(INSTALLED) + "/", "").replace(str(base), "~").replace("\n", "; ")[:600])
                    if c["name"] == "Skill":
                        skills.append(x.get("skill"))
                elif c["type"] == "text":
                    answer = c["text"]
        elif d.get("type") == "result":
            end = d
    choices, todo, sources, points, kept, clearer = {}, 0, [], [], 0, []
    db = base / "data/study-skills/study.db"
    if db.exists():
        c = sqlite3.connect(db)
        choices = set(c.execute("select name, make from choice"))
        todo = c.execute("select count(*) from todo").fetchone()[0]
        sources = c.execute("select name, place, next from source").fetchall()
        points = c.execute("""select p.lesson, p.text, p.proof, group_concat(s.name || iif(d.differs = '', '', ' says: ' || d.differs), ' + ') from point p
            left join said d on d.point = p.id left join source s on s.id = d.source group by p.id""").fetchall()
        kept = c.execute("select count(*) from material").fetchone()[0]
        clearer = c.execute("select way, helped, text, subject, topic from clearer").fetchall()
    low, bad = answer.lower(), []
    bad += [f"{s} wasn't loaded" for s in case.get("skills", []) if s not in skills]
    bad += [f"{s} was loaded" for s in case.get("not_skills", []) if s in skills]
    bad += [f"answer lacks '{t}'" for t in case.get("answer_has", []) if t not in low]
    bad += [f"answer has '{t}'" for t in case.get("answer_not", []) if t in low]
    bad += [f"{g} wasn't read" for g in case.get("reads", []) if not any(g in s for s in steps)]
    if "source_at" in case and not any(case["source_at"] in s[1] and s[2] for s in sources):
        bad.append("the place to continue wasn't saved")
    if "source_at_any" in case and not any(case["source_at_any"] in s[1] for s in sources):
        bad.append("the link wasn't saved")
    if "source_moved_from" in case and any(s[2] == case["source_moved_from"] for s in sources):
        bad.append("the place to continue wasn't moved")
    if "cards_have" in case and not any(case["cards_have"] in f.read_text() for f in (base / "work").rglob("*.json")):
        bad.append(f"no card has '{case['cards_have']}'")
    if len(answer.split()) > case.get("answer_max_words", 10**6):
        bad.append(f"answer has {len(answer.split())} words")
    if "choice" in case and tuple(case["choice"]) not in choices:
        bad.append(f"choice not saved: {choices}")
    if todo < case.get("todo_at_least", 0):
        bad.append(f"{todo} on the list")
    if "points" in case and not case["points"][0] <= len(points) <= case["points"][1]:
        bad.append(f"{len(points)} points")
    if "clearer" in case and not case["clearer"][0] <= len(clearer) <= case["clearer"][1]:
        bad.append(f"{len(clearer)} notes on what made things clear")
    if kept < case.get("kept", 0):
        bad.append(f"{kept} texts kept")
    print(f"\n##### {name}: {'OK' if not bad else 'LOOK: ' + '; '.join(bad)}")
    print(f"expected: {case.get('expect', '')}\n{end.get('subtype', 'timeout')}, {end.get('duration_ms', 0) // 1000}s, "
          f"{end.get('num_turns', '?')} turns, ${end.get('total_cost_usd', 0):.2f}, files: {base}")
    print("\n".join("  " + s[:170] for s in steps))
    for d in end.get("permission_denials", []):
        print("  REFUSED", str(d.get("tool_input", {}).get("command") or d.get("tool_input", {}).get("file_path"))[:200])
    for s in sources:
        print("  SOURCE", " | ".join(s).replace(str(base), "~"))
    for p in points:
        print("  POINT", " | ".join(map(str, p)))
    for r in clearer:
        print("  CLEARER", " | ".join(map(str, r)))
    if not case.get("trigger"):
        print("---\n" + answer[:3500])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cases", nargs="*")
    p.add_argument("--model")
    p.add_argument("-j", type=int, default=3, help="sessions at once")
    a = p.parse_args()
    if not a.cases:
        for n, c in CASES.items():
            print(f"{n}: {c['prompt'][:90]}")
    else:
        names = list(CASES) if a.cases == ["all"] else a.cases
        with ThreadPoolExecutor(a.j) as pool:
            for job in as_completed([pool.submit(run, n, a.model) for n in names]):
                report(*job.result())
