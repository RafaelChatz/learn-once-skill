# Preparing lessons: gather now, learn later

The same file is in the `flashcards` and `second-brain` skills. For every source the user sends for later (Instagram, video, article, book), and for a source on something they already have.

Contents: the idea · step by step · how far to go · same, different or new · checking · making a prepared lesson · commands

## The idea

A link on a list is work for later, and links die. So when the user sends one, take out what it teaches, now. The database then holds for each lesson:

- **Points**: what the lesson has to teach, one statement each, with the sources that say it, what a source says differently, and where it was checked.
- **Kept material**: the caption, transcript or text itself, with its pictures, so that the lesson can be made even if the post is gone.

Learning is still one lesson at a time, when the user wants it. Gathering writes no cards and no page, and needs no yes: it is what "add this to my list" means. Show the result in a few lines.

## Step by step

1. **Known already?** `known 'LINK' 'LINK'`. If a source was used before, say so and go on only with what is left of it.
2. **Read it**: videos and posts as `links.md` says, a book part with `pdftotext`, an article from its page. Look at pictures and screens too. Can't be read, or the user has to paste it first? Put it on the list with its link, say in one line what is missing, and don't guess what it says.
3. **Save it**: `source 'NAME' 'SUBJECT' --at 'LINK'`, then `keep 'NAME' FILE [PICTURES] --part '...'`. "Exactly the same as material 3" means a repost: record the source with `same` for the points of that material, and stop.
4. **Write down its points** in a file, one per line: `what it says @@ where`. In your own words, one statement each, understandable alone, with the names someone would search for ("CDN (content delivery network)"), in one language for the whole subject, whatever the source speaks. Take what is worth learning: 3-10 for a post or a short video, 5-15 for a lesson of a book. Leave out greetings, adverts and opinions without a reason.
5. **Compare**: `compare FILE` shows for each point what looks alike and which lesson it may belong to. It only compares words, so read the points of those lessons with `lesson ID`, and judge by meaning.
6. **Sort them in**, by the table below. A source often feeds several lessons. Only what fits nowhere gets a new lesson (`add`, with subject and topic as always).
7. **Check** what matters (below).
8. **Finished with it?** `source 'NAME' --finished`. Otherwise `--next` with the place where you stopped reading. The place may move now, because the points are safe on the list.
9. **Tell the user** in at most 80 words, in this form. Count the points, don't list them: they come with the lesson. Name only contradictions and mistakes, and what couldn't be checked. Leave out how you did it.

   > **From 3 posts by @dev.tips:** 9 points for 2 lessons.
   > New lesson: Postgres indexes (5). Added to Transactions: 2. You had 2 already.
   > Wrong in one post: "a UUID key is always slower". I noted the correct version.

## How far to go

- **A post, an article, a video up to about 20 minutes**: all of it.
- **A long video or a book**: plan the lessons from the chapters (`material.md`), and gather the points of the next 2-3. Go on when those are used up, or when the user asks to prepare more. If they want the whole book prepared, do it part by part, each saved before the next, and say how far you are.
- **An account or a playlist**: the list of posts first, then the ones that teach something. More than about 10? Name the topics and ask which ones they want.

For a book, keep the text of the parts you gathered. For formulas, tables and drawings, go back to the page itself when you make the lesson.

## Same, different or new

| The new source says | Do |
|---|---|
| The same, in other words | `same POINT 'SOURCE' 'where'`. No new point. |
| The same with more detail, an example or a condition | If it makes the point better, `point ID --text '...'`, and `same`. If it can stand alone, a new point. |
| Something that contradicts it | `same POINT 'SOURCE' 'where' --differs 'what it says'`, then check who is right |
| Both right, for different versions or cases | One point that names the condition: "Up to Java 20 ..., since Java 21 ..." |
| Something not there yet | `points ID FILE --source 'SOURCE'`, in the lesson it belongs to |
| Nothing new at all | Only `same`. Say it: "You have all of this already." |

- **The lesson is finished already**: do the same. Its new points show up in `status` as additions. Then show what to add to the page and the cards, and after saving `done ID`. If the lesson has no points because it is older, compare with its page and cards.
- **An idea that another lesson explains**: the point goes to that lesson, not here (`tidying.md`).
- **Two sources that agree aren't proof.** Posts copy each other. Only a check counts.

## Checking

Look up now, in official documentation or another primary source: contradictions, numbers, versions, "always" and "never", and anything that sounds wrong. For Instagram and other short posts, check every point: they are short because the conditions were left out.

- Right: `verified POINT 'https://...'`
- Wrong: `verified POINT 'https://...' --text 'the correct version'`. What the source said stays next to it, so that the lesson can clear up the mistake. Did another source have it right? `same POINT 'THAT SOURCE'` again, so that it counts as agreeing.
- The source is itself the official documentation: `verified` with its page. Examples you add yourself still need a check.
- Can't be settled: leave it unchecked. Such a point goes into no card and on no page without its owner ("According to X, ...").

Points still marked NOT CHECKED are checked at the latest when the lesson is made.

## Making a prepared lesson

`lesson ID` shows everything: points, sources, contradictions, what is unchecked, the kept material, and what other lessons explain. Start from there, not from the link.

1. Read the kept material it names for the examples and pictures (`material NUMBER -o FILE`).
2. Bring the points into an order for learning, and fill the gaps: the lesson teaches the topic in general, not only what the sources happened to say.
3. Every point is in the page or the cards, or left out on purpose. Not every point is worth a card.
4. A mistake that is common in the sources is worth a sentence, and often a card.
5. `done ID` marks its points as used.

## Commands

```bash
python3 "<skill-dir>/scripts/study.py" known 'https://...' 'https://...'                   # used before?
python3 "<skill-dir>/scripts/study.py" source 'Isolation talk' 'SQL' --at 'https://...'        # save it; --next 'where to go on', --finished
python3 "<skill-dir>/scripts/study.py" add 'Isolation' 'SQL' 'sql::isolation' --source 'Isolation talk' --part '0:00-18:00'   # a new lesson from it
python3 "<skill-dir>/scripts/study.py" keep 'Isolation talk' /tmp/talk.md --part '0:00-18:00'   # text files and pictures; the same part again replaces it
python3 "<skill-dir>/scripts/study.py" compare /tmp/points.txt                             # what looks alike; changes nothing
python3 "<skill-dir>/scripts/study.py" points 27 /tmp/new.txt --source 'Isolation talk'     # lines: what it says @@ 3:20
python3 "<skill-dir>/scripts/study.py" same 12 'Isolation talk' '3:20'                      # it says point 12 too; --differs 'what it says instead'
python3 "<skill-dir>/scripts/study.py" verified 12 'https://...'                            # --text 'the correct version'
python3 "<skill-dir>/scripts/study.py" point 12 --lesson 18                                 # it belongs there; also --text '...', --remove
python3 "<skill-dir>/scripts/study.py" lesson 27                                           # everything ready for lesson 27
python3 "<skill-dir>/scripts/study.py" material 'Isolation talk'                            # what is kept; material 3 -o FILE writes the text
```
