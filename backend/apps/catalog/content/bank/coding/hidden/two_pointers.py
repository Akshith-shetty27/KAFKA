from itertools import combinations

from . import gen
from ._util import cap, ints, word


@gen("palindrome-after-cleaning", edges=[{"s": " "}, {"s": "a."}, {"s": "0P"}, {"s": "Aa"}, {"s": ".,!"}])
def _(r, size):
    half = word(r, cap(size, 60), "abAB1 ,.!")
    s = half + r.choice(["", "x", "Z"]) + half[::-1]
    if r.random() < 0.4:  # break it
        s = s.replace("a", "b", 1) if "a" in s else s + "q1"
    return {"s": "".join(c.upper() if r.random() < 0.3 else c for c in s) or "."}


@gen("widest-water-container", edges=[{"heights": [1, 1]}, {"heights": [0, 0]}, {"heights": [4, 3, 2, 1, 4]},
                                      {"heights": [1, 2, 1]}])
def _(r, size):
    return {"heights": ints(r, cap(size, 150, 2), 0, 50)}


@gen("trapped-rainwater", edges=[{"elevation": [0]}, {"elevation": [5, 0, 5]}, {"elevation": [1, 2, 3]},
                                 {"elevation": [3, 2, 1]}, {"elevation": [4, 2, 0, 3, 2, 5]}])
def _(r, size):
    return {"elevation": ints(r, size, 0, 12)}


@gen("pair-sum-sorted", edges=[{"numbers": [1, 2], "target": 3}, {"numbers": [-1, 0], "target": -1},
                               {"numbers": [5, 25, 75], "target": 100}, {"numbers": [1, 1, 3], "target": 2}])
def _(r, size):
    n = cap(size, 150, 2)
    while True:
        numbers = sorted(ints(r, n, -500, 500))
        i, j = sorted(r.sample(range(n), 2))
        target = numbers[i] + numbers[j]
        if sum(1 for a, b in combinations(range(n), 2) if numbers[a] + numbers[b] == target) == 1:
            return {"numbers": numbers, "target": target}


@gen("three-sum-zero", edges=[{"nums": [0, 0, 0]}, {"nums": [0, 0, 0, 0]}, {"nums": [1, 2, 3]},
                              {"nums": [-2, 0, 1, 1, 2]}])
def _(r, size):
    return {"nums": ints(r, cap(size, 60, 3), -6, 6)}


@gen("squares-of-sorted-array", edges=[{"nums": [0]}, {"nums": [-5]}, {"nums": [-3, -2, -1]}, {"nums": [-2, 2]}])
def _(r, size):
    return {"nums": sorted(ints(r, size, -50, 50))}


@gen("reverse-only-vowels", edges=[{"s": "a"}, {"s": "b"}, {"s": "aA"}, {"s": "xyz"}, {"s": "AEIOUaeiou"}])
def _(r, size):
    return {"s": word(r, size, "aeiouAEbcdX .")}


@gen("merge-two-sorted-arrays", edges=[{"a": [], "b": []}, {"a": [], "b": [1]}, {"a": [2], "b": []},
                                       {"a": [1, 1], "b": [1, 1]}])
def _(r, size):
    return {"a": sorted(ints(r, r.randint(0, size), -20, 20)), "b": sorted(ints(r, r.randint(0, size), -20, 20))}


@gen("remove-value-in-place", edges=[{"nums": [], "val": 0}, {"nums": [1], "val": 1}, {"nums": [2, 2, 2], "val": 2},
                                     {"nums": [1, 2, 3], "val": 4}])
def _(r, size):
    n = cap(size, 100, 0)
    return {"nums": ints(r, n, 0, 5), "val": r.randint(0, 5)}


@gen("sort-three-colours", edges=[{"nums": [0]}, {"nums": [2, 1]}, {"nums": [2, 2, 2]}, {"nums": [1, 0]}])
def _(r, size):
    return {"nums": ints(r, cap(size, 150), 0, 2)}


def _closest_unique(nums, target):
    sums = {a + b + c for a, b, c in combinations(nums, 3)}
    best = min(abs(s - target) for s in sums)
    return len({s for s in sums if abs(s - target) == best}) == 1


@gen("three-sum-closest", edges=[{"nums": [0, 0, 0], "target": 1}, {"nums": [1, 1, 1], "target": -100},
                                 {"nums": [-1000, 1000, 0, 5], "target": 6}])
def _(r, size):
    n = cap(size, 40, 3)
    while True:
        nums, target = ints(r, n, -100, 100), r.randint(-300, 300)
        if _closest_unique(nums, target):
            return {"nums": nums, "target": target}


@gen("keep-at-most-two-duplicates", edges=[{"nums": [1]}, {"nums": [1, 1]}, {"nums": [1, 1, 1]},
                                           {"nums": [0, 0, 1, 1, 1, 1, 2, 3, 3]}])
def _(r, size):
    return {"nums": sorted(ints(r, size, -5, 5))}


@gen("boats-for-everyone", edges=[{"people": [5], "limit": 5}, {"people": [1, 1], "limit": 2},
                                  {"people": [3, 5, 3, 4], "limit": 5}, {"people": [2, 2, 2], "limit": 3}])
def _(r, size):
    limit = r.randint(1, 30)
    return {"people": ints(r, size, 1, limit), "limit": limit}


@gen("palindrome-after-one-deletion", edges=[{"s": "a"}, {"s": "ab"}, {"s": "abc"}, {"s": "deeee"}, {"s": "ebcbbececabbacecbbcbe"},
                                             {"s": "cbbcc"}])
def _(r, size):
    half = word(r, cap(size, 80), "abc")
    s = half + half[::-1]
    for _ in range(r.choice([0, 1, 1, 2])):
        at = r.randint(0, len(s))
        s = s[:at] + r.choice("abcd") + s[at:]
    return {"s": s}


@gen("four-sum", edges=[{"nums": [2, 2, 2, 2, 2], "target": 8}, {"nums": [1], "target": 1},
                        {"nums": [0, 0, 0, 0], "target": 0}, {"nums": [1000000000, 1000000000, 1000000000, 1000000000], "target": -294967296}])
def _(r, size):
    return {"nums": ints(r, cap(size, 40), -8, 8), "target": r.randint(-10, 10)}
