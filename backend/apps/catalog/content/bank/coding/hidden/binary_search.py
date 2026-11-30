from . import gen
from ._util import cap, distinct, ints


def _rotated(r, n):
    nums = sorted(distinct(r, n, -1000, 1000))
    k = r.randrange(n)
    return nums[k:] + nums[:k]


@gen("search-sorted-array", edges=[{"nums": [5], "target": 5}, {"nums": [5], "target": -5}, {"nums": [1, 3], "target": 2},
                                   {"nums": [1, 3], "target": 3}])
def _(r, size):
    nums = sorted(distinct(r, size, -500, 500))
    return {"nums": nums, "target": r.choice(nums) if r.random() < 0.6 else r.randint(-510, 510)}


@gen("minimum-in-rotated-array", edges=[{"nums": [1]}, {"nums": [2, 1]}, {"nums": [1, 2]}, {"nums": [3, 4, 5, 1, 2]}])
def _(r, size):
    return {"nums": _rotated(r, size)}


@gen("integer-square-root", edges=[{"x": 0}, {"x": 1}, {"x": 3}, {"x": 4}, {"x": 2147395599}, {"x": 2147483647},
                                   {"x": 2147395600}])
def _(r, size):
    return {"x": r.choice([r.randint(0, 100), r.randint(0, 2**31 - 1), r.randint(1, 46340) ** 2])}


@gen("first-and-last-position", edges=[{"nums": [], "target": 0}, {"nums": [1], "target": 1}, {"nums": [2, 2], "target": 2},
                                       {"nums": [1, 2, 3], "target": 4}])
def _(r, size):
    nums = sorted(ints(r, size, 0, max(2, size // 2)))
    return {"nums": nums, "target": r.randint(-1, max(2, size // 2) + 1)}


@gen("insert-position", edges=[{"nums": [1], "target": 0}, {"nums": [1], "target": 2}, {"nums": [1, 3, 5, 6], "target": 7}])
def _(r, size):
    nums = sorted(distinct(r, size, -100, 100))
    return {"nums": nums, "target": r.randint(-105, 105)}


@gen("first-failing-build", edges=[{"failed": [True]}, {"failed": [False]}, {"failed": [False, False, False]},
                                   {"failed": [True, True]}])
def _(r, size):
    first = r.randint(0, size)
    return {"failed": [i >= first for i in range(size)]}


@gen("mountain-peak-index", edges=[{"arr": [0, 1, 0]}, {"arr": [1, 3, 5, 4]}, {"arr": [0, 10, 5, 2]}])
def _(r, size):
    n = max(3, size)
    peak = r.randint(1, n - 2)
    values = sorted(distinct(r, n, -1000, 1000))
    top = values.pop()
    left = sorted(r.sample(values, peak))
    rest = [v for v in values if v not in left]
    right = sorted(r.sample(rest, n - 1 - peak), reverse=True)
    return {"arr": left + [top] + right}


@gen("count-negatives-in-grid", edges=[{"grid": [[-1]]}, {"grid": [[1]]}, {"grid": [[3, 2], [1, 0]]}])
def _(r, size):
    m, n = cap(r.randint(1, size), 30), cap(r.randint(1, size), 30)
    grid = [sorted(ints(r, n, -20, 20), reverse=True) for _ in range(m)]
    cols = [sorted((grid[i][j] for i in range(m)), reverse=True) for j in range(n)]
    return {"grid": [[cols[j][i] for j in range(n)] for i in range(m)]}


@gen("search-rotated-array", edges=[{"nums": [1], "target": 0}, {"nums": [1], "target": 1}, {"nums": [3, 1], "target": 1},
                                    {"nums": [5, 1, 3], "target": 5}])
def _(r, size):
    nums = _rotated(r, size)
    return {"nums": nums, "target": r.choice(nums) if r.random() < 0.6 else r.randint(-1005, 1005)}


@gen("find-a-peak", edges=[{"nums": [1]}, {"nums": [1, 2]}, {"nums": [2, 1]}, {"nums": [1, 2, 3, 4]}, {"nums": [4, 3, 2]}])
def _(r, size):
    # Exactly one peak (the problem accepts any peak, so the answer must be unique to be checkable).
    values = sorted(distinct(r, size, -1000, 1000))
    top = values.pop()
    left = sorted(r.sample(values, r.randint(0, len(values))))
    right = sorted((v for v in values if v not in left), reverse=True)
    return {"nums": left + [top] + right}


@gen("search-sorted-matrix", edges=[{"matrix": [[1]], "target": 1}, {"matrix": [[1]], "target": 2}, {"matrix": [[1], [3]], "target": 3}])
def _(r, size):
    m, n = cap(r.randint(1, size), 20), cap(r.randint(1, size), 20)
    flat = sorted(distinct(r, m * n, -1000, 1000))
    matrix = [flat[i * n:(i + 1) * n] for i in range(m)]
    return {"matrix": matrix, "target": r.choice(flat) if r.random() < 0.5 else r.randint(-1005, 1005)}


@gen("slowest-eating-speed", edges=[{"piles": [1], "h": 1}, {"piles": [1000000000], "h": 2}, {"piles": [30, 11, 23, 4, 20], "h": 5},
                                    {"piles": [312884470], "h": 968709470}])
def _(r, size):
    piles = ints(r, size, 1, r.choice([10, 1000, 10**9]))
    return {"piles": piles, "h": r.randint(len(piles), len(piles) * 4 + 3)}


@gen("ship-within-days", edges=[{"weights": [7], "days": 1}, {"weights": [3, 2, 2, 4, 1, 4], "days": 3},
                                {"weights": [1, 2, 3, 1, 1], "days": 5}])
def _(r, size):
    weights = ints(r, size, 1, 500)
    return {"weights": weights, "days": r.randint(1, len(weights))}


@gen("single-unpaired-element", edges=[{"nums": [1]}, {"nums": [1, 2, 2]}, {"nums": [1, 1, 2]}, {"nums": [3, 3, 7, 7, 10, 11, 11]}])
def _(r, size):
    values = sorted(distinct(r, max(1, size // 2) + 1, -100, 100))
    single = r.choice(values)
    nums = sorted(v for v in values for _ in range(1 if v == single else 2))
    return {"nums": nums}


@gen("median-of-two-sorted-arrays", edges=[{"a": [], "b": [1]}, {"a": [2], "b": []}, {"a": [1, 2], "b": [3, 4]},
                                           {"a": [0, 0], "b": [0, 0]}, {"a": [1, 3], "b": [2, 7]}])
def _(r, size):
    a = sorted(ints(r, r.randint(0, size), -50, 50))
    b = sorted(ints(r, r.randint(0 if a else 1, size), -50, 50))
    return {"a": a, "b": b}
