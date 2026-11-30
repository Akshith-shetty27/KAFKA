import copy

from . import gen
from ._util import LOWER, bst_level_order, cap, distinct, ints, random_tree, serialise


def _shape(r, n, values):
    """Random binary tree (dict nodes) with n nodes labelled by `values`."""
    if n == 0:
        return None
    nodes = [{"v": values[0], "l": None, "r": None}]
    for v in values[1:n]:
        node = {"v": v, "l": None, "r": None}
        while True:
            parent, side = r.choice(nodes), r.choice("lr")
            if parent[side] is None:
                parent[side] = node
                break
        nodes.append(node)
    return nodes[0]


def _mirror(node):
    if node is None:
        return None
    return {"v": node["v"], "l": _mirror(node["r"]), "r": _mirror(node["l"])}


@gen("level-order-traversal", edges=[{"root": []}, {"root": [1]}, {"root": [1, None, 2, None, 3]}])
def _(r, size):
    return {"root": random_tree(r, size, -100, 100)}


@gen("count-islands", edges=[{"grid": [["0"]]}, {"grid": [["1"]]}, {"grid": [["1", "0", "1"], ["0", "1", "0"], ["1", "0", "1"]]},
                             {"grid": [["1", "1"], ["1", "1"]]}])
def _(r, size):
    m, n = cap(r.randint(1, size), 25), cap(r.randint(1, size), 25)
    p = r.choice([0.3, 0.5, 0.7])
    return {"grid": [["1" if r.random() < p else "0" for _ in range(n)] for _ in range(m)]}


@gen("maximum-tree-depth", edges=[{"root": []}, {"root": [0]}, {"root": [1, 2, None, 3, None, 4]}])
def _(r, size):
    return {"root": random_tree(r, size)}


@gen("course-order-possible", edges=[{"n": 1, "prerequisites": []}, {"n": 2, "prerequisites": [[1, 0], [0, 1]]},
                                     {"n": 3, "prerequisites": [[0, 0]]}, {"n": 3, "prerequisites": [[1, 0], [2, 1]]}])
def _(r, size):
    n = cap(size, 40)
    order = list(range(n))
    r.shuffle(order)
    pairs = set()
    for _ in range(cap(size * 2, 80, 0)):
        a, b = r.sample(range(n), 2) if n > 1 else (0, 0)
        if a == b:
            continue
        # mostly respect a hidden order (acyclic); sometimes add a back edge
        if order.index(a) < order.index(b) and r.random() < 0.9:
            a, b = b, a
        pairs.add((a, b))
    return {"n": n, "prerequisites": [list(p) for p in sorted(pairs)]}


@gen("mirror-a-tree", edges=[{"root": []}, {"root": [1]}, {"root": [1, 2]}])
def _(r, size):
    return {"root": random_tree(r, cap(size, 100))}


@gen("identical-trees", edges=[{"p": [], "q": []}, {"p": [1], "q": []}, {"p": [1, 2], "q": [1, None, 2]}, {"p": [1, 2, 1], "q": [1, 1, 2]}])
def _(r, size):
    n = cap(size, 100, 0)
    root = _shape(r, n, ints(r, n, 0, 5))
    other = copy.deepcopy(root)
    if other and r.random() < 0.5:
        node = other
        while r.random() < 0.6 and (node["l"] or node["r"]):
            node = node["l"] or node["r"]
        if r.random() < 0.5:
            node["v"] += 1
        else:
            node["l"], node["r"] = node["r"], node["l"]
    return {"p": serialise(root) if root else [], "q": serialise(other) if other else []}


@gen("symmetric-tree", edges=[{"root": [1]}, {"root": [1, 2, 2, None, 3, None, 3]}, {"root": [1, 2, 3]}, {"root": [1, 2, 2, 2, None, 2]}])
def _(r, size):
    half = _shape(r, cap(size // 2, 60, 0), ints(r, 60, 0, 4))
    root = {"v": 1, "l": half, "r": _mirror(half)}
    if r.random() < 0.4 and half:
        root["r"]["v"] += 1  # break the symmetry
    return {"root": serialise(root)}


@gen("root-to-leaf-sum", edges=[{"root": [], "target": 0}, {"root": [1], "target": 1}, {"root": [1, 2], "target": 1},
                                {"root": [-2, None, -3], "target": -5}])
def _(r, size):
    tree = random_tree(r, size, -10, 10)
    return {"root": tree, "target": r.randint(-15, 15)}


@gen("valid-search-tree", edges=[{"root": [1]}, {"root": [1, 1]}, {"root": [5, 1, 4, None, None, 3, 6]},
                                 {"root": [5, 4, 6, None, None, 3, 7]}, {"root": [2147483647]}, {"root": [-2147483648, None, 2147483647]}])
def _(r, size):
    values = distinct(r, size, -1000, 1000)
    tree = bst_level_order(r, values)
    if r.random() < 0.5 and len(tree) > 1:  # break it: change one value
        i = r.choice([k for k, v in enumerate(tree) if v is not None])
        tree[i] = r.randint(-1000, 1000)
    return {"root": tree}


@gen("lowest-common-ancestor-bst", edges=[{"root": [2, 1], "p": 2, "q": 1}, {"root": [2, None, 3], "p": 3, "q": 2}])
def _(r, size):
    values = distinct(r, max(2, size), -1000, 1000)
    p, q = r.sample(values, 2)
    return {"root": bst_level_order(r, values), "p": p, "q": q}


@gen("right-side-view", edges=[{"root": []}, {"root": [1, 2]}, {"root": [1, 2, 3, 4]}])
def _(r, size):
    return {"root": random_tree(r, cap(size, 100))}


@gen("spreading-rot", edges=[{"grid": [[0]]}, {"grid": [[1]]}, {"grid": [[2]]}, {"grid": [[0, 2]]}, {"grid": [[2, 1, 1], [0, 1, 1], [1, 0, 1]]}])
def _(r, size):
    m, n = cap(r.randint(1, size), 10), cap(r.randint(1, size), 10)
    return {"grid": [[r.choice([0, 1, 1, 1, 2]) for _ in range(n)] for _ in range(m)]}


@gen("count-connected-groups", edges=[{"n": 1, "edges": []}, {"n": 3, "edges": []}, {"n": 2, "edges": [[0, 1], [1, 0]]}])
def _(r, size):
    n = cap(size, 100)
    edges = [r.sample(range(n), 2) for _ in range(r.randint(0, n))] if n > 1 else []
    return {"n": n, "edges": edges}


@gen("word-ladder-length", edges=[{"begin": "a", "end": "c", "words": ["a", "b", "c"]},
                                  {"begin": "hit", "end": "cog", "words": ["hot", "dot", "dog", "lot", "log"]},
                                  {"begin": "hot", "end": "dog", "words": ["hot", "dog"]}])
def _(r, size):
    length = r.randint(2, 4)
    alphabet = LOWER[:3]
    words = sorted({"".join(r.choice(alphabet) for _ in range(length)) for _ in range(cap(size, 60, 2))})
    begin = "".join(r.choice(alphabet) for _ in range(length))
    end = r.choice(words) if r.random() < 0.8 else "".join(r.choice(alphabet) for _ in range(length))
    return {"begin": begin, "end": end, "words": words}


@gen("maximum-path-sum", edges=[{"root": [-3]}, {"root": [-1, -2, -3]}, {"root": [2, -1]}, {"root": [-10, 9, 20, None, None, 15, 7]}])
def _(r, size):
    return {"root": random_tree(r, cap(size, 150), -50, 50)}
