# SQL window functions in practice (blog article, 2024)

A window function computes a value for each row from a set of related rows, without collapsing them as GROUP BY does.
`PARTITION BY` splits the rows into groups. `ORDER BY` inside `OVER` puts each group in order.
`ROW_NUMBER()` numbers rows 1, 2, 3 even for ties. `RANK()` gives ties the same number and leaves a gap: 1, 1, 3. `DENSE_RANK()` leaves no gap: 1, 1, 2.
You can't use a window function in WHERE, because WHERE runs before window functions. Put the query in a subquery or CTE and filter outside.
