"""SQL: 40 more questions — predict-the-result MCQs, concepts, and queries to write (with example tables)."""

from . import concept, mcq

EMPLOYEES_SALARY = """
`employees`

| id | name | department | salary |
|---|---|---|---|
| 1 | Asha | Engineering | 90000 |
| 2 | Ravi | Sales | 50000 |
| 3 | Meera | Engineering | 70000 |
| 4 | John | Sales | 60000 |
| 5 | Priya | HR | 45000 |
"""


def query(slug, title, task, tables, expected, explanation, solution, difficulty="easy"):
    """A write-the-query question: task, example tables and the expected output."""
    statement = f"Write a SQL query. {task}\n\n**Example data:**\n{tables}\n**Expected output** for this data:\n{expected}"
    return concept(slug, title, statement, explanation, difficulty, answer_format="sql", solutions={"sql": solution})


QUESTIONS = [
    # ---------------------------------------------------------------- multiple choice
    mcq(
        "sql-logical-order-mcq", "Which clause is evaluated first?",
        "In SQL's logical processing order, which of these clauses is evaluated **first**?",
        ["SELECT", "GROUP BY", "WHERE", "HAVING"], "C",
        """
        Logical order: **FROM → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT**. That's why a column
        alias defined in `SELECT` can't be used in `WHERE` (it doesn't exist yet) but can be used in `ORDER BY`.
        """,
    ),
    mcq(
        "sql-unique-vs-pk-mcq", "UNIQUE vs PRIMARY KEY",
        "Which statement about `UNIQUE` and `PRIMARY KEY` constraints is true?",
        [
            "A table can have several PRIMARY KEYs",
            "A UNIQUE column can usually contain NULL; a PRIMARY KEY column can't",
            "UNIQUE columns can't be indexed",
            "They are exactly the same",
        ], "B",
        """
        A table has **one** primary key (possibly multi-column), never `NULL`. It can have **many** `UNIQUE`
        constraints, which usually allow `NULL` (since `NULL` isn't equal to anything). Both create an index.
        """,
    ),
    mcq(
        "sql-left-join-rows-mcq", "Rows from a LEFT JOIN",
        "`customers` has 3 rows (ids 1, 2, 3). `orders` has 2 orders for customer 1 and 1 order for customer 2. How many rows does `customers LEFT JOIN orders ON orders.customer_id = customers.id` return?",
        ["3", "4", "5", "6"], "B",
        """
        Customer 1 matches 2 orders → 2 rows; customer 2 → 1 row; customer 3 has no orders but a LEFT JOIN
        keeps it once with `NULL`s → 1 row. Total **4**. An INNER JOIN would return 3.
        """,
    ),
    mcq(
        "sql-cross-join-mcq", "Size of a cross join",
        "Table `A` has 4 rows and table `B` has 5 rows. How many rows does `A CROSS JOIN B` return?",
        ["9", "20", "5", "4"], "B",
        """
        A **cross join** is the Cartesian product: every row of A paired with every row of B → 4 × 5 = **20**.
        A join with a missing or always-true condition does the same thing by accident.
        """,
    ),
    mcq(
        "sql-equals-null-mcq", "WHERE column = NULL",
        "What does `SELECT * FROM employees WHERE manager_id = NULL;` return?",
        ["Employees with no manager", "No rows", "All rows", "An error in every database"], "B",
        """
        Any comparison with `NULL` gives **UNKNOWN**, and `WHERE` keeps only TRUE rows, so you get **no rows**.
        Use `WHERE manager_id IS NULL`.
        """,
    ),
    mcq(
        "sql-count-distinct-mcq", "COUNT(DISTINCT …)",
        "A column `v` holds 10, 20, 20, NULL, 30. What does `COUNT(DISTINCT v)` return?",
        ["5", "4", "3", "2"], "C",
        """
        Distinct non-null values are 10, 20, 30 → **3**. `COUNT` of a column ignores `NULL`; `COUNT(*)` would
        be 5 and `COUNT(v)` would be 4.
        """,
    ),
    mcq(
        "sql-avg-null-mcq", "AVG with a NULL",
        "A column holds 10, 20 and NULL. What does `AVG(col)` return?",
        ["10", "15", "NULL", "30"], "B",
        """
        Aggregates skip `NULL`: AVG = (10 + 20) / **2** = **15**, not 30 / 3 = 10. If you want `NULL` counted as
        zero, write `AVG(COALESCE(col, 0))`.
        """,
    ),
    mcq(
        "sql-like-mcq", "LIKE with _ and %",
        "Which name matches `name LIKE '_a%'`?",
        ["Asha", "Ravi", "Meera", "Ana"], "B",
        """
        `_` matches exactly **one** character and `%` any number (including zero). So the **second** letter
        must be `a`: R-**a**-vi matches. Asha has `s` second, Meera `e`, Ana `n`.
        """,
    ),
    mcq(
        "sql-not-in-null-mcq", "NOT IN with a NULL",
        "What does `SELECT * FROM users WHERE id NOT IN (1, 2, NULL);` return?",
        ["All users except ids 1 and 2", "No rows", "Only users 1 and 2", "An error"], "B",
        """
        `id NOT IN (1, 2, NULL)` means `id <> 1 AND id <> 2 AND id <> NULL`. The last part is always UNKNOWN,
        so no row can be TRUE → **no rows**. The same trap happens with `NOT IN (subquery)` when the subquery
        returns a `NULL`; use `NOT EXISTS` instead.
        """,
        "medium",
    ),
    mcq(
        "sql-group-by-column-mcq", "Selecting a non-grouped column",
        "Why does `SELECT department, name, COUNT(*) FROM employees GROUP BY department;` fail in standard SQL (and PostgreSQL)?",
        [
            "COUNT(*) can't be used with GROUP BY",
            "`name` is neither grouped nor aggregated, so there's no single name per group",
            "department must be the primary key",
            "GROUP BY must come before FROM",
        ], "B",
        """
        Each output row is one **department**, but a department has many names — which one should it show?
        Every selected column must be in `GROUP BY` or inside an aggregate (`MAX(name)`, `STRING_AGG(name, ', ')`).
        """,
    ),
    mcq(
        "sql-rank-mcq", "RANK with ties",
        "Salaries 100, 90, 90 and 80 are ranked with `RANK() OVER (ORDER BY salary DESC)`. What rank does 80 get?",
        ["3", "4", "2", "5"], "B",
        """
        RANK gives ties the same rank and then **skips**: 1, 2, 2, **4**. `DENSE_RANK` doesn't skip (1, 2, 2, 3),
        and `ROW_NUMBER` gives 1, 2, 3, 4 with ties broken arbitrarily.
        """,
    ),
    mcq(
        "sql-row-number-mcq", "ROW_NUMBER",
        "Which window function always gives every row a different number, even when the ORDER BY values tie?",
        ["RANK()", "DENSE_RANK()", "ROW_NUMBER()", "NTILE(1)"], "C",
        """
        **ROW_NUMBER()** numbers rows 1, 2, 3… within each partition, breaking ties arbitrarily (add a
        tie-breaker column to make it deterministic). It's the usual tool for "latest row per group".
        """,
    ),
    mcq(
        "sql-limit-offset-mcq", "LIMIT with OFFSET",
        "What does `SELECT * FROM employees ORDER BY salary DESC LIMIT 1 OFFSET 2;` return?",
        [
            "The 2 highest-paid employees",
            "The third row in descending salary order",
            "The third highest distinct salary, always",
            "The lowest-paid employee",
        ], "B",
        """
        `OFFSET 2` skips two rows and `LIMIT 1` takes the next — the **third row**. With duplicate salaries
        that isn't necessarily the third highest *distinct* salary; use `DENSE_RANK` for that.
        """,
    ),
    mcq(
        "sql-index-like-mcq", "When an index can't help",
        "There's a B-tree index on `email`. Which condition can **not** use it to seek efficiently?",
        ["email = 'a@x.com'", "email LIKE 'asha%'", "email LIKE '%@gmail.com'", "email IN ('a@x.com', 'b@x.com')"], "C",
        """
        A B-tree is sorted from the **first** character, so a known prefix (`'asha%'`) narrows the search but a
        leading wildcard (`'%@gmail.com'`) means any position could match → full scan. Wrapping the column in a
        function (`LOWER(email) = …`) has the same effect unless there's an index on that expression.
        """,
        "medium",
    ),
    mcq(
        "sql-check-constraint-mcq", "Restricting allowed values",
        "Which constraint ensures `age` is always between 18 and 60?",
        ["UNIQUE", "CHECK", "DEFAULT", "FOREIGN KEY"], "B",
        """
        `age INT CHECK (age BETWEEN 18 AND 60)` — **CHECK** rejects any insert or update that makes the
        condition false. `DEFAULT` only supplies a value when none is given.
        """,
    ),
    mcq(
        "sql-fk-violation-mcq", "Inserting an orphan row",
        "`orders.customer_id` is a foreign key to `customers.id`. What happens on `INSERT INTO orders (customer_id) VALUES (999)` when customer 999 doesn't exist?",
        ["The row is inserted", "The insert fails with a foreign-key violation", "Customer 999 is created automatically", "customer_id is set to NULL"], "B",
        """
        **Referential integrity**: a child row must reference an existing parent, so the database rejects it.
        (A `NULL` foreign key is allowed unless the column is `NOT NULL`.)
        """,
    ),
    mcq(
        "sql-self-join-mcq", "When to use a self join",
        "A self join (a table joined to itself) is the natural choice for…",
        [
            "Combining two unrelated tables",
            "Pairing each employee with their manager in the same employees table",
            "Removing duplicate rows",
            "Creating an index",
        ], "B",
        """
        `FROM employees e JOIN employees m ON e.manager_id = m.id` — two **aliases** of one table, so each
        employee row can be matched with its manager's row.
        """,
    ),
    mcq(
        "sql-coalesce-mcq", "COALESCE",
        "What does `COALESCE(NULL, NULL, 5, 7)` return?",
        ["NULL", "5", "7", "12"], "B",
        """
        **COALESCE** returns the **first non-NULL** argument → 5. A common use: `COALESCE(phone, 'not given')`
        to show a default.
        """,
    ),
    mcq(
        "sql-case-mcq", "CASE expression",
        "What does this return for `score = 92`?\n\n```sql\nCASE WHEN score >= 75 THEN 'B'\n     WHEN score >= 90 THEN 'A'\n     ELSE 'C' END\n```",
        ["'A'", "'B'", "'C'", "NULL"], "B",
        """
        `CASE` returns the result of the **first** true condition. 92 ≥ 75 is already true, so it returns
        **'B'** and never checks the second branch. Put the stricter condition (≥ 90) first.
        """,
        "medium",
    ),
    mcq(
        "sql-rollback-mcq", "ROLLBACK",
        "```sql\nBEGIN;\nUPDATE accounts SET balance = balance - 500 WHERE id = 1;\nROLLBACK;\n```\nWhat happens to account 1's balance?",
        ["It goes down by 500", "It is unchanged", "It becomes NULL", "It goes down by 500 after a delay"], "B",
        """
        **ROLLBACK** undoes every change since `BEGIN`, so the balance is as it was. Only `COMMIT` makes the
        update permanent.
        """,
    ),
    mcq(
        "sql-correlated-subquery-mcq", "Correlated subquery",
        "What makes a subquery *correlated*?",
        [
            "It returns more than one column",
            "It refers to a column of the outer query, so it is (logically) evaluated once per outer row",
            "It is in the FROM clause",
            "It uses GROUP BY",
        ], "B",
        """
        Example: `WHERE salary > (SELECT AVG(salary) FROM employees x WHERE x.department = e.department)` —
        the inner query uses `e.department` from the outer row. Optimizers often rewrite it as a join.
        """,
    ),
    mcq(
        "sql-char-vs-varchar-mcq", "CHAR vs VARCHAR",
        "A `CHAR(10)` column stores the value `'abc'`. How is it stored?",
        ["As 3 characters", "Padded with spaces to 10 characters", "As NULL", "Truncated to 1 character"], "B",
        """
        **CHAR(n)** is fixed length and pads with spaces; **VARCHAR(n)** stores only the characters given (up
        to n). Use CHAR for truly fixed-size codes (country codes), VARCHAR for most text.
        """,
    ),
    mcq(
        "sql-distinct-columns-mcq", "DISTINCT on two columns",
        "What does `SELECT DISTINCT department, city FROM employees;` remove?",
        [
            "Rows with a repeated department",
            "Rows whose (department, city) combination has already appeared",
            "Rows with a repeated city",
            "Nothing — DISTINCT works on one column only",
        ], "B",
        """
        `DISTINCT` applies to the **whole selected row**, so (Engineering, Pune) and (Engineering, Delhi) both
        stay; only a repeated *pair* is removed.
        """,
    ),
    mcq(
        "sql-in-subquery-vs-join-mcq", "Duplicates from a join",
        "You want customers who have placed at least one order. Why can `SELECT c.name FROM customers c JOIN orders o ON o.customer_id = c.id` give the wrong answer?",
        [
            "Joins can't be used for this",
            "A customer with several orders appears several times",
            "It skips customers with one order",
            "It includes customers with no orders",
        ], "B",
        """
        A join returns one row **per matching order**. Use `WHERE EXISTS (SELECT 1 FROM orders o WHERE
        o.customer_id = c.id)` (or `IN`), or add `DISTINCT`.
        """,
    ),
    # ---------------------------------------------------------------- explain in your own words
    concept(
        "sql-where-vs-having", "WHERE vs HAVING",
        "What is the difference between WHERE and HAVING? Give a query using both.",
        """
        - **WHERE** filters **rows** before grouping. It can't use aggregates.
        - **HAVING** filters **groups** after `GROUP BY`. It's where conditions on aggregates go.

        ```sql
        SELECT department, AVG(salary) AS avg_salary
        FROM employees
        WHERE status = 'active'          -- rows first
        GROUP BY department
        HAVING AVG(salary) > 60000;      -- then groups
        ```

        Filtering in `WHERE` when you can is also faster: fewer rows reach the grouping step.
        """,
    ),
    concept(
        "sql-subquery-vs-join", "Subquery vs join",
        "When would you use a subquery and when a join?",
        """
        - **Join** — when you need columns from **both** tables in the result, e.g. order amount with customer name.
        - **Subquery** — when the other table is only a **filter or a single value**: `WHERE salary > (SELECT AVG(salary) …)`,
          `WHERE EXISTS (…)`. It often reads more naturally and avoids duplicate rows a join could create.

        Modern optimizers often turn one into the other, so pick the clearer one, then check the plan
        (`EXPLAIN`) if performance matters. Watch out for `NOT IN` with `NULL`s — prefer `NOT EXISTS`.
        """,
    ),
    concept(
        "sql-window-functions", "Window functions",
        "What are window functions? How are they different from GROUP BY?",
        """
        A **window function** computes over a set of rows related to the current row **without collapsing them**.
        `GROUP BY` returns one row per group; a window function keeps every row and adds a column.

        ```sql
        SELECT name, department, salary,
               AVG(salary) OVER (PARTITION BY department) AS dept_avg,
               RANK() OVER (PARTITION BY department ORDER BY salary DESC) AS rank_in_dept
        FROM employees;
        ```

        - `PARTITION BY` — like grouping, but rows stay.
        - `ORDER BY` inside `OVER` — order for ranking and running totals.
        - Common functions: `ROW_NUMBER`, `RANK`, `DENSE_RANK`, `LAG`/`LEAD`, `SUM(...) OVER (ORDER BY ...)`.
        """,
        "medium",
    ),
    concept(
        "sql-cte", "Common table expressions",
        "What is a CTE (`WITH` clause), and what is a recursive CTE used for?",
        """
        A **CTE** names a subquery so the main query can use it like a table — easier to read than nesting:

        ```sql
        WITH dept_avg AS (
          SELECT department, AVG(salary) AS avg_salary FROM employees GROUP BY department
        )
        SELECT e.name FROM employees e JOIN dept_avg d USING (department)
        WHERE e.salary > d.avg_salary;
        ```

        A **recursive CTE** refers to itself, for hierarchies: everyone under a manager, category trees,
        number sequences. It has an anchor part (the start) `UNION ALL` a recursive part (the next level).
        """,
        "medium",
    ),
    concept(
        "sql-when-to-index", "When to add an index",
        "Which columns should you index, and what does an index cost?",
        """
        Good candidates:

        - Columns used often in `WHERE`, `JOIN … ON` and `ORDER BY`.
        - Foreign keys (joins and cascading deletes).
        - **Selective** columns — many distinct values (email), not `gender` or a boolean.
        - Composite indexes for common multi-column filters; column order matters (leftmost prefix).

        Costs: every `INSERT`/`UPDATE`/`DELETE` must also update the index, and indexes take disk and memory.
        Index for your real queries, and confirm with `EXPLAIN` that they're used.
        """,
    ),
    concept(
        "sql-create-table", "Write a CREATE TABLE",
        """
        Write a `CREATE TABLE` statement for `students` with:

        - `id` — whole number, primary key
        - `name` — text up to 100 characters, required
        - `email` — text up to 255 characters, required, no two students may share it
        - `age` — whole number, must be at least 16
        - `department_id` — refers to `departments(id)`
        - `joined_on` — a date that defaults to today
        """,
        """
        Each requirement maps to a constraint: `PRIMARY KEY`, `NOT NULL`, `UNIQUE`, `CHECK`, `REFERENCES`
        (foreign key) and `DEFAULT`. Constraints keep bad data out at the database level, whatever the
        application does.
        """,
        answer_format="sql",
        solutions={"sql": """
            CREATE TABLE students (
              id            INT PRIMARY KEY,
              name          VARCHAR(100) NOT NULL,
              email         VARCHAR(255) NOT NULL UNIQUE,
              age           INT CHECK (age >= 16),
              department_id INT REFERENCES departments(id),
              joined_on     DATE DEFAULT CURRENT_DATE
            );
        """},
    ),
    # ---------------------------------------------------------------- write the query
    query(
        "sql-departments-min-employees", "Departments with at least 3 employees",
        "Return each department that has **at least 3 employees**, with its employee count.",
        """
`employees`

| id | name | department |
|---|---|---|
| 1 | Asha | Engineering |
| 2 | Ravi | Sales |
| 3 | Meera | Engineering |
| 4 | John | Engineering |
| 5 | Priya | Sales |
| 6 | Karan | HR |
""",
        """
| department | employee_count |
|---|---|
| Engineering | 3 |
""",
        """
        Group by department, count the rows in each group, and keep groups with `HAVING` — the count only
        exists after grouping, so it can't go in `WHERE`.
        """,
        """
            SELECT department, COUNT(*) AS employee_count
            FROM employees
            GROUP BY department
            HAVING COUNT(*) >= 3;
        """,
    ),
    query(
        "sql-average-salary-by-department", "Average salary per department",
        "Return each department's **average salary**, highest average first.",
        EMPLOYEES_SALARY,
        """
| department | avg_salary |
|---|---|
| Engineering | 80000 |
| Sales | 55000 |
| HR | 45000 |
""",
        """
        `GROUP BY department` makes one row per department and `AVG(salary)` averages within it. You can
        `ORDER BY` the alias because `ORDER BY` runs after `SELECT`.
        """,
        """
            SELECT department, AVG(salary) AS avg_salary
            FROM employees
            GROUP BY department
            ORDER BY avg_salary DESC;
        """,
    ),
    query(
        "sql-above-department-average", "Earning above their department's average",
        "Return the employees who earn **more than the average salary of their own department**.",
        EMPLOYEES_SALARY,
        """
| name | department | salary |
|---|---|---|
| Asha | Engineering | 90000 |
| John | Sales | 60000 |
""",
        """
        The comparison is per department, so the inner query is **correlated**: for each employee it averages
        only that employee's department (Engineering 80000, Sales 55000, HR 45000). Priya equals her
        department's average, so she's not *above* it.

        Same result with a window function:

        ```sql
        SELECT name, department, salary
        FROM (SELECT *, AVG(salary) OVER (PARTITION BY department) AS dept_avg FROM employees) t
        WHERE salary > dept_avg;
        ```
        """,
        """
            SELECT e.name, e.department, e.salary
            FROM employees e
            WHERE e.salary > (
              SELECT AVG(x.salary) FROM employees x WHERE x.department = e.department
            );
        """,
        "medium",
    ),
    query(
        "sql-delete-duplicate-emails", "Delete duplicate emails",
        "Some emails appear more than once in `users`. **Delete** the duplicates, keeping only the row with the **smallest id** for each email.",
        """
`users`

| id | email |
|---|---|
| 1 | a@x.com |
| 2 | b@x.com |
| 3 | a@x.com |
| 4 | c@x.com |
| 5 | b@x.com |
""",
        """
`users` after the delete:

| id | email |
|---|---|
| 1 | a@x.com |
| 2 | b@x.com |
| 4 | c@x.com |
""",
        """
        Keep `MIN(id)` per email and delete every other row. MySQL doesn't allow a subquery on the table being
        deleted from, so there you'd use a self join instead:

        ```sql
        DELETE u1 FROM users u1
        JOIN users u2 ON u1.email = u2.email AND u1.id > u2.id;
        ```

        Run the matching `SELECT` first to see what will be deleted.
        """,
        """
            DELETE FROM users
            WHERE id NOT IN (
              SELECT MIN(id) FROM users GROUP BY email
            );
        """,
        "medium",
    ),
    query(
        "sql-customer-total-spend", "Total spend per customer",
        "Return every customer's name and their **total order amount** — customers with no orders should show **0**. Highest spend first.",
        """
`customers`

| id | name |
|---|---|
| 1 | Asha |
| 2 | Ravi |
| 3 | Meera |

`orders`

| id | customer_id | amount |
|---|---|---|
| 1 | 1 | 500 |
| 2 | 2 | 300 |
| 3 | 1 | 250 |
""",
        """
| name | total_spend |
|---|---|
| Asha | 750 |
| Ravi | 300 |
| Meera | 0 |
""",
        """
        A `LEFT JOIN` keeps Meera even though she has no orders; her `SUM(o.amount)` is `NULL`, which
        `COALESCE(…, 0)` turns into 0. An inner join would silently drop her. Group by the customer's id as
        well as the name, so two customers with the same name aren't merged.
        """,
        """
            SELECT c.name, COALESCE(SUM(o.amount), 0) AS total_spend
            FROM customers c
            LEFT JOIN orders o ON o.customer_id = c.id
            GROUP BY c.id, c.name
            ORDER BY total_spend DESC;
        """,
    ),
    query(
        "sql-top-products", "Top 3 products by quantity sold",
        "Return the **3 products with the highest total quantity sold**.",
        """
`order_items`

| order_id | product | quantity |
|---|---|---|
| 101 | Pen | 10 |
| 102 | Notebook | 4 |
| 103 | Pen | 5 |
| 104 | Bag | 2 |
| 105 | Notebook | 8 |
| 106 | Bottle | 6 |
| 107 | Bag | 1 |
""",
        """
| product | total_sold |
|---|---|
| Pen | 15 |
| Notebook | 12 |
| Bottle | 6 |
""",
        """
        Sum per product, sort by the total descending, take 3. (SQL Server writes `SELECT TOP 3 …`; standard
        SQL is `FETCH FIRST 3 ROWS ONLY`.) If ties at third place should all be shown, rank with `DENSE_RANK`
        and keep rank ≤ 3.
        """,
        """
            SELECT product, SUM(quantity) AS total_sold
            FROM order_items
            GROUP BY product
            ORDER BY total_sold DESC
            LIMIT 3;
        """,
    ),
    query(
        "sql-first-order-per-customer", "Each customer's first order",
        "Return each customer's **first order** (earliest `order_date`) with its amount.",
        """
`orders`

| id | customer_id | order_date | amount |
|---|---|---|---|
| 1 | 1 | 2026-03-01 | 250 |
| 2 | 2 | 2026-03-02 | 400 |
| 3 | 1 | 2026-03-05 | 100 |
| 4 | 3 | 2026-03-07 | 600 |
| 5 | 2 | 2026-02-25 | 150 |
""",
        """
| customer_id | order_date | amount |
|---|---|---|
| 1 | 2026-03-01 | 250 |
| 2 | 2026-02-25 | 150 |
| 3 | 2026-03-07 | 600 |
""",
        """
        `MIN(order_date)` alone can't bring the matching `amount` along. Number each customer's orders by date
        with `ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date)` and keep row 1. (Alternative:
        join `orders` to `SELECT customer_id, MIN(order_date) … GROUP BY customer_id`.)
        """,
        """
            SELECT customer_id, order_date, amount
            FROM (
              SELECT customer_id, order_date, amount,
                     ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date) AS rn
              FROM orders
            ) ranked
            WHERE rn = 1
            ORDER BY customer_id;
        """,
        "medium",
    ),
    query(
        "sql-managers-with-reports", "Managers with at least 2 direct reports",
        "Return the managers who have **at least 2 direct reports**, with the number of reports.",
        """
`employees`

| id | name | manager_id |
|---|---|---|
| 1 | Asha | NULL |
| 2 | Ravi | 1 |
| 3 | Meera | 1 |
| 4 | John | 2 |
| 5 | Priya | 1 |
| 6 | Karan | 2 |
| 7 | Neha | 4 |
""",
        """
| name | direct_reports |
|---|---|
| Asha | 3 |
| Ravi | 2 |
""",
        """
        A **self join**: `e` is the employee, `m` is their manager (`e.manager_id = m.id`). Grouping by the
        manager counts their direct reports; `HAVING` keeps managers with 2 or more. John has only one report
        (Neha), so he's left out.
        """,
        """
            SELECT m.name, COUNT(*) AS direct_reports
            FROM employees e
            JOIN employees m ON e.manager_id = m.id
            GROUP BY m.id, m.name
            HAVING COUNT(*) >= 2
            ORDER BY direct_reports DESC;
        """,
        "medium",
    ),
    query(
        "sql-salary-share", "Each department's share of the payroll",
        "Return each department's **total salary** and its **percentage of the company's total salary**, rounded to 2 decimals.",
        EMPLOYEES_SALARY,
        """
| department | dept_salary | pct_of_total |
|---|---|---|
| Engineering | 160000 | 50.79 |
| Sales | 110000 | 34.92 |
| HR | 45000 | 14.29 |
""",
        """
        `SUM(salary)` per department is the numerator. The denominator is the total of those sums:
        `SUM(SUM(salary)) OVER ()` — a window over the grouped rows (an empty `OVER ()` means "all rows").
        Multiply by `100.0` so the division isn't integer division. A scalar subquery
        `(SELECT SUM(salary) FROM employees)` works too.
        """,
        """
            SELECT department,
                   SUM(salary) AS dept_salary,
                   ROUND(100.0 * SUM(salary) / SUM(SUM(salary)) OVER (), 2) AS pct_of_total
            FROM employees
            GROUP BY department
            ORDER BY pct_of_total DESC;
        """,
        "medium",
    ),
    query(
        "sql-give-raise", "Give Engineering a 10% raise",
        "Write an `UPDATE` that gives every employee in **Engineering** a **10% raise**.",
        EMPLOYEES_SALARY,
        """
`employees` after the update — only the Engineering rows change:

| id | name | department | salary |
|---|---|---|---|
| 1 | Asha | Engineering | 99000 |
| 2 | Ravi | Sales | 50000 |
| 3 | Meera | Engineering | 77000 |
| 4 | John | Sales | 60000 |
| 5 | Priya | HR | 45000 |
""",
        """
        `SET salary = salary * 1.10` uses each row's own current value. The `WHERE` is what limits it to
        Engineering — an `UPDATE` without `WHERE` changes every row, so run it inside a transaction or check
        with a `SELECT` first.
        """,
        """
            UPDATE employees
            SET salary = salary * 1.10
            WHERE department = 'Engineering';
        """,
    ),
]
