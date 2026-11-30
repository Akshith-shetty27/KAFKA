"""
Hidden test inputs for every coding problem.

The examples a student sees are only a couple of cases, so a solution that
handles just those (say, one that assumes the array is sorted) would pass
Submit. Each problem therefore registers a generator here that produces
inputs across a range of sizes, plus hand-picked edge cases. Only *inputs*
are written by hand: the expected outputs are computed by running the
problem's reference solution (apps/catalog/judge.py), and the test suite runs
the reference through the browser harness over every case.

Rules for a generator:
- Respect the problem's constraints and promises ("exactly one answer
  exists", "the answer is unique", "all values distinct" …). Where a problem
  accepts any of several answers, generate inputs whose answer is unique.
- Keep inputs small enough that the reference runs in milliseconds and a
  correct solution passes comfortably within the browser time limit.

    @gen("slug", edges=[{...args...}, ...])
    def _(r, size):          # r: seeded random.Random, size: from SIZES
        return {...args...}
"""

import zlib
from random import Random

SIZES = (1, 2, 3, 4, 6, 9, 14, 25, 60, 150)
REGISTRY: dict = {}


def gen(slug, *, edges=(), sizes=SIZES):
    def register(fn):
        if slug in REGISTRY:
            raise ValueError(f"duplicate hidden-test generator for {slug}")
        REGISTRY[slug] = (fn, list(edges), tuple(sizes))
        return fn

    return register


def hidden_inputs(slug: str) -> list[dict]:
    """Edge cases first, then one generated input per size. Deterministic per slug."""
    if slug not in REGISTRY:
        return []
    fn, edges, sizes = REGISTRY[slug]
    rng = Random(zlib.crc32(slug.encode()))
    return [dict(e) for e in edges] + [fn(rng, size) for size in sizes]


# Register every topic's generators.
from . import (  # noqa: E402,F401
    arrays, binary_search, dp, greedy, hashing, linked_lists, prefix_sum, recursion, sliding_window, sorting,
    stacks, strings, trees, two_pointers,
)
