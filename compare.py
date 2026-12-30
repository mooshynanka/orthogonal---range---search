import gc
import random
from time import perf_counter

from kdtree import KDTree
from quadtree import QuadTree


def stats(node, depth=0):
    """Returns (number of nodes, depth) for both kinds of tree."""
    children = node.children if hasattr(node, "children") else [c for c in (node.left, node.right) if c]
    nodes, deepest = 1, depth
    for child in children:
        n, d = stats(child, depth + 1)
        nodes, deepest = nodes + n, max(deepest, d)
    return nodes, deepest
def uniform(n):
    return [(random.uniform(0, 1000), random.uniform(0, 1000)) for _ in range(n)]


def clusters(n):
    centres = uniform(5)
    return [(random.gauss(x, 2), random.gauss(y, 2)) for x, y in random.choices(centres, k=n)]


def diagonal(n):
    return [(t, t) for t in (random.uniform(0, 1000) for _ in range(n))]


def outlier(n):
    """Almost all points in a tiny square and one far away."""
    return [(random.random(), random.random()) for _ in range(n - 1)] + [(1e6, 1e6)]
def best_time(action, repeats=3):
    """Shortest of a few runs, with the garbage collector off. Returns (seconds, result)."""
    best, result = float("inf"), None
    for _ in range(repeats):
        result = None          # free the previous result outside the measured time
        gc.collect()
        gc.disable()
        start = perf_counter()
        result = action()
        best = min(best, perf_counter() - start)
        gc.enable()
    return best, result


def queries(points, count=100):
    """Rectangles spanned by random pairs of points from the set."""
    result = []
    for _ in range(count):
        (ax, ay), (bx, by) = random.sample(points, 2)
        result.append((min(ax, bx), max(ax, bx), min(ay, by), max(ay, by)))
    return result
if __name__ == "__main__":
    random.seed(1)
    print(f"{'data':<10}{'n':>7}{'tree':>6}{'build ms':>10}{'query ms':>10}{'nodes':>8}{'depth':>7}")
    for data in (uniform, clusters, diagonal, outlier):
        for n in (1_000, 10_000, 100_000):
            points = data(n)
            rects = queries(points)
            answers = []
            for name, cls in (("kd", KDTree), ("quad", QuadTree)):
                tree = found = None
                build, tree = best_time(lambda: cls(points))
                query, found = best_time(lambda: [tree.query(*rect) for rect in rects])
                query /= len(rects)

                answers.append([sorted(f) for f in found])
                nodes, depth = stats(tree.root)
                print(f"{data.__name__:<10}{n:>7}{name:>6}{build * 1000:>10.1f}{query * 1000:>10.3f}{nodes:>8}{depth:>7}")
            assert answers[0] == answers[1], "kd-tree and quadtree disagree"