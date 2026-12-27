#!/usr/bin/env python3
"""Run every check that needs no conversation with Claude, side by side, and show one line for each.

    python3 tests/all.py            no apps, no network, about 40 seconds
    python3 tests/all.py --real     also the real Anki and Anytype (both installed) and the live dictionary

Needs Python 3.9 or newer. uv is needed for the Anki tests, and the claude program for checking the plugin files;
without them, those lines say "not run".
"""
import os, platform, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANKI = "26.11"  # the version of Anki that the real test uses
PARTS = 6  # test_study.py is the longest, so it is split


def commands(real):
    python = [sys.executable, "-B"]
    study = re.findall(r"    def (test_\w+)", (ROOT / "tests/test_study.py").read_text(encoding="utf-8"))
    for n in range(PARTS):
        yield f"study, part {n + 1}", [*python, "tests/test_study.py", *(f"Study.{t}" for t in study[n::PARTS])]
    for name in ("brain", "media", "language", "youtube", "instagram"):
        yield name, [*python, f"tests/test_{name}.py"]
    uv = ["uv", "run", "-q", "--no-project"]
    yield "anki", [*uv, "--with", "anki", "python", "-B", "tests/test_anki.py"]
    for folder in (".", "plugins/learn-once", "plugins/learn-once-links"):
        yield f"plugin files: {folder}", ["claude", "plugin", "validate", "--strict", folder]
    if real:
        yield "real Anki", [*uv, "--with", f"aqt=={ANKI}", "--with", "pyqt6", "--with", "pyqt6-webengine", "python", "-B", "tests/test_real_anki.py"]
        yield "real Anytype", [*uv, "--with", "grpcio-tools", "python", "-B", "tests/test_real_anytype.py"]
        yield "live dictionary", [*python, "tests/test_language.py", "live"]


def run(job):
    name, command = job
    if not shutil.which(command[0]):
        return name, None, 0, f"{command[0]} isn't installed"
    start = time.time()
    r = subprocess.run(command, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    return name, r.returncode == 0, time.time() - start, r.stdout + r.stderr


def version(*command):
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=20).stdout.strip().split("\n")[0] or "?"
    except (OSError, subprocess.TimeoutExpired):
        return "not installed"


def main():
    if set(sys.argv[1:]) - {"--real"}:
        sys.exit(__doc__)
    print(f"{platform.platform()} | Python {platform.python_version()} | Claude Code {version('claude', '--version')} | {version('uv', '--version')}")
    failed = []
    with ThreadPoolExecutor(min(8, os.cpu_count() or 2)) as pool:
        for name, good, seconds, out in pool.map(run, commands("--real" in sys.argv)):
            print(f"{'ok     ' if good else 'not run' if good is None else 'FAILED '}  {name}" + (f"  ({seconds:.0f}s)" if good is not None else f"  ({out})"), flush=True)
            if good is False:
                failed.append((name, out))
    for name, out in failed:
        print(f"\n===== {name}\n{out[-3000:]}")
    sys.exit(f"\n{len(failed)} failed." if failed else 0)


if __name__ == "__main__":
    main()
