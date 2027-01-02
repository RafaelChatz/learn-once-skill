# Changelog

## Not released yet

- Add things to your list from your own pages or notes. Each gets the subject it is really about, whatever the page is called.
- When it isn't clear what you mean, Claude asks at the end of its answer, one question for each thing with a suggestion, and adds it only after you answer. Before, it went on the list under "Unknown".
- Something too big for one lesson is split into parts when it goes on your list.
- A fixed bug gives 3-6 cards instead of 1-3, with what you had to know to avoid it.
- Say why or for what you learn something, and the lesson fits it: what is in it, the examples, the depth. Claude says what it changed and remembers it until you say it's over.
- New to a whole field? The first lesson is the big picture. Something you name as an example gets a place in the plan, but isn't automatically the start.
- When you start a subject or ask for a single topic, Claude reads your whole list for related lessons under other subjects (Docker when you start Linux), links them, puts them in order and tells you. Before, it mostly found lessons with the same words.
- If a lesson depends on your company, exam or course, Claude may ask for its name, which is optional, and looks it up instead of asking you to explain it. The name of an employer, client or school stays off your cards and list.
- When a tutorial and its cards both have to wait until they can be saved, both are remembered. Before, the second replaced the first on your list.
- For contributors: `tests/trials/compare.py` makes the same cards with and without the skill, or with an older version, and shuffles them for judging.

## 0.2.1 (2026-12-27)

- Bring your own lesson plan: name the chapters you want, and Claude adds what is missing if a source shows that it's needed, marked as its own.
- Before something goes on your list, it is compared with your list, finished lessons, cards and tutorials, so that nothing is taught twice.
- "Combine my list" starts the skills by itself again, and "do the Java lesson" with only loose notes on the list plans the subject first.
- Tutorials name only sources that were really opened, and Claude opens some even when you only name a topic. Before, pages could list addresses from memory.
- Changes to a page are shown before they are saved, also small ones you asked for.
- "Check my list" looks for mistakes: old lesson numbers, a missing order, lessons that are too big, things noted twice.
- One narrow topic, such as "git worktrees", goes under its main subject (Git) from the start, ready for more. "Do the Git lesson" starts the skills more reliably.
- Your list is backed up every day you use it (the last 7 are kept), and a changed note says what got lost.
- When a plan replaces a lesson such as "Docker", what had to wait for it still waits. "Do this first" takes along what the lesson needs.
- A finished lesson with a page and cards no longer says "only cards", and a plan's goal no longer shows up at other topics.
- Needs Python 3.9 or newer (this was always so, but it wasn't written down).
- For contributors: `tests/all.py` runs every check, `tests/newcomer.py` plays a new user, and `tests/README.md` explains both.

## 0.2.0 (2026-12-26)

- Choose the lesson size: small, normal or large.
- With both Obsidian and Anytype installed, the skill asks once which one to use.

## 0.1.0 (2026-12-26)

- First version as one project: the skills `flashcards` and `second-brain`, which were separate before.
- Reading YouTube and Instagram links is now a separate, optional plugin, `learn-once-links`. Without it, paste the transcript or send screenshots.
