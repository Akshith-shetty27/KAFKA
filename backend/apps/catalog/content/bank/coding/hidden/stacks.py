from . import gen
from ._util import cap, ints, word


def _brackets(r, n, valid):
    pairs = {"(": ")", "[": "]", "{": "}"}
    if not valid:
        return "".join(r.choice("()[]{}") for _ in range(n))
    out, stack = [], []
    while len(out) + len(stack) < n or stack:
        if stack and (len(out) + len(stack) >= n or r.random() < 0.5):
            out.append(pairs[stack.pop()])
        else:
            ch = r.choice("([{")
            stack.append(ch)
            out.append(ch)
    return "".join(out)


@gen("balanced-brackets", edges=[{"s": "("}, {"s": ")"}, {"s": "()"}, {"s": "(]"}, {"s": "(("}, {"s": "){"}, {"s": "([]{})"}])
def _(r, size):
    return {"s": _brackets(r, max(2, size), r.random() < 0.6)}


@gen("next-greater-element", edges=[{"nums": [1]}, {"nums": [5, 4, 3]}, {"nums": [1, 1, 1]}, {"nums": [1, 2, 1]}])
def _(r, size):
    return {"nums": ints(r, size, -20, 20)}


def _stack_calls(r, n, first, methods):
    calls, size = [[first]], 0
    for _ in range(n):
        op = r.choice(["push", "push"] + (methods if size else []))
        if op == "push":
            calls.append(["push", r.randint(-50, 50)])
            size += 1
        else:
            calls.append([op])
            if op == "pop":
                size -= 1
    return calls


@gen("min-stack", edges=[{"calls": [["MinStack"], ["push", 1], ["get_min"], ["top"]]},
                         {"calls": [["MinStack"], ["push", 0], ["push", 1], ["push", 0], ["get_min"], ["pop"], ["get_min"]]},
                         {"calls": [["MinStack"], ["push", 2], ["push", 2], ["pop"], ["get_min"], ["top"]]}])
def _(r, size):
    return {"calls": _stack_calls(r, cap(size * 2, 120), "MinStack", ["pop", "top", "get_min", "get_min"])}


def _postfix(r, depth):
    if depth == 0 or r.random() < 0.3:
        return [str(r.randint(-20, 20))]
    op = r.choice("+-*/")
    left, right = _postfix(r, depth - 1), _postfix(r, depth - 1)
    if op == "/":
        right = [str(r.choice([v for v in range(-9, 10) if v]))]
    return left + right + [op]


@gen("evaluate-postfix", edges=[{"tokens": ["7"]}, {"tokens": ["-7", "2", "/"]}, {"tokens": ["7", "-2", "/"]},
                                {"tokens": ["0", "3", "/"]}, {"tokens": ["4", "13", "5", "/", "+"]}])
def _(r, size):
    return {"tokens": _postfix(r, cap(size, 6))}


@gen("remove-adjacent-duplicates", edges=[{"s": "a"}, {"s": "aa"}, {"s": "aaa"}, {"s": "abba"}])
def _(r, size):
    return {"s": word(r, size, "ab")}


@gen("backspace-compare", edges=[{"s": "#", "t": "a#"}, {"s": "a##c", "t": "#a#c"}, {"s": "a#c", "t": "b"},
                                 {"s": "xy#z", "t": "xzz#"}])
def _(r, size):
    s = word(r, cap(size, 100), "ab##")
    t = word(r, cap(size, 100), "ab##") if r.random() < 0.5 else s + r.choice(["", "c#", "#", "b"])
    return {"s": s or "#", "t": t or "#"}


@gen("queue-from-two-stacks", edges=[{"calls": [["MyQueue"], ["push", 1], ["pop"], ["empty"]]},
                                     {"calls": [["MyQueue"], ["empty"], ["push", 5], ["peek"], ["empty"]]}])
def _(r, size):
    calls, length = [["MyQueue"]], 0
    for _ in range(cap(size * 2, 100)):
        op = r.choice(["push", "push", "empty"] + (["pop", "peek"] if length else []))
        calls.append(["push", r.randint(1, 9)] if op == "push" else [op])
        length += 1 if op == "push" else -1 if op == "pop" else 0
    return {"calls": calls}


@gen("score-tally", edges=[{"ops": ["1"]}, {"ops": ["1", "C"]}, {"ops": ["-5", "D", "+"]}])
def _(r, size):
    ops, scores = [], 0
    for _ in range(size):
        choices = ["num", "num"] + (["D", "C"] if scores >= 1 else []) + (["+"] if scores >= 2 else [])
        op = r.choice(choices)
        if op == "num":
            ops.append(str(r.randint(-30, 30)))
            scores += 1
        else:
            ops.append(op)
            scores += -1 if op == "C" else 1
    return {"ops": ops}


@gen("days-until-warmer", edges=[{"temps": [30]}, {"temps": [30, 40, 50, 60]}, {"temps": [90, 60, 30]}, {"temps": [50, 50]}])
def _(r, size):
    return {"temps": ints(r, size, 30, 100)}


@gen("simplify-file-path", edges=[{"path": "/"}, {"path": "/../"}, {"path": "/a/./b/../../c/"}, {"path": "/..."},
                                  {"path": "//a//b//"}, {"path": "/a/../../b/../c//.//"}])
def _(r, size):
    parts = [r.choice(["a", "bb", "c1", ".", "..", "", "...", "x_y"]) for _ in range(cap(size, 40))]
    return {"path": "/" + "/".join(parts) + r.choice(["", "/"])}


def _encoded(r, depth):
    out = ""
    for _ in range(r.randint(1, 2)):
        if depth and r.random() < 0.5:
            out += f"{r.randint(1, 4)}[{_encoded(r, depth - 1)}]"
        else:
            out += word(r, r.randint(1, 2), "abc")
    return out


@gen("decode-repeat-notation", edges=[{"s": "a"}, {"s": "10[a]"}, {"s": "2[abc]3[cd]ef"}, {"s": "3[z]2[2[y]pq4[2[jk]e1[f]]]ef"}])
def _(r, size):
    while True:  # the problem promises s.length <= 30
        s = _encoded(r, cap(size // 3, 3, 0))
        if len(s) <= 30:
            return {"s": s}


@gen("asteroid-collisions", edges=[{"asteroids": [8, -8]}, {"asteroids": [-2, -1, 1, 2]}, {"asteroids": [1, -2, -2, -2]},
                                   {"asteroids": [10, 2, -5]}])
def _(r, size):
    return {"asteroids": [r.choice([-1, 1]) * r.randint(1, 10) for _ in range(max(2, size))]}


@gen("remove-k-digits", edges=[{"num": "9", "k": 1}, {"num": "10", "k": 2}, {"num": "10200", "k": 1}, {"num": "112", "k": 1},
                               {"num": "1111111", "k": 3}])
def _(r, size):
    num = "".join(r.choice("0123456789" if r.random() < 0.5 else "0019") for _ in range(size))
    return {"num": num, "k": r.randint(1, len(num))}


@gen("largest-histogram-rectangle", edges=[{"heights": [0]}, {"heights": [5]}, {"heights": [2, 4]}, {"heights": [1, 1, 1, 1]}])
def _(r, size):
    return {"heights": ints(r, size, 0, 20)}


def _expression(r, depth):
    if depth == 0 or r.random() < 0.3:
        return str(r.randint(0, 30))
    left, right = _expression(r, depth - 1), _expression(r, depth - 1)
    form = r.choice(["{} + {}", "{}-{}", "({}) - ({})", "-({})+{}", "({})+({})"])
    sp = r.choice(["", " "])
    return form.format(left, right).replace(" ", sp)


@gen("expression-calculator", edges=[{"s": "1"}, {"s": "-1"}, {"s": "- (3 + (4 + 5))"}, {"s": "(1+(4+5+2)-3)+(6+8)"},
                                     {"s": "1-(     -2)"}, {"s": "2147483647"}])
def _(r, size):
    return {"s": _expression(r, cap(size, 5))}

