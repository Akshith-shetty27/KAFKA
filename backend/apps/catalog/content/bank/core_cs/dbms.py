"""DBMS: 40 more questions (keys, normalization, transactions, concurrency, indexing, recovery)."""

from . import concept, mcq

QUESTIONS = [
    # ---------------------------------------------------------------- multiple choice
    mcq(
        "dbms-primary-key-null-mcq", "Can a primary key be NULL?",
        "Can a column that is part of a table's primary key contain `NULL`?",
        ["Yes, always", "No, never", "Only in a composite key", "Only if the column is also UNIQUE"], "B",
        """
        A primary key must identify every row, and `NULL` means "unknown", so it can't identify anything.
        This is the **entity integrity** rule: no part of a primary key may be `NULL` — in a composite
        key too. (A `UNIQUE` column, by contrast, may usually hold `NULL`.)
        """,
    ),
    mcq(
        "dbms-foreign-key-mcq", "What does a foreign key reference?",
        "A foreign key column in table `orders` must point to…",
        ["Any column of any table", "A primary key or unique key of a table", "A column with the same name", "An index on the same table"], "B",
        """
        A foreign key refers to a **primary key or a unique key** — a column that identifies exactly one
        row — usually in another table (it can be the same table, e.g. `employee.manager_id`). That is
        **referential integrity**: every `orders.customer_id` must match an existing customer.
        """,
    ),
    mcq(
        "dbms-1nf-mcq", "When is a table in 1NF?",
        "A table is in First Normal Form (1NF) when…",
        [
            "It has no transitive dependencies",
            "Every column holds a single (atomic) value and there are no repeating groups",
            "Every non-key column depends on the whole key",
            "Every determinant is a candidate key",
        ], "B",
        """
        **1NF**: each cell holds one value (no lists like `"Maths, Physics"` in one column) and no repeating
        column groups (`phone1`, `phone2`, …). The other options describe 3NF, 2NF and BCNF.
        """,
    ),
    mcq(
        "dbms-bcnf-mcq", "The BCNF rule",
        "A relation is in BCNF if, for every non-trivial functional dependency X → Y, X is…",
        ["A prime attribute", "A super key", "A non-key attribute", "Part of the primary key"], "B",
        """
        **BCNF** (Boyce–Codd): the left side of every non-trivial dependency must be a **super key**.
        3NF is slightly weaker — it also allows X → Y when Y is a prime attribute (part of some
        candidate key).
        """,
        "medium",
    ),
    mcq(
        "dbms-weak-entity-mcq", "Weak entity",
        "In an ER diagram, a weak entity is one that…",
        [
            "Has very few attributes",
            "Cannot be uniquely identified by its own attributes and depends on an owner entity",
            "Has no relationships",
            "Is stored in a temporary table",
        ], "B",
        """
        A **weak entity** has no key of its own. It's identified by the owner's key plus its own
        **partial key** (discriminator). Example: `Dependent(name)` of an `Employee` — "Riya" is only
        unique together with the employee's ID. It's drawn with a double rectangle.
        """,
    ),
    mcq(
        "dbms-many-to-many-mcq", "Storing a many-to-many relationship",
        "Students enrol in many courses and each course has many students. How is this stored in a relational schema?",
        [
            "A foreign key in the students table",
            "A separate table holding (student_id, course_id), each a foreign key",
            "One table with all student and course columns",
            "It can't be stored in a relational database",
        ], "B",
        """
        An M:N relationship becomes a **junction (bridge) table**, e.g. `enrolments(student_id, course_id)`
        with the pair as its primary key. A single foreign key can only express 1:N.
        """,
    ),
    mcq(
        "dbms-dirty-read-mcq", "Reading uncommitted data",
        "Transaction T2 reads a value that T1 has written but not yet committed; T1 then rolls back. What is this called?",
        ["Lost update", "Dirty read", "Phantom read", "Non-repeatable read"], "B",
        """
        Reading another transaction's **uncommitted** change is a **dirty read** — T2 used a value that
        officially never existed. The `READ COMMITTED` isolation level (and above) prevents it.
        """,
    ),
    mcq(
        "dbms-phantom-mcq", "New rows appear in a re-run query",
        "Within one transaction, `SELECT * FROM orders WHERE amount > 500` returns 3 rows, and running it again returns 4 because another transaction inserted and committed a row. This is a…",
        ["Dirty read", "Non-repeatable read", "Phantom read", "Deadlock"], "C",
        """
        A **phantom** is a *new row* that appears in a repeated range query. A non-repeatable read is the
        same *existing* row changing its value. Only `SERIALIZABLE` (or predicate/range locks) rules out
        phantoms in the SQL standard.
        """,
    ),
    mcq(
        "dbms-serializable-mcq", "The strictest isolation level",
        "Which isolation level prevents dirty reads, non-repeatable reads and phantom reads?",
        ["Read uncommitted", "Read committed", "Repeatable read", "Serializable"], "D",
        """
        **Serializable** makes concurrent transactions behave as if they ran one after another, so none
        of the three anomalies can happen. Stricter isolation costs concurrency, which is why most
        databases default to `READ COMMITTED`.
        """,
    ),
    mcq(
        "dbms-2pl-mcq", "What two-phase locking guarantees",
        "Basic two-phase locking (2PL) — acquire locks in a growing phase, release them in a shrinking phase — guarantees…",
        ["Freedom from deadlock", "Conflict serializability", "No starvation", "No cascading rollbacks"], "B",
        """
        2PL guarantees **conflict-serializable** schedules. It does **not** prevent deadlocks (two
        transactions can wait on each other's locks), and basic 2PL still allows cascading rollbacks —
        *strict* 2PL (hold write locks until commit) fixes that.
        """,
        "medium",
    ),
    mcq(
        "dbms-wal-mcq", "The write-ahead logging rule",
        "Under write-ahead logging (WAL), what must reach stable storage before a modified data page is written to disk?",
        ["The whole database", "The log record describing that change", "An index rebuild", "A checkpoint"], "B",
        """
        **WAL rule**: log first, data later. If the system crashes, recovery replays (redo) committed changes
        and undoes uncommitted ones from the log. This is how atomicity and durability are implemented.
        """,
    ),
    mcq(
        "dbms-range-index-mcq", "Index for a range query",
        "Which index type serves `WHERE age BETWEEN 20 AND 30` best?",
        ["Hash index", "B+ tree index", "Bitmap of primary keys", "No index helps range queries"], "B",
        """
        A **B+ tree** keeps keys sorted and links its leaves, so it finds 20 and then scans forward to 30.
        A **hash index** only answers exact-match lookups (`age = 25`).
        """,
    ),
    mcq(
        "dbms-clustered-count-mcq", "How many clustered indexes?",
        "How many clustered indexes can a table have?",
        ["One", "Two", "One per column", "Unlimited"], "A",
        """
        A clustered index decides the **physical order of the rows**, and rows can be stored in only one
        order — so **one** per table. You can have many non-clustered indexes.
        """,
    ),
    mcq(
        "dbms-candidate-key-mcq", "Find the candidate key",
        "R(A, B, C, D) has dependencies A → B, B → C and C → D. Which is a candidate key?",
        ["A", "B", "AB", "ABCD"], "A",
        """
        A⁺ = {A, B, C, D} (A → B → C → D), so **A** alone determines everything and is minimal — a candidate
        key. AB and ABCD are super keys but not minimal. B⁺ = {B, C, D} misses A.
        """,
        "medium",
    ),
    mcq(
        "dbms-closure-mcq", "Attribute closure",
        "R(A, B, C, D, E) with A → B, B → C and CD → E. What is the closure {A, D}⁺?",
        ["{A, B, C}", "{A, B, C, D}", "{A, B, C, D, E}", "{A, D}"], "C",
        """
        Start with {A, D}. A → B adds B; B → C adds C; now C and D are both present, so CD → E adds E.
        {A, D}⁺ = **{A, B, C, D, E}**, which makes AD a key of R.
        """,
        "medium",
    ),
    mcq(
        "dbms-projection-mcq", "Relational algebra: picking columns",
        "Which relational algebra operator returns only some **columns** of a relation?",
        ["σ (selection)", "π (projection)", "⋈ (join)", "∪ (union)"], "B",
        """
        **Projection π** picks columns (like the `SELECT` column list). **Selection σ** picks rows (like
        `WHERE`) — the names are easy to swap, so remember: σ = rows, π = columns.
        """,
    ),
    mcq(
        "dbms-natural-join-mcq", "Natural join",
        "A natural join of two tables joins them on…",
        [
            "The primary key of the first table only",
            "All columns that have the same name in both tables, keeping one copy of each",
            "Every pair of rows (Cartesian product)",
            "Columns you list in an ON clause",
        ], "B",
        """
        A **natural join** matches on *every* identically named column and shows each once. It's risky in
        practice: adding an unrelated column with a shared name (like `created_at`) silently changes the
        join, so explicit `JOIN … ON` is preferred.
        """,
    ),
    mcq(
        "dbms-ddl-mcq", "Which is a DDL command?",
        "Which of these is a Data Definition Language (DDL) command?",
        ["SELECT", "INSERT", "ALTER", "UPDATE"], "C",
        """
        **DDL** defines structure: `CREATE`, `ALTER`, `DROP`, `TRUNCATE`. **DML** works with the data
        inside: `SELECT`, `INSERT`, `UPDATE`, `DELETE`.
        """,
    ),
    mcq(
        "dbms-dcl-mcq", "GRANT and REVOKE",
        "`GRANT` and `REVOKE` belong to which category of SQL commands?",
        ["DDL", "DML", "DCL", "TCL"], "C",
        """
        **DCL** (Data Control Language) manages permissions: `GRANT`, `REVOKE`. **TCL** (Transaction
        Control) is `COMMIT`, `ROLLBACK`, `SAVEPOINT`.
        """,
    ),
    mcq(
        "dbms-wait-die-mcq", "The wait–die scheme",
        "In the wait–die deadlock-prevention scheme, an **older** transaction asks for a lock held by a **younger** one. What happens?",
        ["The older one is rolled back", "The older one waits", "The younger one is rolled back", "Both are rolled back"], "B",
        """
        **Wait–die** (non-preemptive): older → waits; younger → "dies" (rolls back and restarts with its
        original timestamp). **Wound–wait** is the reverse: an older one "wounds" (rolls back) the younger
        holder. Both avoid cycles because waiting only goes one way in age.
        """,
        "medium",
    ),
    mcq(
        "dbms-checkpoint-mcq", "Why checkpoints?",
        "Why does a DBMS take checkpoints?",
        [
            "To compress the data files",
            "To limit how much of the log must be scanned during crash recovery",
            "To release all locks",
            "To create a full backup",
        ], "B",
        """
        At a checkpoint, dirty pages are flushed and the point is recorded in the log. After a crash,
        recovery starts from the last checkpoint instead of the beginning of the log — much faster.
        """,
    ),
    mcq(
        "dbms-denormalization-mcq", "Why denormalize?",
        "What is the usual reason to denormalize a schema?",
        [
            "To remove redundancy",
            "To make reads faster by avoiding joins, accepting some redundancy",
            "To satisfy BCNF",
            "To reduce storage",
        ], "B",
        """
        **Denormalization** copies data (e.g. storing `customer_name` on each order) so frequent reads skip
        joins. The cost is redundancy: updates must keep the copies in sync. Common in reporting and
        read-heavy systems.
        """,
    ),
    mcq(
        "dbms-view-mcq", "What is a view?",
        "A normal (non-materialized) view is…",
        [
            "A copy of a table's data",
            "A saved query that behaves like a virtual table",
            "An index on several columns",
            "A backup of a table",
        ], "B",
        """
        A **view** stores only its query; each time you select from it, the query runs on the base tables.
        Views simplify complex queries and restrict what users can see. A **materialized view** stores
        the result and must be refreshed.
        """,
    ),
    mcq(
        "dbms-cascade-mcq", "ON DELETE CASCADE",
        "`orders.customer_id` references `customers.id` with `ON DELETE CASCADE`. What happens when a customer is deleted?",
        ["The delete fails", "Their orders are deleted too", "Their orders' customer_id becomes NULL", "Nothing happens to the orders"], "B",
        """
        **CASCADE** deletes the child rows too. `SET NULL` would null the column; the default
        (`RESTRICT` / `NO ACTION`) makes the delete fail while child rows exist.
        """,
    ),
    mcq(
        "dbms-mvcc-mcq", "MVCC",
        "With multi-version concurrency control (MVCC), a reading transaction usually…",
        [
            "Blocks all writers until it finishes",
            "Reads a consistent snapshot without blocking writers",
            "Reads uncommitted data",
            "Locks the whole table",
        ], "B",
        """
        **MVCC** (used by PostgreSQL, MySQL InnoDB, Oracle) keeps old versions of rows. A reader sees the
        snapshot that was valid when it started, so **readers don't block writers and writers don't block
        readers**. Old versions are cleaned up later (e.g. VACUUM).
        """,
        "medium",
    ),
    # ---------------------------------------------------------------- explain in your own words
    concept(
        "dbms-vs-file-system", "Why a DBMS instead of files?",
        "Why do applications use a DBMS instead of storing data in plain files?",
        """
        Plain files leave every hard problem to the application. A DBMS solves them once:

        - **Less redundancy and inconsistency** — data lives in one place, constraints keep it valid.
        - **Querying** — SQL instead of writing custom file-parsing code for every question.
        - **Concurrency** — many users can read and write safely (locking / MVCC).
        - **Recovery** — transactions and logs survive crashes (ACID).
        - **Security** — users and permissions per table or column.
        - **Data independence** — storage can change without rewriting applications.
        """,
    ),
    concept(
        "dbms-schema-vs-instance", "Schema vs instance",
        "What is the difference between a database schema and a database instance?",
        """
        - **Schema** — the *design*: tables, columns, types, keys and constraints. It changes rarely.
          Example: `Student(roll_no INT PRIMARY KEY, name VARCHAR(50))`.
        - **Instance** (state) — the *data* stored at a particular moment. It changes with every insert,
          update or delete.

        Analogy: the schema is a class definition; the instance is the set of objects alive right now.
        """,
    ),
    concept(
        "dbms-three-schema", "Three-schema architecture and data independence",
        "Explain the three levels of a DBMS architecture and what data independence means.",
        """
        - **Internal (physical) level** — how data is stored: files, pages, indexes.
        - **Conceptual (logical) level** — what data exists: tables, relationships, constraints.
        - **External (view) level** — what each user or application sees (views).

        **Data independence** is changing one level without breaking the one above it:

        - *Physical* independence — add an index or move files without changing the tables.
        - *Logical* independence — add a column without breaking applications that use views.
        """,
        "medium",
    ),
    concept(
        "dbms-er-model", "The ER model",
        "What are entities, attributes and relationships in an ER diagram? Name the kinds of attributes.",
        """
        - **Entity** — a real-world thing with its own identity: `Student`, `Course` (rectangle).
        - **Attribute** — a property of it (oval). Kinds:
          - *simple* (`age`) vs *composite* (`name` = first + last),
          - *single-valued* vs *multi-valued* (`phone_numbers`, double oval),
          - *derived* (`age` from `date_of_birth`, dashed oval),
          - *key* attribute (underlined).
        - **Relationship** — an association between entities: `Student ENROLS_IN Course` (diamond), with a
          cardinality of 1:1, 1:N or M:N.
        """,
    ),
    concept(
        "dbms-functional-dependency", "Functional dependency",
        "What is a functional dependency? Give an example and say what makes one trivial.",
        """
        **X → Y** means: whenever two rows have the same X, they must have the same Y — X *determines* Y.

        Example in `Student(roll_no, name, dept_id, dept_name)`:
        `roll_no → name` and `dept_id → dept_name`.

        - **Trivial**: Y is part of X, e.g. `{roll_no, name} → name` — always true, tells you nothing.
        - **Non-trivial**: Y is not a subset of X — these drive normalization (here `dept_id → dept_name`
          shows department data should move to its own table).
        """,
    ),
    concept(
        "dbms-anomalies", "Insertion, update and deletion anomalies",
        "What problems does an unnormalized table cause? Explain the three anomalies with one example.",
        """
        Take `Employee(emp_id, name, dept_id, dept_name, dept_head)` — department data is repeated in every row.

        - **Update anomaly** — renaming a department means changing many rows; miss one and data contradicts itself.
        - **Insertion anomaly** — you can't add a new department until it has at least one employee.
        - **Deletion anomaly** — deleting the last employee of a department also deletes the department's details.

        Fix: normalize — move department columns into `Department(dept_id, dept_name, dept_head)`.
        """,
    ),
    concept(
        "dbms-3nf-vs-bcnf", "3NF vs BCNF",
        "What is the difference between 3NF and BCNF? When is a table in 3NF but not BCNF?",
        """
        For each non-trivial dependency X → Y:

        - **3NF**: X is a super key, **or** Y is a prime attribute (part of some candidate key).
        - **BCNF**: X must be a super key — no exception.

        Example in 3NF but not BCNF: `Teaching(student, subject, teacher)` where each teacher teaches one
        subject (`teacher → subject`) and the key is (student, subject). `teacher` isn't a super key, but
        `subject` is prime, so 3NF allows it and BCNF doesn't. Splitting to reach BCNF can lose a
        dependency — that's the trade-off.
        """,
        "medium",
    ),
    concept(
        "dbms-transaction-states", "Transaction states",
        "Describe the states a transaction moves through.",
        """
        - **Active** — executing its reads and writes.
        - **Partially committed** — the last statement ran; changes may still be in memory.
        - **Committed** — changes are permanent (log forced to disk).
        - **Failed** — an error or abort means it can't continue.
        - **Aborted** — rolled back; the database is as before it started. It may then be restarted or killed.

        Path: Active → Partially committed → Committed, or Active / Partially committed → Failed → Aborted.
        """,
    ),
    concept(
        "dbms-serializability", "Serializability",
        "What is a serializable schedule, and how do you test for conflict serializability?",
        """
        A **schedule** interleaves the operations of concurrent transactions. It's **serializable** if its
        result equals *some* serial order (one transaction fully after another).

        **Conflict serializability** test:
        1. Two operations conflict if they're from different transactions, on the same item, and at least one is a write.
        2. Draw a **precedence graph**: an edge Ti → Tj when Ti's conflicting operation comes first.
        3. **No cycle** → conflict serializable; a topological order of the graph is the equivalent serial order.
        """,
        "medium",
    ),
    concept(
        "dbms-concurrency-problems", "Problems with concurrent transactions",
        "What can go wrong when transactions run concurrently without control? Explain with examples.",
        """
        - **Lost update** — T1 and T2 both read balance 100, each adds 50 and writes 150; one update is lost (should be 200).
        - **Dirty read** — T2 reads T1's uncommitted change; T1 rolls back.
        - **Non-repeatable read** — T1 reads a row twice and gets different values because T2 updated it in between.
        - **Phantom read** — T1 re-runs a range query and sees new rows T2 inserted.

        Databases prevent these with locking or MVCC, at the chosen **isolation level**.
        """,
    ),
    concept(
        "dbms-shared-exclusive-locks", "Shared and exclusive locks",
        "Explain shared and exclusive locks and their compatibility.",
        """
        - **Shared (S) lock** — for reading. Many transactions can hold S on the same item together.
        - **Exclusive (X) lock** — for writing. Only one transaction may hold it, and no S locks alongside.

        | held ↓ / requested → | S | X |
        |---|---|---|
        | S | allowed | wait |
        | X | wait | wait |

        A transaction can upgrade S → X when it decides to write. Locks are released according to the
        locking protocol (e.g. strict 2PL: at commit).
        """,
    ),
    concept(
        "dbms-clustered-vs-nonclustered", "Clustered vs non-clustered index",
        "What is the difference between a clustered and a non-clustered index?",
        """
        - **Clustered** — the table's rows are *stored in index order*; the leaf level is the data itself.
          One per table (often the primary key). Great for range scans.
        - **Non-clustered** — a separate structure of (key → pointer to the row). Many per table. A lookup
          may need an extra hop to fetch the row unless the index **covers** the query.

        Analogy: a dictionary is clustered by word; a book's back-of-book index is non-clustered.
        Trade-off for any index: faster reads, slower writes and more storage.
        """,
    ),
    concept(
        "dbms-sql-vs-nosql", "SQL vs NoSQL databases",
        "Compare relational (SQL) and NoSQL databases. When would you choose each?",
        """
        | | SQL (relational) | NoSQL |
        |---|---|---|
        | Data model | Tables with a fixed schema | Documents, key–value, wide-column, graph |
        | Schema | Defined up front | Flexible |
        | Transactions | Strong ACID | Often relaxed / eventual consistency |
        | Scaling | Mostly vertical; sharding is harder | Built to scale horizontally |
        | Examples | PostgreSQL, MySQL | MongoDB, Redis, Cassandra, Neo4j |

        Choose **SQL** for structured data with relationships and transactions (banking, orders).
        Choose **NoSQL** for flexible or huge, fast-changing data, caching, or very high write throughput.
        """,
    ),
    concept(
        "dbms-cap-theorem", "The CAP theorem",
        "What does the CAP theorem say about distributed databases?",
        """
        In a distributed system you want:

        - **Consistency** — every read sees the latest write.
        - **Availability** — every request gets a response.
        - **Partition tolerance** — the system keeps working when the network between nodes breaks.

        Network partitions *will* happen, so during one you must choose: **CP** (refuse some requests to
        stay consistent — e.g. HBase, MongoDB with majority writes) or **AP** (answer everything, maybe
        with stale data — e.g. Cassandra, DynamoDB). When there's no partition you can have both C and A.
        """,
        "medium",
    ),
    concept(
        "dbms-sharding-vs-replication", "Sharding vs replication",
        "What is the difference between sharding and replication?",
        """
        - **Replication** — the *same* data copied to several servers. Gives read scaling and fault
          tolerance (a replica can take over). Writes still go to the primary (in leader–follower setups),
          and replicas can lag.
        - **Sharding** (partitioning) — *different* rows on different servers, split by a **shard key**
          (e.g. `user_id % 4`). Scales writes and storage, but cross-shard queries and joins become hard,
          and a bad key creates hot spots.

        Large systems use both: each shard is itself replicated.
        """,
        "medium",
    ),
]
