# Videos, PDFs and books as sources

Take from a source what the topic needs. A tutorial is about a topic, not a summary of everything in a video or chapter. For a long source, or several for one page, read `references/material.md` too: it says how far to go, where to continue and how to combine them. A source for later: `references/gathering.md`. Instagram: `references/links.md`. Use your own words, name the source under `sources`, and put the exact place (time, page) there or next to the fact.

## YouTube videos

Get the transcript first, as `references/links.md` says: with the `study-links` skill if it is installed, otherwise pasted by the user.

- Take 10-20 minutes at a time, and playlists one video at a time. Save the link with `study.py source`, and where you stopped, so that the user never has to send it again.
- **Don't trust the words blindly.** Automatic captions get names, terms, numbers and "not" wrong. Speakers simplify and misspeak. Check every fact that goes on the page. In one trial, a good talk on Postgres had both a caption error ("current" for "concurrent") and a wrong statement about when the snapshot is taken.
- **Look at the screen** when code, formulas or diagrams are shown ("as you can see here"): a picture from `study-links`, or a screenshot from the user. Copy code from the picture, never from the captions.
- Never guess the content from the title.
- Link to the moment: `[explained at 3:53](https://youtu.be/ID?t=233)`. The number is in seconds.

## PDFs and books

```bash
pdfinfo book.pdf                              # pages
pdftotext -layout -f 1 -l 20 book.pdf -       # table of contents
pdftotext -f 57 -l 70 book.pdf -              # a part, as text
```

- Take one chapter or section at a time, and save where the book goes on. Read all of the part before writing.
- Look at the page itself with the Read tool for formulas, code, tables and diagrams, and for scanned books. Text extraction breaks them.
- Printed page numbers differ from PDF pages. Cite the printed one, and only one you have seen.
- Older books: check what may have changed, and say so on the page.
- Don't try to open files with copy protection.

## Web pages, code and conversations

- Prefer official documentation and primary sources. Note the date or version.
- For a bug that was just fixed: the problem, the cause, the fix, and how to recognize it next time. Leave out passwords, customer names and other private details.
