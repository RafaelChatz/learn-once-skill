# Obsidian: setting up and using it well

For Obsidian 1.16 (December 2026). What the app does comes from its [documentation](https://obsidian.md/help). How to organize is experience and opinion, marked as such.

Contents: strengths and weaknesses · connecting · organizing · writing for Obsidian · features to use · renaming and moving · phone and backup

## Strengths and weaknesses

| Strong | Weak | What to do about it |
|---|---|---|
| Notes are plain Markdown files on the user's computer. They work offline and in other programs | Nothing is backed up by itself | Set up a backup (below) |
| Links between notes, with backlinks and previews | Links don't make themselves | Every page links to what it builds on |
| Free, without an account | Sync between devices is a paid add-on, or something to set up | See "Phone and backup" |
| Very flexible, thousands of plugins | Easy to spend the time on the system instead of on studying | Start with the setup below. Change it only when something can't be found |
| Fast search and quick opening by name | No spaced repetition built in | That is Anki's job |

If the user starts asking for themes, plugins or a new folder system before there are about 20 pages, say kindly that it can wait. Users with years of experience give the same advice: start simple.

## Connecting

Obsidian needs no key, no plugin and doesn't have to be open.

```bash
python3 "<skill-dir>/scripts/brain.py" status                                  # lists the vaults it finds
python3 "<skill-dir>/scripts/brain.py" use obsidian '/path/to/vault/Study'
```

- Use the vault the user already has. Suggest a folder in it, such as `Study`, so that private notes stay out of searches. The folder must exist; ask before creating it.
- No vault yet: they choose **Create new vault** in Obsidian, or you use any folder and they choose **Open folder as vault** later.
- Don't make a vault per subject, or a vault inside a vault: links don't work between vaults.
- Never write in the `.obsidian` folder. It holds the user's settings.

## Organizing

Each tool has one job. Using two for the same thing is what makes a vault messy.

| Tool | Its job here | Example |
|---|---|---|
| Folder | The subject, one place per page. The same as the Anki deck, at most two levels | `Study/SQL/Postgres/` |
| Link | How ideas belong together, also across subjects | `[[Transactions]]` in a Java page |
| Tag | The topic, the same as the Anki tag. The script adds it | `postgres/isolation` |
| Property | Facts to sort and filter by | `sources`, `updated` |
| File name | The words the user would search for | `Transaction isolation levels` |

- **Folders or links?** People disagree. Obsidian's own CEO uses almost no folders, and the author of a detailed guide for students advises against folders for subjects, because ideas belong to several. Many students want them, to know where things are. Here a few shallow folders match the Anki decks, and links do the rest. If the user prefers no subject folders, that is a good choice too, but the skill sorts by subject.
- **A page fits two subjects:** put it where the user studies it, and link to it from the other. Never copy it.
- **A new folder** for a part of a subject (`SQL/Postgres`) is worth it from about five pages. Before that, use the parent subject. A main subject gets its folder with the first page.
- **Links:** one to three that help. Say why in the sentence ("builds on [[Transactions]]"), because a bare list of links tells the reader nothing. A link to a page that doesn't exist yet is a good reminder of what to write next.
- **Tags:** no others, unless the user has a use for them. Tags with slightly different spellings are a common mess. `tag:postgres` in search also finds `postgres/isolation`.
- **Other names** go in `aliases`, such as an abbreviation or the word in another language. Search and quick opening find them.

**Seeing everything:** `overview` adds `Tutorials.base`, a table of all tutorials by subject that Obsidian updates by itself. Offer it from about five pages. It needs Obsidian 1.9 or later.

**A learning path:** when a subject has more than about five pages and the user wants an order, write one page such as `Learning Java` (topic `java::overview`): the pages as a numbered list of links, half a sentence each on what it adds. Here the warnings about missing sections are fine.

## Writing for Obsidian

These work in Obsidian on top of `writing.md`. Use them where they help, not as decoration.

**Links** can show other text: `[[Transactions|the basics]]`. Inside a table, that needs a backslash: `[[Transactions\|the basics]]`.

| For | Write | Note |
|---|---|---|
| Link to a section | `[[Transactions#How it works]]`, or `[[#How it works]]` on the same page | |
| One warning or key point | `> [!warning] Title`, also `tip`, `example` | At most two per page |
| Diagram | a `mermaid` code block | Small: up to about eight boxes |
| Formula | `$...$` | |
| Picture from the vault | `![[plan.png]]` | The user puts the file in the vault |
| Page in a PDF from the vault | `[[book.pdf#page=3]]` | |

What goes wrong, and the script reports:

- A table directly below a line of text stays plain text. It needs an empty line above it.
- A link with other text in a table, without the backslash, breaks the table.
- `[[ACID]]` doesn't find a page that only has ACID as another name. Write `[[Transactions|ACID]]`.
- Two pages with the same name make links unclear, so the script refuses that.

Obsidian needs `SQL/Postgres` where Anki has `SQL::Postgres`: it takes `SQL::` for a web address. The script translates; in the file you write, both are fine.

## Features to use

Built in, and enough for studying:

| Feature | For |
|---|---|
| **Quick switcher** (`Ctrl+O`) | Open a page by a few letters |
| **Reading view** (`Ctrl+E`) | Read and test yourself without changing anything by accident |
| **Backlinks** | Which pages use this idea. The command "Toggle backlinks in document" shows them below the page |
| **Page preview** | Point at a link to peek at the page; while editing, hold `Ctrl` too |
| **Outline** | Jump between the sections of a page |
| **Search** | `path:Study tag:postgres "write skew"` |
| **Bases** | The overview table |
| **Random note** (off at first: Settings → Core plugins) | Now and then reread an old page |

Useful sometimes: **Canvas** to lay pages out as a map before an exam, made by the user; **local graph** to see a page's neighbours.

Leave out:

- **The big graph** as a goal. It looks nice, but more links aren't more learning.
- **Flashcard plugins.** Two review systems compete, and the cards are in Anki.
- **Community plugins** in general, until a real need appears. Obsidian can't limit what they do: they can read files on the computer and use the internet. Nothing here needs one.
- **Daily notes, templates and task systems.** Fine if the user likes them, but not needed.

If the properties at the top of each page bother the user: Settings → Editor → Properties in document → Hidden.

## Renaming, moving, deleting

The user does this inside Obsidian, never in the file manager, and not you with a command: only Obsidian corrects the links in other pages. It asks first, unless **Automatically update internal links** is on (Settings → Files and links). Recommend turning it on.

After a move to another folder, `list` says that the folder and the subject differ. Offer to correct it: `show` the page, change `subject` to match the folder, and save.

## Phone and backup

- **Obsidian Sync** is the simplest way to a phone: paid (from $4 a month in December 2026), one vault in the cheaper plan. iCloud works between Apple devices; for others see [the documentation](https://obsidian.md/help/sync-notes). Use one method, never two for the same vault.
- **Sync isn't a backup.** A mistake is copied to all devices. The user needs a separate copy: their computer's normal backup is enough if it includes the vault.
- **File recovery** in Obsidian keeps versions for 7 days. The skill also keeps the old version of each page it changes, in `~/.local/share/second-brain-skill/backups/`.

## Where the advice comes from

Read in December 2026: Obsidian's documentation on links, properties, tags, callouts, Bases, sync, backup and plugin security; Obsidian's [skills for AI assistants](https://github.com/obsidianmd/obsidian-skills); [how its CEO uses it](https://stephango.com/vault); [a guide for studying after four years of use](https://obsidian-guide.neocities.org/guide) (all but the last part); and forum threads by [students](https://forum.obsidian.md/t/my-struggles-with-obsidian-for-college-asking-for-organization-advice/96108) and [people who prefer folders](https://forum.obsidian.md/t/folder-first-organization-i-quit-obsidian-then-came-back/80353). These are experiences of keen users, not studies. The numbers (five pages, 20 pages, three links) are judgement.
