# Studying with Anki, and its settings

Contents: habits · buttons · how many new cards · which settings · changing settings · backlog

Menu names and defaults change between versions. Check https://docs.ankiweb.net if something doesn't match.

## Habits

- **Every day, short.** The schedule assumes it. Fifteen to twenty minutes is plenty for most people.
- **Answer before flipping**, aloud or in writing. Looking and thinking "I knew that" isn't recall.
- **Learn first, then review.** Cards keep what was understood.
- **One subject per sitting is fine.** Open the deck to study; its subdecks come along. Mixing helps between similar things, such as SQL and Postgres or two past tenses, not between Spanish and Java. Do visit every deck with due cards each day.
- **Finish due reviews before adding new cards.**
- **Flag a card that annoys you** (Ctrl+1 on desktop) and fix it afterwards, not in the middle of a session.
- **Use the knowledge**: speak, build, solve.

## Buttons

| Button | When |
|---|---|
| Again | Wrong, or couldn't recall. Partly right counts as wrong if it would fail in real life |
| Hard | **Correct**, but with doubt or slowly |
| Good | Correct with some effort. The usual button |
| Easy | Instant, no effort |

Pressing Hard for a forgotten card is the most damaging habit, since Anki takes it as success and the intervals grow too long. Using only Again and Good is fine. The manual expects Again about 5-20% of the time.

## How many new cards

Each new card brings many reviews. The Anki manual estimates that 20 new cards a day leads to about 200 reviews a day. Starting at 5-10 is safer. Raise it after a few steady weeks.

The limit counts per deck: 10 new cards each in Spanish, Java and SQL is 30 a day. With several subjects, lower each one or add new cards in one subject at a time. When a parent deck is opened, its own limit applies to the whole session.

To put cards aside for now, such as advanced ones or basics the user already knows, use `suspend` with their note ids, and `unsuspend` later.

## Settings worth changing

A new user can study for a few weeks with the defaults, though 10 new cards a day and `bury=on` are good from the start. After that:

- **FSRS**: turn it on in the deck options (all devices need Anki 23.10 or AnkiDroid 2.17, or later). It is the newer scheduler and fits the user's own memory.
- **Desired retention**: 90% is the default and a good choice. The work rises steeply above that; the manual advises staying below 97%. Lower it a little if the load is too much.
- **Learning steps**: shorter than one day with FSRS, for example `10m` or `1m 10m`.
- **Optimize** the FSRS parameters about once a month, after a few hundred reviews. Don't copy someone else's.
- **Bury siblings**: turn it on, so that the two directions of a word don't appear on the same day.
- **Leeches**: new decks in Anki 26.11 only tag cards that keep failing, so they keep coming back until they are fixed (`references/repairing.md`).

## Changing settings

Settings quietly shape months of reviews, so change only what the user asked about or agreed to.

```bash
python3 "<skill-dir>/scripts/anki.py" settings 'Spanish'                            # current values
python3 "<skill-dir>/scripts/anki.py" set 'Spanish' new-per-day=10 bury=on           # preview
python3 "<skill-dir>/scripts/anki.py" set 'Spanish' new-per-day=10 bury=on --apply   # change
python3 "<skill-dir>/scripts/anki.py" undo FILE --apply                              # go back; `set` prints the file
python3 "<skill-dir>/scripts/anki.py" preset 'Spanish' 'Languages' --apply           # own preset, copied from the current one if new
```

Names: `new-per-day`, `reviews-per-day`, `retention` (percent), `learning-steps` and `relearning-steps` (`"1m 10m"`), `max-interval` (days), `bury` (on/off), `leech-threshold`, `leech-action` (suspend/tag).

1. Preview, then show the user the old and new values, any warnings, and which other decks share the preset. If only one deck should change, give it its own preset first.
2. Use `--apply` once they agree, and tell them how to undo it.

Only the user can turn on FSRS, press Optimize, or change limits set for a single deck ("This deck"): deck gear > Options. The script can't see those single-deck limits, so if a new limit seems to do nothing, ask them to look there. Their deck options window should be closed while you make changes.

## Backlog after a break

1. Set new cards to 0.
2. Do a fixed amount each day, say 20 minutes, until it is gone.
3. Suspend or delete what no longer matters.
4. Don't reset the deck: long gaps that were still remembered are useful information for the scheduler.
5. Bring back new cards slowly.

If reviews keep feeling heavy, the cause is usually too many new cards or poor cards. Fix those before changing settings.
