# The database

The same file is in the `flashcards` and `second-brain` skills. Read it when the user asks where their data is, opens the database themselves, wants a backup or moves to another computer.

Contents: what is where · tables · looking inside · backup

## What is where

One SQLite file for both skills: `~/.local/share/study-skills/study.db` (in `$XDG_DATA_HOME`, if that is set). Next to it, `drafts/` keeps finished files that couldn't be saved yet, `material/` the pictures of sources, and `backup/` a copy of the database for each of the last 7 days it was used. Cards are in Anki and tutorials in Obsidian or Anytype, not here. Nothing is sent anywhere.

**Use the commands of `study.py`, never your own SQL.** They keep the tables in step. If a command is missing for what the user wants, say so.

## Tables

A lesson is a row in `todo`, also after it is finished. Everything else points to it by its number, the `#18` in the list.

| Table | One row is | Columns |
|---|---|---|
| `todo` | A lesson | `id`, `title`, `subject` (Anki deck), `topic` (Anki tag), `note` ("include: ..."), `make` (cards, tutorial, both; empty: the saved choice counts), `draft` (files not saved yet, one on each line: `.json` is cards, anything else the tutorial), `state` (open, done, dropped), `place` (order in the list), `added`, `finished`, `checked` (compared with its source), `tidied` (compared with other lessons), `saved` (cards or tutorial: this half is made, the other is still to do) |
| `source` | A book, video, page or folder | `id`, `name`, `place` (link or file), `subject`, `next` (where to continue), `finished`, `changed` |
| `used` | A lesson uses a source | `lesson` → `todo.id`, `source` → `source.id`, `part` (pages, minutes) |
| `material` | The text of a source, or of one part of it | `id`, `source` → `source.id`, `part`, `text` (with `![](file)` for each picture), `key` (to recognize the same text again), `added` |
| `point` | One thing a lesson has to teach | `id`, `lesson` → `todo.id`, `text`, `key` (as in `idea`), `proof` (where it was checked), `checked`, `used` (when it went into the page or cards), `added` |
| `said` | A source says a point | `point` → `point.id`, `source` → `source.id`, `part` (page, minute), `differs` (what this source says instead; empty: it agrees) |
| `need` | A lesson that must come after another | `lesson` → `todo.id`, `first` → `todo.id` (the one to do before it) |
| `idea` | An idea and the one lesson that explains it | `id`, `name`, `key` (the name without spaces, accents and capitals, to compare), `lesson` → `todo.id`, `changed` |
| `mention` | Another lesson that uses the idea | `idea` → `idea.id`, `lesson` → `todo.id` |
| `choice` | What to make: cards, tutorial or both | `kind` (topic, subject, all), `name`, `subject`, `make`, `changed` |
| `feedback` | What the user said about cards or pages | `id`, `text`, `subject`, `topic`, `always` (1: a lasting wish), `added`, `handled` |
| `clearer` | A way of explaining that helped or didn't | `id`, `way` (everyday, steps, table ...), `text` (what was unclear, what was used), `subject`, `topic`, `helped` (1 or 0), `added` |
| `agreed` | What the user said about always using a way | `way`, `subject` (empty: everywhere), `answer` (yes, no), `changed`, `seen` (the last `clearer.id` at that moment) |
| `switch` | A feature the user switched on or off, and the lesson size (no row: as from the start) | `name`, `value` (on, off; for `size`: small, normal, large), `changed`. `offers` isn't here but in `~/.claude/CLAUDE.md` |

Dates are `2026-12-25`. An empty date means: not yet. `PRAGMA user_version` is the version of the layout; the script updates older files by itself, and refuses a file from a newer version of the skill.

## Looking inside

With DBeaver or another SQLite program: open the file **read-only**. A change that isn't committed there locks the database, and `study.py` then says "database is locked". Closing the connection in that program solves it.

All lessons with their links:

```sql
SELECT t.id, t.title, t.state, s.name, s.place, u.part
FROM todo t JOIN used u ON u.lesson = t.id JOIN source s ON s.id = u.source ORDER BY t.id;
```

All points of a lesson with who says them:

```sql
SELECT p.id, p.text, p.proof, s.name, d.part, d.differs
FROM point p LEFT JOIN said d ON d.point = p.id LEFT JOIN source s ON s.id = d.source WHERE p.lesson = 27 ORDER BY p.id;
```

## Backup and another computer

**Something went wrong in the list?** `backup/study-2026-01-31.db` is the list as it was before the first change of that day. Show the user what differs before you put anything back. For one lesson, correct it with `note` and the other commands. For everything, once they agree: keep a copy of the present `study.db`, then copy the backup over it. What was done since that morning is then gone from the list, though not from Anki or the notes app.

Copy the whole folder `~/.local/share/study-skills` while no study session is running, and put it in the same place on the other computer. Links keep working; the paths of kept pictures only if your user name is the same there. For books and other files, correct the path with `source NAME --at`. Cards and tutorials have their own backup in Anki and in the notes app.
