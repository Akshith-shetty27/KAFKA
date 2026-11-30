from collections import Counter

from . import gen
from ._util import cap, ints, word


def solved_sudoku(r):
    """A random valid, complete Sudoku grid (pattern + digit/row/column shuffles that keep it valid)."""
    digits = r.sample(range(1, 10), 9)
    bands = r.sample(range(3), 3)
    rows = [b * 3 + i for b in bands for i in r.sample(range(3), 3)]
    stacks = r.sample(range(3), 3)
    cols = [s * 3 + i for s in stacks for i in r.sample(range(3), 3)]
    return [[str(digits[(rr * 3 + rr // 3 + cc) % 9]) for cc in cols] for rr in rows]


@gen("any-duplicates", edges=[{"nums": [1]}, {"nums": [1, 1]}, {"nums": [-1, 1]}])
def _(r, size):
    return {"nums": ints(r, size, 0, size * 2)}


@gen("letters-from-magazine", edges=[{"note": "a", "magazine": "a"}, {"note": "a", "magazine": "b"}, {"note": "aab", "magazine": "baa"}])
def _(r, size):
    magazine = word(r, size, "abcd")
    note = "".join(r.sample(magazine, r.randint(1, size))) if r.random() < 0.5 else word(r, r.randint(1, size), "abcd")
    return {"note": note, "magazine": magazine}


@gen("common-values", edges=[{"a": [1], "b": [2]}, {"a": [1, 1], "b": [1]}, {"a": [4, 9, 5], "b": [9, 4, 9, 8, 4]}])
def _(r, size):
    return {"a": ints(r, size, 0, 15), "b": ints(r, r.randint(1, size), 0, 15)}


@gen("same-letter-pattern", edges=[{"s": "a", "t": "b"}, {"s": "ab", "t": "aa"}, {"s": "aa", "t": "ab"}, {"s": "badc", "t": "baba"},
                                   {"s": "paper", "t": "title"}])
def _(r, size):
    s = word(r, size, "abcd")
    mapping = dict(zip("abcd", r.sample("wxyz", 4)))
    t = "".join(mapping[c] for c in s)
    if r.random() < 0.5:
        i = r.randrange(size)
        t = t[:i] + r.choice("wxyz") + t[i + 1:]
    return {"s": s, "t": t}


@gen("words-follow-pattern", edges=[{"pattern": "a", "s": "dog"}, {"pattern": "ab", "s": "dog dog"}, {"pattern": "aa", "s": "dog cat"},
                                    {"pattern": "abc", "s": "a b"}, {"pattern": "aaaa", "s": "dog cat cat dog"}])
def _(r, size):
    pattern = word(r, cap(size, 30), "abc")
    words = dict(zip("abc", r.sample(["dog", "cat", "fish", "owl"], 3)))
    s = [words[c] for c in pattern]
    if r.random() < 0.5:
        s[r.randrange(len(s))] = r.choice(["dog", "cat", "fish", "owl"])
    if r.random() < 0.15:
        s = s[:-1] or ["dog", "dog"]
    return {"pattern": pattern, "s": " ".join(s)}


@gen("happy-number", edges=[{"n": 1}, {"n": 2}, {"n": 7}, {"n": 2147483647}, {"n": 1111111}])
def _(r, size):
    return {"n": r.choice([r.randint(1, 100), r.randint(1, 2**31 - 1)])}


@gen("top-k-frequent", edges=[{"nums": [1], "k": 1}, {"nums": [4, 1, -1, 2, -1, 2, 3], "k": 2}, {"nums": [5, 5, 6], "k": 2}])
def _(r, size):
    while True:
        nums = ints(r, size, -5, 5)
        counts = sorted(Counter(nums).values(), reverse=True)
        k = r.randint(1, len(counts))
        if k == len(counts) or counts[k - 1] != counts[k]:  # the answer must be unique
            return {"nums": nums, "k": k}


@gen("longest-consecutive-run", edges=[{"nums": []}, {"nums": [0]}, {"nums": [1, 2, 0, 1]}, {"nums": [9, 1, 4, 7, 3, -1, 0, 5, 8, -1, 6]}])
def _(r, size):
    return {"nums": ints(r, size, -size, size)}


@gen("valid-sudoku-board")
def _(r, size):
    board = solved_sudoku(r)
    for i in range(9):
        for j in range(9):
            if r.random() < 0.6:
                board[i][j] = "."
    if r.random() < 0.5:  # plant a repeat in a row, column or box
        i, j = r.randrange(9), r.randrange(9)
        kind = r.choice(["row", "col", "box"])
        if kind == "row":
            i2, j2 = i, (j + r.randint(1, 8)) % 9
        elif kind == "col":
            i2, j2 = (i + r.randint(1, 8)) % 9, j
        else:
            i2, j2 = i // 3 * 3 + (i + 1) % 3, j // 3 * 3 + (j + 1) % 3
        digit = str(r.randint(1, 9))
        board[i][j] = board[i2][j2] = digit
    return {"board": board}


@gen("four-lists-zero-sum", edges=[{"a": [0], "b": [0], "c": [0], "d": [0]}, {"a": [1], "b": [1], "c": [1], "d": [1]}])
def _(r, size):
    n = cap(size, 40)
    return {k: ints(r, n, -5, 5) for k in "abcd"}


@gen("sort-by-frequency", edges=[{"s": "a"}, {"s": "Aabb"}, {"s": "cccaaa"}, {"s": "2a554442f544asfasssffffasss"}])
def _(r, size):
    return {"s": word(r, size, "aAbB12 c")}


@gen("pairs-with-difference", edges=[{"nums": [1], "k": 0}, {"nums": [1, 1, 1, 1, 1], "k": 0}, {"nums": [1, 2, 3, 4, 5], "k": 1},
                                     {"nums": [1, 3, 1, 5, 4], "k": 0}, {"nums": [1, 2], "k": 10000000}])
def _(r, size):
    return {"nums": ints(r, size, -10, 10), "k": r.randint(0, 6)}


@gen("lru-cache", edges=[{"calls": [["LRUCache", 1], ["put", 2, 1], ["get", 2], ["put", 3, 2], ["get", 2], ["get", 3]]},
                         {"calls": [["LRUCache", 2], ["put", 2, 1], ["put", 2, 2], ["get", 2], ["put", 1, 1], ["put", 4, 1], ["get", 2]]}])
def _(r, size):
    capacity = r.randint(1, 4)
    calls = [["LRUCache", capacity]]
    for _ in range(cap(size * 2, 150)):
        key = r.randint(1, 6)
        calls.append(["put", key, r.randint(0, 50)] if r.random() < 0.5 else ["get", key])
    return {"calls": calls}


@gen("most-points-on-a-line", edges=[{"points": [[0, 0]]}, {"points": [[0, 0], [1, 1]]}, {"points": [[0, 0], [0, 5], [0, -3], [1, 1]]},
                                     {"points": [[1, 1], [3, 2], [5, 3], [4, 1], [2, 3], [1, 4]]}])
def _(r, size):
    n = cap(size, 40)
    points = set()
    while len(points) < n:
        if points and r.random() < 0.5:  # extend a line through two existing points
            (x1, y1), (x2, y2) = r.sample(sorted(points), 2) if len(points) > 1 else (next(iter(points)), (0, 0))
            t = r.randint(-3, 3)
            x, y = x1 + t * (x2 - x1), y1 + t * (y2 - y1)
            if abs(x) <= 10**4 and abs(y) <= 10**4:
                points.add((x, y))
        else:
            points.add((r.randint(-10, 10), r.randint(-10, 10)))
    return {"points": [list(p) for p in sorted(points)]}


@gen("concatenated-word-windows", edges=[{"s": "a", "words": ["a"]}, {"s": "aaa", "words": ["a", "a"]},
                                         {"s": "wordgoodgoodgoodbestword", "words": ["word", "good", "best", "good"]}])
def _(r, size):
    length = r.randint(1, 3)
    words = [word(r, length, "ab") for _ in range(r.randint(1, 3))]
    s = "".join(r.choice(words + [word(r, length, "abc")]) for _ in range(cap(size, 30)))
    return {"s": s, "words": words}

