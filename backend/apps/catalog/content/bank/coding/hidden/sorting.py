from . import gen
from ._util import cap, distinct, ints


@gen("evens-before-odds", edges=[{"nums": [0]}, {"nums": [1]}, {"nums": [1, 3, 5]}, {"nums": [-2, -3, 4]}])
def _(r, size):
    return {"nums": ints(r, size, -20, 20)}


@gen("relative-order-sort", edges=[{"arr1": [1], "arr2": [1]}, {"arr1": [28, 6, 22, 8, 44, 17], "arr2": [22, 28, 8, 6]},
                                   {"arr1": [3, 3, 1], "arr2": [3]}])
def _(r, size):
    arr1 = ints(r, size, 0, 20)
    pool = sorted(set(arr1))
    arr2 = r.sample(pool, r.randint(1, len(pool)))
    return {"arr1": arr1, "arr2": arr2}


@gen("out-of-place-heights", edges=[{"heights": [1]}, {"heights": [5, 1, 2, 3, 4]}, {"heights": [1, 2, 3, 4, 5]}])
def _(r, size):
    return {"heights": ints(r, cap(size, 100), 1, 10)}


@gen("largest-product-of-three", edges=[{"nums": [-1, -2, -3]}, {"nums": [-100, -98, -1, 2, 3, 4]}, {"nums": [0, 0, 0]},
                                        {"nums": [-1000, -1000, 1000]}])
def _(r, size):
    return {"nums": ints(r, cap(size, 150, 3), -100, 100)}


@gen("largest-triangle-perimeter", edges=[{"sides": [1, 2, 1]}, {"sides": [1, 1, 1]}, {"sides": [3, 6, 2, 3]}, {"sides": [1, 2, 3]}])
def _(r, size):
    return {"sides": ints(r, cap(size, 150, 3), 1, 30)}


@gen("closest-value-pairs", edges=[{"arr": [1, 2]}, {"arr": [-5, 5]}, {"arr": [3, 8, -10, 23, 19, -4, -14, 27]}])
def _(r, size):
    return {"arr": distinct(r, cap(size, 150, 2), -200, 200)}


@gen("merge-sort", edges=[{"nums": [1]}, {"nums": [2, 1]}, {"nums": [5, 1, 1, 2, 0, 0]}, {"nums": [-1, -1]}])
def _(r, size):
    return {"nums": ints(r, size, -100, 100)}


@gen("kth-largest", edges=[{"nums": [1], "k": 1}, {"nums": [3, 2, 3, 1, 2, 4, 5, 5, 6], "k": 4}, {"nums": [2, 2], "k": 2}])
def _(r, size):
    nums = ints(r, size, -50, 50)
    return {"nums": nums, "k": r.randint(1, len(nums))}


@gen("largest-concatenated-number", edges=[{"nums": [0]}, {"nums": [0, 0]}, {"nums": [3, 30, 34, 5, 9]}, {"nums": [121, 12]},
                                           {"nums": [1000000000, 1]}])
def _(r, size):
    return {"nums": [r.choice([r.randint(0, 99), r.randint(0, 10**9)]) for _ in range(cap(size, 100))]}


@gen("meeting-rooms-needed", edges=[{"intervals": [[1, 2]]}, {"intervals": [[1, 5], [5, 10]]}, {"intervals": [[7, 10], [2, 4]]},
                                    {"intervals": [[1, 10], [2, 3], [4, 5], [6, 7]]}])
def _(r, size):
    out = []
    for _ in range(size):
        a = r.randint(0, 50)
        out.append([a, a + r.randint(1, 15)])
    return {"intervals": out}


@gen("research-h-index", edges=[{"citations": [0]}, {"citations": [100]}, {"citations": [1, 3, 1]}, {"citations": [0, 0, 0]}])
def _(r, size):
    return {"citations": ints(r, size, 0, max(1, size + 3))}


@gen("insert-an-interval", edges=[{"intervals": [], "new": [5, 7]}, {"intervals": [[1, 5]], "new": [2, 3]},
                                  {"intervals": [[1, 5]], "new": [6, 8]}, {"intervals": [[3, 5]], "new": [0, 1]},
                                  {"intervals": [[1, 2], [3, 5], [6, 7], [8, 10], [12, 16]], "new": [4, 8]}])
def _(r, size):
    points = sorted(distinct(r, 2 * cap(size, 40, 0), 0, 300))
    intervals = [[points[i], points[i + 1]] for i in range(0, len(points), 2)]
    a = r.randint(0, 300)
    return {"intervals": intervals, "new": [a, a + r.randint(0, 60)]}


@gen("count-inversions", edges=[{"nums": [1]}, {"nums": [2, 1]}, {"nums": [1, 1, 1]}, {"nums": [5, 4, 3, 2, 1]}])
def _(r, size):
    return {"nums": ints(r, size, -30, 30)}


@gen("maximum-sorted-gap", edges=[{"nums": [10]}, {"nums": [1, 1]}, {"nums": [1, 10000000]}, {"nums": [1, 1, 1, 1, 5, 5]}])
def _(r, size):
    return {"nums": ints(r, size, 0, r.choice([100, 10**9]))}


@gen("smaller-after-self", edges=[{"nums": [-1]}, {"nums": [-1, -1]}, {"nums": [2, 0, 1]}])
def _(r, size):
    return {"nums": ints(r, size, -20, 20)}
