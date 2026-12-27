<p align="center">
  <img src="plugins/learn-once/.claude-plugin/icon.png" width="120" alt="Learn Once icon: an open book on a stack of cards">
</p>

# Learn Once Skill

Study skills for [Claude Code](https://claude.com/claude-code) that help you understand something, and then not forget it. You get a short tutorial in **Obsidian** or **Anytype**, and **Anki** flashcards that link back to it.

> **You:** Teach me Postgres isolation levels from this article.
>
> **Claude** reads it, checks the facts, and shows you a one-page tutorial and 7 cards. You say yes, and they are saved.

There are two skills, `second-brain` for tutorials and `flashcards` for cards. They work together, and each also works alone.

## What you need

- Claude Code, Git and Python 3.9 or newer, on the same computer as your study apps
- For cards: [Anki](https://apps.ankiweb.net)
- For tutorials: [Obsidian](https://obsidian.md) **or** [Anytype](https://anytype.io) (the desktop app)
- For PDF books: the `poppler-utils` package

Tested on Linux only, not yet on macOS or Windows.

## Install

In a terminal:

```bash
claude plugin marketplace add RafaelChatz/learn-once-skill
claude plugin install learn-once@learn-once
```

The first line tells Claude Code to look in this GitHub repository, and the second installs the plugin from it. Then start a new Claude Code session.

To update later: `claude plugin marketplace update learn-once`, then `claude plugin update learn-once@learn-once`.

## Set up your apps

- **Anki**: open **Tools > Add-ons > Get Add-ons**, enter `2055492159` (AnkiConnect), and restart Anki. Keep Anki open while Claude adds cards.
- **Obsidian**: tell Claude: *"Use a Study folder in my Obsidian vault for my second brain."* If the folder doesn't exist yet, Claude offers to create it.
- **Anytype**: open it and tell Claude: *"Connect my second brain to Anytype."* Then [allow access in Anytype](plugins/learn-once/skills/second-brain/README.md#connect-anytype).

## Use it

Ask in your own words, for example:

- "Teach me Java threads"
- "Make flashcards from chapter 3 of ~/Books/postgres.pdf"
- "Add Docker to my list"
- "What should I learn next?"
- "From now on, only flashcards"

You get one lesson at a time, and Claude is told to show it to you before saving. AI makes mistakes, so read it before you say yes.

**[Everything else it can do](plugins/learn-once/README.md)**

## YouTube and Instagram links

Without an add-on, you paste a video's transcript or send screenshots of a post. The optional add-on [`learn-once-links`](plugins/learn-once-links/) gets the text from the link instead. Both sites forbid automated access without their permission, so read [its page](plugins/learn-once-links/README.md) before you install it.

## Only one of the skills?

Copy just its folder:

```bash
git clone https://github.com/RafaelChatz/learn-once-skill.git
mkdir -p ~/.claude/skills
cp -r learn-once-skill/plugins/learn-once/skills/flashcards ~/.claude/skills/      # or second-brain
```

---

[What changed](CHANGELOG.md) · [Run the tests](tests/README.md) · [MIT license](LICENSE)
