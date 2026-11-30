"""
Judge specs: what the in-browser code runner needs to run a coding problem.

For every coding problem the seed builds one spec, stored on
`CodingDetail.judge`:

    {
      "kind": "function" | "design",
      "entry": "pair_with_target_sum",          # Python name (JS uses camelCase)
      "params": [{"name": "nums", "type": null}, ...],   # type: null | "list" | "tree" | "cycle"
      "returns": null | "list" | "tree",
      "compare": "exact" | "unordered" | "groups" | "peak" | "palindrome",
      "visible": 2,                              # the first N cases are the examples ("Run")
      "cases": [{"args": {...}, "expected": ...}, ...],  # all cases are checked on "Submit"
      "starter": {"python": "...", "javascript": "..."},
    }

Design problems (a class with methods) use args {"calls": [["MinStack"], ["push", 1], ...]}
and expect the list of results of the calls that return something.

Problems from the v2 bank already carry executable cases (`Problem.runnable`).
The original problems only have their examples as display text, so those are
parsed here ("nums = [3, 0, 1]" → {"nums": [3, 0, 1]}). Every spec is checked
against its reference solution by the test suite, through the same Python
harness the browser runs (frontend/src/runner/harness.py).

Hidden tests: on top of the examples, every problem gets generated inputs
(content/bank/coding/hidden/) whose expected outputs are computed here by
running the reference solution — so Submit really checks a solution, and no
expected output is ever typed by hand.
"""

import ast
import copy
import json
import re
import textwrap

from apps.catalog.content.bank.coding import _from_linked, _from_tree, _ListNode, _to_linked, _to_tree, _TreeNode
from apps.catalog.content.bank.coding.hidden import hidden_inputs

COMPARE_GROUPS = {"group-anagrams", "three-sum-zero", "four-sum"}
# Problems that accept any of several answers: the harness checks the answer's property instead.
COMPARE_OVERRIDES = {"find-a-peak": "peak", "longest-palindromic-substring": "palindrome"}
LIST_PARAMS = {"head", "l1", "l2", "list1", "list2"}
TREE_PARAMS = {"root", "p", "q"}


# --- parsing the original problems' example text -------------------------------------------

def _value(text: str):
    """One displayed value → Python value ("true" → True, "1 → 2" → [1, 2], "(empty)" → [])."""
    text = text.strip()
    if text in ("(empty)", "(end)"):
        return []
    if "→" in text:
        return [_value(part) for part in text.split("→")]
    text = re.sub(r"\btrue\b", "True", re.sub(r"\bfalse\b", "False", re.sub(r"\bnull\b", "None", text)))
    return ast.literal_eval(text)


def _split_top(text: str) -> list[str]:
    """Split on commas that aren't inside brackets or quotes."""
    parts, depth, quote, current = [], 0, None, ""
    for ch in text:
        if quote:
            current += ch
            if ch == quote:
                quote = None
            continue
        if ch in "\"'":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(current)
            current = ""
            continue
        current += ch
    if current.strip():
        parts.append(current)
    return parts


def _args(text: str) -> dict:
    out = {}
    for part in _split_top(text):
        name, _, value = part.partition("=")
        out[name.strip()] = _value(value)
    return out


def _calls(text: str, class_name: str) -> list:
    calls = [[class_name]]
    for match in re.finditer(r"(\w+)\(([^()]*)\)", text):
        args = [_value(a) for a in _split_top(match.group(2))] if match.group(2).strip() else []
        calls.append([match.group(1), *args])
    return calls


def _cycle_case(text: str) -> dict:
    """'3 → 2 → 0 → -4 → (back to 2)' → {"head": {"values": [3, 2, 0, -4], "pos": 1}}."""
    parts = [p.strip() for p in text.split("→")]
    values = [_value(p) for p in parts if not p.startswith("(")]
    pos = -1
    if back := re.search(r"back to (-?\d+)", text):
        pos = values.index(int(back.group(1)))
    return {"head": {"values": values, "pos": pos}}


# --- the reference code: entry point, parameter kinds, starter code --------------------------

def _functions(code: str):
    tree = ast.parse(textwrap.dedent(code))
    return tree, [n for n in tree.body if isinstance(n, ast.FunctionDef)]


def _annotation(node) -> str:
    return ast.unparse(node) if node is not None else ""


def _required(fn) -> list:
    """Parameters the tests pass (helpers with defaults, like low=-inf, stay out of the starter)."""
    args = fn.args.args
    return args[: len(args) - len(fn.args.defaults)]


def _signature(fn) -> str:
    parts = [a.arg + (f": {_annotation(a.annotation)}" if a.annotation is not None else "") for a in _required(fn)]
    return ", ".join(parts)


def _param_type(name: str, annotation: str) -> str | None:
    if "ListNode" in annotation or name in LIST_PARAMS:
        return "list"
    if "TreeNode" in annotation or name in TREE_PARAMS:
        return "tree"
    return None


def _return_type(annotation: str) -> str | None:
    if "ListNode" in annotation:
        return "list"
    if "TreeNode" in annotation:
        return "tree"
    return None


def camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(w[:1].upper() + w[1:] for w in rest)


def _starters(code: str, kind: str, entry: str, params: list[dict]) -> dict:
    code = textwrap.dedent(code)
    tree = ast.parse(code)
    uses_list = any(p["type"] in ("list", "cycle") for p in params) or "ListNode" in code
    uses_tree = any(p["type"] == "tree" for p in params) or "TreeNode" in code
    py_head, js_head = [], []
    if uses_list:
        py_head.append("# ListNode is provided:\n#   class ListNode:\n#       def __init__(self, val=0, next=None): ...\n")
        js_head.append("// ListNode is provided: new ListNode(val = 0, next = null)\n")
    if uses_tree:
        py_head.append("# TreeNode is provided:\n#   class TreeNode:\n#       def __init__(self, val=0, left=None, right=None): ...\n")
        js_head.append("// TreeNode is provided: new TreeNode(val = 0, left = null, right = null)\n")

    if kind == "design":
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == entry)
        py_methods, js_methods = [], []
        for fn in [n for n in cls.body if isinstance(n, ast.FunctionDef)]:
            sig = _signature(fn)
            ret = f" -> {_annotation(fn.returns)}" if fn.returns is not None else ""
            py_methods.append(f"    def {fn.name}({sig}){ret}:\n        pass\n")
            js_args = ", ".join(a.arg for a in _required(fn)[1:])
            js_name = "constructor" if fn.name == "__init__" else camel(fn.name)
            js_methods.append(f"  {js_name}({js_args}) {{\n  }}\n")
        python = "".join(py_head) + f"class {entry}:\n" + "\n".join(py_methods)
        javascript = "".join(js_head) + f"class {entry} {{\n" + "\n".join(js_methods) + "}\n"
        return {"python": python, "javascript": javascript}

    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == entry)
    ret = f" -> {_annotation(fn.returns)}" if fn.returns is not None else ""
    python = "".join(py_head) + f"def {entry}({_signature(fn)}){ret}:\n    # Write your solution here.\n    pass\n"
    js_args = ", ".join(p["name"] for p in params)
    javascript = "".join(js_head) + f"function {camel(entry)}({js_args}) {{\n  // Write your solution here.\n}}\n"
    return {"python": python, "javascript": javascript}


# --- building specs ---------------------------------------------------------------------------

def _from_bank(problem) -> dict:
    spec = problem.runnable
    code = problem["solutions"]["python"]
    design = any("calls" in a for a, _ in spec["cases"])
    params = []
    if not design:
        _, fns = _functions(code)
        fn = next(f for f in fns if f.name == spec["entry"])
        params = [{"name": a.arg, "type": spec["types"].get(a.arg)} for a in _required(fn)]
    cases = []
    for args, expected in spec["cases"]:
        if "calls" in args:
            args = {"calls": [list(c) for c in args["calls"]]}
        cases.append({"args": args, "expected": expected})
    return {
        "kind": "design" if design else "function",
        "entry": spec["entry"],
        "params": params,
        "returns": spec["returns"],
        "compare": spec["compare"],
        "visible": len(problem["examples"]),
        "cases": json.loads(json.dumps(cases)),  # tuples → lists: exactly what the browser receives
        "starter": _starters(code, "design" if design else "function", spec["entry"], params),
    }


def _from_text(problem) -> dict:
    code = textwrap.dedent(problem["solutions"]["python"])
    tree, fns = _functions(code)
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name not in ("ListNode", "TreeNode")]
    slug = problem["slug"]
    compare = "groups" if slug in COMPARE_GROUPS else "unordered" if "any order" in problem["statement"].lower() else "exact"

    if classes:  # a design problem: "push(-2), push(0), get_min()" → "-3, 0, -2"
        entry = classes[-1].name
        cases = [
            {"args": {"calls": _calls(e["input"], entry)},
             "expected": [_value(v) for v in _split_top(e["output"])]}
            for e in problem["examples"]
        ]
        return {
            "kind": "design", "entry": entry, "params": [], "returns": None, "compare": "exact",
            "visible": len(cases), "cases": cases, "starter": _starters(code, "design", entry, []),
        }

    fn = fns[-1]
    params = [{"name": a.arg, "type": _param_type(a.arg, _annotation(a.annotation))} for a in _required(fn)]
    returns = _return_type(_annotation(fn.returns))
    cases = []
    for e in problem["examples"]:
        if "back to" in e["input"] or "(end)" in e["input"]:  # a list that may have a cycle
            params = [{"name": params[0]["name"], "type": "cycle"}]
            args = {params[0]["name"]: _cycle_case(e["input"])["head"]}
        else:
            args = _args(e["input"])
        expected = _value(e["output"])
        for p in params:  # "l2 = 0" / "head = 1": a one-node list written as a bare value
            if p["type"] in ("list", "tree") and not isinstance(args.get(p["name"]), list):
                args[p["name"]] = [args[p["name"]]]
        if returns and not isinstance(expected, list):
            expected = [expected]
        cases.append({"args": args, "expected": expected})
    return {
        "kind": "function", "entry": fn.name, "params": params, "returns": returns, "compare": compare,
        "visible": len(cases), "cases": cases, "starter": _starters(code, "function", fn.name, params),
    }


# --- hidden tests: inputs from the generators, outputs from the reference solution -----------

def _to_cycle(spec, cls):
    nodes = [cls(v) for v in spec["values"]]
    for a, b in zip(nodes, nodes[1:]):
        a.next = b
    if nodes and spec.get("pos", -1) >= 0:
        nodes[-1].next = nodes[spec["pos"]]
    return nodes[0] if nodes else None


def _plain(value):
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return sorted((_plain(v) for v in value), key=repr)
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    return value


def reference_runner(problem, spec):
    """A function args → expected output, running the problem's reference solution (our own trusted code)."""
    namespace = {"ListNode": _ListNode, "TreeNode": _TreeNode, "__name__": "kafka_reference"}
    exec(compile(textwrap.dedent(problem["solutions"]["python"]), f"<{problem['slug']}>", "exec"), namespace)  # noqa: S102
    target = namespace[spec["entry"]]
    list_cls, tree_cls = namespace["ListNode"], namespace["TreeNode"]
    convert = {"list": lambda v: _to_linked(v, list_cls), "tree": lambda v: _to_tree(v, tree_cls),
               "cycle": lambda v: _to_cycle(v, list_cls)}
    types = {p["name"]: p["type"] for p in spec["params"]}

    def run(args):
        args = copy.deepcopy(args)
        if spec["kind"] == "design":
            obj, got = None, []
            for name, *call_args in args["calls"]:
                if obj is None:
                    obj = target(*call_args)
                    continue
                result = getattr(obj, name)(*call_args)
                if result is not None:
                    got.append(result)
            return _plain(got)
        values = [convert[types[p["name"]]](args[p["name"]]) if types.get(p["name"]) else args[p["name"]]
                  for p in spec["params"]]
        got = target(*values)
        if spec["returns"] == "list":
            got = _from_linked(got)
        elif spec["returns"] == "tree":
            got = _from_tree(got)
        return json.loads(json.dumps(_plain(got)))

    return run


def _add_hidden(problem, spec) -> dict:
    inputs = hidden_inputs(problem["slug"])
    if not inputs:
        return spec
    run = reference_runner(problem, spec)
    seen = {json.dumps(c["args"], sort_keys=True) for c in spec["cases"]}
    for args in inputs:
        args = json.loads(json.dumps(args))  # tuples → lists: what the browser receives
        key = json.dumps(args, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        spec["cases"].append({"args": args, "expected": run(args)})
    return spec


def build_spec(problem) -> dict:
    """The judge spec for one coding problem (a content dict, or a bank Problem): examples + hidden tests."""
    spec = _from_bank(problem) if getattr(problem, "runnable", None) else _from_text(problem)
    spec["compare"] = COMPARE_OVERRIDES.get(problem["slug"], spec["compare"])
    return _add_hidden(problem, spec)
