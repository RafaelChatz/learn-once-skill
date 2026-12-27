# Decks, topics and levels

Contents: decks and subdecks · topics · levels · order of new cards · how a subject stands · tagging existing cards

Three separate tools; keep their jobs apart:

| Tool | Answers | Example |
|---|---|---|
| Deck, subdeck | What do I sit down to study? | `Java`, `SQL::Postgres` |
| Topic tag | What is this card about? | `java::threads` |
| Level tag | What should I learn first? | `level::1-basic` |

## Decks and subdecks

Opening a deck brings up everything below it and nothing beside it: `SQL` includes `SQL::Postgres`, and opening `SQL::Postgres` shows Postgres alone.

- **Top-level deck = a subject the user sits down to study**: `Spanish`, `Java`, `SQL`, `React`, `Linux`. It may start with a single topic: Git worktrees go into `Git`, so that the next Git topic finds its place.
- **Subdeck = a part of that subject**, when it has enough cards or could be studied alone: `SQL::SQLite`, `Java::Quarkus`, `Java::Hibernate`. Test: when studying the parent, would this card be welcome? If not, it isn't a subdeck. Don't make one for a handful of cards.
- **A card lives in one deck only.** When it could fit two, ask which subject the *answer* teaches. An N+1 problem caused by a Hibernate setting → `Java::Hibernate`; the index that makes the query fast → `SQL`. Tag it with the other subject.
- **Fronts still name their subject** ("Postgres: ..."), since cards from sibling subdecks appear together.

A card in the wrong place can be moved, and keeps its review history: `move 'SQL::Postgres' ID [ID ...]`, then the same with `--apply`.

## Topics: always

Give every card one topic tag, `subject::topic`, in lower case with hyphens: `java::classes`, `java::threads`, `spanish::past-tenses`. Add a second one only if it truly belongs to both.

- About 5-12 topics for a subject. A topic with two cards is too narrow; one with half the deck is too wide.
- Words of a language are one topic, `greek::vocabulary`, however many there are.
- Run `decks` first and reuse the existing tags. `java::thread` next to `java::threads` splits the topic.
- Themes that cut across subjects (`concurrency`, `security`, `gotcha`, a project name) may be added next to the topic. The user can study a theme across decks with Tools > Create Filtered Deck and a search such as `tag:security`.

**Don't turn topics into subdecks.** When only thread cards appear, the user knows every answer is about threads and can guess. Meeting topics mixed forces them to recognize what a question is about, as in real life. The Anki manual advises against such small decks for this reason.

Studying one topic alone is fine now and then, before an interview or an exam, or to repair a weak area: click the deck, then Custom Study > Study by card state or tag. Afterwards go back to the whole deck.

## Levels: only when order matters

A level says **what must be understood first**, not how hard a card feels. Its one job is to put new cards in a sensible order. After the first few reviews Anki knows from the user's own answers how hard each card is for them, which is better than any label. So levels never decide what is reviewed.

| Subject | Levels? | How |
|---|---|---|
| Programming, databases, systems | Yes | `level::1-basic`, `level::2-intermediate`, `level::3-advanced` |
| Maths, physics, chemistry | Yes | The same, by what builds on what |
| Languages | Yes | `level::a1` to `level::c1`: grammar as in the official syllabus (`language-course.md`), words by how common they are |
| A textbook | No | Chapter order does the job (`book::name::ch03`) |
| Medicine, law | Rarely | Group by system or area; for an exam, tag what is asked most |
| History, geography, names, vocabulary of one field | No | No fact depends on another |
| A few cards from a bug or an article | No | Learn them now, while they are fresh |

Skip levels as well when a deck has fewer than about 30 new cards waiting: the user will see them all within days.

**What the levels mean in a technical subject**
- **1-basic**: other cards make no sense without it. "What does `synchronized` guarantee?"
- **2-intermediate**: needed to work with the subject week to week. "Why can `i++` lose updates between threads?"
- **3-advanced**: internals, rare traps, tuning. "What does the happens-before rule say about `volatile`?"

**Assigning them.** Compare cards with each other ("which of these two must come first?") instead of judging each alone; that is more reliable. Judgements of difficulty are only roughly right, even from experts, so treat levels as a draft and let the user correct them. Don't force a balance such as 10-20-20. Never tag a card advanced only because its wording is hard: fix the wording.

**The user's own level matters more than the label.** Someone who works with Java every day doesn't need the basic cards at all. Ask, and leave them out. For beginners, use more hints, more examples and smaller steps; for advanced users, use plain questions and real situations.

## Putting new cards in order

Anki shows new cards in the order they were added. So list basic cards first in the JSON file. When basics are added later than advanced ones, put the waiting cards in order:

```bash
python3 "<skill-dir>/scripts/anki.py" order 'Java'           # preview
python3 "<skill-dir>/scripts/anki.py" order 'Java' --apply
```

It sorts only cards not yet studied, by level tag; cards without a level come first, and the order within a level stays. Subdecks are each sorted on their own, since Anki takes new cards from the parent deck first and then from each subdeck in alphabetical order.

Within a level, alternate topics that are easily confused rather than adding them in long blocks. In a study of Spanish past tenses, alternating the two while learning and mixing them at random in practice worked better than one tense at a time.

## Seeing how a subject stands

```bash
python3 "<skill-dir>/scripts/anki.py" overview 'Java'
```

It counts cards per topic and level: new, learning, young, known (next review at least 21 days after the last) and struggling (forgotten three times or more). Use it when the user asks how they are doing, what is missing or what to study next:

- Many **struggling** in one topic: the topic isn't understood, or its cards get mixed up. Explain it again and fix the cards before adding more.
- **Known** basics with few advanced cards: ready to go deeper.
- Advanced cards with no basics: a gap, unless the user already knows the basics.
- An untagged pile: suggest topics, and add them once the user agrees.

Small numbers say little; don't draw conclusions from a handful of reviews.

## Tagging existing cards

```bash
python3 "<skill-dir>/scripts/anki.py" tag 'java::threads' ID [ID ...]
python3 "<skill-dir>/scripts/anki.py" untag 'misc' ID [ID ...]
```

Show the user the plan first when it touches more than a few cards. Tags belong to the note, so both directions of a reversed card share them.
