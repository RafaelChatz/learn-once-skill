"""End-to-end check: the skill's script against real Anki with the real AnkiConnect add-on.

Run: uv run --no-project --with aqt==26.11 --with pyqt6 --with pyqt6-webengine python tests/test_real_anki.py
Use the aqt version that matches the installed Anki. Takes about 20 seconds after the first download.

Anki runs invisibly with a temporary profile, a copy of the add-on and its own port, so the user's
collection is never touched. Set ANKI_ADDON if the add-on isn't found.
"""
import json, os, re, shutil, socket, subprocess, sys, tempfile, time, urllib.request
from contextlib import contextmanager
from pathlib import Path

SCRIPT = os.environ.get("ANKI_SCRIPT", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugins/learn-once/skills/flashcards/scripts/anki.py"))
ADDON = [os.environ.get("ANKI_ADDON", ""), "~/snap/anki-desktop/common/addons21/2055492159",
         "~/.local/share/Anki2/addons21/2055492159", "~/Library/Application Support/Anki2/addons21/2055492159"]


def launch(base):
    from aqt.profiles import ProfileManager
    manager = ProfileManager(Path(base))
    manager.setupMeta()
    manager.setLang("en_US")
    manager.meta["firstRun"] = False
    manager.create("Test")
    manager.load("Test")
    manager.save()
    manager.db.close()
    import aqt
    sys.argv = ["anki", "-b", base, "-p", "Test"]
    aqt.run()


@contextmanager
def throwaway_anki(tmp):
    """Real Anki with AnkiConnect, an empty collection in the folder tmp and its own port. Gives the environment for the scripts."""
    addon = next((Path(p).expanduser() for p in ADDON if p and Path(p).expanduser().is_dir()), None)
    if not addon:
        sys.exit("AnkiConnect not found; set ANKI_ADDON to its folder.")
    base = Path(tmp) / "anki"
    copy = base / "addons21" / "2055492159"
    shutil.copytree(addon, copy)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    meta_file = copy / "meta.json"
    meta = json.loads(meta_file.read_text()) if meta_file.exists() else {}
    meta["config"] = {**json.loads((copy / "config.json").read_text()), "webBindPort": port, "apiKey": None}
    meta_file.write_text(json.dumps(meta))

    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    env.update(QT_QPA_PLATFORM="offscreen", QTWEBENGINE_DISABLE_SANDBOX="1", QTWEBENGINE_CHROMIUM_FLAGS="--disable-gpu",
               ANKI_SINGLE_INSTANCE_KEY=f"flashcards-test-{port}", XDG_DATA_HOME=str(Path(tmp) / "xdg"),
               PYTHONDONTWRITEBYTECODE="1", ANKI_CONNECT_URL=f"http://127.0.0.1:{port}")
    with open(base / "anki.log", "w+") as log:
        anki = subprocess.Popen([sys.executable, __file__, "launch", str(base)], env=env, stdout=log, stderr=log)
        try:
            for _ in range(80):
                try:
                    urllib.request.urlopen(env["ANKI_CONNECT_URL"], timeout=1)
                    break
                except OSError:
                    if anki.poll() is not None:
                        break
                    time.sleep(0.5)
            else:
                anki.kill()
                anki.wait()
            if anki.poll() is not None:
                log.seek(0)
                sys.exit("Anki did not start:\n" + log.read()[-2000:])
            time.sleep(1)
            yield env
        finally:
            anki.terminate()
            try:
                anki.wait(10)
            except subprocess.TimeoutExpired:
                anki.kill()


def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        work = Path(tmp) / "work"
        work.mkdir()
        with throwaway_anki(tmp) as env:
            check(env, work)


def check(env, work):
    failures = 0

    def run(*args, code=0, has=()):
        nonlocal failures
        r = subprocess.run([sys.executable, SCRIPT, *map(str, args)], env=env, cwd=work, capture_output=True, text=True, timeout=60)
        out = r.stdout + r.stderr
        good = r.returncode == code and all(text in out for text in has)
        failures += not good
        print("PASS" if good else "FAIL", *args)
        if not good:
            print(out)
        return out

    (work / "dot.png").write_bytes(b"\x89PNG\r\n\x1a\nfake")
    (work / "cards.json").write_text(json.dumps({"deck": "SQL::Postgres", "cards": [
        {"front": f"advanced `a::b` ![]({work}/dot.png)", "back": "x", "extra": "y", "tags": ["postgres::locking", "level::3-advanced"]},
        {"front": "basic", "back": "x", "tags": ["postgres::locking", "level::1-basic"]},
        {"deck": "SQL", "type": "cloze", "text": "{{c1::JOIN}} joins", "tags": ["sql::joins"]},
        {"deck": "Spanish", "type": "reversed", "front": "el mapa", "back": "the map", "tags": ["spanish::things", "leech"]}]}))
    run("check", "cards.json", has=["4 of 4"])
    run("add", "cards.json", has=["SQL::Postgres (2), SQL (1), Spanish (1)"])
    run("add", "cards.json", code=1, has=["duplicate", "Added 0 of 4"])
    run("decks", has=["SQL::Postgres", "sql::joins"])
    run("find", '"deck:SQL"', has=["3 notes"])
    note = re.search(r"\[(\d+)\] el mapa", run("find", '"deck:Spanish"', has=["1 notes"]))[1]
    run("overview", "SQL", has=["postgres::locking", "1-basic"])
    run("order", "SQL", "--apply", has=["1-basic (1), then 3-advanced (1)", "now in this order"])
    run("order", "SQL", has=["Nothing to change"])
    run("suspend", note, has=["Suspended 2"])
    run("unsuspend", note, has=["Unsuspended 2 of 2"])
    run("tag", "spanish::maps", note)
    run("untag", "spanish::things", note)
    (work / "fix.json").write_text(json.dumps({"updates": [{"id": int(note), "type": "reversed", "front": "el mapa", "back": "map"}]}))
    run("update", "fix.json", "--apply", has=["Updated"])
    run("move", "Languages", note, "--apply", has=["2 cards: 'Spanish' -> 'Languages'"])
    run("show", note, has=["deck: Languages | tags: spanish::maps", "Back: map"])
    run("preset", "Languages", "Own", "--apply", has=["Changed"])
    changed = run("set", "Languages", "new-per-day=7", "retention=88", "bury=on", "learning-steps=1m 15m", "--apply", has=["Changed"])
    run("settings", "Languages", has=["new-per-day: 7", "retention: 88%", "bury: on", "learning-steps: 1m 15m"])
    run("settings", "SQL", has=["new-per-day: 20"])
    run("undo", re.search(r"undo (\S+)", changed)[1], "--apply", has=["new-per-day: 7 -> 20"])
    run("sync", code=1, has=["log in"])
    print("All passed." if not failures else f"{failures} failed.")
    sys.exit(bool(failures))


if __name__ == "__main__":
    launch(sys.argv[2]) if sys.argv[1:2] == ["launch"] else main()
