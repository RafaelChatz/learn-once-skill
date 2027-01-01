# Fitting a lesson to the user's context

The same file is in the `flashcards` and `second-brain` skills. For anything the user says about why, for what or in which situation they learn something: "I'm building an online shop", "I know Python already", "I only want to follow the news", "I have to teach this", "my exam is on 20 January".

There is no list of allowed contexts. Take what they say in their own words, and ask yourself one thing: **what does this change about the lesson?**

## What it can change

| It can change | Example |
|---|---|
| What to include or leave out | "Only enough to follow the news" → no formulas |
| Depth | "I have to teach this" → the why, and the questions people will ask |
| Where to start | "I know Python" → start from what differs in Java |
| Examples | "I'm building a shop" → orders and customers |
| What to practise | "I want to order food in Spain" → short dialogues, words to say and not only to recognize |
| Time and order | "Exam in two weeks" → the most important lessons first, fewer of them |
| Wording | "With my 10-year-old" → everyday words, short sentences |

Usually one or two of these change, and the rest stays as in the other guides. Changes nothing? Make the normal lesson, and don't squeeze the context in.

## Step by step

1. **Decide what changes**, and tell the user in one line before you write: "Because you're building a shop, I'll use orders as examples and leave out the theory of B-trees." Go on without waiting; they see the lesson before it is saved. The preview starts with the same line: `**Fitted to you:** orders as examples, no theory of B-trees`.
2. **Ask only if** two readings of it would give really different lessons. One question, with your suggestion.
3. **Look up what can be looked up.** Does the lesson depend on what a company does, what an exam asks or what a course covers? Look it up instead of asking the user to describe it. Name not given, and it would change the lesson or plan? Ask for it once, and say that it's optional and that you would search the web for it: "Which company is it, if you're happy to say? Then I can look up what it does." Ask at the end, next to the lesson or plan, and go on without it. Say what you found in one line, so that they can correct it. Save what it means for the lessons ("the company runs oil tankers"), not the name of an employer, client or school. That counts for sources too: a page of or about their employer isn't saved with `source` and isn't named on the page or a card. Give its link in your answer only, and use a general source for the lesson. An exam's or a public course's name may be saved.
4. **Save it with the lesson**, so that they never have to say it again. Wider only if they say so ("for all my Java lessons") or describe their own situation or knowledge ("I have an exam in Biology", "I know Python"):

   | It counts for | Save it |
   |---|---|
   | One lesson | In its note, after the pieces: `note 18 'Context: building an online shop' --also`. Not on the list yet? `add` it with `--note`, at the latest when the user has said yes and you save the lesson |
   | A topic, a subject or everything | `feedback "Context: exam on 2027-01-20" 'Biology' --always` (with the topic too, or without a subject) |

   "Teach me indexes, I'm building a shop" and "teach me inflation, just enough for the news" are about one lesson: `note`, not `feedback`. The next lesson in that subject may have another purpose. Say in a few words what it counts for. Write dates in full, never "in two weeks".
5. **Use it** when `status`, `todo` or `lesson` shows it. A context for one lesson goes before a wider one, and what the user says now goes before both.

## What stays the same

- **The facts.** They are checked as always. The context decides what to tell, never what is true.
- **The topic they asked for.** "Teach me indexes, my product search is slow" is a lesson on indexes with the shop as its example, not a repair of the search. Title, subject and main ideas are those of the topic. Their problem gets a section of its own, or a short answer next to the lesson. Did they name a whole field with an example ("the business side, like chartering")? Then the field is the topic: plan it with `references/session.md`, "Big subjects".
- **The core of the topic.** Something they need in order to understand the rest stays in, also when the context seems not to need it. Leaving out more than details? Name it.
- **Cards that last.** A card must make sense after the exam or the project is over. Examples from their field are fine; the names of their company, client or school don't belong on cards. The page may be closer to their situation.
- **Nothing invented about their situation.** What an exam asks, how a company interviews or what a class knows comes from them or from a source you opened (step 3). Otherwise say that it is a guess.
- **Private things stay private.** Names of people or employers, health, and money don't go into web searches, unless they ask you to look that up or gave the name for it (step 3). Then search for what it does, never together with the user's name or details from their work.

## When it is over

A date has passed, or the user says so ("the exam is done"): end it with `handled NUMBER`, and say so in one line. Lessons still on the list stay there. Looks out of date, but has no date? Ask once, when it would change the lesson.
