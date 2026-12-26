---
title: SQL ranking functions
subject: SQL
topic: sql::ranking
sources:
  - window-article.md
---
**In short:** `ROW_NUMBER`, `RANK` and `DENSE_RANK` number the rows inside each group.

## Worked example

Scores 90, 90, 80, highest first:

| score | ROW_NUMBER | RANK | DENSE_RANK |
|---|---|---|---|
| 90 | 1 | 1 | 1 |
| 90 | 2 | 1 | 1 |
| 80 | 3 | 2 | 3 |

`RANK` leaves no gap after a tie, `DENSE_RANK` does.

## Check yourself

> [!question]- Two people share first place. Which function gives the next one number 2?
> `RANK`.

## My notes

In your own words, without looking:

Ties are the only difference between the three.
