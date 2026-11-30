from . import gen
from ._util import cap, ints


@gen("reverse-linked-list", edges=[{"head": []}, {"head": [1]}, {"head": [1, 2]}])
def _(r, size):
    return {"head": ints(r, size, -5000, 5000)}


@gen("detect-cycle", edges=[{"head": {"values": [], "pos": -1}}, {"head": {"values": [1], "pos": 0}},
                            {"head": {"values": [1], "pos": -1}}, {"head": {"values": [1, 2], "pos": 0}}])
def _(r, size):
    values = ints(r, size, -100, 100)
    return {"head": {"values": values, "pos": r.choice([-1, r.randrange(size)])}}


@gen("merge-two-sorted-lists", edges=[{"l1": [], "l2": []}, {"l1": [5], "l2": [1, 2, 3]}, {"l1": [1, 1], "l2": [1]}])
def _(r, size):
    return {"l1": sorted(ints(r, cap(r.randint(0, size), 50, 0), -20, 20)),
            "l2": sorted(ints(r, cap(r.randint(0, size), 50, 0), -20, 20))}


@gen("remove-nth-from-end", edges=[{"head": [1], "n": 1}, {"head": [1, 2], "n": 1}, {"head": [1, 2], "n": 2}])
def _(r, size):
    head = ints(r, cap(size, 30), 0, 100)
    return {"head": head, "n": r.randint(1, len(head))}


@gen("middle-of-list", edges=[{"head": [1]}, {"head": [1, 2]}, {"head": [1, 2, 3, 4, 5, 6]}])
def _(r, size):
    return {"head": ints(r, cap(size, 100), 1, 100)}


@gen("dedupe-sorted-list", edges=[{"head": []}, {"head": [1, 1, 1]}, {"head": [1, 2, 3]}])
def _(r, size):
    return {"head": sorted(ints(r, size, -5, 5))}


@gen("list-is-palindrome", edges=[{"head": [1]}, {"head": [1, 2]}, {"head": [1, 1]}, {"head": [1, 2, 1]}, {"head": [1, 2, 3, 1]}])
def _(r, size):
    half = ints(r, max(1, size // 2), 0, 9)
    head = half + ints(r, size % 2, 0, 9) + half[::-1]
    if r.random() < 0.4:
        head[r.randrange(len(head))] = r.randint(0, 9)
    return {"head": head}


@gen("remove-value-from-list", edges=[{"head": [], "val": 1}, {"head": [7, 7, 7], "val": 7}, {"head": [1, 2], "val": 1}])
def _(r, size):
    return {"head": ints(r, size, 1, 4), "val": r.randint(1, 5)}


@gen("reverse-a-section", edges=[{"head": [5], "left": 1, "right": 1}, {"head": [3, 5], "left": 1, "right": 2},
                                 {"head": [1, 2, 3], "left": 2, "right": 3}])
def _(r, size):
    head = ints(r, size, -50, 50)
    left = r.randint(1, len(head))
    return {"head": head, "left": left, "right": r.randint(left, len(head))}


@gen("rotate-list", edges=[{"head": [], "k": 0}, {"head": [], "k": 5}, {"head": [1], "k": 99}, {"head": [0, 1, 2], "k": 4},
                           {"head": [1, 2], "k": 2000000000}])
def _(r, size):
    return {"head": ints(r, size, -10, 10), "k": r.choice([r.randint(0, size * 2), r.randint(0, 2 * 10**9)])}


@gen("odd-then-even-positions", edges=[{"head": []}, {"head": [1]}, {"head": [1, 2]}, {"head": [2, 1, 3, 5, 6, 4, 7]}])
def _(r, size):
    return {"head": ints(r, size, -10, 10)}


def _digits(r, n):
    if n == 1:
        return [r.randint(0, 9)]
    return ints(r, n - 1, 0, 9) + [r.randint(1, 9)]  # reverse order: last node is the leading digit


@gen("add-digit-lists", edges=[{"l1": [0], "l2": [0]}, {"l1": [9, 9, 9, 9], "l2": [9, 9]}, {"l1": [5], "l2": [5]}])
def _(r, size):
    return {"l1": _digits(r, cap(r.randint(1, size), 100)), "l2": _digits(r, cap(r.randint(1, size), 100))}


@gen("partition-list-around-value", edges=[{"head": [], "x": 0}, {"head": [2, 1], "x": 2}, {"head": [1, 1], "x": 0}])
def _(r, size):
    return {"head": ints(r, size, -5, 5), "x": r.randint(-6, 6)}


@gen("swap-adjacent-pairs", edges=[{"head": []}, {"head": [1]}, {"head": [1, 2, 3]}])
def _(r, size):
    return {"head": ints(r, cap(size, 100), 0, 100)}


@gen("reverse-in-groups", edges=[{"head": [1], "k": 1}, {"head": [1, 2, 3], "k": 3}, {"head": [1, 2, 3, 4, 5], "k": 1},
                                 {"head": [1, 2, 3, 4], "k": 3}])
def _(r, size):
    head = ints(r, size, 0, 100)
    return {"head": head, "k": r.randint(1, len(head))}
