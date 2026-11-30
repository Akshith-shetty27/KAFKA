from functools import lru_cache

from . import gen
from ._util import cap, distinct, ints, word

INT32 = 2**31 - 1


@gen("ways-to-climb-stairs", edges=[{"n": 1}, {"n": 2}, {"n": 45}])
def _(r, size):
    return {"n": cap(size, 45)}


@gen("fewest-coins", edges=[{"coins": [1], "amount": 0}, {"coins": [2], "amount": 3}, {"coins": [186, 419, 83, 408], "amount": 6249},
                            {"coins": [2147483647], "amount": 2}, {"coins": [3, 7], "amount": 11}])
def _(r, size):
    coins = distinct(r, cap(r.randint(1, size), 6), 1, 40)
    return {"coins": coins, "amount": r.randint(0, cap(size * 10, 600, 0))}


@gen("street-robber", edges=[{"amounts": [0]}, {"amounts": [5]}, {"amounts": [2, 1]}, {"amounts": [2, 1, 1, 2]}])
def _(r, size):
    return {"amounts": ints(r, cap(size, 100), 0, 400)}


@gen("longest-common-subsequence", edges=[{"a": "a", "b": "a"}, {"a": "a", "b": "b"}, {"a": "abc", "b": "def"}, {"a": "bsbininm", "b": "jmjkbkjkv"}])
def _(r, size):
    return {"a": word(r, cap(size, 80), "abcd"), "b": word(r, cap(r.randint(1, size), 80), "abcd")}


@gen("nth-fibonacci", edges=[{"n": 0}, {"n": 1}, {"n": 2}, {"n": 78}])
def _(r, size):
    # F(78) is the largest Fibonacci number a JavaScript number holds exactly.
    return {"n": cap(r.randint(0, size + 5), 78, 0)}


@gen("cheapest-climb", edges=[{"cost": [0, 0]}, {"cost": [5, 1]}, {"cost": [1, 100, 1, 1, 1, 100, 1, 1, 100, 1]}])
def _(r, size):
    return {"cost": ints(r, cap(size, 150, 2), 0, 999)}


@gen("pascal-row", edges=[{"row_index": 0}, {"row_index": 1}, {"row_index": 33}])
def _(r, size):
    return {"row_index": cap(r.randint(0, size), 33, 0)}


@gen("grid-paths", edges=[{"m": 1, "n": 1}, {"m": 1, "n": 100}, {"m": 100, "n": 1}, {"m": 2, "n": 2}, {"m": 17, "n": 17}])
def _(r, size):
    # Results stay well inside a JavaScript number's exact range.
    return {"m": cap(r.randint(1, size), 17), "n": cap(r.randint(1, size), 17)}


@gen("longest-increasing-subsequence", edges=[{"nums": [7]}, {"nums": [7, 7, 7, 7]}, {"nums": [5, 4, 3, 2]}, {"nums": [0, 1, 0, 3, 2, 3]}])
def _(r, size):
    return {"nums": ints(r, cap(size, 150), -50, 50)}


@gen("word-break", edges=[{"s": "a", "words": ["a"]}, {"s": "a", "words": ["b"]}, {"s": "catsandog", "words": ["cats", "dog", "sand", "and", "cat"]},
                          {"s": "aaaaaaab", "words": ["a", "aa", "aaa"]}])
def _(r, size):
    words = sorted({word(r, r.randint(1, 4), "ab") for _ in range(cap(size, 8, 2))})
    if r.random() < 0.6:
        s = "".join(r.choice(words) for _ in range(cap(size, 25)))
    else:
        s = word(r, cap(size, 60), "abc")
    return {"s": s, "words": words}


def _ways(amount, coins):
    dp = [1] + [0] * amount
    for c in coins:
        for a in range(c, amount + 1):
            dp[a] += dp[a - c]
    return dp[amount]


@gen("ways-to-make-change", edges=[{"amount": 0, "coins": [7]}, {"amount": 3, "coins": [2]}, {"amount": 10, "coins": [10]}])
def _(r, size):
    while True:
        coins = distinct(r, cap(r.randint(1, size), 8), 1, 30)
        amount = r.randint(0, cap(size * 8, 300, 0))
        if _ways(amount, coins) <= INT32:
            return {"amount": amount, "coins": coins}


@gen("equal-sum-split", edges=[{"nums": [1]}, {"nums": [2, 2]}, {"nums": [1, 2, 3, 5]}, {"nums": [100, 100, 100, 100, 100, 100, 100, 100]}])
def _(r, size):
    nums = ints(r, cap(size, 60), 1, 30)
    if r.random() < 0.5 and len(nums) > 1:  # make the total even more often
        nums[-1] += sum(nums) % 2
    return {"nums": nums}


def _decodings(s):
    @lru_cache(None)
    def ways(i):
        if i == len(s):
            return 1
        if s[i] == "0":
            return 0
        total = ways(i + 1)
        if i + 1 < len(s) and 10 <= int(s[i:i + 2]) <= 26:
            total += ways(i + 2)
        return total
    return ways(0)


@gen("decode-digit-message", edges=[{"s": "0"}, {"s": "10"}, {"s": "100"}, {"s": "27"}, {"s": "226"}, {"s": "1111111111"}, {"s": "301"}])
def _(r, size):
    while True:
        s = "".join(r.choice("1122260") for _ in range(cap(size, 40)))
        if _decodings(s) <= INT32:
            return {"s": s}


@gen("edit-distance", edges=[{"word1": "", "word2": ""}, {"word1": "", "word2": "abc"}, {"word1": "abc", "word2": ""},
                             {"word1": "intention", "word2": "execution"}])
def _(r, size):
    return {"word1": word(r, cap(r.randint(0, size), 60, 0), "abc"), "word2": word(r, cap(r.randint(0, size), 60, 0), "abc")}


def _distinct_count(s, t):
    dp = [1] + [0] * len(t)
    for ch in s:
        for j in range(len(t), 0, -1):
            if t[j - 1] == ch:
                dp[j] += dp[j - 1]
    return dp[len(t)]


@gen("count-distinct-subsequences", edges=[{"s": "a", "t": "a"}, {"s": "a", "t": "b"}, {"s": "a", "t": "aa"}, {"s": "babgbag", "t": "bag"}])
def _(r, size):
    while True:
        s = word(r, cap(size, 60), "ab")
        t = word(r, r.randint(1, min(5, len(s))), "ab")
        if _distinct_count(s, t) <= INT32:
            return {"s": s, "t": t}
