# Explaining so that this user understands

The same file is in the `flashcards` and `second-brain` skills. For "I don't get it", "explain it again", a check question they get wrong, and "how do you explain things to me?".

People differ in what they already know and in which explanation makes a thing clear. So remember what worked for this user, and start there next time. This isn't about "learning styles" (`evidence.md`): the same person may need a comparison for one topic and exact terms for the next.

## When something isn't clear

1. **Find the exact point.** Often their question shows it. If not, ask once: "Which part: what a collision is, or what happens then?"
2. **Explain only that part, in a different way**, in at most 200 words: one way, one example, no further facts about the topic. A long answer hides the one thing they need. Saying the same again with other words rarely helps. Look first at what `status` shows for the subject, then at the reason:

   | What seems to be missing | Way to try |
   |---|---|
   | They can't picture it | `everyday`, `picture`, `example-first` |
   | The words are the problem | `simpler` |
   | A step was skipped | `steps` |
   | It looks like something else they know | `known`, `table` |
   | They follow the example but not the rule | `rule-first`, `exact` |
   | They want to know why | `deeper` |
   | Too much at once | `short`, then `try` |

   For `known`, use finished lessons (`made`) and what they told you. With `everyday`, say where the comparison stops being true, or it teaches something wrong.
3. **Ask one small question** that can't be answered by repeating your words: a new case, or "what would happen if". Feeling that it is clear isn't enough: a smooth explanation makes people more confident, not always better.
4. **Still unclear**: try one other way. After that the cause is probably something earlier that is missing. Find it and explain that first.

## Note what worked

Note it without asking, in half a sentence, when they answered the question right, or say themselves what made it clear. In that case only note it and go on; don't explain the topic again:

```bash
python3 "<skill-dir>/scripts/study.py" clearer everyday "hash collision: two families sharing a post box" 'Java' 'java::collections'
python3 "<skill-dir>/scripts/study.py" clearer table "hash collision: comparing with a tree" 'Java' 'java::collections' --not
```

`--not` is for a way that didn't help. Always give the subject (hash collisions: `Java`, unless they learn it elsewhere), because what helps in one may not help in another. Write what was unclear and what was used, nothing about the person ("slow", "bad at maths"). Don't note a guess, and don't note every lesson that simply went well.

Good places to look: their questions, "My notes" on a page, "Check yourself" answers. Forgotten cards are only a hint, because a badly written card is forgotten too.

Then use it: replace the unclear part of the page with the explanation that worked (`writing.md` of `second-brain`), and correct a card that carries the unclear wording. Show the change first, as always.

## Use it in the next lesson

`status` prints up to three lists:

- **Agreed with the user**: do this in every explanation it covers.
- **What made things clear before**: a hint. Try it first where it fits the topic, and leave it where it doesn't.
- **Ask the user once**: something helped at least three times, in different topics. Ask in one sentence, at the end of an answer: "Comparisons with everyday things helped you three times in Java. Always start with one?" Then save the answer, also a no, so that it isn't asked again:

  ```bash
  python3 "<skill-dir>/scripts/study.py" agree everyday 'Java'          # without a subject: everywhere
  python3 "<skill-dir>/scripts/study.py" agree everyday 'Java' --no
  ```

  The same list says when an agreed way stopped helping. Then ask whether to drop it.

If they ask for it themselves ("always give me an example first"), save it with `agree` at once. Wishes that fit none of the ways ("shorter answers", "more code") go in `feedback --always`.

## What never changes

- **The facts, and what must be in the lesson.** Simpler words, but nothing wrong and nothing important left out. Give the technical term too, since they will meet it elsewhere.
- **They still have to think.** Questions, cards and "My notes" don't get easier because an explanation did.
- **Other ways stay in use.** Now and then use a second one: two views of an idea teach more than one, and what helps changes as they learn more.

## When they want to see or change it

"What do you know about how I learn?": run `clearer` without anything else and tell them what it shows, in a few plain lines: what helped, what didn't, what is agreed. Leave out the list and other settings. `clearer --remove 3` takes back a note, `agree everyday 'Java' --forget` a rule. Everything is only in the database on their computer.
