# Checking what was made

The same file is in the `flashcards` and `second-brain` skills. For "check the cards from chapter 3", "is this page right?", "did we miss something?", "improve them with my feedback".

There are two ways to check. If the user doesn't say which, do both, and look at the feedback first.

- **Against the source**: is it right, and is anything important missing?
- **From feedback**: does it work for this user?

Check one lesson at a time, only when asked. A check that finds nothing is a good result: don't invent changes.

## Prepare

1. `made 'SQL'` lists finished lessons with their sources and parts, and what was checked before. Take the one they mean, otherwise the oldest not checked.
2. Collect everything that belongs to it, and read it in full:
   - cards: `anki.py find 'tag:sql::storage'`, or `'tag:book::ddia::ch03'` for a chapter, then `show`;
   - the page: `brain.py find`, then `show ID -o FILE`.

   Work with what is in the apps now, not with an old draft: the user may have changed it.

## Against the source

1. **Read the source first**, the same part again, before you look at the cards (`lesson ID` names the kept text and the points noted then). Note its 5-10 most important ideas. In the other order you only see what is already there and miss what isn't.
2. If the source can't be opened any more, say so and check the facts elsewhere. Don't check from memory and call it done.
3. **Compare each card and each section**:

   | Question | If not |
   |---|---|
   | Does the source say this? | Correct it, or mark it as added from elsewhere |
   | Is it still true (version, date)? | Correct it and name the version |
   | Is every important idea covered, or left out on purpose? | Propose a card or a paragraph |
   | Is it worth remembering? | Propose to drop it |
   | Do page and cards say the same? | Correct the wrong one |

   With several sources, check each fact against the one it came from, and look for contradictions between them.

## From feedback

Look at all of it:

- **What they said**: in this conversation, and what `made` and `status` show.
- **What Anki shows** (cards): `overview 'SQL'`, `find 'tag:sql::storage prop:lapses>=3'`, `find 'flag:1'`. Cards never studied say nothing yet.
- **What made things clear** or didn't: `clearer` (`explaining.md`).
- **What they wrote** under "My notes" (page): a mistake there shows what the page didn't explain.

Then find the reason behind it. "Too long" on two cards is probably true of others too: look for them in the same lesson. Repair cards with `repairing.md` of the `flashcards` skill, and pages as `writing.md` of `second-brain` says.

**Keep feedback when it comes**, also outside a check:

- About one card or page, and you fix it now: nothing to save.
- You can't fix it now: `feedback "the card on SSTables is vague" 'SQL' 'sql::storage'`. Then `handled` once it is fixed.
- A wish for the future ("shorter answers", "more code"): `feedback "shorter answers" --always`, with a subject if it is only for that one. `status` shows it before every new lesson; follow it. If they change their mind, `handled` ends it.

## Show and save

```markdown
**Checked: <lesson>** against <source, part>
8 cards: 6 fine, 1 wrong, 1 vague. 1 idea missing.

1. Wrong: <old> → <new> (<why, with page or time>)
2. Vague: <old> → <new>
3. New: <front> → <back>

Change these?
```

Leave out what is fine, apart from the count. After their yes, change it (`update` keeps the review history), then `checked ID`. If a change makes the page or the cards differ from each other, change both.

## Commands

```bash
python3 "<skill-dir>/scripts/study.py" made 'SQL'                       # finished lessons, their sources, what was checked
python3 "<skill-dir>/scripts/study.py" checked 4                        # lesson 4 was compared
python3 "<skill-dir>/scripts/study.py" feedback "shorter answers" --always      # or: TEXT 'SQL' 'sql::storage'
python3 "<skill-dir>/scripts/study.py" handled 2                        # feedback 2 is dealt with
```
