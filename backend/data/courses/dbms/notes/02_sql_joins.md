# SQL Queries & Joins
topic_id: sql_joins

## INNER, LEFT, RIGHT & FULL OUTER JOIN
- **INNER JOIN:** Returns only rows where the join predicate matches in both tables.
- **LEFT OUTER JOIN:** Returns all rows from the left table and matched rows from the right table; unmatched right columns become `NULL`.
- **RIGHT OUTER JOIN:** Returns all rows from the right table and matched rows from the left table.
- **FULL OUTER JOIN:** Returns all rows from both tables, filling `NULL` wherever a match does not exist.
- **NATURAL JOIN:** Implicitly joins on all columns with identical names; risky in production if schemas evolve.

## GROUP BY, HAVING vs WHERE Execution Order
SQL logical query execution order:
1. `FROM` / `JOIN`
2. `WHERE` (filters **individual rows before grouping**; cannot contain aggregate functions like `SUM` or `COUNT`)
3. `GROUP BY` (forms groups; every non-aggregated column in `SELECT` must appear in `GROUP BY`)
4. `HAVING` (filters **groups after aggregation**, e.g., `HAVING COUNT(*) > 3`)
5. `SELECT`
6. `ORDER BY` / `LIMIT`

## Correlated Subqueries, IN & EXISTS
- **Uncorrelated Subquery:** Inner query runs once and passes its result set to the outer query.
- **Correlated Subquery:** Inner query references a column from the outer query and executes logically once per outer row.
- **`EXISTS` vs `IN`:** `EXISTS` returns boolean `TRUE` as soon as the first matching row is found (short-circuits and handles `NULL`s safely). `NOT IN` fails unexpectedly if the subquery returns even a single `NULL` because `x != NULL` evaluates to `UNKNOWN`.

## Relational Algebra Basics
- **Selection ($\sigma_p$):** Filters rows (horizontal subset).
- **Projection ($\pi_A$):** Selects columns and eliminates duplicates (vertical subset).
- **Division ($\div$):** Used for "for all" queries (e.g., find students who enrolled in *all* core courses). Defined as $\pi_X(R) - \pi_X((\pi_X(R) \times S) - R)$.
