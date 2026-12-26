# Anytype: setting up and using it well

For Anytype 0.57 on the computer (December 2026). What the app does comes from its [documentation](https://doc.anytype.io/anytype/) and from tests. How to organize is mostly experience and opinion, marked as such.

Contents: strengths and weaknesses · the future of Anytype · connecting · organizing · writing for Anytype · features to use · renaming and deleting · key, sync and backup

## Strengths and weaknesses

| Strong | Weak | What to do about it |
|---|---|---|
| Subject, topic and lists of pages are built in, without plugins | More to learn: types, properties, queries, collections. Users often say they got lost | Use only what "Organizing" names |
| Encrypted, and works offline | Losing the key means losing the notes. Anytype can't help | Write the key down (below) |
| Sync between devices and an encrypted copy online are included for free | The notes aren't ordinary files | Export now and then (below) |
| Folded answers, callouts, diagrams and formulas look good | The skill works only while the desktop app is open | |
| Phone apps | The app itself is being replaced | Next section |

If the user starts building types, templates and dashboards before there are about 20 pages, say kindly that it can wait.

## The future of Anytype

In September 2026 its makers [announced a new app](https://community.anytype.io/t/anytwo-and-the-future-of-anytype/31235), code name "Anytwo". It isn't an update: it needs a new key, and a tool is promised to move the notes. Most of the team works on it. In December they hoped to release it in January 2027 and recommended to go on using Anytype until then. Anytype stays usable, with fewer changes.

- **The user already uses Anytype:** no reason to leave. Export regularly.
- **The user is still choosing:** tell them this, and that Obsidian's plain files carry less risk. The choice is theirs.
- This can be out of date. Check that page before giving advice that depends on it.

## Connecting

1. The user opens the Anytype desktop app.
2. Run `connect`, then stop and wait. Anytype shows **"Second Brain skill" wants to connect**, with `python3` below it.
3. The user ticks the space for the tutorials. One space, not all of them.
4. They change **Access** from "Read only" to **"Read and write"**. It starts at read only and is easy to miss.
5. They press **Allow** and tell you the 4-digit code. Run `connect 1234`, then `use anytype SPACE-ID` with an id from the list.

A request stays open for 3 minutes, and a code works for 5. After **Deny**, Anytype refuses the skill until it is restarted.

If this doesn't work, the user can make a key in Anytype's settings under **API Keys**, with read and write access, and run this in their own terminal: `python3 "<skill-dir>/scripts/brain.py" connect --paste`. Never ask for the key in the chat, and never print the key file. The same place in the settings takes the access away.

The first saved page adds a page type "Tutorial" with the fields Study subject and Study topic. Say so before saving. Never edit Anytype's own data folder.

## Organizing

Anytype has no folders. Each tool has one job:

| Tool | Its job here | Example |
|---|---|---|
| Space (also called channel) | One for studying, or the user's personal one. Not one per subject: spaces don't share types | `Study` |
| Type | What a thing is. All pages of the skill are a "Tutorial" | `Tutorial` |
| Property | The subject, the same as the Anki deck, and the topic, the same as the Anki tag | `SQL::Postgres` |
| Link | How ideas belong together, also across subjects | `[[Transactions]]` in a Java page |
| Name | The words the user would search for | `Transaction isolation levels` |

- **Seeing everything:** click **Tutorials** in the sidebar. The view "By subject" has a column per subject, and "All" is a table. The skill makes both, so `overview` isn't needed.
- **One subject at a time:** in "All", filter on Study subject and save it as a new view. The documentation gives the same advice: don't make a query when a type is enough.
- **Not a type per subject.** A type says what a thing is, not what it is about. Few types and few properties is the most common advice, both in the documentation and from users.
- **Collections** are lists put together by hand: good for "before the exam", not for sorting everything.
- **Links:** one to three that help, with the reason in the sentence. They only work to pages that exist, so write pages in learning order. A page shows its backlinks below the title, some seconds after saving.
- **A learning path:** as in Obsidian, one page such as `Learning Java` (topic `java::overview`) with the pages as a numbered list of links, once a subject has more than about five pages.
- **Other names** (`aliases`) don't exist here. Put an abbreviation in the first sentence, so that search finds it.

## Writing for Anytype

Write the same Markdown as for Obsidian. The script turns it into Anytype's own blocks, and `show` turns them back.

| For | Write | In Anytype |
|---|---|---|
| "Check yourself" | `> [!question]- Question`, and the answer below it with `> ` | A toggle: answer first, then click |
| One warning or key point | `> [!warning] Title`, also `tip`, `example`, `important`, `note` | A callout with an icon. At most two per page |
| Diagram | a `mermaid` code block | Drawn. Up to about eight boxes |
| Formula | `$...$`, or `$$` alone on the lines above and below it | Drawn |
| Sources | only `sources` at the top of the file | A "Sources" section with links, before "My notes" |

What is different, and the script handles or reports:

- Inside a folded answer or a callout: only text, lists and code. Put a table outside it.
- `[[#Section]]` becomes the section's name in italics. `[[Page#Section]]` opens the page.
- `[[Links]]` to pages that don't exist become plain text.
- Pictures can't be added by the skill. The user can paste one into the page.
- Code deep inside a list is misread. Put it after the list.
- Wide tables: columns are narrow, so keep it to three and few words.
- Only the changed sections are replaced. A section with something the script can't write, such as a picture, is refused: leave it, or let the user edit it.

## Features to use

| Feature | For |
|---|---|
| **Search** (`Ctrl+K`) | Open a page by a few letters |
| **Toggles** | Testing yourself |
| **Backlinks** below the title | Which pages use this idea |
| **Lines at the right edge** of a page | Jump between sections |
| **`@`** while typing | Link to a page from "My notes" |
| **Star** at the top | Keep the page you study this week at hand |

Useful sometimes: a PDF or YouTube video put into a page by the user; the graph around one page.

Leave out: many types and relations, templates (the skill gives pages their structure), flashcard systems built from queries (that is Anki's job), and publishing pages without thinking about who may read them.

## Renaming and deleting

The user can rename a page in Anytype or ask you: links keep working, though their text stays the same. A new subject is a change of the field, nothing is moved. Deleting is for the user; pages go to the Bin and stay there until it is emptied.

## Key, sync and backup

- **The key** is 12 words, in Anytype's settings. Ask once whether the user has written it down outside this computer. Never ask to see it.
- **Sync and an online copy** are on by default and encrypted. As of December 2026, 100 MB is free, and only files count towards it, not text. Local-only mode turns the online copy off, so this computer then holds the only one.
- **Sync isn't a backup.** Export about once a month from the space's settings: **Markdown** to read elsewhere, **Any-Block** to bring it back into Anytype. Some users found exports incomplete, so open one and look.
- Never put Anytype's data folder in Dropbox or a similar service.
- The skill keeps the old version of each page it changes, in `~/.local/share/second-brain-skill/backups/`.

## Where the advice comes from

Read in December 2026: Anytype's documentation on [objects](https://doc.anytype.io/anytype/create/objects), [types](https://doc.anytype.io/anytype/organize/types), [queries](https://doc.anytype.io/anytype/organize/queries), [collections](https://doc.anytype.io/anytype/organize/collections), the [key](https://doc.anytype.io/anytype/basics/key), [sync](https://doc.anytype.io/anytype/data/sync-and-backup) and [export](https://doc.anytype.io/anytype/data/import-and-export); [prices](https://anytype.io/pricing); and forum threads on [types or tags](https://community.anytype.io/t/how-you-organize-your-data-types-vs-tags/27200), [a simple way to organize](https://community.anytype.io/t/simple-genius-way-to-organize-anytype/23008) and [why someone left](https://community.anytype.io/t/why-im-leaving-anytype/31297). These are experiences of keen users, not studies. The numbers (five pages, 20 pages, once a month) are judgement.
