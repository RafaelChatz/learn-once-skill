# Flashcards for Anki

Part of [Learn Once](../../README.md), which has the list of things to say and what both skills share.

It writes few, clear cards instead of many weak ones, shows them to you before adding anything, and sorts them into the right decks.

> **You:** Help me remember this bug: two equal `Integer` ids compared with `==` were false in production.
>
> **Claude drafts:**
> **Q:** Java: `Integer a` and `b` hold the same number. `a == b` is true for 100 but false for 1000. Why?
> **A:** `==` compares objects, and only small values share one cached object

## Also for the cards you have

| You want to | Say something like |
|---|---|
| Repair cards | "Fix the cards I keep forgetting" |
| Tidy up | "Move these cards to SQL" |
| Change settings | "Set Spanish to 10 new cards a day" |
| See your progress | "How am I doing in Java?" |

Study in Anki as usual, and press Sync to get new cards on your phone.

## How cards are organized

- **Decks are subjects.** Studying `Spanish` never shows Java. Studying `SQL` also shows `SQL::Postgres`.
- **Tags are topics**, such as `java::threads`, so you can see which topics are weak.
- **Levels** (basic, intermediate, advanced, or A1 to C1 for languages) decide what you learn first, only in subjects that build up step by step.

## Is it safe for my collection?

- It never deletes cards.
- It syncs only when you ask.
- Claude is told to ask before adding or changing anything. If you tell it to add cards straight away, it does.
- When it rewords cards or changes deck options, it saves the old version first.

Still, make a backup before big changes: **File > Export** in Anki. And read the cards before you accept them, since AI can make mistakes.

## If something doesn't work

- **"You need to open the Anki app"**, but it is open: check that the AnkiConnect add-on is installed.
- **New cards don't show up**: you may have reached today's limit of new cards for that deck.
- **An edit disappeared**: close Anki's card browser while Claude edits cards.
