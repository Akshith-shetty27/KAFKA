"""
SQL query questions show students example tables and the expected output.
Every one is checked here: the example tables are read back out of the
statement, the reference query runs against them in SQLite, and the result
must equal the "Expected output" table — so a typo in the content can't
mislead a student. For an UPDATE / DELETE question the expected table is
the changed table afterwards. Write-the-DDL questions (no example data) must
at least run.
"""

import re
import sqlite3
import textwrap

from django.test import SimpleTestCase

from apps.catalog.content import core_cs


def sql_questions():
    return [q for t in core_cs.CATEGORY["topics"] for q in t["questions"] if q.get("answer_format") == "sql"]


def parse_tables(statement: str):
    """{name: (columns, rows)} for each `name` + Markdown table, plus the expected-output table under 'expected'."""
    text = textwrap.dedent(statement)
    tables, label = {}, None
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if re.fullmatch(r"`(\w+)`", line):
            label = line.strip("`")
        elif line.startswith("**Expected output**"):
            label = "expected"
        elif line.startswith("|") and label:
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            tables[label] = (block[0], block[2:])  # header, separator, rows
            label = None
            continue
        i += 1
    return tables


def value(cell):
    if cell == "NULL":
        return None
    return int(cell) if re.fullmatch(r"-?\d+", cell) else cell


def normal(v):
    """Compare numbers by value (SQLite's AVG gives 80000.0 for a shown 80000), everything else as text."""
    if v is None or v == "NULL":
        return None
    try:
        return round(float(v), 2)
    except (TypeError, ValueError):
        return str(v)


def has_expected_output(q):
    return "**Expected output**" in q["statement"]


class SqlQuestionTests(SimpleTestCase):
    def test_there_are_sql_questions(self):
        self.assertGreaterEqual(len(sql_questions()), 15)

    def test_ddl_questions_run(self):
        for q in sql_questions():
            if has_expected_output(q):
                continue
            with self.subTest(question=q["slug"]):
                db = sqlite3.connect(":memory:")
                sql = textwrap.dedent(q["solutions"]["sql"])
                for parent in set(re.findall(r"REFERENCES\s+(\w+)", sql)):
                    db.execute(f"CREATE TABLE {parent} (id INTEGER PRIMARY KEY)")
                db.executescript(sql)

    def test_examples_and_expected_output_agree_with_the_reference_query(self):
        for q in [q for q in sql_questions() if has_expected_output(q)]:
            with self.subTest(question=q["slug"]):
                tables = parse_tables(q["statement"])
                self.assertIn("expected", tables, "statement needs an Expected output table")
                self.assertGreaterEqual(len(tables), 2, "statement needs at least one example table")
                db = sqlite3.connect(":memory:")
                for name, (cols, rows) in tables.items():
                    if name == "expected":
                        continue
                    db.execute(f"CREATE TABLE {name} ({', '.join(cols)})")
                    db.executemany(f"INSERT INTO {name} VALUES ({', '.join('?' * len(cols))})",
                                   [[value(c) for c in r] for r in rows])
                sql = textwrap.dedent(q["solutions"]["sql"])
                cursor = db.execute(sql)
                if cursor.description is None:  # UPDATE / DELETE: compare the changed table afterwards
                    changed = re.search(r"(?:UPDATE|DELETE\s+FROM)\s+(\w+)", sql, re.I).group(1)
                    cursor = db.execute(f"SELECT * FROM {changed} ORDER BY id")
                got_cols = [d[0] for d in cursor.description]
                got = [[normal(v) for v in row] for row in cursor.fetchall()]
                expected_cols, expected_rows = tables["expected"]
                self.assertEqual(got_cols, expected_cols)
                self.assertEqual(got, [[normal(c) for c in r] for r in expected_rows])
