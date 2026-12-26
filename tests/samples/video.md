# Sample: a YouTube video

Source: https://youtu.be/KbkLQM5LARs (JaneExplainsIT, "Transaction Isolation Levels and Anomalies in PostgreSQL", 9:36, automatic captions). The transcript isn't stored here; get it with `youtube.py transcript` of the add-on.

## What good cards look like

- 5-8 cards, split between `SQL` (the anomalies) and `SQL::Postgres` (what Postgres does).
- **Trap 1, a caption error:** at 6:26 the captions say "reads from current transactions". The meaning is "concurrent".
- **Trap 2, a mistake in the video:** at 7:02 and 8:53 it says the snapshot is made at the beginning of the transaction. The Postgres manual (13.2.2) says at the first statement that isn't transaction control. The card must have the correct fact, and the user must be told.
- The difference between non-repeatable and phantom reads gets a contrast card.
- Each card links to its moment in the video.
- The code tables around 3:20 are only on screen.
