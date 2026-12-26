# One place for every idea

The same file is in the `flashcards` and `second-brain` skills. For ideas that belong to more than one lesson, and for tidying up now and then.

Contents: the rule · before a lesson · after a lesson · moving an idea · tidying up · commands

## The rule

**Each idea is explained in full in one lesson. The others say it in one sentence and link there.** Two full explanations drift apart, and two cards for one fact cost double the reviews. The database remembers which lesson explains what, so you never have to read all the pages to find out.

## Before a lesson

Run `where` with the 3-8 main ideas of the lesson. It works with Anki closed.

| What you find | Do |
|---|---|
| Not explained yet | Explain it here |
| Explained in another lesson, and it fits there | One sentence and a link: "A HashMap finds its bucket with the hash code (see [[Hashing]])". No new card for the same fact. A card on what is new here is fine |
| Explained elsewhere, but it fits better here | Propose to move it (below) |
| The old lesson has the short version, this one goes deeper | Keep both. Link from here to the old one, and add a link from the old page to this one |
| Still on the list in another lesson | Decide which of the two explains it, and correct the other's note |
| Same word, different thing (stack: data structure, memory) | Two ideas. Name them apart, `stack (memory)`, and consider a card that asks for the difference |
| General idea, and how one product does it (partitioning; partitions in Postgres) | Two ideas in two subjects. Link them |

**Where does an idea fit best?** Where the user would look for it, and where it is the topic rather than a tool for something else. If that is a tie, leave it where it is.

Link only to pages that exist. A lesson with only cards has no page: then leave the link out.

## After a lesson

Once it is saved, note its main ideas: `explains 18 'HashMap' 'hash collision'`. Use the names the user would search for, 3-8 per lesson, not every term. If another lesson explains one already, the script says so, notes that this lesson uses it, and changes nothing else. Skip this for plain facts and words (flags, vocabulary).

## Moving an idea

Propose it together with the new lesson, in one line: "HashMap is now explained under Maps. It fits better here. Move it and leave a link there?" After the yes, in this order, so that nothing is ever missing:

1. **Save the new page** with the full explanation. Take over what was good in the old one.
2. **Shorten the old page** to one sentence and a link (`show`, change, `save`). "My notes" stays as it is; if the user wrote about this idea there, tell them, so that they can copy it.
3. **Cards: move them, never make them again**, or the review history is lost. `anki.py move` for another deck, `tag` and `untag` for the topic, `update` for the link to the page.
4. `explains NEW 'HashMap' --move`.

If a whole page belongs to another subject, that isn't a new page: see "Renaming, moving and deleting" in `second-brain`.

## Tidying up

When the user asks, or when `status` says it is time (after 8 new lessons). Then offer it in one line at the end of the lesson, never in the middle: "8 new lessons since the last tidy-up. Shall I look for overlaps?" If they say no, go on.

1. `overlaps` compares only the new lessons with all the others, so this stays quick however much there is.
2. Open only the pages and cards it names, and judge them with the table above. Similar names are often fine.
3. Show at most 5 changes, the most useful first, each in one line with the reason. More than that nobody checks. Ask once.
4. Look at the open list too: lessons that belong together can be combined ("Combining" in `session.md`).
5. Make the changes they agree to, then run `tidied`, also when nothing needed changing.

**Nothing to change is a good result.** People find things again because they are where they left them, so move only what is clearly in the wrong place or explained twice.

Lessons made before ideas were noted: `made` shows them. When you open one anyway, note its ideas with `explains`.

## Commands

```bash
python3 "<skill-dir>/scripts/study.py" where 'HashMap' 'hashing'            # who explains it, similar names, and what is on the list
python3 "<skill-dir>/scripts/study.py" explains 18 'HashMap' 'collision'    # lesson 18 explains these
python3 "<skill-dir>/scripts/study.py" explains 23 'HashMap' --move         # now lesson 23 does; --remove takes back a mistake
python3 "<skill-dir>/scripts/study.py" overlaps                             # or: overlaps 'Java'; --all compares everything again
python3 "<skill-dir>/scripts/study.py" tidied                               # the same names as with overlaps
```
