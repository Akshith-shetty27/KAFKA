from collections import Counter

from . import gen
from ._util import UPPER, cap, ints, word


@gen("best-average-window", edges=[{"nums": [5], "k": 1}, {"nums": [-1, -2, -3], "k": 3}, {"nums": [0, 4, 0, 3, 2], "k": 1}])
def _(r, size):
    nums = ints(r, size, -100, 100)
    return {"nums": nums, "k": r.randint(1, len(nums))}


@gen("longest-unique-substring", edges=[{"s": ""}, {"s": " "}, {"s": "bbbbb"}, {"s": "abba"}, {"s": "dvdf"}, {"s": "a b!a"}])
def _(r, size):
    return {"s": word(r, size, r.choice(["abc", "abcdefgh", "ab c!1"]))}


@gen("shortest-subarray-at-least-target", edges=[{"target": 4, "nums": [1, 4, 4]}, {"target": 11, "nums": [1, 1, 1, 1]},
                                                 {"target": 1, "nums": [1]}, {"target": 15, "nums": [1, 2, 3, 4, 5]}])
def _(r, size):
    nums = ints(r, size, 1, 20)
    return {"target": r.randint(1, sum(nums) + 5), "nums": nums}


def _min_windows(s, t):
    need = Counter(t)
    best, found = None, set()
    for i in range(len(s)):
        have = Counter()
        for j in range(i, len(s)):
            have[s[j]] += 1
            if all(have[c] >= n for c, n in need.items()):
                length = j - i + 1
                if best is None or length < best:
                    best, found = length, {i}
                elif length == best:
                    found.add(i)
                break
    return found


@gen("minimum-window-substring", edges=[{"s": "a", "t": "a"}, {"s": "a", "t": "aa"}, {"s": "ab", "t": "b"},
                                        {"s": "aAbB", "t": "AB"}])
def _(r, size):
    n = cap(size, 60)
    while True:
        s = word(r, n, "abcAB")
        t = word(r, r.randint(1, max(1, min(4, n))), "abcAB")
        if len(_min_windows(s, t)) <= 1:
            return {"s": s, "t": t}


@gen("windows-meeting-average", edges=[{"arr": [1], "k": 1, "threshold": 1}, {"arr": [1, 1, 1], "k": 3, "threshold": 2}])
def _(r, size):
    arr = ints(r, size, 1, 10)
    return {"arr": arr, "k": r.randint(1, len(arr)), "threshold": r.randint(1, 10)}


@gen("most-vowels-in-window", edges=[{"s": "a", "k": 1}, {"s": "xyz", "k": 2}, {"s": "aeiou", "k": 5}])
def _(r, size):
    s = word(r, size, "aeibcd")
    return {"s": s, "k": r.randint(1, len(s))}


@gen("nearby-duplicate", edges=[{"nums": [1], "k": 0}, {"nums": [1, 1], "k": 0}, {"nums": [1, 1], "k": 1},
                                {"nums": [1, 2, 3, 1, 2, 3], "k": 2}])
def _(r, size):
    return {"nums": ints(r, size, 0, max(1, size // 2)), "k": r.randint(0, size)}


@gen("closest-k-scores", edges=[{"nums": [5], "k": 1}, {"nums": [3, 3], "k": 2}, {"nums": [1, 100], "k": 2}])
def _(r, size):
    nums = ints(r, size, 0, 200)
    return {"nums": nums, "k": r.randint(1, len(nums))}


@gen("longest-repeat-after-replacements", edges=[{"s": "A", "k": 0}, {"s": "AB", "k": 0}, {"s": "AABABBA", "k": 1},
                                                 {"s": "ABCD", "k": 4}])
def _(r, size):
    s = word(r, size, UPPER[: r.choice([2, 3, 5])])
    return {"s": s, "k": r.randint(0, len(s))}


@gen("contains-a-permutation", edges=[{"s1": "a", "s2": "a"}, {"s1": "ab", "s2": "a"}, {"s1": "adc", "s2": "dcda"},
                                      {"s1": "hello", "s2": "ooolleoooleh"}])
def _(r, size):
    s2 = word(r, size, "abcd")
    if r.random() < 0.5 and size > 1:
        i = r.randrange(size)
        piece = s2[i:i + r.randint(1, 4)]
        s1 = "".join(r.sample(piece, len(piece)))
    else:
        s1 = word(r, r.randint(1, 4), "abcd")
    return {"s1": s1, "s2": s2}


@gen("anagram-start-positions", edges=[{"s": "a", "p": "a"}, {"s": "a", "p": "ab"}, {"s": "abab", "p": "ab"},
                                       {"s": "aaaa", "p": "aa"}])
def _(r, size):
    return {"s": word(r, size, "abc"), "p": word(r, r.randint(1, 3), "abc")}


@gen("longest-ones-with-flips", edges=[{"nums": [0], "k": 0}, {"nums": [0], "k": 1}, {"nums": [1, 1], "k": 0},
                                       {"nums": [0, 0, 0], "k": 3}])
def _(r, size):
    nums = ints(r, size, 0, 1)
    return {"nums": nums, "k": r.randint(0, len(nums))}


@gen("two-fruit-baskets", edges=[{"fruits": [0]}, {"fruits": [1, 1, 1]}, {"fruits": [0, 1, 2, 2]},
                                 {"fruits": [3, 3, 3, 1, 2, 1, 1, 2, 3, 3, 4]}])
def _(r, size):
    return {"fruits": ints(r, size, 0, r.choice([1, 2, 3, 5]))}


@gen("products-below-k", edges=[{"nums": [1, 2, 3], "k": 0}, {"nums": [1, 1, 1], "k": 1}, {"nums": [1, 1, 1], "k": 2},
                                {"nums": [1000], "k": 1000}])
def _(r, size):
    return {"nums": ints(r, size, 1, 12), "k": r.choice([r.randint(0, 50), r.randint(0, 10**6)])}


@gen("window-maximums", edges=[{"nums": [1], "k": 1}, {"nums": [1, -1], "k": 1}, {"nums": [9, 8, 7, 6], "k": 2},
                               {"nums": [4, 4, 4], "k": 3}])
def _(r, size):
    nums = ints(r, size, -50, 50)
    return {"nums": nums, "k": r.randint(1, len(nums))}
