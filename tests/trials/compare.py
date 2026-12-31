#!/usr/bin/env python3
"""Make the same cards in two ways, and show both without saying which is which.

    compare.py FOLDER              with the skill, and without it
    compare.py FOLDER --old HEAD   the skill as it is now, and as it was in that commit

Writes FOLDER/blind.md, and FOLDER/key.json with the answer.

Every request is two real Claude sessions and uses up the user's limit. Judge blind.md before opening key.json.
Data is throwaway, Anki is unreachable on purpose, and nobody has web access, so that both have the same means.
"""
import argparse
import json
import os
import random
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TESTS = Path(__file__).resolve().parents[1]
PROJECT = TESTS.parent
SKILLS = "plugins/learn-once/skills"


def sample(name):
    """Only the source text, without the notes on what good cards look like."""
    text = (TESTS / f"samples/{name}.md").read_text(encoding="utf-8")
    return "\n".join(line[2:] for line in text.splitlines() if line.startswith(">"))


REQUESTS = {
    "article": "Make flashcards from this article.\n\n" + sample("article"),
    "bug": "Help me remember this bug I just fixed, with flashcards.\n\n" + sample("programming"),
    "topic": "Make flashcards about SQL joins.",
    "new": "Make flashcards about how DNS works.",  # the card rules were never changed because of this one
}
FORMAT = ("\n\nOnly flashcards, no tutorial. Don't add them to Anki or save them anywhere else yet. Write the finished cards to {file}, "
          "and nothing else in that file. For each card a line 'Q: ...', a line 'A: ...', and if you want something shown "
          "below the answer, a line 'Extra: ...'. An empty line between cards.")


def run(name, arm, model, old):
    base = Path(tempfile.mkdtemp(prefix="compare-"))
    work, cards = base / "work", base / "work/cards.md"
    work.mkdir()
    env = {**os.environ, "XDG_CONFIG_HOME": str(base / "conf"), "XDG_DATA_HOME": str(base / "data"), "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
           "ANKI_CONNECT_URL": "http://127.0.0.1:9", "TMPDIR": str(work)}
    tools, allowed = "Read,Write,Edit", [f"Read(/{base}/**)", f"Write(/{work}/**)", f"Edit(/{work}/**)"]
    if arm != "none":
        tools += ",Skill,Bash"
        folder = work / ".claude/skills"  # a copy, and the user's installed skills are left out below
        if arm == "old":
            archive = subprocess.run(["git", "archive", old, SKILLS], cwd=PROJECT, check=True, capture_output=True).stdout
            subprocess.run(["tar", "-x", "-C", str(base)], input=archive, check=True)
            shutil.copytree(base / SKILLS, folder)
        else:
            shutil.copytree(PROJECT / SKILLS, folder)
        allowed += [f"Read(/{folder}/**)", *(f'Bash(python3 {q}{folder}/{s}/scripts/{n}.py{q} *)' for q in ('"', "") for s in ("flashcards", "second-brain") for n in ("anki", "study", "brain"))]
    command = ["claude", "-p", REQUESTS[name] + FORMAT.format(file=cards), "--permission-mode", "manual", "--setting-sources", "project", "--tools", tools, "--allowedTools", *allowed,
               "--no-session-persistence", "--max-budget-usd", "1.5", "--output-format", "stream-json", "--verbose", *(["--model", model] if model else [])]
    try:
        out = subprocess.run(command, cwd=work, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=420).stdout
    except subprocess.TimeoutExpired:
        out = ""
    (base / "log.jsonl").write_text(out)
    events = [json.loads(line) for line in out.splitlines() if line.startswith("{")]
    end = next((e for e in events if e.get("type") == "result"), {})
    skills = [c["input"].get("skill") for e in events if e.get("type") == "assistant" for c in e["message"]["content"] if c["type"] == "tool_use" and c["name"] == "Skill"]
    return {"request": name, "arm": arm, "cards": cards.read_text(encoding="utf-8").strip() if cards.exists() else "(no cards)", "skills": skills, "end": end.get("subtype", "timeout"),
            "seconds": end.get("duration_ms", 0) // 1000, "usd": round(end.get("total_cost_usd", 0), 2), "right_copy": arm == "none" or f"{work}/.claude/skills/flashcards" in out, "models": list(end.get("modelUsage", {})), "files": str(base)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path)
    p.add_argument("--old", metavar="COMMIT", help="compare with the skill in this commit, not with no skill")
    p.add_argument("--model")
    p.add_argument("-j", type=int, default=2, help="sessions at once")
    a = p.parse_args()
    a.folder.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(a.j) as pool:
        results = list(pool.map(lambda job: run(*job, a.model, a.old), [(n, arm) for n in REQUESTS for arm in ("skill", "old" if a.old else "none")]))
    key, text = [], []
    for name in REQUESTS:
        pair = [r for r in results if r["request"] == name]
        random.shuffle(pair)
        for letter, r in zip("AB", pair):
            key.append({"set": f"{name} {letter}", **{k: v for k, v in r.items() if k != "cards"}})
            text.append(f"## {name}, set {letter}\n\n{r['cards']}\n")
    (a.folder / "blind.md").write_text("\n".join(text), encoding="utf-8")
    (a.folder / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    # only what doesn't give away the answer
    print(f"{len(results)} sessions, {sum(r['cards'] != '(no cards)' for r in results)} with cards, all ended well: {all(r['end'] == 'success' for r in results)}, "
          f"skill loaded in all of its sessions: {all('flashcards' in r['skills'] for r in results if r['arm'] != 'none')}, right copy: {all(r['right_copy'] for r in results)}, "
          f"together about ${sum(r['usd'] for r in results):.2f} of usage")
