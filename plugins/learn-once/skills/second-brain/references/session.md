# Choices, big subjects and the to-do list

The same file is in the `flashcards` and `second-brain` skills, and both use one database on the user's computer (`~/.local/share/study-skills/study.db`). It works between conversations.

## What to make

`status 'Java' 'java::threads'` prints the user's choice. The closest one counts: the topic, then its subject, then everything. Without a choice it is both.

| The user says | Do |
|---|---|
| "Only flashcards", "no tutorial" about the lesson you are on | `make cards 'Java' 'java::threads'` |
| "For Java I only want tutorials" | `make tutorial 'Java'` |
| "From now on I want both", naming no subject | `make both` |
| "Just this once", "this time only" | Do it, save nothing |
| "What did I choose?" | `status` without a subject |

- Save the choice as soon as they say it, without asking, and confirm in one line that names what it covers: "Java threads: only flashcards from now on." If you took it too wide or too narrow, they can correct you.
- The latest choice wins: a wider one replaces the narrower ones below it. The script says which.
- Naming one isn't a choice. "Make flashcards about streams" follows the saved choice. Only words like "only", "no", "just" and "from now on" change it.
- If they ask for exactly what their choice leaves out, make that too this time, and keep the choice.
- A choice of both doesn't force a tutorial where there is nothing to explain (see `SKILL.md`).

## Big subjects: a plan, then one lesson at a time

"Java flashcards" is a whole course. Making everything at once means mistakes nobody checks and hundreds of cards on one day. A language has its own way of planning: `references/language-course.md`. If a request needs more than one tutorial or about 10 cards, split it:

1. Need their level and goal, and don't know them? Ask that one question.
2. See what exists already, and what they noted: `todo 'Java' --all`, Anki's `overview 'Java'`, the tutorials' `list 'Java'`. Leave out what is covered.
3. Make a plan of 5-12 lessons in learning order, each one topic: a tutorial, 5-10 cards, or both. For something bigger, plan the first part only. For a book, a video or a playlist, follow `references/material.md`: it also saves where to continue.
4. Put it on the list with `plan`, show the titles, and start with the first lesson. If there is nothing to explain (flags, capitals, words), add `--make cards`, or the list keeps waiting for tutorials.
5. **One lesson per turn.** Finish it, wait for their yes, save, mark it `done`, and name the next. Go on when they say so. If they ask for everything at once, say in one line why one at a time is better. If they insist, still check and save lesson by lesson.

## Loose things the user noted

Users jot down what they run into: "hashmap", "second highest in SQL", a new word. These are **pieces of a lesson, not lessons**. Making only the piece leaves the user with a fact and nothing around it.

**Putting them on the list.** Group what belongs together, name the lesson after its topic, and put the pieces in the note: `add 'Collections: maps' 'Java' 'java::collections' --note 'include: HashMap'`. If an open lesson already covers it, add the piece to that lesson with `note` (it replaces the note, so repeat the old pieces). Show the sorted list afterwards. For words alone nothing is looked up yet; if they want the lessons prepared too ("get everything ready"), use good sources of your own as `gathering.md` says, 2-3 lessons at a time.

**Words of a language** aren't sorted by theme. Each language has one open lesson, `Greek words` (`greek::vocabulary`), and every new word goes into its note. Full at about 10? Start `Greek words 2`. The lesson is about what the words mean. With fewer than 5 noted words, fill it up with other useful ones of the same level, and say which ones you added. Grammar still gets lessons by topic.

**Not clear what it means?** Use the rest of the list as context first. Still unclear: don't guess, and don't let it hold up the rest. Put it under the subject `Unknown` in the user's own words, with your best guess in the note: `add 'tumble sql' 'Unknown' --note 'unknown: perhaps tumbling time windows'`. Mention it in one line. Do the same when a lesson turns out to be unclear only once you start it. "Next" skips these. Once the user explains it, `add` it where it belongs and `drop` the unknown one; if they don't remember either, just `drop` it.

**Combining.** Look at the open list when you add to it, when you tidy up, and when the user asks for a shorter list. Combine lessons with `merge 39 48 --title '...'`: it keeps the notes, sources and ideas of both.

- **Combine**: the same thing noted twice, also under two subjects; small pieces of one topic; a reminder that belongs to a lesson ("check this fact first").
- **Leave apart**: what would be more than one lesson together (about 6 pieces, or 10 cards); what has to be learned one after the other; subjects the user studies separately; things that only share a word (stack and queue, stack and heap); a lesson that is partly done.

A shorter list isn't the goal, so when in doubt leave them apart. If they asked for it, just do it and show in a few lines what went where: the old lessons stay in `todo --all`, and `reopen` brings one back. Otherwise propose it.

**What builds on what.** When you add or plan lessons, note real prerequisites, also between subjects: `needs 42 41` (Kubernetes after Docker). Only where the later lesson can't be understood without the earlier one. "It would be nice first" doesn't count, or half the list gets blocked. Lessons of one plan are in order already.

**Starting one.** How much to teach depends on what the user names:

| The user says | Do |
|---|---|
| The subject: "do the Java lesson", "start Java" | Start the subject in general. If there is no real plan yet, only loose pieces, make one as above, from the beginning for their level. Give every piece its place: `include: HashMap` in the note of the lesson where it belongs. Then `drop` the loose items that the plan replaces, and start with lesson 1, even if none of the pieces is in it. Say in one line where they come. |
| A topic: "the Java exceptions lesson" | Teach the topic as if they had noted nothing: what it is, why it exists, how it is used, the usual mistakes. The pieces are part of it. Too much for one lesson? Split it, and start with the first. |
| Only the piece: "just HashMap", "only that question" | Only that |

Before you show a lesson, check that every piece in its note is there.

## "What should I learn next?"

When they don't name a lesson and ask what you recommend, or say "you choose" or "surprise me":

1. Run `recommend` (with a subject if they named one). It gives up to three lessons that can be started now, from different subjects, and why: written but not saved, put first by the user, others build on it, goes on with the last subject.
2. **Weigh it with what the script can't know**: their goal, level and mood, the time they have ("I have 10 minutes" → a short one, such as words), and Anki if it is open (`overview`). Many reviews waiting, or the cards of the last lesson not studied yet? Then recommend those first, and say so.
3. **Give one recommendation with its reason**, up to two others in half a line each, and ask:

   > I'd do **Docker**: Kubernetes and sharing GPUs build on it. Or something shorter: Greek words. Or go on with flags. Start with Docker?

4. Start when they agree. If they said "just pick one", start straight away.

If they mention a goal ("I have a backend interview in March"), keep it with `feedback "Goal: ..." --always`, and let it lead. "Next" and "continue" are something else: they go on with the subject you are on, without a recommendation.

## The to-do list

```bash
python3 "<skill-dir>/scripts/study.py" status 'Java' 'java::threads'        # what to make, what is waiting, what is next
python3 "<skill-dir>/scripts/study.py" make cards 'Java' 'java::threads'    # or: tutorial, both; without names for everything
python3 "<skill-dir>/scripts/study.py" todo 'Java'                          # the list; --all also shows what is done
python3 "<skill-dir>/scripts/study.py" add 'Virtual threads' 'Java' 'java::threads' --source 'Loom talk' --at 'https://...'   # with a link; material.md
python3 "<skill-dir>/scripts/study.py" plan 'Java' lessons.txt              # one per line: Title | java::topic | note
python3 "<skill-dir>/scripts/study.py" note 3 'include: HashMap, TreeMap'    # replaces the note; --title 'Maps' also renames it
python3 "<skill-dir>/scripts/study.py" merge 3 7 --title 'Maps and sets'     # 7 goes into 3, nothing is lost
python3 "<skill-dir>/scripts/study.py" recommend                          # what to do next, and why; or: recommend 'Java'
python3 "<skill-dir>/scripts/study.py" needs 42 41                        # 42 comes after 41; --remove takes it back
python3 "<skill-dir>/scripts/study.py" done 3                               # `done 3 tutorial`: the cards are still to do
python3 "<skill-dir>/scripts/study.py" draft 3 cards.json                   # keeps a finished file that can't be saved yet
python3 "<skill-dir>/scripts/study.py" first 3                              # do it next; also: drop 3, reopen 3
```

A link or a file for later is more than a title: read it now and save what it teaches with the lesson (`gathering.md`). In the list, "prepared: 8 points" means that is done; start such a lesson with `lesson ID`.

Put something on it when:

- the user wants it later: "I also want to learn Docker some time". Add it and confirm in one line.
- they asked for more than fits in one lesson, or you agreed on something and didn't get to it.
- something is written but can't be saved, for example because Anki is closed. Keep the file: `draft ID cards.json`, or `add 'Threads: cards' 'Java' 'java::threads' --make cards --draft cards.json`. Tell them, and save it the next time the app is open. `status` shows what is waiting. Save that before you start a new lesson, so that drafts don't pile up. Cards the user has seen aren't shown again unless they ask.

**Each skill marks its own part**, right after saving: `done 3 tutorial` when the page is saved, `done 3 cards` when the cards are in Anki. The lesson leaves the list when both are done. If only one was wanted, that one finishes it. "only cards" next to a lesson means that only the cards are left to do.

"Next", "continue" and "go on" mean the first item of the subject you are on. Don't put your own ideas on the list; mention them, and add them if the user likes them. Things to change in the skills themselves aren't for this list.

## Lesson size

The user decides how much is made in one go, because they see how well it works with the model they use. "Smaller lessons", "do more at once" and "it skips things in long chapters" belong here. It counts for every subject until they change it; "just this once" isn't saved. `status` names it when it isn't normal, and then it replaces the amounts in the other guides.

| Size | Cards or pages | From a book or a video |
|---|---|---|
| `small` | 3-5 cards, or one short page | 5-12 pages, 5-10 minutes |
| `normal` | 5-10 cards, or one page | 10-25 pages, 10-20 minutes |
| `large` | 10-20 cards, or two pages | Two normal parts |

- **Large is two normal lessons, not one crowded one.** Read the first part, note its main points and draft it, then do the same with the second. Before you show them together, compare both with your notes, so that nothing is lost. Each keeps its own topic and page, and is marked `done` by itself. If the topic is finished after one, stop there: never fill up.
- **Small is a whole piece of the topic**, not a thin version of all of it. If the lesson on the list holds more, put the rest on the list as its own lesson, with the notes that belong to it, and say so.
- **The quality stays the same** in every size: the same checks, and every card worth keeping.
- When the user points out things that were missed or wrong, repair them, and offer smaller lessons once. Don't change the size yourself, and don't guess it from the name of the model.
- A wish with its own number ("always 15 cards for flags") is lasting feedback: `feedback "..." Geography --always`. It goes before the size.

## Features on and off

`switch` shows what the user can switch, and what is on. "Show my settings", "stop reminding me to tidy up", "offer me cards while we code" all belong here (Anki's own settings are something else: `anki.py`).

| Name | What it does | From the start |
|---|---|---|
| `explaining` | Remember which explanations work for them (`explaining.md`) | on |
| `question` | A small question after explaining something again | on |
| `tidy` | The reminder to look for overlaps after 8 new lessons (`tidying.md`) | on |
| `gather` | Read a link for later right away (`gathering.md`) | on |
| `links` | A link to the tutorial on each new card | on |
| `offers` | Offer to save something for study at the end of a coding task | off |

- Their request is the yes: switch it at once and confirm in one line. `status` lists what is off and what to do instead; follow it. What they ask for directly, they still get.
- Show the list in plain words with on or off, without the names of commands.
- **`offers` is kept in `~/.claude/CLAUDE.md`**, not in the database, because skills aren't loaded during ordinary work. `switch` writes a few marked lines there, takes only those out again, and leaves the rest alone. Tell the user where it is and that it counts from the next conversation on. When they accept an offer, one to three cards are enough, or a note on the list if they are busy.
- **Not for switching off**: checking facts, showing things before saving, and never deleting. If they want something added without looking at it first, do it this time.

```bash
python3 "<skill-dir>/scripts/study.py" switch                  # everything, with on or off
python3 "<skill-dir>/scripts/study.py" switch tidy off
python3 "<skill-dir>/scripts/study.py" switch size small        # small, normal or large
```
