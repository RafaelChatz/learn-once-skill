# Repairing cards

For cards that are forgotten, confusing or badly written, and for drafts the user wrote.

If several cards on one topic fail, the topic was probably never understood. Improve its tutorial with the `second-brain` skill (a new example, a comparison), ask the user to read it again, and only then repair the cards.

## Steps

1. **Find them**, then read them in full with `show`:

   | Looking for | Command |
   |---|---|
   | Cards Anki gave up on (leeches) | `find 'tag:leech'` |
   | Often forgotten | `find 'prop:lapses>=4'` |
   | Flagged red by the user | `find 'flag:1'` |
   | One subject | `find 'deck:Spanish'` |

2. **Say what is wrong with each**, using the table below.
3. **Propose a fix**: reword, split, add a contrast card, or delete. Deleting is often right. Show old and new side by side.
4. **After the user agrees**: `update` for rewording, `add` for new cards, `suspend` to put a card aside. The user deletes in Anki: Browse, search `nid:ID`, delete.
5. **Bring fixed cards back**: `unsuspend` also removes the leech tag.

## What is wrong, and the fix

A leech is a card failed again and again (8 times by default). Anki tags it, and also suspends it if the leech action is set to suspend. The card is the problem, not the user.

| Cause | Fix |
|---|---|
| Too much in it | Split it |
| Several answers fit | Sharpen the question |
| Confused with another card | Contrast card; suspend one of the two until the other is solid |
| Never understood | Go back to the source, then rewrite |
| Arbitrary fact | Image, mnemonic, or example from the user's life |
| Doesn't matter | Delete it |

## Commands

```bash
python3 "<skill-dir>/scripts/anki.py" update fixes.json          # preview
python3 "<skill-dir>/scripts/anki.py" update fixes.json --apply  # make the edits; saves the old text first
python3 "<skill-dir>/scripts/anki.py" suspend ID [ID ...]        # also: unsuspend
python3 "<skill-dir>/scripts/anki.py" move 'SQL::Postgres' ID [ID ...] --apply   # wrong deck; review history is kept
```

`fixes.json`:

```json
{"updates": [{"id": 123, "type": "basic", "front": "...", "back": "...", "extra": "..."}]}
```

- `update` replaces **all** the text of a note, so include everything worth keeping. Tags and review history stay.
- The note must not be open in Anki's card browser meanwhile, or the edit can be lost.
