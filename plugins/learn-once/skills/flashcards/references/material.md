# Working through a book, a video or several sources

The same file is in the `flashcards` and `second-brain` skills. How to read a book or a video is in their own guides; this one is about how far to go, where to continue, and combining sources. For something they send for later, read `gathering.md`: it says how to take out what the source teaches and save it with the lesson.

Contents: every link is saved · up to a point · continuing · several sources · commands

## Every link is saved

**The user gives a link or a file once.** Save it as a source as soon as you use it or put it on the list, also when it is short, so that "continue the video" or "check it against the article" works in any later conversation:

- **For a lesson**: `add 'Threads' 'Java' 'java::threads' --source 'Threads talk' --at 'https://...' --part '0:00-12:30'` saves the lesson and the link together. For a lesson that is on the list already: `source`, then `use`.
- **Stopped in the middle**: `source 'Threads talk' --next '12:30'`. **All of it used**: `--finished`. It stays saved, and `sources --all` shows it.
- Name it as the user would say it, from its title, not the address.
- The script knows a YouTube video by any of its links. A video link that belongs to a playlist is saved as that one video. If they mean the whole playlist, save the playlist's own link.

Before you ask the user for a link, look: `sources --all`.

## Up to a point, never the whole thing

"Make flashcards from this book" means: start, do one good part, and remember where it stopped. Don't ask whether they meant the whole book.

1. **Known already?** `sources` shows it, with the place to continue. Then go to "Continuing".
2. **Look at the table of contents** (book), the chapters (video) or the list (playlist).
3. **Decide where to start**: where the user says, otherwise the first chapter with real content, not the preface. Don't wait for an answer; say it in one line, so that they can correct you: "I start with chapter 1. Already further? Tell me where."
4. **Save the source** with `source`, and **plan the next 3-8 lessons** with `plan --source`, each with its place in the source. Plan the rest when you get there: by then you know the user's level better.
5. **Make the first lesson.** (If they only want it on the list, prepare the next 2-3 instead, as `gathering.md` says.) One lesson is what gives one tutorial or about 5-10 cards: a short chapter, 10-25 pages of a long one, or 10-20 minutes of video. If `status` names a lesson size, take that instead (`session.md`). Stop at the end of a section, never in the middle of an idea.
6. **Save where it goes on** with `source NAME --next`, but only once the part is safe: saved in the apps, kept as a draft on the list, or its points saved with a lesson. Otherwise a closed chat loses the cards, and the next one skips that part. If an app is closed, keep the draft right away, before you ask anything. Write the place so that a new conversation finds it at once: chapter, section and page, "ch. 3, 'Column storage', p. 95 (PDF page 117)", or the time in a video.
7. **End with where you stopped**: "Done up to p. 94. Next: Column storage. Continue?"

If something important was left out on purpose, say so. Then a gap is a choice and not an accident.

## Continuing

"Continue the book", "next chapter", "go on with the video": first the lessons from it that are on the list already (`todo`; prepared ones with `lesson ID`), then the place that `sources` gives. Start there without asking. With several sources in use and no name given, take the one of the subject you are on, otherwise the first in the list.

- **The user read further or wants to skip**: move the place with `--next`, and `drop` the lessons they don't need.
- **The file is gone**: ask where it is now, then save the new place with `--at`. A different edition has different pages: find the section by its title, and correct the place.
- **The end**: `source NAME --finished`, and offer once to check what was made (`checking.md`).

## Several sources for one lesson

A lesson is about a topic, not about a source. So a book chapter and a video on the same topic give **one** lesson: one tutorial and one set of cards.

1. **Read all of them first**, then write. Making the cards from the book and adding some from the video gives doubles. Collect their points with the lesson (`gathering.md`): then you see what both say, what only one says, and where they differ.
2. **Let one lead**, usually the most thorough or most reliable one. It gives the order. Take from the others what they do better: a clearer example, a picture, a newer version, a missing step.
3. **Where they disagree**, check a primary source, such as the official documentation. Say what you found and don't mix the two versions. If it can't be settled, name who says what.
4. **Record each one** with `use`, with the part you used.
5. **Credit the right one**: `extra` of a card names the source of that fact, and the card gets the tags of the sources it really came from (`book::...`, `video::...`). The tutorial lists them all under `sources`.

**A source for a lesson that exists already** ("here is a video on the isolation levels we did"): don't make a second lesson. Compare it with the points of the lesson, or with its page and cards, show only what is new, better or contradicted, add that, and record it. The same when a book reaches a topic the user already has.

Each source keeps its own place. Using ten minutes from the middle of a video doesn't change where it goes on.

## Commands

```bash
python3 "<skill-dir>/scripts/study.py" source 'DDIA' 'SQL' --at ~/Books/ddia.pdf          # add it; the short name is used from now on
python3 "<skill-dir>/scripts/study.py" plan 'SQL' lessons.txt --source 'DDIA'             # one per line: Title | sql::topic | ch. 3, p. 69-84; with --at it also saves a new source
python3 "<skill-dir>/scripts/study.py" add 'Columns' 'SQL' 'sql::columns' --source 'DDIA' --part 'ch. 3, p. 84-103'   # one lesson; --draft cards.json keeps its cards
python3 "<skill-dir>/scripts/study.py" source 'DDIA' --next "ch. 3, 'Column storage', p. 95"   # where to continue
python3 "<skill-dir>/scripts/study.py" sources 'SQL'                                      # all in use; --all also finished ones
python3 "<skill-dir>/scripts/study.py" use 4 'Isolation talk' '4:30-9:00'                 # lesson 4 also uses this source
python3 "<skill-dir>/scripts/study.py" source 'DDIA' --finished
```

Use a short name the user would say. For a book, use the same one in the tag: `book::ddia::ch03`.
