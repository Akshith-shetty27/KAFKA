"""
Judge specs for the in-browser code runner.

Every coding problem's reference solution is run through the *same* Python
harness the browser runs (frontend/src/runner/harness.py), against every case
in its spec: if KAFKA can't judge its own model answer as Accepted, a student
couldn't be judged fairly either.
"""

import importlib.util
import json
import textwrap
from pathlib import Path
from unittest import skipUnless

from django.conf import settings
from django.test import SimpleTestCase

from apps.catalog.content import coding
from apps.catalog.content.bank.coding import all_problems
from apps.catalog.judge import build_spec, camel

HARNESS = Path(settings.BASE_DIR).parent / "frontend" / "src" / "runner" / "harness.py"


def problems():
    bank = {p["slug"]: p for ps in all_problems().values() for p in ps}
    return [bank.get(q["slug"], q) for t in coding.CATEGORY["topics"] for q in t["questions"]]


def load_harness():
    spec = importlib.util.spec_from_file_location("kafka_harness", HARNESS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@skipUnless(HARNESS.exists(), "frontend harness not present (backend-only checkout)")
class JudgeSpecTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.harness = load_harness()
        cls.problems = problems()

    def run_code(self, code, spec, indexes=None):
        return json.loads(self.harness.run(code, json.dumps(spec), json.dumps(indexes)))

    def test_every_coding_problem_has_a_spec(self):
        self.assertEqual(len(self.problems), 210)
        for problem in self.problems:
            with self.subTest(problem=problem["slug"]):
                spec = build_spec(problem)
                self.assertTrue(spec["cases"])
                self.assertEqual(spec["visible"], len(problem["examples"]))
                json.dumps(spec)  # what the browser receives

    def test_reference_solutions_are_accepted_by_the_browser_harness(self):
        for problem in self.problems:
            spec = build_spec(problem)
            with self.subTest(problem=problem["slug"]):
                report = self.run_code(textwrap.dedent(problem["solutions"]["python"]), spec)
                self.assertNotIn("error", report)
                failed = [r for r in report["results"] if not r["passed"]]
                self.assertEqual(failed, [])

    def test_python_starters_compile_and_define_the_entry(self):
        for problem in self.problems:
            spec = build_spec(problem)
            with self.subTest(problem=problem["slug"]):
                namespace = {"ListNode": self.harness.ListNode, "TreeNode": self.harness.TreeNode}
                exec(compile(spec["starter"]["python"], "starter.py", "exec"), namespace)  # noqa: S102 — our own code
                self.assertIn(spec["entry"], namespace)

    def test_javascript_starters_name_the_entry_in_camel_case(self):
        for problem in self.problems:
            spec = build_spec(problem)
            name = spec["entry"] if spec["kind"] == "design" else camel(spec["entry"])
            with self.subTest(problem=problem["slug"]):
                self.assertIn(name, spec["starter"]["javascript"])

    def test_wrong_answers_errors_and_missing_entry_are_reported(self):
        problem = next(p for p in self.problems if p["slug"] == "missing-number")
        spec = build_spec(problem)
        wrong = self.run_code("def missing_number(nums):\n    print('hi')\n    return -1\n", spec, [0])
        self.assertFalse(wrong["results"][0]["passed"])
        self.assertEqual(wrong["results"][0]["stdout"], "hi\n")
        crash = self.run_code("def missing_number(nums):\n    return 1 // 0\n", spec, [0])
        self.assertIn("ZeroDivisionError", crash["results"][0]["error"])
        self.assertIn("line 2", crash["results"][0]["error"])
        self.assertIn("Define a function named missing_number", self.run_code("x = 1\n", spec)["error"])
        self.assertIn("SyntaxError", self.run_code("def missing_number(:\n", spec)["error"])

    def test_booleans_are_not_numbers_and_tuples_are_lists(self):
        h = self.harness
        self.assertFalse(h._equal(1, True))
        self.assertTrue(h._equal(h._plain((1, 2)), [1, 2]))
        self.assertTrue(h._equal(0.1 + 0.2, 0.3))

    def test_original_problems_parse_linked_lists_cycles_trees_and_design_calls(self):
        by_slug = {p["slug"]: build_spec(p) for p in self.problems}
        self.assertEqual(by_slug["merge-two-sorted-lists"]["cases"][1]["args"], {"l1": [], "l2": [0]})
        self.assertEqual(by_slug["detect-cycle"]["cases"][0]["args"], {"head": {"values": [3, 2, 0, -4], "pos": 1}})
        self.assertEqual(by_slug["level-order-traversal"]["cases"][0]["args"]["root"], [3, 9, 20, None, None, 15, 7])
        self.assertEqual(by_slug["min-stack"]["cases"][0]["args"]["calls"][0], ["MinStack"])
        self.assertEqual(by_slug["group-anagrams"]["compare"], "groups")


# --- hidden tests --------------------------------------------------------------------------------

WRONG_SOLUTIONS = {
    # The student's report: two pointers only work on sorted input.
    "pair-with-target-sum": """
def pair_with_target_sum(nums, target):
    l, r = 0, len(nums) - 1
    while l < r:
        s = nums[l] + nums[r]
        if s == target:
            return [l, r]
        if s < target:
            l += 1
        else:
            r -= 1
    return []
""",
    "maximum-subarray-sum": """
def max_subarray_sum(nums):
    best = cur = 0          # wrong when every number is negative
    for x in nums:
        cur = max(0, cur + x)
        best = max(best, cur)
    return best
""",
    "product-except-self": """
def product_except_self(nums):
    total = 1
    for x in nums:
        total *= x
    return [total // x if x else 0 for x in nums]   # division breaks on zeros
""",
    "missing-number": """
def missing_number(nums):
    nums = sorted(nums)
    for i, x in enumerate(nums):
        if x != i:
            return i
    return 0                 # forgets that n itself can be missing
""",
    "rotate-array-right": """
def rotate(nums, k):
    return nums[-k:] + nums[:-k] if k else nums   # k larger than n
""",
    "merge-overlapping-intervals": """
def merge_intervals(intervals):
    out = []
    for s, e in intervals:   # never sorts
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out
""",
    "valid-search-tree": """
def is_valid_bst(root):
    if root is None:
        return True
    if root.left and root.left.val >= root.val:
        return False
    if root.right and root.right.val <= root.val:
        return False
    return is_valid_bst(root.left) and is_valid_bst(root.right)   # only checks direct children
""",
    "longest-unique-substring": """
def longest_unique_substring(s):
    return len(set(s))
""",
    "lru-cache": """
class LRUCache:
    def __init__(self, capacity):
        self.cap, self.d = capacity, {}
    def get(self, key):
        return self.d.get(key, -1)          # no recency update: evicts in insertion order
    def put(self, key, value):
        if key not in self.d and len(self.d) == self.cap:
            del self.d[next(iter(self.d))]
        self.d[key] = value
""",
    "longest-palindromic-substring": """
def longest_palindrome(s):
    return s[0]
""",
    "ways-to-make-change": """
def change(amount, coins):
    dp = [1] + [0] * amount
    for a in range(1, amount + 1):          # counts orderings, not combinations
        for c in coins:
            if c <= a:
                dp[a] += dp[a - c]
    return dp[amount]
""",
    "reverse-linked-list": """
def reverse_list(head):
    return head
""",
}

JS_SAFE = 2**53


def _numbers(value):
    if isinstance(value, bool):
        return
    if isinstance(value, (int, float)):
        yield value
    elif isinstance(value, list):
        for v in value:
            yield from _numbers(v)
    elif isinstance(value, dict):
        for v in value.values():
            yield from _numbers(v)


@skipUnless(HARNESS.exists(), "frontend harness not present (backend-only checkout)")
class HiddenTestTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.harness = load_harness()
        cls.specs = {p["slug"]: build_spec(p) for p in problems()}

    def test_every_problem_has_hidden_tests_beyond_its_examples(self):
        for slug, spec in self.specs.items():
            with self.subTest(problem=slug):
                self.assertGreaterEqual(len(spec["cases"]) - spec["visible"], 5)

    def test_common_wrong_solutions_are_rejected(self):
        for slug, code in WRONG_SOLUTIONS.items():
            with self.subTest(problem=slug):
                report = json.loads(self.harness.run(textwrap.dedent(code), json.dumps(self.specs[slug]), "null"))
                self.assertFalse(all(r["passed"] for r in report["results"]))

    def test_numbers_stay_exact_in_javascript(self):
        for slug, spec in self.specs.items():
            with self.subTest(problem=slug):
                for case in spec["cases"]:
                    for n in [*_numbers(case["args"]), *_numbers(case["expected"])]:
                        self.assertLess(abs(n), JS_SAFE)

    def test_problems_that_promise_a_unique_answer_keep_that_promise(self):
        from itertools import combinations

        def cases(slug):
            return [c["args"] for c in self.specs[slug]["cases"]]

        for a in cases("pair-with-target-sum"):
            pairs = [p for p in combinations(range(len(a["nums"])), 2) if a["nums"][p[0]] + a["nums"][p[1]] == a["target"]]
            self.assertEqual(len(pairs), 1, a)
        for a in cases("pair-sum-sorted"):
            self.assertEqual(a["numbers"], sorted(a["numbers"]))
            pairs = [p for p in combinations(range(len(a["numbers"])), 2) if a["numbers"][p[0]] + a["numbers"][p[1]] == a["target"]]
            self.assertEqual(len(pairs), 1, a)
        for a in cases("three-sum-closest"):
            sums = {sum(t) for t in combinations(a["nums"], 3)}
            best = min(abs(s - a["target"]) for s in sums)
            self.assertEqual(len({s for s in sums if abs(s - a["target"]) == best}), 1, a)
        for a in cases("top-k-frequent"):
            from collections import Counter

            counts = sorted(Counter(a["nums"]).values(), reverse=True)
            self.assertTrue(a["k"] == len(counts) or counts[a["k"] - 1] != counts[a["k"]], a)
        for a in cases("majority-element"):
            from collections import Counter

            self.assertGreater(Counter(a["nums"]).most_common(1)[0][1], len(a["nums"]) // 2)
        for a in cases("mountain-peak-index"):
            arr, top = a["arr"], a["arr"].index(max(a["arr"]))
            self.assertTrue(0 < top < len(arr) - 1)
            self.assertTrue(all(arr[i] < arr[i + 1] for i in range(top)))
            self.assertTrue(all(arr[i] > arr[i + 1] for i in range(top, len(arr) - 1)))

    def test_sudoku_puzzles_match_their_solutions(self):
        spec = self.specs["solve-sudoku"]
        for case in spec["cases"]:
            board, solved = case["args"]["board"], case["expected"]
            for i in range(9):
                self.assertEqual(sorted(solved[i]), list("123456789"))
                self.assertEqual(sorted(row[i] for row in solved), list("123456789"))
                for j in range(9):
                    if board[i][j] != ".":
                        self.assertEqual(board[i][j], solved[i][j])

    def test_any_answer_problems_accept_every_valid_answer(self):
        h, peak = self.harness, self.specs["find-a-peak"]
        self.assertEqual(peak["compare"], "peak")
        two_peaks = next(i for i, c in enumerate(peak["cases"]) if c["args"]["nums"] == [1, 2, 1, 3, 5, 6, 4])
        for answer in (1, 5):
            code = f"def find_peak(nums):\n    return {answer}\n"
            report = json.loads(h.run(code, json.dumps(peak), json.dumps([two_peaks])))
            self.assertTrue(report["results"][0]["passed"])
        wrong = json.loads(h.run("def find_peak(nums):\n    return 2\n", json.dumps(peak), json.dumps([two_peaks])))
        self.assertFalse(wrong["results"][0]["passed"])

        pal = dict(self.specs["longest-palindromic-substring"], cases=[{"args": {"s": "babad"}, "expected": "bab"}])
        for answer, ok in (("bab", True), ("aba", True), ("ab", False), ("bb", False)):
            report = json.loads(h.run(f"def longest_palindrome(s):\n    return {answer!r}\n", json.dumps(pal)))
            self.assertEqual(report["results"][0]["passed"], ok, answer)
