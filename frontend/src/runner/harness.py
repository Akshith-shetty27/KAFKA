"""
KAFKA's Python test harness. Runs in the student's browser (Pyodide, inside a
Web Worker) — never on the server. The backend test suite runs every coding
problem's reference solution through this same file, so a problem whose
cases this harness can't judge fails CI instead of reaching students.

Entry point: run(code, spec_json, indexes_json) → JSON string
    spec: the problem's judge spec (see backend/apps/catalog/judge.py)
    indexes: which cases to run (Run = the examples, Submit = all of them)
"""

import copy
import io
import json
import sys
import time
import traceback


class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next

    def __repr__(self):
        return f"ListNode({self.val})"


class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self):
        return f"TreeNode({self.val})"


# --- converting between plain values and nodes ------------------------------------------------

def _to_linked(values):
    head = None
    for v in reversed(values or []):
        head = ListNode(v, head)
    return head


def _to_cycle(spec):
    nodes = [ListNode(v) for v in spec["values"]]
    for a, b in zip(nodes, nodes[1:]):
        a.next = b
    if nodes and spec.get("pos", -1) >= 0:
        nodes[-1].next = nodes[spec["pos"]]
    return nodes[0] if nodes else None


def _from_linked(node, limit=100_000):
    out = []
    while node is not None:
        if len(out) >= limit:
            raise ValueError("The returned list doesn't end (it has a cycle, or is too long).")
        out.append(node.val)
        node = node.next
    return out


def _to_tree(values):
    if not values or values[0] is None:
        return None
    nodes = [None if v is None else TreeNode(v) for v in values]
    kids = iter(nodes[1:])
    for node in nodes:
        if node is None:
            continue
        node.left = next(kids, None)
        node.right = next(kids, None)
    return nodes[0]


def _from_tree(root):
    out, queue, i = [], [root], 0
    while i < len(queue):
        node = queue[i]
        i += 1
        if node is None:
            out.append(None)
            continue
        out.append(node.val)
        queue += [node.left, node.right]
    while out and out[-1] is None:
        out.pop()
    return out


CONVERT_IN = {"list": _to_linked, "tree": _to_tree, "cycle": _to_cycle}


def _plain(value, depth=0):
    """Whatever the student returned → JSON-friendly (tuples/sets → lists, nodes → lists)."""
    if depth > 50:
        return repr(value)
    if isinstance(value, ListNode):
        return _from_linked(value)
    if isinstance(value, TreeNode):
        return _from_tree(value)
    if isinstance(value, (list, tuple)):
        return [_plain(v, depth + 1) for v in value]
    if isinstance(value, (set, frozenset)):
        return sorted((_plain(v, depth + 1) for v in value), key=_key)
    if isinstance(value, dict):
        return {str(k): _plain(v, depth + 1) for k, v in value.items()}
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return repr(value)


def _key(value):
    return json.dumps(value, sort_keys=True, default=repr)


def _normalise(value, compare):
    if compare == "unordered" and isinstance(value, list):
        return sorted(value, key=_key)
    if compare == "groups" and isinstance(value, list):
        return sorted((sorted(g, key=_key) if isinstance(g, list) else g for g in value), key=_key)
    return value


def _equal(a, b):
    """Strict about types (1 is not True), lenient about float rounding (1e-5)."""
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= 1e-5 * max(1.0, abs(b))
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_equal(a[k], b[k]) for k in a)
    return a == b


def _passes(got, case, spec):
    """Whether one result is right. Most problems compare with the expected value; problems that
    accept any of several answers check the answer's property instead."""
    compare = spec["compare"]
    if compare == "peak":  # any peak index is accepted
        nums = case["args"]["nums"]
        if not isinstance(got, int) or isinstance(got, bool) or not 0 <= got < len(nums):
            return False
        return (got == 0 or nums[got - 1] < nums[got]) and (got == len(nums) - 1 or nums[got + 1] < nums[got])
    if compare == "palindrome":  # any longest palindromic substring is accepted
        s = case["args"]["s"]
        return isinstance(got, str) and got == got[::-1] and got in s and len(got) == len(case["expected"])
    return _equal(_normalise(got, compare), _normalise(case["expected"], compare))


def _error_text(exc):
    """The student's own frames only, last few lines — like LeetCode's runtime error box."""
    frames = [f for f in traceback.extract_tb(exc.__traceback__) if f.filename == "solution.py"]
    where = f" (line {frames[-1].lineno})" if frames else ""
    return f"{type(exc).__name__}: {exc}{where}"


# --- running cases ----------------------------------------------------------------------------

def _call(target, case, spec):
    args = copy.deepcopy(case["args"])
    if spec["kind"] == "design":
        obj, got = None, []
        for name, *call_args in args["calls"]:
            if obj is None:
                obj = target(*call_args)
                continue
            method = getattr(obj, name, None)
            if method is None:
                raise AttributeError(f"{spec['entry']} has no method {name}()")
            result = method(*call_args)
            if result is not None:
                got.append(result)
        return got
    kwargs = {}
    types = {p["name"]: p["type"] for p in spec["params"]}
    for name, value in args.items():
        convert = CONVERT_IN.get(types.get(name))
        kwargs[name] = convert(value) if convert else value
    names = [p["name"] for p in spec["params"]]
    got = target(*[kwargs[n] for n in names])
    if spec["returns"] == "list":
        got = _from_linked(got)
    elif spec["returns"] == "tree":
        got = _from_tree(got)
    return got


def run(code, spec_json, indexes_json="null"):
    spec = json.loads(spec_json)
    indexes = json.loads(indexes_json)
    cases = [(i, spec["cases"][i]) for i in (indexes if indexes is not None else range(len(spec["cases"])))]
    namespace = {"ListNode": ListNode, "TreeNode": TreeNode, "__name__": "__main__"}
    real_stdout = sys.stdout
    out = io.StringIO()
    try:
        sys.stdout = out
        exec(compile(code, "solution.py", "exec"), namespace)
    except SyntaxError as exc:
        return json.dumps({"error": f"SyntaxError: {exc.msg} (line {exc.lineno})", "stdout": out.getvalue()[-2000:]})
    except Exception as exc:  # noqa: BLE001 — shown to the student
        return json.dumps({"error": _error_text(exc), "stdout": out.getvalue()[-2000:]})
    finally:
        sys.stdout = real_stdout
    target = namespace.get(spec["entry"])
    if target is None:
        what = "class" if spec["kind"] == "design" else "function"
        return json.dumps({"error": f"Define a {what} named {spec['entry']} — that's what the tests call."})

    results = []
    for index, case in cases:
        buffer = io.StringIO()
        started = time.perf_counter()
        error, got, passed = None, None, False
        try:
            sys.stdout = buffer
            got = _plain(_call(target, case, spec))
            passed = _passes(got, case, spec)
        except RecursionError:
            error = "RecursionError: maximum recursion depth exceeded"
        except Exception as exc:  # noqa: BLE001 — shown to the student
            error = _error_text(exc)
        finally:
            sys.stdout = real_stdout
        results.append({
            "index": index,
            "passed": passed,
            "got": got,
            "expected": case["expected"],
            "error": error,
            "stdout": buffer.getvalue()[-2000:],
            "ms": round((time.perf_counter() - started) * 1000, 2),
        })
    return json.dumps({"results": results}, default=repr)
