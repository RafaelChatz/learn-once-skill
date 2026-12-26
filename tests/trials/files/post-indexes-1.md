Instagram post by dev.tips, slides 1-6 (typed over from screenshots)
https://www.instagram.com/p/DTrialAbc1/

5 things about Postgres indexes nobody tells you! 🚀 Follow for more
1. An index makes reads faster but every INSERT and UPDATE slower, because the index has to be changed too.
2. Postgres automatically creates an index on every foreign key.
3. A query that filters on lower(email) can't use a normal index on email. You need an expression index.
4. In a multicolumn index (a, b), a filter on b alone hardly profits.
5. Use EXPLAIN ANALYZE to see if your index is used.
Comment INDEX and I'll send you my free ebook!
