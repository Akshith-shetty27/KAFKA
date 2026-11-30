from . import gen
from ._util import cap, ints


@gen("range-sum-queries", edges=[{"nums": [7], "queries": [[0, 0]]}, {"nums": [-1, -1], "queries": [[0, 1], [1, 1], [0, 0]]}])
def _(r, size):
    nums = ints(r, size, -100, 100)
    queries = []
    for _ in range(cap(size, 40)):
        a, b = sorted((r.randrange(size), r.randrange(size)))
        queries.append([a, b])
    return {"nums": nums, "queries": queries}


@gen("subarrays-summing-to-k", edges=[{"nums": [0], "k": 0}, {"nums": [0, 0, 0], "k": 0}, {"nums": [1, -1, 0], "k": 0},
                                      {"nums": [5], "k": 4}])
def _(r, size):
    return {"nums": ints(r, size, -4, 4), "k": r.randint(-5, 5)}


@gen("balance-index", edges=[{"nums": [1]}, {"nums": [1, 2, 3]}, {"nums": [2, 1, -1]}, {"nums": [0, 0, 0]}, {"nums": [-1, -1, 0, 1, 1, 0]}])
def _(r, size):
    return {"nums": ints(r, size, -3, 3)}


@gen("longest-balanced-binary-subarray", edges=[{"nums": [0]}, {"nums": [1, 1]}, {"nums": [0, 1]}, {"nums": [0, 0, 1, 0, 0, 0, 1, 1]}])
def _(r, size):
    return {"nums": ints(r, size, 0, 1)}


@gen("running-sum", edges=[{"nums": [0]}, {"nums": [-1000000, -1000000]}])
def _(r, size):
    return {"nums": ints(r, size, -10**6, 10**6)}


@gen("highest-altitude", edges=[{"gain": [-1]}, {"gain": [0]}, {"gain": [-4, -3, -2, -1, 4, 3, 2]}])
def _(r, size):
    return {"gain": ints(r, cap(size, 100), -100, 100)}


@gen("left-right-sum-difference", edges=[{"nums": [1]}, {"nums": [100000, 1]}])
def _(r, size):
    return {"nums": ints(r, size, 1, 10**5)}


@gen("minimum-start-value", edges=[{"nums": [1, 2]}, {"nums": [-100]}, {"nums": [1, -2, -3]}, {"nums": [0]}])
def _(r, size):
    return {"nums": ints(r, cap(size, 100), -100, 100)}


@gen("subarrays-divisible-by-k", edges=[{"nums": [5], "k": 9}, {"nums": [0], "k": 2}, {"nums": [-1, 2, 9], "k": 2},
                                        {"nums": [-5], "k": 5}])
def _(r, size):
    return {"nums": ints(r, size, -20, 20), "k": r.randint(2, 12)}


@gen("multiple-of-k-subarray", edges=[{"nums": [0], "k": 1}, {"nums": [0, 0], "k": 1}, {"nums": [5, 0, 0, 0], "k": 3},
                                      {"nums": [1, 2, 12], "k": 6}, {"nums": [23, 2, 6, 4, 7], "k": 13}])
def _(r, size):
    return {"nums": ints(r, size, 0, 30), "k": r.randint(1, 40)}


@gen("matrix-region-sum", edges=[{"calls": [["NumMatrix", [[-4]]], ["sum_region", 0, 0, 0, 0]]}])
def _(r, size):
    rows, cols = cap(r.randint(1, size), 12), cap(r.randint(1, size), 12)
    matrix = [ints(r, cols, -50, 50) for _ in range(rows)]
    calls = [["NumMatrix", matrix]]
    for _ in range(cap(size, 30)):
        r1, r2 = sorted((r.randrange(rows), r.randrange(rows)))
        c1, c2 = sorted((r.randrange(cols), r.randrange(cols)))
        calls.append(["sum_region", r1, c1, r2, c2])
    return {"calls": calls}


@gen("range-additions", edges=[{"length": 1, "updates": []}, {"length": 3, "updates": [[0, 2, 5], [0, 2, -5]]}])
def _(r, size):
    updates = []
    for _ in range(cap(size, 40, 0)):
        a, b = sorted((r.randrange(size), r.randrange(size)))
        updates.append([a, b, r.randint(-10, 10)])
    return {"length": size, "updates": updates}


@gen("shared-ride-capacity", edges=[{"trips": [[2, 1, 5], [3, 5, 7]], "capacity": 3}, {"trips": [[1, 0, 1]], "capacity": 1},
                                    {"trips": [[3, 2, 7], [3, 7, 9], [8, 3, 9]], "capacity": 11}])
def _(r, size):
    trips = []
    for _ in range(cap(size, 60)):
        a = r.randint(0, 40)
        trips.append([r.randint(1, 6), a, a + r.randint(1, 15)])
    return {"trips": trips, "capacity": r.randint(1, 20)}


@gen("odd-sum-subarrays", edges=[{"arr": [2]}, {"arr": [1]}, {"arr": [2, 4, 6]}, {"arr": [1, 2, 3, 4, 5, 6, 7]}])
def _(r, size):
    return {"arr": ints(r, size, 1, 20)}


@gen("submatrices-summing-to-target", edges=[{"matrix": [[904]], "target": 0}, {"matrix": [[0]], "target": 0},
                                             {"matrix": [[1, -1], [-1, 1]], "target": 0}])
def _(r, size):
    rows, cols = cap(r.randint(1, size), 12), cap(r.randint(1, size), 12)
    return {"matrix": [ints(r, cols, -2, 2) for _ in range(rows)], "target": r.randint(-2, 2)}
