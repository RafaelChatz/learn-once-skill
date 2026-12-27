# Second brain in Obsidian or Anytype

Part of [Learn Once](../../README.md), which has the list of things to say and what both skills share.

Each page covers one topic, with a worked example, a few questions to test yourself, and a space for your own words. Pages can come from an article, a video transcript, a book chapter, your code or just a question.

## Connect your app

**Which app?** Use the one you have. If you have both, Claude asks once which one to use. If you are still choosing: Obsidian keeps your notes as ordinary files, and Anytype has lists, sync and encryption built in. Know that Anytype's makers are [working on a new app](https://community.anytype.io/t/anytwo-and-the-future-of-anytype/31235) to replace it, with a tool to move your notes.

### Connect Obsidian

Obsidian notes are ordinary files, so there is no key and nothing to install in Obsidian.

Tell Claude: *"Use a Study folder in my Obsidian vault for my second brain."* If the folder doesn't exist yet, Claude offers to create it. Obsidian doesn't have to be open.

One setting to turn on: **Settings → Files and links → Automatically update internal links**. Then links keep working when you rename or move a page.

### Connect Anytype

Anytype encrypts its data, so the skill asks the app for permission. You do this once.

1. Open the Anytype desktop app.
2. Tell Claude: *"Connect my second brain to Anytype."*
3. Anytype asks if "Second Brain skill" may connect. Tick the space for your tutorials, change **Access** from "Read only" to **Read and write**, and press **Allow**.
4. Anytype shows a 4-digit code. Type it to Claude.

You never copy or paste a key. Anytype must be open whenever Claude reads or saves pages.

<details>
<summary>If the code doesn't work: use a key instead</summary>

1. In Anytype, open the settings, then **API Keys**, and create a key with read and write access to your space.
2. Ask Claude: *"Give me the command to paste an Anytype key."* Run it in your own terminal and paste the key there, not in the chat.
3. Tell Claude: *"Anytype is connected, use my Study space."*

</details>

## How pages are organized

### In Obsidian

You don't need any plugins. This is how the pages are organized:

- **Folders** are subjects, the same as your Anki decks: `Study/SQL/Postgres/`.
- **Links** connect ideas, also between subjects. Point at a link to peek at the page (while editing, hold `Ctrl` too).
- **Tags** are topics, the same as in Anki: `postgres/isolation`.
- **"Check yourself"** has the answers folded away. Answer first, then click.
- **`Tutorials`** is a table of all your pages, which Obsidian keeps up to date. Claude offers to make it once you have about five pages, or ask for it. It needs Obsidian 1.9 or newer.

Rename, move and delete pages inside Obsidian, not in your file manager. Obsidian doesn't make backups, so include your vault in your computer's normal backup.

### In Anytype

- **Tutorials** in the sidebar shows all your pages, with a column for each subject. The subjects are the same as your Anki decks.
- **Links** connect ideas. Below its title, a page shows which other pages link to it.
- **"Check yourself"** has the answers folded away. Answer first, then click.
- **Sources** are at the end of each page.

Write down your Anytype key (12 words, in the settings) and keep it somewhere safe: without it, nobody can recover your notes. Export your space now and then as a backup.

## Is it safe for my notes?

- It never deletes anything.
- Claude is told to show you what it will save, and to ask first.
- It never changes your "My notes" section unless you ask.
- If you changed a page in the meantime, it stops instead of overwriting your text.
- Before changing a page, it keeps the old version in `~/.local/share/second-brain-skill/backups/`.
- In Obsidian, it only reads and writes in the folder you choose (it also looks at the names of your other notes, to avoid two with the same name). In Anytype, it can only reach the spaces you allow, and only changes its own tutorials.
- The Anytype key stays on your computer, in `~/.config/second-brain-skill/`, readable only by you. To take the access away, delete the key in Anytype under **API Keys**.

What Claude reads from your notes is sent to Claude, like everything else in Claude Code. AI also makes mistakes, so read with a critical eye.

## If something doesn't work

- **"You need to open the Anytype app"**: open it on this computer; the phone app isn't enough.
- **Anytype refuses to connect**: it may still show an earlier request, so answer that one or wait 3 minutes. After pressing **Deny**, restart Anytype.
- **"This access is read only"**: connect again, and change **Access** to **Read and write** before you press Allow.
- **A new page doesn't show up in Obsidian**: check that Claude saves into the vault you have open: ask *"where do my tutorials go?"*
