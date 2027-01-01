# Learn Once: how to use it

Two skills for [Claude Code](https://claude.com/claude-code): [`second-brain`](skills/second-brain/README.md) writes short tutorials in **Obsidian** or **Anytype**, and [`flashcards`](skills/flashcards/README.md) makes **Anki** cards that link back to them.

Not installed yet? See [what you need, how to install it and how to set up your apps](https://github.com/RafaelChatz/learn-once-skill#what-you-need).

## What to say

Use your own words. These are examples:

| You want to | Say something like |
|---|---|
| Learn a topic | "Teach me Java threads" |
| Learn from an article | "Make a lesson from this article: https://..." |
| Learn from a book | "Make flashcards from chapter 3 of ~/Books/postgres.pdf" |
| Learn from a video or post | "Make a lesson from this", with the transcript or screenshots ([how](#videos-and-posts)) |
| Combine sources | "Make a lesson from chapter 7 and this article: https://..." |
| Remember a fix | "Help me remember this bug" |
| Start a language | "Teach me Spanish from zero, I speak Greek and English" |
| Go on | "Next", "Do the Git lesson", "Continue the book", "What should I learn next?" |
| Understand it better | "I don't get the example on isolation levels" |
| Check what was made | "Check the cards from chapter 3 against the book" |
| See your progress | "How am I doing in Java?" |
| Repair cards | "Fix the cards I keep forgetting" |

**To remember more:** read the page, answer "Check yourself" without looking, write "My notes" in your own words, and then study the cards.

## How it works

- **One lesson at a time.** A big subject becomes a plan on your list, and a book is done part by part. Claude remembers where you stopped, also in a new conversation.
- **Send a source once.** Claude saves the link and what it took from it. When several sources say the same, you get it once, and Claude tells you when they contradict each other.
- **Lessons know each other.** A new lesson links to what you already have instead of explaining it again. "Tidy up my lessons" looks for overlaps.
- **Languages follow a course** based on a free textbook and an official syllabus. Reading, listening and talking stay up to you.
- **It learns how to explain things to you.** Say "I don't get it" for a different explanation. Claude remembers what helped. To see or change that, ask "What do you know about how I learn?"
- **Say what it's for, if you like:** "Teach me SQL indexes, I'm building an online shop", "I know Python already", "I only want to follow the news". Claude tells you what that changes and remembers it, for one lesson or a whole subject. Tell it when that is over.

## Your list

- **Add things as you meet them:** "Add to my list: hashmap, second highest in sql, what is a CDN". Claude sorts them into lessons under a main subject, so "git worktrees" goes into Git, ready for more. What is too big for one lesson is split. If something isn't clear, Claude asks at the end, with a suggestion, and adds it once you answer.
- **Use notes you already have:** "Add what's on my Finance page to my list". Claude picks the subject of each thing by what it is about, not by the name of the page, and changes nothing in your notes.
- **Bring your own plan:** "Add a lesson on running a web shop, with chapters on payments, returns, taxes and others". Your chapters stay as you named them, and Claude adds a chapter only where a source shows that it's needed, marked so that you can remove it. If you had something already, in your list, cards or tutorials, it tells you instead of adding it twice.
- **Add a link for later**, and Claude reads it right away, so the lesson is prepared even if the page disappears.
- **Use it:** "What's on my list?", "Do Docker next", "Take Docker off the list", "Combine what belongs together", "Check my list for mistakes", "I have 10 minutes, you choose".

## Your choices

Say it once and it counts for later conversations too.

**What you get:** "For Java I only want tutorials", "From now on I want both". With "just this once", it isn't remembered.

**How much at once:** "Smaller lessons from now on", "Do more at once". If your model skips things or makes mistakes, go smaller.

| Lesson size | Cards or pages in one go |
|---|---|
| Small | About 3-5 cards or a short page |
| Normal (at first) | About 5-10 cards or one page |
| Large | About 10-20 cards or two pages |

**How it should be:** "Shorter answers from now on".

**What is on or off:** "Show my settings", "No more tidy-up reminders".

| Feature | At first |
|---|---|
| Remember which explanations work for you | on |
| Ask a small question after explaining something again | on |
| Remind you to look for overlaps after 8 new lessons | on |
| Read links right away when you save them for later | on |
| Put a link to the tutorial on each card | on |
| Offer to save something for study after a coding task (adds a few marked lines to `~/.claude/CLAUDE.md`) | off |

## Videos and posts

This plugin doesn't open YouTube or Instagram links, because both sites forbid automated access without their permission. Give Claude the text instead:

- **A YouTube video**: click **...more** below the video, then **Show transcript**. Copy all of it, with the times, and paste it with the link. Then cards can link to the right moment.
- **A post**: send screenshots, or paste the caption.
- **A video you saved**: give Claude the file. This needs [`whisper-ctranslate2`](https://github.com/Softcatala/whisper-ctranslate2) to hear what is said (`uv tool install whisper-ctranslate2`), and `ffmpeg` to look at the screen.

A separate, optional add-on gets the text from a link by itself: [Learn Once Links](https://github.com/RafaelChatz/learn-once-skill/tree/main/plugins/learn-once-links).

## Is it safe?

- **Nothing is deleted**, neither cards nor pages. Claude is told to show you what it will save and to ask first.
- **Old versions are kept** when it rewords cards, changes deck options or changes a page. Your list is backed up once on each day you use it, and the last 7 backups are kept.
- **Your list, choices and sources stay on your computer**, in `~/.local/share/study-skills/study.db` ([what is in it, and how to back it up](skills/flashcards/references/database.md)). What Claude reads from your notes, cards and sources is sent to Claude, like everything else in Claude Code.
- **Online, the scripts only ask** Wiktionary, Tatoeba and a word-frequency list on GitHub, for languages. Claude also opens web pages when you send a link or it checks facts.

AI makes mistakes, so read with a critical eye. The research behind the advice: [cards](skills/flashcards/references/evidence.md), [tutorials](skills/second-brain/references/evidence.md).

## If something doesn't work

- **Claude answers without the skills**: name one, for example "use the flashcards skill".
- **Claude Code asks for permission to run a script**: that is normal. For `study.py`, which only keeps your list and choices, you can choose not to be asked again. For `anki.py` and `brain.py`, keep the question if you want to see every change.
- Problems with [Anki](skills/flashcards/README.md#if-something-doesnt-work) or [Obsidian and Anytype](skills/second-brain/README.md#if-something-doesnt-work).

## License

[MIT](LICENSE)
