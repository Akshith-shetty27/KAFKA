"""
SQL questions show students example tables and the expected output, and are
judged in the browser against those plus hidden datasets (catalog/sql_judge.py).
Checked here, in SQLite (the engine the browser runs):

- the statement's "Expected output" equals what the reference query returns, so
  a typo in the content can't mislead a student;
- every query question has hidden datasets, each loadable and answerable;
- the CREATE TABLE question's reference passes all of its schema checks, and a
  careless table fails some.
"""

import textwrap

from django.test import SimpleTestCase

from apps.catalog import sql_judge
from apps.catalog.content import core_cs
from apps.catalog.content.bank.core_cs.sql_tests import HIDDEN, ORDERED, SCHEMA_CHECKS
from apps.catalog.management.commands.seed_content import sql_judge_for


def sql_questions():
    return [q for t in core_cs.CATEGORY["topics"] for q in t["questions"] if q.get("answer_format") == "sql"]


def query_questions():
    return [q for q in sql_questions() if "**Expected output**" in q["statement"]]


def normal(v):
    """Numbers by value (SQLite's AVG gives 80000.0 for a shown 80000), text as text."""
    if v is None or v == "NULL":
        return None
    try:
        return round(float(v), 2)
    except (TypeError, ValueError):
        return str(v)


class SqlQuestionTests(SimpleTestCase):
    def test_there_are_sql_questions(self):
        self.assertGreaterEqual(len(query_questions()), 15)

    def test_examples_and_expected_output_agree_with_the_reference_query(self):
        for q in query_questions():
            with self.subTest(question=q["slug"]):
                tables, expected = sql_judge.parse_tables(q["statement"])
                self.assertIsNotNone(expected, "statement needs an Expected output table")
                self.assertTrue(tables, "statement needs at least one example table")
                columns, rows = sql_judge.run(tables, q["solutions"]["sql"])
                self.assertEqual(columns, expected[0])
                self.assertEqual([[normal(v) for v in r] for r in rows], [[normal(c) for c in r] for r in expected[1]])

    def test_every_query_question_has_hidden_datasets(self):
        slugs = {q["slug"] for q in query_questions()}
        self.assertEqual(slugs, set(HIDDEN), "each query question needs hidden data (and no stray entries)")
        self.assertTrue(ORDERED <= slugs)

    def test_judges_carry_every_dataset_with_its_expected_result(self):
        for q in query_questions():
            with self.subTest(question=q["slug"]):
                judge = sql_judge_for(q)
                self.assertEqual(judge["kind"], "query")
                self.assertEqual(len(judge["datasets"]), 1 + len(HIDDEN[q["slug"]]))
                self.assertEqual(judge["ordered"], q["slug"] in ORDERED)
                for dataset in judge["datasets"]:
                    self.assertTrue(dataset["expected"]["columns"])
                # Hidden data must actually differ from the example.
                example = judge["datasets"][0]["tables"]
                self.assertTrue(all(d["tables"] != example for d in judge["datasets"][1:]))

    def test_mutating_questions_are_judged_on_the_changed_table(self):
        judge = sql_judge_for(next(q for q in query_questions() if q["slug"] == "sql-delete-duplicate-emails"))
        self.assertEqual(judge["mutates"], "users")
        self.assertEqual(judge["datasets"][0]["expected"]["rows"], [[1, "a@x.com"], [2, "b@x.com"], [4, "c@x.com"]])

    def test_create_table_reference_passes_every_schema_check(self):
        for q in sql_questions():
            if q["slug"] not in SCHEMA_CHECKS:
                continue
            with self.subTest(question=q["slug"]):
                judge = sql_judge_for(q)
                self.assertEqual(judge["kind"], "schema")
                self.assertTrue(all(sql_judge.run_schema_checks(judge, q["solutions"]["sql"])))
                careless = "CREATE TABLE students (id INT, name TEXT, email TEXT, age INT, department_id INT, joined_on DATE);"
                self.assertFalse(all(sql_judge.run_schema_checks(judge, careless)))

    def test_every_sql_question_is_judged(self):
        for q in sql_questions():
            with self.subTest(question=q["slug"]):
                self.assertIsNotNone(sql_judge_for(q))

    def test_reference_queries_are_plain_sql_text(self):
        for q in sql_questions():
            self.assertTrue(textwrap.dedent(q["solutions"]["sql"]).strip())
