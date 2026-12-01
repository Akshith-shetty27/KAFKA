"""
Hidden test data for the SQL write-the-query questions (like LeetCode's hidden tests).

HIDDEN[slug] is a list of datasets, each written like the statement's example
data: a `table` label line, then a Markdown table. The expected results are
not written here — they're computed at seed time by running the question's
reference query (apps/catalog/sql_judge.py), so they can't drift from it.
Each dataset targets an edge case: ties, NULLs, empty results, unsorted input.

ORDERED: questions whose statement asks for a specific order; every other
result is compared in any order. (Ordered datasets avoid ties in the sort key.)

SCHEMA_CHECKS: write-the-DDL questions. After the student's CREATE TABLE runs
(with foreign keys on), each check must succeed ("ok"), fail ("error"), or
return a value.
"""

ORDERED = {"sql-average-salary-by-department", "sql-customer-total-spend"}

HIDDEN = {
    "sql-second-highest-salary": [
        """
        `employees`

        | id | name | salary |
        |---|---|---|
        | 1 | Asha | 50000 |
        | 2 | Ravi | 50000 |
        | 3 | Meera | 50000 |
        """,
        """
        `employees`

        | id | name | salary |
        |---|---|---|
        | 1 | Asha | 300 |
        | 2 | Ravi | 200 |
        | 3 | Meera | 300 |
        | 4 | John | 100 |
        """,
    ],
    "sql-earning-more-than-manager": [
        """
        `employees`

        | id | name | salary | manager_id |
        |---|---|---|---|
        | 1 | Priya | 100000 | NULL |
        | 2 | Arjun | 90000 | 1 |
        | 3 | Kavya | 100000 | 1 |
        | 4 | Rahul | 95000 | 2 |
        """,
        """
        `employees`

        | id | name | salary | manager_id |
        |---|---|---|---|
        | 1 | Priya | 100000 | NULL |
        """,
    ],
    "sql-duplicate-emails": [
        """
        `users`

        | id | email |
        |---|---|
        | 1 | a@mail.com |
        | 2 | a@mail.com |
        | 3 | a@mail.com |
        | 4 | b@mail.com |
        """,
        """
        `users`

        | id | email |
        |---|---|
        | 1 | a@mail.com |
        | 2 | b@mail.com |
        | 3 | c@mail.com |
        """,
    ],
    "sql-top-salary-per-department": [
        """
        `employees`

        | id | name | salary | dept_id |
        |---|---|---|---|
        | 1 | Asha | 60000 | 1 |
        | 2 | Ravi | 80000 | 2 |
        | 3 | Meera | 80000 | 2 |
        | 4 | John | 50000 | 2 |

        `departments`

        | id | name |
        |---|---|
        | 1 | Design |
        | 2 | Support |
        | 3 | Legal |
        """,
    ],
    "sql-customers-without-orders": [
        """
        `customers`

        | id | name |
        |---|---|
        | 1 | Asha |
        | 2 | Ravi |

        `orders`

        | id | customer_id | total |
        |---|---|---|
        | 1 | 1 | 100 |
        | 2 | 2 | 200 |
        """,
        """
        `customers`

        | id | name |
        |---|---|
        | 1 | Asha |
        | 2 | Ravi |

        `orders`

        | id | customer_id | total |
        |---|---|---|
        """,
    ],
    "sql-running-total": [
        """
        `sales`

        | sale_date | amount |
        |---|---|
        | 2026-02-03 | 30 |
        | 2026-02-01 | 10 |
        | 2026-02-02 | 20 |
        """,
    ],
    "sql-departments-min-employees": [
        """
        `employees`

        | id | name | department |
        |---|---|---|
        | 1 | A | HR |
        | 2 | B | HR |
        | 3 | C | HR |
        | 4 | D | HR |
        | 5 | E | Sales |
        | 6 | F | Sales |
        | 7 | G | Sales |
        | 8 | H | Ops |
        | 9 | I | Ops |
        """,
        """
        `employees`

        | id | name | department |
        |---|---|---|
        | 1 | A | HR |
        | 2 | B | Sales |
        """,
    ],
    "sql-average-salary-by-department": [
        """
        `employees`

        | id | name | department | salary |
        |---|---|---|---|
        | 1 | A | IT | 50000 |
        | 2 | B | IT | 60001 |
        | 3 | C | Ops | 30000 |
        | 4 | D | Legal | 70000 |
        """,
    ],
    "sql-above-department-average": [
        """
        `employees`

        | id | name | department | salary |
        |---|---|---|---|
        | 1 | A | IT | 50000 |
        | 2 | B | IT | 50000 |
        | 3 | C | Ops | 40000 |
        | 4 | D | Ops | 60000 |
        """,
    ],
    "sql-delete-duplicate-emails": [
        """
        `users`

        | id | email |
        |---|---|
        | 1 | x@x.com |
        | 2 | x@x.com |
        | 3 | x@x.com |
        | 4 | y@x.com |
        """,
        """
        `users`

        | id | email |
        |---|---|
        | 1 | x@x.com |
        | 2 | y@x.com |
        """,
    ],
    "sql-customer-total-spend": [
        """
        `customers`

        | id | name |
        |---|---|
        | 1 | Neel |
        | 2 | Zara |
        | 3 | Om |

        `orders`

        | id | customer_id | amount |
        |---|---|---|
        | 1 | 1 | 100 |
        | 2 | 3 | 300 |
        | 3 | 1 | 50 |
        """,
    ],
    "sql-top-products": [
        """
        `order_items`

        | order_id | product | quantity |
        |---|---|---|
        | 1 | Pen | 3 |
        | 2 | Ink | 5 |
        """,
        """
        `order_items`

        | order_id | product | quantity |
        |---|---|---|
        | 1 | Pen | 3 |
        | 2 | Ink | 9 |
        | 3 | Pad | 4 |
        | 4 | Pen | 4 |
        | 5 | Tag | 1 |
        """,
    ],
    "sql-first-order-per-customer": [
        """
        `orders`

        | id | customer_id | order_date | amount |
        |---|---|---|---|
        | 1 | 7 | 2026-05-09 | 90 |
        | 2 | 7 | 2026-05-01 | 40 |
        | 3 | 7 | 2026-05-04 | 70 |
        """,
    ],
    "sql-managers-with-reports": [
        """
        `employees`

        | id | name | manager_id |
        |---|---|---|
        | 1 | A | NULL |
        | 2 | B | 1 |
        | 3 | C | 2 |
        | 4 | D | 3 |
        """,
    ],
    "sql-salary-share": [
        """
        `employees`

        | id | name | department | salary |
        |---|---|---|---|
        | 1 | A | IT | 20000 |
        | 2 | B | IT | 10000 |
        | 3 | C | Ops | 10000 |
        """,
    ],
    "sql-give-raise": [
        """
        `employees`

        | id | name | department | salary |
        |---|---|---|---|
        | 1 | A | Sales | 40000 |
        | 2 | B | HR | 30000 |
        """,
        """
        `employees`

        | id | name | department | salary |
        |---|---|---|---|
        | 1 | A | Engineering | 55555 |
        | 2 | B | Sales | 40000 |
        """,
    ],
}

SCHEMA_CHECKS = {
    "sql-create-table": {
        "setup": """
            CREATE TABLE departments (id INTEGER PRIMARY KEY);
            INSERT INTO departments (id) VALUES (1);
        """,
        "checks": [
            {"label": "A valid student can be added",
             "sql": "INSERT INTO students (id, name, email, age, department_id) VALUES (1, 'Asha', 'asha@x.com', 20, 1)",
             "expect": "ok"},
            {"label": "id is the primary key (no duplicates)",
             "sql": "INSERT INTO students (id, name, email, age, department_id) VALUES (1, 'Ravi', 'ravi@x.com', 20, 1)",
             "expect": "error"},
            {"label": "name is required",
             "sql": "INSERT INTO students (id, name, email, age, department_id) VALUES (2, NULL, 'b@x.com', 20, 1)",
             "expect": "error"},
            {"label": "email is required",
             "sql": "INSERT INTO students (id, name, email, age, department_id) VALUES (3, 'Ravi', NULL, 20, 1)",
             "expect": "error"},
            {"label": "email must be unique",
             "sql": "INSERT INTO students (id, name, email, age, department_id) VALUES (4, 'Ravi', 'asha@x.com', 20, 1)",
             "expect": "error"},
            {"label": "age must be at least 16",
             "sql": "INSERT INTO students (id, name, email, age, department_id) VALUES (5, 'Kid', 'kid@x.com', 15, 1)",
             "expect": "error"},
            {"label": "department_id must exist in departments",
             "sql": "INSERT INTO students (id, name, email, age, department_id) VALUES (6, 'Om', 'om@x.com', 20, 99)",
             "expect": "error"},
            {"label": "joined_on defaults to today",
             "sql": "SELECT joined_on = CURRENT_DATE FROM students WHERE id = 1",
             "expect": {"value": 1}},
        ],
    },
}
