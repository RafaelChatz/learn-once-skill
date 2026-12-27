# Writing a tutorial

Write for the user in six months: they know the basics around the topic but have forgotten this one. Explain as a good colleague would, in plain words, in the language they study in.

## Sections

Use the ones the topic needs, in this order. Only the first, an example, "Check yourself" and "My notes" are always there.

| Section | What goes in |
|---|---|
| *(no heading)* | **In short:** the idea in one to three sentences. Someone who reads only this should get the point |
| `## Before you start` | Only if something else must be understood first: links to those pages |
| `## Why it matters` | The problem that exists without it. Concrete, not "it is important because" |
| `## Worked example` | One small, complete, realistic case, solved step by step, **with the reason for each step** |
| `## How it works` | The rules or the mechanism behind the example |
| `## Easy to confuse` | The nearest neighbour and how to tell them apart, usually as a small table |
| `## Common mistakes` | What goes wrong, how it looks, what to do instead |
| `## Check yourself` | 3-5 questions |
| `## My notes` | Empty except for a prompt. It belongs to the user |

## What makes it work

- **Example before theory** for anything new. Show a case, then name the rule. Then give a second case where something changes, or a small task to try.
- **Both abstract and concrete.** Say explicitly which part of the example each rule refers to.
- **A picture when there is a structure**: a table, or a small Mermaid diagram, which both apps draw. Explain it in words right next to it.
- **Say why**, not only what. "Because" should appear often.
- **Short paragraphs**, one idea each. Cut history, filler and everything true of any topic.
- **Explain it the user's way.** `study.py status` shows what made things clear before and what was agreed (`explaining.md`).
- **Match the level.** Beginners need full steps; an advanced user needs the exceptions and the reasons.
- **Be exact.** Check facts at a source you open now, not one you remember, give versions ("As of Postgres 18"), and mark what you couldn't check. Run code before you put it on a page, if it can be run safely. That includes what you say next to it: "`LIKE 'abc%'` can use this index" is true in one database and false in another, so try it in the one the example uses.

More than about 900 words usually means two topics. Split it and link the pages.

## Check yourself

Questions that need thinking, not looking up: *why*, *what would happen if*, *how does this differ from*, *when wouldn't you*. Fold a short answer under each question, so that the user tries first and then clicks. Both apps show it that way:

```markdown
> [!question]- Two reports in one Read Committed transaction give different totals. Why?
> Each statement sees what was committed before it started. See [[#How it works]].
```

The `-` keeps it closed. Keep an empty line between two questions.

- Weak: What is Read Committed?
- Better: Two reports run in one Read Committed transaction and give different totals. Why?

## My notes

End every new page with this, and make the second line fit the topic:

```markdown
## My notes

In your own words, without looking:

An example from your own work or life:
```

Writing this part is where much of the learning happens, so don't offer to fill it in. If the user asks for feedback on it, say what is right, what is missing and what is wrong, and let them change it.

## By subject

- **Programming and databases:** a runnable example with its real output, the mistake it prevents, and when not to use it. Name the version.
- **Languages:** read `references/language-course.md` first: which sources, and the parts of a grammar page. One point per page, examples before the rule, a comparison with a language the user knows, and sentences to produce. No word lists; those are for cards.
- **Maths and science:** the idea in words, the formula with every symbol explained, one solved problem, one to try. Write formulas as `$...$`, with no space after the first or before the last `$`; that works in both apps.
- **History, law, medicine and others:** causes and consequences, a timeline or comparison table, one real case. Say who claims what when it is disputed.
- **A book or course:** pages by topic, not by chapter. Several sources can feed one page.

## Changing an old page

Look first at what the user wrote under "My notes" and at the cards they keep missing. Those show what the page failed to explain. Replace the weak part, with the explanation that made it clear to them if there was one (`explaining.md`); don't add another explanation below it.
