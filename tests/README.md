# Checking the project

From a fresh copy of the repository:

```bash
python3 tests/all.py            # no apps, no network, about 40 seconds
python3 tests/all.py --real     # also the real Anki and Anytype, and the live dictionary
```

No test touches your own cards, notes or study list.

## What you need

| For | You need |
|---|---|
| Most tests | Python 3.9 or newer, nothing else |
| The Anki tests | [`uv`](https://docs.astral.sh/uv/), which downloads Anki's engine by itself |
| Checking the plugin files | The `claude` program |
| `--real` | Linux, with Anki and its AnkiConnect add-on, and Anytype, installed |

What is missing shows up as "not run", not as passed.

## Playing a new user

```bash
uv run --no-project --with aqt==26.11 --with pyqt6 --with pyqt6-webengine python tests/newcomer.py
```

Real conversations with Claude: a first lesson, a book continued in a new conversation, a user without any setup, and the list. After each answer it looks into Anki and the vault. Is nothing saved before the yes? Do the cards link to the page? Are the user's own notes still there? Were the named sources really opened?

It uses up your Claude limit and takes a few minutes. Linux with `bwrap` only. **Read the answers too**: whether a lesson is right and clear, no check can tell.

`tests/trials/try.py` tries single requests in the same way.

## Last results

2026-12-27, Linux, version 0.2.1. Claude Code 2.1.316, Anki 26.11, Anytype 0.57.7.

| Check | Result |
|---|---|
| `all.py --real` | All passed |
| `test_study.py` on Python 3.9, 3.12, 3.13 and 3.14 | All passed. The other offline tests ran on 3.12 now, and on 3.9 to 3.14 the day before. 3.8 doesn't work |
| `newcomer.py first-lesson list`, Opus | All passed |
| `newcomer.py`, all four conversations, Opus 5.5, the day before | All passed |
| `newcomer.py first-lesson --model sonnet` (Sonnet 5.5), the day before | All passed |
| `trials/try.py check-my-list whole-subject-replaced one-narrow-topic`, Opus and Sonnet | The right result each time, played once each |

Found this way, and fixed: pages listed web sources that were never opened, and Sonnet saved a change without showing it first.

## Known gaps

- macOS and Windows were never tried.
- Real Instagram links, and whole YouTube playlists.
- `newcomer.py` saves to Obsidian only. Anytype is tested with its real engine, but not in a whole conversation.
- Clicking a card's link on a computer or a phone.
- Nobody but the author has used it yet.
- One right answer doesn't mean always: Claude answers differently each time, and each conversation was played only once or twice.
- Before a place for tutorials is chosen, a page can't be checked for its format. That happens when it is saved.
