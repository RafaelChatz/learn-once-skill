<img src="plugins/learn-once/.claude-plugin/icon.png" width="120" alt="Learn Once icon: an open book on a stack of cards">

# Learn Once Skill

Study skills for [Claude Code](https://claude.com/claude-code) that help you understand something, and then not forget it: short tutorials in **Obsidian** or **Anytype**, and **Anki** flashcards that link back to them. **Learn it once, review it a little, keep it.**

> **You:** Teach me Postgres isolation levels from this article.
>
> **Claude** reads it, checks the facts, and shows you a one-page tutorial and 7 cards. You say yes, and they are saved.

**[How to use it, and everything it can do](plugins/learn-once/README.md)**

## Two plugins

| Plugin | What it does |
|---|---|
| [`learn-once`](plugins/learn-once/) | The skills themselves: `flashcards` and `second-brain`. This is all you need |
| [`learn-once-links`](plugins/learn-once-links/) | Optional add-on: gets the text of YouTube videos and Instagram posts from their links, so that you don't have to paste it. Read [its page](plugins/learn-once-links/README.md) first: both sites forbid automated access without their permission |

## Install

In a terminal:

```bash
claude plugin marketplace add RafaelChatz/learn-once-skill
claude plugin install learn-once@learn-once
```

The first line tells Claude Code to look in this GitHub repository, and the second installs the plugin from it. Then start a new Claude Code session and [set up your apps](plugins/learn-once/README.md#set-up). The add-on, if you want it:

```bash
claude plugin install learn-once-links@learn-once
```

**Only one of the skills?** Copy just its folder:

```bash
git clone https://github.com/RafaelChatz/learn-once-skill.git
mkdir -p ~/.claude/skills
cp -r learn-once-skill/plugins/learn-once/skills/flashcards ~/.claude/skills/      # or second-brain
```

## What's inside

```
plugins/learn-once/         the main plugin
plugins/learn-once-links/   the optional add-on
tests/                      tests for the scripts, and trials with real requests
tools/share.py              copies the files both main skills use from one to the other
.claude-plugin/             makes the plugins installable with the commands above
```

What changed: [CHANGELOG](CHANGELOG.md).

## License

[MIT](LICENSE)
