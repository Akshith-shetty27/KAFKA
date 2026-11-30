from . import gen
from ._util import cap, distinct, ints, word


@gen("content-children", edges=[{"greed": [1], "sizes": []}, {"greed": [10, 9, 8, 7], "sizes": [5, 6, 7, 8]}, {"greed": [1, 1], "sizes": [1]}])
def _(r, size):
    return {"greed": ints(r, size, 1, 10), "sizes": ints(r, r.randint(0, size), 1, 10)}


@gen("lemonade-change", edges=[{"bills": [10]}, {"bills": [5]}, {"bills": [5, 5, 10, 10, 20]}, {"bills": [5, 5, 5, 20]}, {"bills": [5, 10, 5, 20]}])
def _(r, size):
    return {"bills": [5] + [r.choice([5, 5, 10, 20]) for _ in range(size - 1)]}


@gen("loading-a-truck", edges=[{"box_types": [[1, 1]], "truck_size": 1}, {"box_types": [[5, 10], [2, 5], [4, 7], [3, 9]], "truck_size": 10},
                               {"box_types": [[2, 3]], "truck_size": 100}])
def _(r, size):
    return {"box_types": [[r.randint(1, 10), r.randint(1, 10)] for _ in range(size)], "truck_size": r.randint(1, size * 6)}


def _bed(r, n):
    bed = [0] * n
    for i in range(n):
        if r.random() < 0.3 and (i == 0 or bed[i - 1] == 0):
            bed[i] = 1
    return bed


@gen("planting-flowers", edges=[{"bed": [0], "n": 1}, {"bed": [1], "n": 1}, {"bed": [0], "n": 0}, {"bed": [0, 0], "n": 2}, {"bed": [1, 0, 0, 0, 1], "n": 2}])
def _(r, size):
    bed = _bed(r, size)
    return {"bed": bed, "n": r.randint(0, size // 2 + 1)}


@gen("negate-k-times", edges=[{"nums": [-1], "k": 1}, {"nums": [0], "k": 3}, {"nums": [-2, 9, 9, 8, 4], "k": 5}, {"nums": [3, -1, 0, 2], "k": 3}])
def _(r, size):
    return {"nums": ints(r, size, -20, 20), "k": r.randint(1, size + 3)}


@gen("moving-chips", edges=[{"positions": [1]}, {"positions": [2, 2, 2, 3, 3]}, {"positions": [1, 1000000000]}])
def _(r, size):
    return {"positions": ints(r, cap(size, 100), 1, r.choice([10, 10**9]))}


@gen("can-reach-the-end", edges=[{"nums": [0]}, {"nums": [0, 1]}, {"nums": [1, 0]}, {"nums": [3, 2, 1, 0, 4]}, {"nums": [2, 0, 0]}])
def _(r, size):
    return {"nums": ints(r, size, 0, 3)}


def _reachable(nums):
    far = 0
    for i, x in enumerate(nums):
        if i > far:
            return False
        far = max(far, i + x)
    return True


@gen("fewest-jumps", edges=[{"nums": [0]}, {"nums": [1, 0]}, {"nums": [1, 1, 1, 1]}, {"nums": [5, 1, 1, 1, 1]}])
def _(r, size):
    while True:
        nums = ints(r, size, 0, 4)
        if _reachable(nums):
            return {"nums": nums}


@gen("circular-fuel-route", edges=[{"gas": [5], "cost": [4]}, {"gas": [4], "cost": [5]}, {"gas": [2, 3, 4], "cost": [3, 4, 3]},
                                   {"gas": [5, 1, 2, 3, 4], "cost": [4, 4, 1, 5, 1]}])
def _(r, size):
    return {"gas": ints(r, size, 0, 8), "cost": ints(r, size, 0, 8)}


@gen("partition-labels", edges=[{"s": "a"}, {"s": "eccbbbbdec"}, {"s": "abc"}])
def _(r, size):
    return {"s": word(r, cap(size, 150), "abcdefghij"[: r.randint(2, 10)])}


def _intervals(r, n, lo=-50, hi=50):
    out = []
    for _ in range(n):
        a = r.randint(lo, hi)
        out.append([a, a + r.randint(1, 12)])
    return out


@gen("remove-overlapping-intervals", edges=[{"intervals": [[1, 2]]}, {"intervals": [[1, 2], [1, 2], [1, 2]]}, {"intervals": [[1, 2], [2, 3]]},
                                            {"intervals": [[-52, 31], [-73, -26], [82, 97], [-65, -11], [-62, -49], [95, 99]]}])
def _(r, size):
    return {"intervals": _intervals(r, size)}


@gen("fewest-arrows", edges=[{"points": [[1, 2]]}, {"points": [[1, 2], [3, 4], [5, 6], [7, 8]]}, {"points": [[1, 2], [2, 3], [3, 4], [4, 5]]},
                             {"points": [[-2147483648, 2147483647]]}])
def _(r, size):
    points = _intervals(r, size)
    for p in points:
        if r.random() < 0.2:
            p[1] = p[0]  # a point-sized balloon
    return {"points": points}


@gen("fair-candy", edges=[{"ratings": [5]}, {"ratings": [1, 2, 2]}, {"ratings": [3, 2, 1]}, {"ratings": [1, 3, 2, 2, 1]}])
def _(r, size):
    return {"ratings": ints(r, size, 0, 6)}


@gen("fewest-refuelling-stops", edges=[{"target": 1, "start_fuel": 1, "stations": []}, {"target": 100, "start_fuel": 1, "stations": [[10, 100]]},
                                       {"target": 100, "start_fuel": 50, "stations": [[25, 25], [50, 50]]},
                                       {"target": 1000, "start_fuel": 299, "stations": [[13, 21], [26, 115], [100, 47], [225, 99], [299, 141], [444, 198], [608, 190], [636, 157], [647, 255], [841, 123]]}])
def _(r, size):
    target = r.randint(2, 300)
    stations = sorted(distinct(r, cap(r.randint(0, size), min(60, target - 1), 0), 1, target - 1))
    return {"target": target, "start_fuel": r.randint(1, target), "stations": [[p, r.randint(1, 80)] for p in stations]}


@gen("patch-the-array", edges=[{"nums": [1], "n": 1}, {"nums": [1, 5, 10], "n": 20}, {"nums": [1, 2, 2], "n": 5},
                               {"nums": [1, 2, 31, 33], "n": 2147483647}])
def _(r, size):
    return {"nums": sorted(ints(r, cap(size, 60), 1, 100)), "n": r.choice([r.randint(1, 200), r.randint(1, 2**31 - 1)])}
