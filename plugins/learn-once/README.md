# Learn Once

Two skills for [Claude Code](https://claude.com/claude-code) that help you understand something, and then not forget it. **Learn it once, review it a little, keep it.**

| Skill | What it does |
|---|---|
| [`second-brain`](skills/second-brain/) | Writes short tutorials in **Obsidian** or **Anytype**, to understand a topic |
| [`flashcards`](skills/flashcards/) | Makes good **Anki** cards, to remember it |

Ask once and you get both: a tutorial, and cards that link back to it. Each skill also works alone.

> **You:** Teach me Postgres isolation levels from this article.
>
> **Claude** reads it, checks the facts, and shows you a one-page tutorial and 7 cards. You say yes, and they are saved.

It works with articles, books (PDF), video transcripts, screenshots, your notes, your code, or just a question. It makes a few good cards instead of many weak ones, takes big subjects one lesson at a time, and shows you everything before saving.

## What you need

- Claude Code, Git and Python 3, on the same computer as your study apps
- For cards: [Anki](https://apps.ankiweb.net) with the [AnkiConnect](https://ankiweb.net/shared/info/2055492159) add-on
- For tutorials: [Obsidian](https://obsidian.md) **or** the [Anytype](https://anytype.io) desktop app
- Optional, for PDFs: `pdftotext` and `pdftoppm`, from the `poppler-utils` package
- Optional, for videos you saved: [`whisper-ctranslate2`](https://github.com/Softcatala/whisper-ctranslate2) to hear what is said (`uv tool install whisper-ctranslate2`), and `ffmpeg` to look at the screen

Tested on Linux with Anki 26.11, Obsidian 1.16.2 and Anytype 0.57.7. macOS and Windows haven't been tested.

## Set up

In a terminal:

```bash
claude plugin marketplace add RafaelChatz/learn-once-skill
claude plugin install learn-once@learn-once
```

Then start a new Claude Code session, and set up the apps you use:

- **Anki**: open **Tools > Add-ons > Get Add-ons**, enter `2055492159`, and restart Anki. Keep Anki open while Claude adds cards.
- **Obsidian or Anytype**: follow [the short steps](skills/second-brain/README.md#connect-your-app).

## Use it

Ask in your own words:

| You want to | Say something like |
|---|---|
| Learn a topic | "Teach me Java threads" |
| Learn from an article | "Make a lesson from this article: https://..." |
| Learn from a video | "Make a lesson from this video", with its link and the pasted transcript ([how](#videos-and-posts)) |
| Learn from a book | "Make flashcards from chapter 3 of ~/Books/postgres.pdf", later "Continue the book" |
| Learn from a post | "Make a lesson from these screenshots" |
| Combine sources | "Make a lesson from chapter 7 and this article: https://..." |
| Remember a fix | "Help me remember this bug" |
| Start a language | "Teach me Spanish from zero, I speak Greek and English" |
| Save something for later | "Add this video to my list", "What's on my list?" |
| Go on | "What should I learn next?" |
| Understand it better | "I don't get the example on isolation levels" |
| Check what was made | "Check the cards from chapter 3 against the book" |
| See your progress | "How am I doing in Java?" |
| Repair cards | "Fix the cards I keep forgetting" |

To get the most out of it: read the page, answer "Check yourself" without looking, write "My notes" in your own words, and then study the cards. Studies suggest that people learn less when AI does all the note-taking, so that part is left to you.

More about each skill: [flashcards](skills/flashcards/README.md), [second-brain](skills/second-brain/README.md).

## Your choices and your list

**Choose what you get.** Say it once and Claude remembers it, also in new conversations:

- "For this lesson, only flashcards"
- "For Java I only want tutorials"
- "From now on I want both"
- "Just this once, only cards" (this one isn't remembered)

**Big subjects go step by step.** Ask for "Java flashcards", and Claude makes a plan of lessons, puts it on your to-do list, and starts with the first one. Say "next" to go on.

**Note things as you meet them.** Send a messy list ("hashmap, second highest in sql, what is a CDN"), and Claude sorts it into lessons. New words go in one list per language. When you start a lesson, it teaches the whole topic and includes what you noted. If you want only that one thing, say "just HashMap". What Claude doesn't understand goes under "Unknown", until you explain it or remove it.

**Ask what to do next.** "What should I learn next?" or "I have 10 minutes, you choose". Claude knows which lessons build on others and recommends one, with the reason.

**Combine lessons.** "Combine what belongs together on my list" makes the list shorter without losing anything you noted.

**Save things for later.** "I also want to learn Docker some time", "What's on my list?", "Do Docker next", "Take Docker off the list".

**Choose how much you get at once.** Say "smaller lessons from now on" or "do more at once". You see best what your model handles well: if it skips things or makes mistakes, go smaller.

| Lesson size | Cards or pages in one go |
|---|---|
| Small | About 3-5 cards or a short page |
| Normal (at first) | About 5-10 cards or one page |
| Large | About 10-20 cards or two pages, worked out one part after the other |

**Switch features on and off.** Say "show my settings", or just "no more tidy-up reminders". It counts for both skills and for later conversations:

| Feature | At first |
|---|---|
| Remember which explanations work for you | on |
| Ask a small question after explaining something again | on |
| Remind you to look for overlaps after 8 new lessons | on |
| Read links right away when you save them for later | on |
| Put a link to the tutorial on each card | on |
| Offer to save something for study when a coding task taught you something | off |

The last one adds a few marked lines to your `~/.claude/CLAUDE.md`, because the skills aren't running while you code. Switching it off takes only those lines out. Checking facts and showing you things before saving them can't be switched off.

**Nothing is explained twice.** Claude remembers which lesson explains what. When a new lesson touches something you already have, it links to it, or suggests moving it if it fits better in the new one. After every 8 new lessons it offers to look for overlaps. You can also ask: "tidy up my lessons", "where did I learn about hashing?"

**Books and long videos go part by part.** "Make flashcards from this book" makes one good part, not the whole book, and remembers where it stopped. Later, also in a new conversation, say "continue the book".

**Send a link once.** Claude saves every video, post, article and book you give it, with the place where you stopped. So "continue the threads video" needs no link, also weeks later.

**Lessons get prepared.** Add a link to your list, and Claude reads it right away and saves what it teaches with the right lesson, together with the text and pictures. When you want the lesson, everything is ready, even if the page is gone. For a long book it prepares the next few lessons, not all of it.

**The same thing from many sources stays one thing.** When a new post, video or book says what you already have, Claude only notes that it agrees. It adds what is new, also to a finished lesson, shows where sources contradict each other, and looks up who is right.

**Languages follow a real course.** Claude looks for a free, legal textbook and the official syllabus, picks one of each, and plans lessons of five kinds: sounds, phrases, words, grammar and practice. A grammar page compares with a language you already speak. Every word is looked up in a dictionary first. Reading, listening and talking stay up to you, and they matter as much as the cards.

**Combine sources.** "Make a lesson from chapter 7 of this book and this video" gives one lesson from both. Claude tells you when they contradict each other. You can also add a source to a lesson you already have.

**It learns how to explain things to you.** Say "I don't get it", and Claude explains that part in a different way and checks with a small question. It remembers what made it clear: a comparison, small steps, an example first. When something helps you several times, it asks whether to always do it. Ask "what do you know about how I learn?" to see, change or remove it.

**Check what was made.** "Check the cards from chapter 3 against the book" looks for mistakes and gaps. "Improve them, the answers are too long" uses your feedback. Wishes such as "shorter answers from now on" are remembered.

Your choices, the list, your sources and what was taken from them, your feedback, your switches, what made things clear to you and what each lesson explains are in a small database on your computer, `~/.local/share/study-skills/study.db`. Nothing to install. [`database.md`](skills/flashcards/references/database.md) describes what is in it, and how to back it up.

## Is it safe?

- **Nothing is deleted**, neither cards nor pages, and Claude is told to show you what it will save and to ask first.
- **Old versions are kept** when it rewords cards, changes deck options or changes a page.
- **Your list and settings stay on your computer.** What Claude reads from your notes, cards and sources is sent to Claude, like everything else in Claude Code.
- **What it asks online:** Wiktionary, Tatoeba and a word-frequency list on GitHub for languages, and web pages when you send a link or Claude checks facts. The scripts connect to nothing else, except the study apps on your own computer.

AI makes mistakes, so read with a critical eye. Each skill's page has the details.

## Videos and posts

This plugin doesn't open YouTube or Instagram links itself, because both sites forbid automated access without their permission. Give Claude the text instead:

- **A YouTube video**: click **...more** below the video, then **Show transcript**. Copy all of it, with the times, and paste it with the link. Then cards can link back to the right moment. Automatic captions contain mistakes, which is why Claude is told to check facts before they become cards.
- **A post**: send screenshots, or paste the caption.
- **A video you saved**: give Claude the file. It writes down what is said, and looks at the screen when code or a diagram is shown.

There is a separate, optional add-on that gets the text from a link by itself. It isn't part of this plugin: see [Learn Once Links](https://github.com/RafaelChatz/learn-once-skill/tree/main/plugins/learn-once-links).

## What's inside

Each skill has `SKILL.md` (the main instructions), `references/` (guides) and `scripts/`.

The scripts are plain Python and also run by hand: `anki.py` (Anki), `brain.py` (Obsidian and Anytype), `study.py` (your choices, list and sources), `media.py` (videos you saved) and `language.py` (dictionary, example sentences, word frequency). The research behind the advice, and how solid it is: [cards](skills/flashcards/references/evidence.md), [tutorials](skills/second-brain/references/evidence.md).

## If something doesn't work

- **Claude answers without the skills**: name one, for example "use the flashcards skill". The smallest model, Haiku, doesn't always start them by itself.
- **Claude Code asks for permission to run a script**: that is normal. For `study.py`, which only keeps your list, you can choose not to be asked again. For `anki.py` and `brain.py`, keep the question if you want to see every change.
- Problems with [Anki](skills/flashcards/README.md#if-something-doesnt-work) or [Obsidian and Anytype](skills/second-brain/README.md#if-something-doesnt-work).

## License

[MIT](LICENSE)
