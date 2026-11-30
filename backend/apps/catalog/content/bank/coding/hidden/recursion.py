from . import gen
from ._util import cap, distinct, word

# A well-known puzzle with exactly one solution. Relabelling digits and permuting rows/columns inside bands
# (and the bands themselves), or transposing, gives a different puzzle that still has exactly one solution.
SUDOKU = ["53..7....", "6..195...", ".98....6.", "8...6...3", "4..8.3..1", "7...2...6", ".6....28.", "...419..5", "....8..79"]


def _transform_sudoku(r):
    digits = dict(zip("123456789", r.sample("123456789", 9)))
    rows = [b * 3 + i for b in r.sample(range(3), 3) for i in r.sample(range(3), 3)]
    cols = [s * 3 + i for s in r.sample(range(3), 3) for i in r.sample(range(3), 3)]
    grid = [[SUDOKU[rr][cc] for cc in cols] for rr in rows]
    if r.random() < 0.5:
        grid = [list(row) for row in zip(*grid)]
    return [[digits.get(ch, ".") for ch in row] for row in grid]


@gen("power-of-three", edges=[{"n": 0}, {"n": 1}, {"n": -3}, {"n": 3}, {"n": 45}, {"n": 1162261467}, {"n": 1162261466},
                              {"n": -2147483648}, {"n": 2147483647}])
def _(r, size):
    return {"n": r.choice([3 ** r.randint(0, 19), r.randint(-50, 2**31 - 1), 3 ** r.randint(1, 19) + r.choice([-1, 1])])}


@gen("all-binary-strings", edges=[{"n": n} for n in range(1, 11)])
def _(r, size):
    return {"n": cap(size, 10)}


@gen("tower-of-hanoi", edges=[{"n": n} for n in range(1, 11)])
def _(r, size):
    return {"n": cap(size, 10)}


@gen("letter-case-variants", edges=[{"s": "1"}, {"s": "a"}, {"s": "12345"}, {"s": "Ab"}])
def _(r, size):
    return {"s": word(r, cap(size, 9), "aB1c2")}


def _nested(r, depth, budget):
    out = []
    for _ in range(r.randint(0, 3)):
        if budget[0] <= 0:
            break
        if depth and r.random() < 0.4:
            out.append(_nested(r, depth - 1, budget))
        else:
            out.append(r.randint(-9, 9))
            budget[0] -= 1
    return out


@gen("flatten-nested-list", edges=[{"nested": []}, {"nested": [[]]}, {"nested": [[[[1]]]]}, {"nested": [[], [1, []], 2]}])
def _(r, size):
    return {"nested": _nested(r, cap(size, 6), [size * 2]) + [r.randint(0, 9)]}


@gen("all-subsets", edges=[{"nums": [0]}, {"nums": [-1, 1]}])
def _(r, size):
    return {"nums": distinct(r, cap(size, 8), -10, 10)}


@gen("all-permutations", edges=[{"nums": [1]}, {"nums": [0, 1]}, {"nums": [1, 2, 3, 4, 5, 6]}])
def _(r, size):
    return {"nums": distinct(r, cap(size, 5), -10, 10)}


@gen("combination-sum", edges=[{"candidates": [2], "target": 1}, {"candidates": [1], "target": 1}, {"candidates": [2, 3, 5], "target": 8}])
def _(r, size):
    return {"candidates": distinct(r, cap(size, 8), 2, 20), "target": r.randint(1, 30)}


@gen("balanced-parentheses", edges=[{"n": n} for n in range(1, 9)])
def _(r, size):
    return {"n": cap(size, 7)}


@gen("phone-keypad-words", edges=[{"digits": ""}, {"digits": "2"}, {"digits": "79"}, {"digits": "9999"}])
def _(r, size):
    return {"digits": "".join(r.choice("23456789") for _ in range(cap(size, 4, 0)))}


@gen("word-in-grid", edges=[{"board": [["a"]], "word": "a"}, {"board": [["a"]], "word": "b"}, {"board": [["a", "a"]], "word": "aaa"},
                            {"board": [["A", "B"], ["C", "D"]], "word": "ABDC"}])
def _(r, size):
    m, n = cap(r.randint(1, size), 6), cap(r.randint(1, size), 6)
    board = [[r.choice("ABC") for _ in range(n)] for _ in range(m)]
    if r.random() < 0.6:  # a word that's really there: a random path
        i, j = r.randrange(m), r.randrange(n)
        seen, letters = {(i, j)}, [board[i][j]]
        for _ in range(r.randint(0, 8)):
            steps = [(i + di, j + dj) for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))
                     if 0 <= i + di < m and 0 <= j + dj < n and (i + di, j + dj) not in seen]
            if not steps:
                break
            i, j = r.choice(steps)
            seen.add((i, j))
            letters.append(board[i][j])
        target = "".join(letters)
    else:
        target = word(r, r.randint(1, 8), "ABC")
    return {"board": board, "word": target}


@gen("palindrome-partitions", edges=[{"s": "a"}, {"s": "ab"}, {"s": "aaaa"}, {"s": "racecar"}])
def _(r, size):
    return {"s": word(r, cap(size, 10), "ab")}


@gen("n-queens-count", edges=[{"n": n} for n in range(1, 10)])
def _(r, size):
    return {"n": cap(size, 8)}


@gen("solve-sudoku", sizes=(1, 2, 3, 4, 5))
def _(r, size):
    return {"board": _transform_sudoku(r)}


@gen("insert-operators", edges=[{"num": "0", "target": 0}, {"num": "00", "target": 0}, {"num": "105", "target": 5}, {"num": "1", "target": 2}])
def _(r, size):
    num = str(r.randint(1, 9)) + "".join(r.choice("0123456789") for _ in range(cap(size, 6, 0)))
    return {"num": num, "target": r.choice([r.randint(-20, 50), int(num[: r.randint(1, len(num))]) if num else 0])}

