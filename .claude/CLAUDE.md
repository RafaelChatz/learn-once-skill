# Working on this project

Two plugins in one repository:

- `plugins/learn-once`: the skills `flashcards` and `second-brain`. This folder is what Anthropic's directory checks, and what people get when they install it, so everything it needs is inside.
- `plugins/learn-once-links`: an optional add-on with the skill `study-links`, only on GitHub. It fetches YouTube and Instagram links.

**Nothing in `plugins/learn-once` may fetch from YouTube or Instagram.** Both sites forbid it without permission, and the directory's [policy](https://support.claude.com/en/articles/13145358-anthropic-software-directory-policy) (3.F) wants software to connect only to what its developer owns or controls. `references/links.md` says what to do with such a link: load `study-links` if it is there, otherwise ask for the text. A test checks this. The add-on has no `dependencies` entry on purpose: someone who has the main plugin from the directory would get it a second time.

In `learn-once`, paths below are from `plugins/learn-once/`. The two skills work alone and together: with both, a request to learn a topic gives a tutorial and cards. The steps for that are only in `skills/second-brain/SKILL.md` ("Tutorial and cards together"); `flashcards` points there.

## Shared files

Each skill must work alone, and plugins may not contain symbolic links, so the files both need exist twice. **Change them in `plugins/learn-once/skills/flashcards`, then run `python3 tools/share.py`**, which has the list. A test checks that they are the same.

`study.py` keeps everything in one SQLite database (`references/database.md`; a test compares the guide with the real tables). A new version of it gets a step in `STEPS`, never a change to an old one. A new feature that could annoy someone gets a switch in `FEATURES`.

## How the skills are written

From the official guides ([best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices), [Claude Code](https://code.claude.com/docs/en/skills), [agentskills.io](https://agentskills.io/skill-creation/best-practices)) and from our own trials:

- `SKILL.md` stays under 5,000 tokens (about 18,000 characters) and holds what every request needs, the most important first. In a long conversation Claude Code keeps only the first 5,000 tokens.
- Everything else goes in a guide in `references/`, linked straight from `SKILL.md` with **when** to read it. If a guide must always be read, make that a numbered step: guides only listed in a table were skipped in a trial.
- The description says what the user wants, not how the skill works, in at most 1,024 characters and without a colon followed by a space.
- In `SKILL.md`, write script paths as `"${CLAUDE_SKILL_DIR}/scripts/..."`. In the guides it isn't filled in, so they say `<skill-dir>`.
- No `allowed-tools`: with it, Claude Code asks before loading the skill, and if that is refused Claude works without it.
- Show the form of an answer as a template, and put surprises under "Gotchas".
- The page format of `second-brain` is the same for every app; the script translates. What only one app has goes in that app's guide.
- Open the source before putting a figure or claim in an `evidence.md`. Search summaries have been wrong.

## Tests

Run them from this folder, at the same time to save time. They use throwaway data and never the user's own.

| Test | When |
|---|---|
| `python3 tests/test_study.py` | Always. Also checks the shared files and the database guide |
| `uv run --no-project --with anki python tests/test_anki.py` | `anki.py` changed |
| `python3 tests/test_brain.py` | `brain.py` changed |
| `python3 tests/test_media.py`, `test_language.py`, and for the add-on `test_youtube.py`, `test_instagram.py` | Those scripts changed. `live` after `test_language.py` or `test_youtube.py` asks the real sites |
| `uv run --no-project --with aqt==26.11 --with pyqt6 --with pyqt6-webengine python tests/test_real_anki.py` | Against the real Anki, in a throwaway profile (use the installed version) |
| `uv run --no-project --with grpcio-tools python tests/test_real_anytype.py` | Against the real Anytype engine; Anytype must be installed. After an update, set `VERSION` in `anytype_engine.py` |
| `tests/look_in_obsidian.sh FILE`, `python3 tests/look_in_anytype.py FILE` | How a page looks in the app, for example `tests/drafts/isolation-levels.md` |
| `claude plugin validate --strict FOLDER`, for `.` and each folder in `plugins/` | The plugin files or a skill's header changed |

`tests/trials/` holds example requests. `python3 tests/trials/try.py` lists them, and `try.py NAME` tries one in a fresh Claude session. Each uses up the user's limit, so run only the few that a change affects. Set `CLAUDE_CONFIG_DIR` in anything that runs `switch offers`, or it changes the real `~/.claude/CLAUDE.md`. `tests/samples/` has source texts with notes on what good cards look like, and `tests/drafts/` what was made from them.

## With every change

1. Update the READMEs in the same commit when the change affects them. The one at the top says what the plugins are and how to install them, the one of each plugin how to use it, the ones in the skills only what is special to that skill. Nothing twice.
2. Read `SKILL.md` and the changed guide once more for contradictions between files.
3. A release needs a higher `version` in the `.claude-plugin/plugin.json` of the plugin that changed, and a line in `CHANGELOG.md`, or users keep the old copy.

## What was learned about Obsidian (1.16.2)

- `SQL::Postgres` in a property is shown as a dead web link, so files say `SQL/Postgres`. The script translates both ways.
- Links go by file name, never by alias.
- A table needs an empty line above it.
- New files and changes from outside show up within two seconds.
- The CLI's `rename` waits for a question on the screen unless "Automatically update internal links" is on, and always reports success. That's why the skill leaves renaming to the user.

## What was learned about Anytype (0.57.7, engine v0.51.7)

- **Don't use API v1 for page text.** Reading a page and writing it back damages it more each time: tables are copied into lists, backslashes pile up, code loses its language. v2 edits single blocks.
- v2 shortens space ids when there are several spaces; `ids=full` is needed for links.
- It nests list items too deep when they are indented by 4 spaces, and misreads code blocks deep in lists. `reindent` and `check` handle this.
- Folded answers, callouts, Mermaid and `$$` formulas can't be sent as Markdown, only as blocks. `pieces` splits a page into both.
- A page link with a `spaceId` works but isn't counted as a link, so there is no backlink. Page links go without it, links for Anki with it. Backlinks appear up to 10 seconds later.
- Web addresses in a text property can't be clicked, so sources are a section on the page.
- The permission window starts at "Read only".
- The makers are replacing Anytype by "Anytwo". Look at [its news](https://community.anytype.io/t/anytwo-and-the-future-of-anytype/31235) before bigger work on Anytype, and correct `references/anytype.md` if it has changed.
- A connection request stays open for 3 minutes, a code for 5. At most 10 requests per run of the app, and Deny blocks the caller until a restart.
