"""
SQL query questions show students example tables and the expected output.
Every one is checked here: the example tables are read back out of the
statement, the reference query runs against them in SQLite, and the result
must equal the "Expected output" table — so a typo in the content can't
mislead a student.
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


class SqlQuestionTests(SimpleTestCase):
    def test_there_are_sql_questions(self):
        self.assertEqual(len(sql_questions()), 6)

    def test_examples_and_expected_output_agree_with_the_reference_query(self):
        for q in sql_questions():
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
                cursor = db.execute(textwrap.dedent(q["solutions"]["sql"]))
                got_cols = [d[0] for d in cursor.description]
                got = [[None if v is None else str(v) for v in row] for row in cursor.fetchall()]
                expected_cols, expected_rows = tables["expected"]
                self.assertEqual(got_cols, expected_cols)
                self.assertEqual(got, [[None if c == "NULL" else c for c in r] for r in expected_rows])
