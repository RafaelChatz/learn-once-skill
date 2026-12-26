---
title: Transaction isolation levels
subject: SQL::Postgres
topic: postgres::isolation
sources:
  - https://youtu.be/KbkLQM5LARs
  - https://www.postgresql.org/docs/current/transaction-iso.html
---
In short: the isolation level decides which changes by other transactions yours can see while it runs. A stricter level protects you from more surprises, but your transaction may fail and have to be repeated.

## Why it matters

Your code reads a value, decides something, and then writes. In between, another transaction can change what you read. In tests nothing goes wrong, because nobody else is there. In production you get a total that doesn't add up, or a rule that is broken although every transaction checked it.

## Worked example

The rule: at least one doctor must be on call. Alice and Bob both are, and both want to go home at the same moment.

| Step | Alice's transaction | Bob's transaction |
|---|---|---|
| 1 | Counts doctors on call: 2 | |
| 2 | | Counts doctors on call: 2 |
| 3 | Sets Alice to off call | |
| 4 | | Sets Bob to off call |
| 5 | Commits | Commits |

Nobody is on call, although both transactions checked the rule.

- **Why didn't the count help?** Neither can see the other's change, because it wasn't committed yet when they counted.
- **Why did Postgres not complain?** They changed *different* rows, so there was no conflict on one row.
- **What fixes it?** With `SERIALIZABLE`, Postgres notices that no one-after-the-other order gives this result. One transaction fails, and your code runs it again. This time it counts 1 and stops.

This surprise is called *write skew*.

**Now change one thing:** both transactions try to change the *same* row. What happens at `REPEATABLE READ`? Decide first, then read on.

## How it works

Postgres shows a transaction a *snapshot*: the committed data at one moment. The level mainly decides when the snapshot is taken.

| Level | Snapshot | What can still surprise you |
|---|---|---|
| `READ COMMITTED` (default) | New for every statement | The same query can give two answers |
| `REPEATABLE READ` | Once, at the first query (not at `BEGIN`) | Write skew, as in the example |
| `SERIALIZABLE` | Once, plus extra checks | Nothing, but it can fail more often |

- At `REPEATABLE READ`, changing a row that someone else changed and committed after your snapshot fails with `could not serialize access due to concurrent update`. That is the answer to the question above.
- After such an error, repeat the **whole** transaction, including the reads. The old reads are out of date.
- Postgres accepts `READ UNCOMMITTED`, but treats it as `READ COMMITTED`. You never see uncommitted data.

## Easy to confuse

| Surprise | What changed between two reads |
|---|---|
| Non-repeatable read | The **values** in a row you already read |
| Phantom read | **Which rows** match your condition |

The SQL standard allows phantom reads at `REPEATABLE READ`, but Postgres prevents them there. Other databases may not.

## Common mistakes

- Using a stricter level without code that repeats the transaction. The errors are expected, not bugs.
- Thinking `BEGIN` fixes the snapshot at `REPEATABLE READ`. Anything committed before your first query is still visible.

## Check yourself

> [!question]- Two sums in one `READ COMMITTED` transaction differ. Why, and which level prevents it?
> Each statement takes a new snapshot, so the second one sees what was committed in between. `REPEATABLE READ` prevents it. See [[#How it works]].

> [!question]- Why does `REPEATABLE READ` not save the doctors?
> The two transactions change different rows, so Postgres sees no conflict. Only `SERIALIZABLE` checks whether the result fits some one-after-the-other order. See [[#Worked example]].

> [!question]- Why must you repeat the reads too after a serialization error?
> Your decision was based on them, and they are out of date. See [[#How it works]].

> [!question]- When would you stay with the default level?
> When no decision depends on two reads agreeing, for example when each statement stands alone.

## My notes

In your own words, without looking:

An example from your own work:
