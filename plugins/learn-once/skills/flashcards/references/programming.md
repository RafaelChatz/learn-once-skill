# Programming and computer science

## When to make a card

- **After using it, not before.** Try the thing in code first. That shows what is worth remembering and gives the card a context. Don't stockpile cards for a technology with no project behind it.
- **From mistakes.** After a bug, ask what knowledge would have prevented it, and card that, not the story. Aim for the whole class of bug.
- **At the end of a project**: which decision would you make differently, and why?
- **From code worth copying**: the technique and when to use it.

Skip what the editor completes, what the compiler catches at once, and parameters looked up twice a year. Do card things that are used weekly and keep being looked up, silent failures, defaults that surprise, and ideas that outlive the tool.

## What to ask

| Kind | Question shape |
|---|---|
| Behaviour | What does this print, and why? |
| Trap | Why does this fail or misbehave? |
| Choice | When would you pick X over Y? What do you give up? |
| Symptom | You see this error or slowdown. What is the likely cause? |
| Mechanism | What happens inside when ...? |
| Syntax | Cloze one token in a real line, or type the command |
| Defaults | What is the default ..., and why does it matter? |

Symptom cards deserve special care. In real work the user meets the problem, not the name of the concept, so make the front a situation.

## Code on cards

- Under about 8 lines, no scrolling, nothing irrelevant. State the language and version if behaviour depends on it.
- One blank per card, on the part that carries meaning, not on a variable name.
- Run the snippet before making a "what does this print" card whenever you can. Don't trust your memory of the output.
- Don't ask for whole functions. Ask for the idea, the key line, the invariant, the complexity.
- Use `typed` for short commands only.

## By topic

**Algorithms and data structures.** Don't memorize implementations. For each, card: the kind of problem that signals it, the main idea in one sentence, the invariant, the complexity *and why*, and what breaks it.
- Which property of the input lets you use binary search? → The search condition is monotonic: once true, it stays true (a sorted array is the common case)
- Why is building a binary heap from an array O(n), not O(n log n)? → Most nodes are near the bottom and sift down only a few levels
- Dijkstra: why do negative edges break it? → It treats a node's distance as final when it is removed from the queue, and a later negative edge could lower it

**Databases.** Isolation anomalies as short scenarios, index use ("why can't this query use the index?"), locking, plan reading.
- Postgres 17 and older: index on `(a, b)`. Why does `WHERE b = 5` benefit little? → Entries are sorted by `a` first, so matching rows are scattered through the index (extra: Postgres 18 can skip-scan, which helps when `a` has few distinct values)

**Concurrency.** Two-thread interleavings with a concrete result. Ask which ordering causes the bug.

**Frameworks (React, Quarkus, Hibernate...).** Lifecycle, defaults and traps. Add the version when the behaviour depends on it.
- Hibernate: what is the N+1 problem? → One query loads N parents, then one more runs per parent to load its children

**Systems and networking.** Causes, limits, orders of magnitude, and what each layer guarantees.
- What does TCP guarantee that UDP doesn't? → Ordered, reliable delivery of a byte stream

**Security.** The attack, the condition that allows it, and the defence, as separate cards.

**Command line.** Card the task → the command. For options that get mixed up, split it: one card for the command, one for the argument order.
- Create a symbolic link: which command and option? → `ln -s`
- In `ln -s A B`, what is `B`? → The new link (`A` is what it points to)

**Theory** (automata, complexity, proofs): see `maths-science.md`.

## What cards can't do

Cards keep facts, traps and patterns at hand. They don't teach programming: writing, tracing and debugging code does. For interview preparation, use cards for signals and ideas, and solve mixed problems separately.
