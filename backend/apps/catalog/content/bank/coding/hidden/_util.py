"""Small random-input helpers for hidden-test generators (all take a seeded `random.Random`)."""

import string

LOWER = string.ascii_lowercase
UPPER = string.ascii_uppercase
DIGITS = string.digits


def ints(r, n, lo, hi):
    return [r.randint(lo, hi) for _ in range(n)]


def distinct(r, n, lo, hi):
    return r.sample(range(lo, hi + 1), n)


def word(r, n, alphabet=LOWER[:3]):
    return "".join(r.choice(alphabet) for _ in range(n))


def cap(size, hi, lo=1):
    """Clamp a schedule size into what a problem allows (and what stays fast in the browser)."""
    return max(lo, min(size, hi))


def tree_level_order(r, n, values):
    """A random binary-tree shape with n nodes, labelled from `values`, as a level-order list with None gaps."""
    if n == 0:
        return []
    vals = list(values)
    nodes = [{"v": vals[0], "l": None, "r": None}]
    for v in vals[1:n]:
        node = {"v": v, "l": None, "r": None}
        while True:
            parent = r.choice(nodes)
            side = r.choice("lr")
            if parent[side] is None:
                parent[side] = node
                break
        nodes.append(node)
    return serialise(nodes[0])


def serialise(root):
    out, queue, i = [], [root], 0
    while i < len(queue):
        node = queue[i]
        i += 1
        if node is None:
            out.append(None)
            continue
        out.append(node["v"])
        queue += [node["l"], node["r"]]
    while out and out[-1] is None:
        out.pop()
    return out


def bst_level_order(r, values):
    """Insert `values` in the given order into a BST; level-order list."""
    root = None
    for v in values:
        node = {"v": v, "l": None, "r": None}
        if root is None:
            root = node
            continue
        cur = root
        while True:
            side = "l" if v < cur["v"] else "r"
            if cur[side] is None:
                cur[side] = node
                break
            cur = cur[side]
    return serialise(root) if root else []


def random_tree(r, n, lo=-20, hi=20):
    return tree_level_order(r, n, ints(r, n, lo, hi))
