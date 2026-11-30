from . import gen
from ._util import cap, distinct, ints


def _unique_pair(r, n, lo, hi):
    """nums with exactly one pair (i < j) summing to target."""
    while True:
        nums = ints(r, n, lo, hi)
        i, j = r.sample(range(n), 2)
        target = nums[i] + nums[j]
        pairs = sum(1 for a in range(n) for b in range(a + 1, n) if nums[a] + nums[b] == target)
        if pairs == 1:
            return nums, target


@gen("pair-with-target-sum", edges=[{"nums": [3, 3], "target": 6}, {"nums": [-1, -2, -3, -4, -5], "target": -8},
                                    {"nums": [0, 4, 3, 0], "target": 0}])
def _(r, size):
    nums, target = _unique_pair(r, cap(size, 120, 2), -10**6, 10**6)
    return {"nums": nums, "target": target}


@gen("maximum-subarray-sum", edges=[{"nums": [-3, -1, -2]}, {"nums": [5]}, {"nums": [-1]}, {"nums": [2, -1, 2, -1, 2]}])
def _(r, size):
    return {"nums": ints(r, size, -100, 100)}


@gen("move-zeroes-to-end", edges=[{"nums": [0]}, {"nums": [0, 0, 1]}, {"nums": [1, 2, 3]}])
def _(r, size):
    return {"nums": [0 if r.random() < 0.4 else r.randint(-50, 50) for _ in range(size)]}


def _bounded_products(nums):
    limit = 2**31
    for seq in (nums, nums[::-1]):
        p = 1
        for x in seq:
            p *= x
            if abs(p) >= limit:
                return False
    return True


@gen("product-except-self", edges=[{"nums": [0, 0]}, {"nums": [0, 4, 5]}, {"nums": [-1, 1, 0, -3, 3]}, {"nums": [2, 3]}])
def _(r, size):
    n = cap(size, 150, 2)
    while True:
        nums = [r.choice([1, -1, 1, -1, 2, -2, 3, 0, 1, -1]) for _ in range(n)]
        if _bounded_products(nums):
            return {"nums": nums}


@gen("second-largest-distinct", edges=[{"nums": [7]}, {"nums": [4, 4, 4]}, {"nums": [-5, -9]}, {"nums": [10**9, -10**9]}])
def _(r, size):
    return {"nums": ints(r, size, -20, 20)}


@gen("missing-number", edges=[{"nums": [0]}, {"nums": [1]}, {"nums": [1, 2]}, {"nums": [0, 1]}])
def _(r, size):
    values = list(range(size + 1))
    values.remove(r.randint(0, size))
    r.shuffle(values)
    return {"nums": values}


@gen("longest-run-of-ones", edges=[{"nums": [0]}, {"nums": [1]}, {"nums": [0, 0, 0]}, {"nums": [1, 1, 1, 1]}])
def _(r, size):
    return {"nums": ints(r, size, 0, 1)}


@gen("add-one-to-digits", edges=[{"digits": [0]}, {"digits": [9]}, {"digits": [9, 9, 9]}, {"digits": [1, 0, 9, 9]}])
def _(r, size):
    n = cap(size, 100)
    digits = [r.randint(1, 9)] + ints(r, n - 1, 0, 9)
    if r.random() < 0.4:  # trailing nines carry
        k = r.randint(1, n)
        digits[n - k:] = [9] * k
        digits[0] = digits[0] or 1
    return {"digits": digits}


@gen("best-single-trade", edges=[{"prices": [5]}, {"prices": [7, 6, 4, 3, 1]}, {"prices": [1, 2]}, {"prices": [3, 3, 3]}])
def _(r, size):
    return {"prices": ints(r, size, 0, 10**4)}


@gen("majority-element", edges=[{"nums": [1]}, {"nums": [2, 2]}, {"nums": [-1, 5, -1]}])
def _(r, size):
    n = size
    value = r.randint(-100, 100)
    count = n // 2 + 1
    nums = [value] * count + [r.randint(-100, 100) for _ in range(n - count)]
    r.shuffle(nums)
    return {"nums": nums}


@gen("rotate-array-right", edges=[{"nums": [1], "k": 0}, {"nums": [1, 2], "k": 3}, {"nums": [1, 2, 3], "k": 3},
                                  {"nums": [1, 2, 3, 4], "k": 10**9}])
def _(r, size):
    return {"nums": ints(r, size, -100, 100), "k": r.choice([r.randint(0, size), r.randint(0, 10**9)])}


@gen("merge-overlapping-intervals", edges=[{"intervals": [[1, 4], [4, 5]]}, {"intervals": [[5, 5]]},
                                           {"intervals": [[1, 10], [2, 3], [4, 5]]}, {"intervals": [[6, 8], [1, 2]]}])
def _(r, size):
    out = []
    for _ in range(size):
        a = r.randint(0, 60)
        out.append([a, a + r.randint(0, 8)])
    return {"intervals": out}


@gen("spiral-order", edges=[{"matrix": [[1]]}, {"matrix": [[1, 2, 3]]}, {"matrix": [[1], [2], [3]]},
                            {"matrix": [[1, 2], [3, 4], [5, 6]]}])
def _(r, size):
    m, n = cap(r.randint(1, size), 10), cap(r.randint(1, size), 10)
    return {"matrix": [ints(r, n, -100, 100) for _ in range(m)]}


@gen("rotate-square-matrix", edges=[{"matrix": [[1]]}, {"matrix": [[1, 2], [3, 4]]}])
def _(r, size):
    n = cap(size, 20)
    return {"matrix": [ints(r, n, -1000, 1000) for _ in range(n)]}


@gen("first-missing-positive", edges=[{"nums": [1]}, {"nums": [2]}, {"nums": [-1, -2]}, {"nums": [1, 1, 2, 2]},
                                      {"nums": [7, 8, 9, 11, 12]}, {"nums": [1, 2, 3]}])
def _(r, size):
    if r.random() < 0.5:
        nums = distinct(r, size, 1, size + 1)  # 1..n+1 with one gap
    else:
        nums = ints(r, size, -5, size + 3)
    return {"nums": nums}
