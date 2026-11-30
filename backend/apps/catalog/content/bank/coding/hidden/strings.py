from . import gen
from ._util import DIGITS, LOWER, UPPER, cap, word

ROMAN = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
         (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]


def to_roman(n):
    out = ""
    for value, sym in ROMAN:
        while n >= value:
            out += sym
            n -= value
    return out


@gen("anagram-check", edges=[{"s": "a", "t": "a"}, {"s": "a", "t": "b"}, {"s": "ab", "t": "a"}, {"s": "aab", "t": "abb"}])
def _(r, size):
    s = word(r, size, LOWER[:4])
    if r.random() < 0.5:
        t = "".join(r.sample(s, len(s)))
    else:
        t = list(s)
        t[r.randrange(len(t))] = r.choice(LOWER[:5])
        t = "".join(r.sample(t, len(t)))
    return {"s": s, "t": t}


@gen("group-anagrams", edges=[{"words": [""]}, {"words": ["a"]}, {"words": ["", "", "b"]}, {"words": ["ab", "ba", "abc"]}])
def _(r, size):
    bases = [word(r, r.randint(0, 4), LOWER[:4]) for _ in range(max(1, size // 3))]
    words = ["".join(r.sample(b, len(b))) for b in (r.choice(bases) for _ in range(size))]
    return {"words": words}


@gen("first-unique-character", edges=[{"s": "a"}, {"s": "aa"}, {"s": "aabb"}, {"s": "abab c".replace(" ", "")}])
def _(r, size):
    return {"s": word(r, size, LOWER[: r.choice([2, 3, 6, 26])])}


def _unique_longest_palindrome(s):
    best, found = 0, set()
    n = len(s)
    for c in range(2 * n - 1):
        lo, hi = c // 2, c // 2 + c % 2
        while lo >= 0 and hi < n and s[lo] == s[hi]:
            lo, hi = lo - 1, hi + 1
        length = hi - lo - 1
        if length > best:
            best, found = length, {s[lo + 1:hi]}
        elif length == best and length > 0:
            found.add(s[lo + 1:hi])
    return len(found) == 1


@gen("longest-palindromic-substring", edges=[{"s": "a"}, {"s": "bb"}, {"s": "abcba"}, {"s": "abacdfgdcaba"}])
def _(r, size):
    n = cap(size, 150)
    while True:
        s = word(r, n, "ab1c")
        if r.random() < 0.5 and n > 4:  # plant a palindrome
            half = word(r, r.randint(1, n // 3), "ab1c")
            pal = half + r.choice(["", "x"]) + half[::-1]
            at = r.randint(0, n - 1)
            s = (s[:at] + pal + s[at:])[: n + len(pal)]
        if _unique_longest_palindrome(s):
            return {"s": s}


@gen("reverse-word-order", edges=[{"s": "a"}, {"s": "  hello  "}, {"s": "a   b"}, {"s": " 1 22  333 "}])
def _(r, size):
    words = [word(r, r.randint(1, 5), LOWER + DIGITS) for _ in range(cap(size, 60))]
    s = "".join(" " * r.randint(0 if i else 0, 3) + w for i, w in enumerate(words)) + " " * r.randint(0, 3)
    return {"s": s if s.strip() else "x"}


@gen("longest-common-prefix", edges=[{"words": [""]}, {"words": ["abc"]}, {"words": ["ab", ""]}, {"words": ["a", "b"]},
                                     {"words": ["same", "same"]}])
def _(r, size):
    prefix = word(r, r.randint(0, 6), "abc")
    return {"words": [prefix + word(r, r.randint(0, 4), "abc") for _ in range(cap(size, 60))]}


@gen("run-length-encoding", edges=[{"s": "a"}, {"s": "aaaaaaaaaaaa"}, {"s": "abc"}, {"s": "  !!"}])
def _(r, size):
    return {"s": "".join(r.choice("ab ") * r.randint(1, 12) for _ in range(cap(size, 40)))}


@gen("roman-to-integer", edges=[{"s": "I"}, {"s": "MMMCMXCIX"}, {"s": "XLIX"}, {"s": "CDXLIV"}])
def _(r, size):
    return {"s": to_roman(r.randint(1, 3999))}


@gen("is-subsequence", edges=[{"s": "", "t": ""}, {"s": "", "t": "abc"}, {"s": "a", "t": ""}, {"s": "abc", "t": "abc"},
                              {"s": "aab", "t": "ab"}])
def _(r, size):
    t = word(r, size, "abc")
    if r.random() < 0.5:
        s = "".join(ch for ch in t if r.random() < 0.4)
    else:
        s = word(r, r.randint(1, max(1, size // 2)), "abc")
    return {"s": s, "t": t}


@gen("integer-to-roman", edges=[{"num": 1}, {"num": 3999}, {"num": 4}, {"num": 944}, {"num": 2024}])
def _(r, size):
    return {"num": r.randint(1, 3999)}


@gen("parse-integer", edges=[{"s": ""}, {"s": "   "}, {"s": "+"}, {"s": "-"}, {"s": "+-12"}, {"s": "2147483648"},
                             {"s": "-2147483649"}, {"s": "   +0 123"}, {"s": "words and 987"}, {"s": "00000-42a1234"},
                             {"s": "-91283472332"}, {"s": "3.14159"}])
def _(r, size):
    sign = r.choice(["", "", "+", "-", "-"])
    digits = "".join(r.choice(DIGITS) for _ in range(r.randint(0, min(size, 14))))
    tail = r.choice(["", "abc", " 12", ".5", "-3"])
    return {"s": " " * r.randint(0, 3) + sign + digits + tail}


@gen("count-and-say", edges=[{"n": 1}, {"n": 2}, {"n": 30}])
def _(r, size):
    return {"n": cap(size, 28)}


@gen("zigzag-rows", edges=[{"s": "A", "num_rows": 1}, {"s": "AB", "num_rows": 1}, {"s": "ABC", "num_rows": 5},
                           {"s": "ABCD", "num_rows": 2}])
def _(r, size):
    s = word(r, cap(size, 200), UPPER + ",.")
    return {"s": s, "num_rows": r.randint(1, len(s) + 2)}


def _number(r, n):
    return "0" if n == 0 else str(r.randint(1, 9)) + "".join(r.choice(DIGITS) for _ in range(n - 1))


@gen("multiply-number-strings", edges=[{"a": "0", "b": "0"}, {"a": "0", "b": "987"}, {"a": "9", "b": "9"},
                                       {"a": "999", "b": "999"}, {"a": "1", "b": "1"}])
def _(r, size):
    return {"a": _number(r, cap(r.randint(1, size), 60)), "b": _number(r, cap(r.randint(1, size), 60))}


@gen("shortest-palindrome-by-prepending", edges=[{"s": ""}, {"s": "a"}, {"s": "ab"}, {"s": "aba"}, {"s": "abcd"},
                                                 {"s": "aaaaab"}])
def _(r, size):
    return {"s": word(r, size, r.choice(["ab", "abc", "a"]))}
