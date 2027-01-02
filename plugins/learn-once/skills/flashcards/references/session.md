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
2. See what exists already, and what they noted: `todo 'Java' --all`, Anki's `overview 'Java'`, the tutorials' `list 'Java'`. Then the other subjects: "Related lessons under other subjects" below. When the plan is written, check it as in "What is there already".
3. Make a plan of 5-12 lessons in learning order, each one topic: a tutorial, 5-10 cards, or both. For something bigger, plan the first part only. Two things decide the first lesson:
   - **New to the whole field?** Start with the big picture: who or what is in it, how the parts connect, and the words that come back everywhere. Details come after. Skip it if they know the field, or if the subject has an obvious first step (a programming language).
   - **An example isn't the starting point.** "The business side, like chartering for example" names something the plan must include, not where it begins. Put it where it can be understood. Only "start with" or "first" fixes the place.

   For a book, a video or a playlist, follow `references/material.md`: it also saves where to continue.
4. Put it on the list with `plan`, show the titles, and start with the first lesson. If there is nothing to explain (flags, capitals, words), add `--make cards`, or the list keeps waiting for tutorials.
5. **One lesson per turn.** Finish it, wait for their yes, save, mark it `done`, and name the next. Go on when they say so. If they ask for everything at once, say in one line why one at a time is better. If they insist, still check and save lesson by lesson.

## The user brings their own plan

"A lesson on X, with chapters on A, B and C, and others." They give the frame, you fill it in. The more they fixed, the less you decide.

1. **What they named stays**: every chapter, under their name for it, with their details in its note (`include: ...`). Don't rename one or drop it silently. Their order stays too, unless one can't be understood without a later one; then say what you moved and why.
2. **"And others" is room, not an order to fill it.** Look for what is missing, and check each idea before it goes on the list. Open one to three good sources on the goal, official ones first; what comes to mind from memory often sounds right and isn't. Keep a chapter only if all three are true:
   - a source you opened, or one of their own chapters, shows that the goal needs it;
   - no other chapter covers it; otherwise it goes into that one's note;
   - you can say in one sentence what the user would do wrong without it.

   Adding one, or none, is a good result. Start its note with `added by Claude:` and that reason, and link the source with `use`. Save what the opened sources say about each chapter now, as points (`points ID FILE --source`, `gathering.md`); with only a link, everything has to be read and checked again when the lesson is made. Doubtful ones aren't added: name them in one line and let the user decide. If they say "only these", add nothing. Without "and others", mention a real gap instead of filling it.
3. **Each chapter becomes a lesson of its own**, also when they said "a lesson with chapters": one page covers one topic. Give all of them the same topic and a shared start of the title ("Agent files: login rules"), so that they stay together. Only chapters that really are a few lines each stay together in one lesson, in its note. How many fit depends on the goal: "explain it, how to avoid it, how to test it" makes three cards or more of each piece, so 3 pieces fill a lesson. Where a common base is missing, the first lesson is a short overview that says how the chapters fit together.
4. **Look for what is there already**, as described below. People forget what they noted or learned, and suggest it again.
5. **Put it on the list** with `plan 'AI' lessons.txt --goal 'what to write in each file, not theory'`. The goal is then shown at every chapter, also in a new conversation. Show the plan with yours marked, and in one line each what you left out or changed because it was there. Start only if they asked for that. They can change it at any time: `note`, `add`, `drop`.

When a chapter's turn comes, teach it as in "Starting one": their details must be in it, the rest is up to you.

## What is there already

Before any plan goes on the list, theirs or yours, so that nothing is taught twice:

1. `plan 'AI' lessons.txt --check` compares each lesson with all others (on the list, finished, dropped, ideas explained elsewhere, the plan with itself), and searches the cards and tutorials for its main words. It adds nothing. (`add` and `plan` without `--check` say it too, but only after adding.)
2. It searches for the words in the titles and the names after `include:`, so put the names there, separated by commas, and explanations after a full stop. Would the user have used another word back then ("sign-in" for login)? Search for that too: `anki.py find`, `brain.py find`.
3. Similar isn't the same. Open what looks close (`show`) and decide:

| What you find | Do |
|---|---|
| The same lesson, still on the list | No second one. Put what is new into its note. If the whole plan is there, show it and ask what should change |
| Finished, or a page or cards exist | Leave it out, and say where it is: "Login: a page and 8 cards since 12 December". Offer to go deeper or to repeat it. A lesson that improves the page says so in its note, or a second page gets written |
| Partly covered | The lesson teaches only the rest. Write that in its note: `new here: two-factor login; link to #26 for passwords` |
| Dropped by the user before | Say so, and ask once whether they want it after all |
| Two lessons of the plan share an idea | It goes where the user would look for it. The other's note says `only link: ...` |
| Only a word in common | Two things. Leave both |

"Not searched" means that an app is closed or no place for tutorials is chosen. Don't let it hold up the list. Tell the user in one line, and check it before the first lesson of the plan.

## Related lessons under other subjects

The user asks for "Linux" and doesn't think of the Docker and SSH they noted months ago. Find them yourself. `--check` can't: it only sees the same words.

1. **Read the whole list once**: `todo --all`, without a subject. Do it when a subject starts, and when they ask for a single topic, unless you read it earlier in this conversation. Go by what each lesson is about, not by its words or its subject.
2. **Related means that one helps to understand or use the other**: Docker uses Linux's kernel, SSH keys use public-key encryption. A word or a field in common isn't enough ("also about computers").
3. **Decide for each:**
   - Can't be understood without the other: `needs`, in the right direction.
   - Explains something the other only touches: `only link: RSA is in lesson #76` in the note of the one that touches it, with `--also`.
   - The same thing twice: the table above.
   - It really belongs to the new subject: propose moving it. Don't move it yourself.
4. **Tell them together with the plan**, one line for each and the closest first, at most about 6: "#41 Docker (DevOps): comes after lesson 5, because containers are processes." Nothing related? Say so in half a line. For a single topic, name only what changes the lesson or comes next.

Links and order between lessons may be saved with the plan. If they asked only to see the plan, or to change nothing, propose them.

## Loose things the user noted

Users jot down what they run into: "hashmap", "second highest in SQL", a new word. These are **pieces of a lesson, not lessons**. Making only the piece leaves the user with a fact and nothing around it.

**Putting them on the list.** Group what belongs together, name the lesson after its topic, and put the pieces in the note: `add 'Collections: maps' 'Java' 'java::collections' --note 'include: HashMap'`. If an open lesson already covers it, add the piece to that lesson: `note 18 'TreeMap' --also`. Without `--also` the note is replaced. Use `add` for loose things; `plan` is for lessons that follow each other. Show the sorted list afterwards. For words alone nothing is looked up yet; if they want the lessons prepared too ("get everything ready"), use good sources of your own as `gathering.md` says, 2-3 lessons at a time.

**One narrow thing, such as "git worktrees"?** It goes under the main subject the user would study it in, also when it's the only thing there: `add 'Worktrees' 'Git' 'git::worktrees'`. The next Git topic then finds its place, and nothing has to be moved.

- Look at the subjects on the list and the decks first. One that fits is used as it is spelled there: `DevOps::Docker`, no new `Docker`. A part of a known subject goes below it: Postgres into `SQL::Postgres`.
- The subject is never the narrow thing itself: not `Git worktrees`, not `Krebs cycle` (that is `Biology`). Test: would other lessons fit in it?
- Add only what they named. A new subject gets its other lessons when the user asks for the subject as a whole ("do the Git lesson"); then the narrow lesson takes its place in that plan.

**Too big for one lesson?** Split it while you add it; no need to ask first. "Make a custom agent (API call, system prompt, my documents, tools, permissions, guardrails, model router)" becomes three: the call, the system prompt and tools; documents, permissions and guardrails; the model router.

- Too big is more than about 6 pieces, or 10 cards. Cut by what belongs together, so that each part makes sense in one sitting, not into equal halves.
- The parts share the start of the title ("Build your own agent: ...") and the topic. Use `needs` where a part can't be understood without another.
- Every piece the user named is in exactly one part. What another lesson explains is only linked.
- A lesson on the list that has grown too big: `add` its parts, then `drop` it `--into` them.
- A whole subject named alone ("Kubernetes") stays one item, with the note `a whole subject: make a plan of lessons when it starts`.
- Say in one line how you split it, so that they can change it.

**From the user's own pages or notes** ("add what's on my Finance page to my list": a page in Anytype or Obsidian, a notes app, a document). Take what they want to learn, and decide the subject yourself.

- **The subject comes from what each thing is about**, never from the title of the page, folder or database it was in. Read the text, not only the name, and choose for each thing separately. One page often feeds several subjects: from a page "Psychology", survivorship bias goes to `Critical Thinking` and Alice in Wonderland syndrome, a neurological condition, to `Neuroscience`. The page's name is right only where you would have chosen it without seeing the page, as for a classic psychology experiment.
- **Take everything they want to learn**: loose lines, empty pages with only a title, and pages that already have text. Look inside lists and databases on the page too; its plain text may not show them. Leave out what isn't for learning, such as chores.
- **They wrote something about it already?** Say so in the note, so that the lesson starts from their text and checks it against sources.
- Only read their pages; change nothing there. Afterwards show each thing with its lesson and subject, and name what you left out and why.

**Words of a language** aren't sorted by theme. Each language has one open lesson, `Greek words` (`greek::vocabulary`), and every new word goes into its note. Full at about 10? Start `Greek words 2`. The lesson is about what the words mean. With fewer than 5 noted words, fill it up with other useful ones of the same level, and say which ones you added. Grammar still gets lessons by topic.

**Not sure what they mean?** Use the rest of the list as context first. If that makes it clear, add it and say how you understood it. If not, **don't add it: ask**. It must not hold up the rest, so add everything that is clear, and end your answer with one numbered question for each unclear thing, each with your suggestion:

> Not added yet, because I'm not sure what you mean:
> 1. **"select for insert"**: I'd add `INSERT INTO ... SELECT` (copying rows) to SQL. Or do you mean locking before an insert?
> 2. **"zorbel"**: I don't know this one. Is it a tool? Where did you see it?

- Give the likeliest meaning first, with the lesson or subject it would go into, so that "yes" is enough. A plain "yes" means that first one. No idea what it is? Say so instead of inventing something.
- Add each one when they have answered it. If they answer only some, ask once more about the others. What they don't remember either is left out.
- The same when a lesson turns out to be unclear once you start it: ask before you write.
- Older lists can have a subject `Unknown`, which "next" skips. Ask about those in the same way, then `add` each where it belongs and `drop` the old one.

**Combining.** Look at the open list when you add to it, when you tidy up, and when the user asks for a shorter list. Combine lessons with `merge 39 48 --title '...'`: it keeps the notes, sources and ideas of both.

- **Combine**: the same thing noted twice, also under two subjects; small pieces of one topic; a reminder that belongs to a lesson ("check this fact first").
- **Leave apart**: what would be more than one lesson together (about 6 pieces, or 10 cards); what has to be learned one after the other; subjects the user studies separately; things that only share a word (stack and queue, stack and heap); a lesson that is partly done.

A shorter list isn't the goal, so when in doubt leave them apart. If they asked for it, just do it and show in a few lines what went where: the old lessons stay in `todo --all`, and `reopen` brings one back. Otherwise propose it.

**What builds on what.** When you add or plan lessons, note real prerequisites, also between subjects: `needs 42 41` (Kubernetes after Docker). Only where the later lesson can't be understood without the earlier one. "It would be nice first" doesn't count, or half the list gets blocked. Look at the whole list for this, not only at the new lessons: CORS can't be understood without HTTP, which is under another subject. Lessons of one topic are in order already.

**Links between lessons.** "Only link: webhooks are in lesson #36" says who explains what, not what comes first. If #36 has to be known, also use `needs`. If it isn't made yet when you write the lesson, one sentence explains the thing, and the link comes later.

**Starting one.** How much to teach depends on what the user names:

| The user says | Do |
|---|---|
| The subject: "do the Java lesson", "start Java" | Start the subject in general. If there is no real plan yet, only loose pieces, make one as above, from the beginning for their level. Give every piece its place: `include: HashMap` in the note of the lesson where it belongs. Then drop the loose items that the plan replaces with `drop 41 --into 85 86`: what they hold goes along, and what had to wait for Docker (Kubernetes) now waits for these lessons. They also take its place in the list. The same for a lesson that is too big: `add` its parts, then `drop` it `--into` them. Start with lesson 1, even if none of the pieces is in it. Say in one line where they come. |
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

If they mention a goal or a situation ("I have a backend interview in March"), save it as `context.md` says, and let it lead. "Next" and "continue" are something else: they go on with the subject you are on, without a recommendation.

## Checking the whole list

When the user asks whether their list or plan is right, after they added a lot at once (about 10), and before you start on a plan that has waited for months.

1. `inspect` (or `inspect 'AI'`) finds what a script can see: notes that name dropped lessons, links to lessons that aren't made yet, lessons that are too big, things that look alike, what is unclear, damage. It changes nothing, and not everything it shows is wrong.
2. Then read the list yourself, for what it can't see:
   - **Order**: could the user follow this lesson with only the ones before it? Look across subjects.
   - **Size**: pieces times what the goal asks about each. A wish such as "a healthy brain, reaching goals, being a better person" is several lessons.
   - **Place**: is it where the user would look for it? Does one topic lie under two subjects?
   - **Purpose**: does the lesson do what they asked for, or only name the thing? Is every piece they named still there?
   - **Truth**: claims in the notes that nobody checked, or that get old.
3. Show the mistakes and what you would do about each, in a few lines. Change the list after they agree; it is their plan.

## The to-do list

```bash
python3 "<skill-dir>/scripts/study.py" status 'Java' 'java::threads'        # what to make, what is waiting, what is next
python3 "<skill-dir>/scripts/study.py" make cards 'Java' 'java::threads'    # or: tutorial, both; without names for everything
python3 "<skill-dir>/scripts/study.py" todo 'Java'                          # the list; --all also shows what is done
python3 "<skill-dir>/scripts/study.py" add 'Virtual threads' 'Java' 'java::threads' --source 'Loom talk' --at 'https://...'   # with a link; material.md
python3 "<skill-dir>/scripts/study.py" plan 'Java' lessons.txt              # one per line: Title | java::topic | note; --check adds nothing and shows what is there already
python3 "<skill-dir>/scripts/study.py" note 3 'include: HashMap, TreeMap'    # replaces the note; --title 'Maps' also renames it, --also adds to it
python3 "<skill-dir>/scripts/study.py" merge 3 7 --title 'Maps and sets'     # 7 goes into 3, nothing is lost
python3 "<skill-dir>/scripts/study.py" recommend                          # what to do next, and why; or: recommend 'Java'
python3 "<skill-dir>/scripts/study.py" needs 42 41                        # 42 comes after 41; --remove takes it back
python3 "<skill-dir>/scripts/study.py" done 3                               # `done 3 tutorial`: the cards are still to do
python3 "<skill-dir>/scripts/study.py" draft 3 cards.json                   # keeps a finished file that can't be saved yet; page.md the same way
python3 "<skill-dir>/scripts/study.py" first 3                              # do it next, after what it needs; also: drop 3, reopen 3
python3 "<skill-dir>/scripts/study.py" drop 41 --into 85 86                 # these lessons replace it and take its place; nothing is lost
python3 "<skill-dir>/scripts/study.py" inspect                             # looks for mistakes in the list; changes nothing
```

A link or a file for later is more than a title: read it now and save what it teaches with the lesson (`gathering.md`). In the list, "prepared: 8 points" means that is done; start such a lesson with `lesson ID`.

Put something on it when:

- the user wants it later: "I also want to learn Docker some time". Add it and confirm in one line.
- they asked for more than fits in one lesson, or you agreed on something and didn't get to it.
- something is written but can't be saved, for example because Anki is closed. Keep the file: `draft ID cards.json`, for a tutorial `draft ID page.md` (a lesson can have both waiting), or `add 'Threads: cards' 'Java' 'java::threads' --make cards --draft cards.json`. Tell them, and save it the next time the app is open. `status` shows what is waiting. Save that before you start a new lesson, so that drafts don't pile up. Cards the user has seen aren't shown again unless they ask.

**Each skill marks its own part**, right after saving: `done 3 tutorial` when the page is saved, `done 3 cards` when the cards are in Anki. The lesson leaves the list when both are done. If only one was wanted, that one finishes it.

"tutorial saved, still to do: cards" next to a lesson means that this half is left.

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
