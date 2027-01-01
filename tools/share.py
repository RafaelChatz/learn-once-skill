#!/usr/bin/env python3
"""Copy the files that both skills use from flashcards to second-brain.

Each skill must also work alone, and plugins may not use links, so these files exist twice.
Change them in plugins/learn-once/skills/flashcards, then run this. tests/test_study.py checks that they are the same.
"""
import shutil
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "plugins/learn-once/skills"
SHARED = [
    "references/answers.md",
    "references/checking.md",
    "references/context.md",
    "references/database.md",
    "references/explaining.md",
    "references/gathering.md",
    "references/language-course.md",
    "references/links.md",
    "references/material.md",
    "references/session.md",
    "references/tidying.md",
    "scripts/language.py",
    "scripts/media.py",
    "scripts/study.py",
]

if __name__ == "__main__":
    for name in SHARED:
        source, target = SKILLS / "flashcards" / name, SKILLS / "second-brain" / name
        if not target.exists() or source.read_bytes() != target.read_bytes():
            shutil.copyfile(source, target)
            print("copied", name)
