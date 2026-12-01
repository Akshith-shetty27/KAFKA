"""
The judge for SQL questions, built when content is seeded.

A write-the-query question shows example tables and the expected output in its
statement. Here those tables (plus hidden datasets from
content/bank/core_cs/sql_tests.py) are loaded into SQLite and OUR reference
query is run on each, so every dataset carries its expected result. That's our
own content, not student code: the student's query only ever runs in their
browser (sql.js in a Web Worker), against the same datasets.

    {"kind": "query", "visible": 1, "ordered": bool, "mutates": "users" | None,
     "datasets": [{"tables": [{"name", "columns", "rows"}], "expected": {"columns", "rows"}}]}

For UPDATE / DELETE questions (`mutates`), the expected result is the changed
table afterwards. A write-the-DDL question gets {"kind": "schema", "setup",
"checks"} instead: statements run after the student's CREATE TABLE, each
expected to succeed, fail, or return a value.
"""

import re
import sqlite3
import textwrap

TABLE_LABEL = re.compile(r"`(\w+)`")


def cell(text: str):
    """A Markdown table cell → a SQLite value."""
    if text == "NULL":
        return None
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if re.fullmatch(r"-?\d+\.\d+", text):
        return float(text)
    return text


def parse_tables(markdown: str) -> tuple[dict, tuple | None]:
    """({name: (columns, rows)}, expected (columns, rows) | None) from `name` labels + Markdown tables."""
    lines = textwrap.dedent(markdown).splitlines()
    tables, expected, label, i = {}, None, None, 0
    while i < len(lines):
        line = lines[i].strip()
        if TABLE_LABEL.fullmatch(line):
            label = line.strip("`")
        elif line.startswith("**Expected output**"):
            label = "__expected__"
        elif line.startswith("|") and label:
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            columns, rows = block[0], [[cell(c) for c in r] for r in block[2:]]  # header, separator, rows
            if label == "__expected__":
                expected = (columns, rows)
            else:
                tables[label] = (columns, rows)
            label = None
            continue
        i += 1
    return tables, expected


def mutated_table(sql: str) -> str | None:
    match = re.search(r"^\s*(?:UPDATE\s+(\w+)|DELETE\s+FROM\s+(\w+)|INSERT\s+INTO\s+(\w+))", sql, re.I | re.M)
    return next((g for g in match.groups() if g), None) if match else None


def load(tables: dict) -> sqlite3.Connection:
    db = sqlite3.connect(":memory:")
    for name, (columns, rows) in tables.items():
        quoted = ", ".join('"' + c + '"' for c in columns)
        db.execute(f"CREATE TABLE {name} ({quoted})")
        if rows:
            db.executemany(f"INSERT INTO {name} VALUES ({', '.join('?' * len(columns))})", rows)
    return db


def run(tables: dict, sql: str) -> tuple[list, list]:
    """Run `sql` against `tables`; the result's (columns, rows), or the changed table for UPDATE/DELETE."""
    db = load(tables)
    try:
        cursor = db.execute(textwrap.dedent(sql).strip())
        changed = mutated_table(sql)
        if cursor.description is None and changed:
            cursor = db.execute(f"SELECT * FROM {changed}")
        return [d[0] for d in cursor.description], [list(r) for r in cursor.fetchall()]
    finally:
        db.close()


def build_query_judge(statement: str, reference: str, *, hidden: list[str] = (), ordered: bool = False) -> dict:
    example, _ = parse_tables(statement)
    datasets = []
    for tables in [example] + [parse_tables(h)[0] for h in hidden]:
        columns, rows = run(tables, reference)
        datasets.append({
            "tables": [{"name": n, "columns": c, "rows": r} for n, (c, r) in tables.items()],
            "expected": {"columns": columns, "rows": rows},
        })
    return {"kind": "query", "visible": 1, "ordered": ordered, "mutates": mutated_table(reference), "datasets": datasets}


def build_schema_judge(spec: dict) -> dict:
    return {"kind": "schema", "setup": textwrap.dedent(spec["setup"]).strip(), "checks": spec["checks"]}


def run_schema_checks(judge: dict, ddl: str) -> list[bool]:
    """Which checks pass for `ddl` (used by the tests to prove the reference passes them all)."""
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(judge["setup"])
    db.executescript(textwrap.dedent(ddl))
    results = []
    for check in judge["checks"]:
        try:
            row = db.execute(check["sql"]).fetchone()
            ok = check["expect"] == "ok" or (isinstance(check["expect"], dict) and row and row[0] == check["expect"]["value"])
        except sqlite3.Error:
            ok = check["expect"] == "error"
        results.append(bool(ok))
    db.close()
    return results
