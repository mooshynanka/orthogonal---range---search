"""Step-by-step demo of one tree. Both trees get the same points and the same query.

    python3 ai_demo.py kd
    python3 ai_demo.py quad
    python3 ai_demo.py quad --gif     saves ai_quad_build.gif and ai_quad_query.gif instead
"""
import sys

from kdtree import KDTree
from quadtree import QuadTree
from visualiser import Visualiser

TREES = {"kd": KDTree, "quad": QuadTree}

# no repeated x or y, so the lines of the kd-tree do not overlap
points = [(10, 38), (35, 33), (19, 31), (16, 15), (12, 5), (25, 24),
          (37, 25), (29, 14), (17, 10), (11, 27), (31, 22), (6, 19)]
rect = (23, 38, 7, 39)   # x1, x2, y1, y2

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in TREES:
        sys.exit("usage: python3 ai_demo.py kd|quad [--gif]")
    name = sys.argv[1]

    build_steps, query_steps = [], []
    tree = TREES[name](points, build_steps)
    print(sorted(tree.query(*rect, query_steps)))

    vis = Visualiser(tree)
    build, query = vis.build(build_steps), vis.query(query_steps, *rect)
    if "--gif" in sys.argv:
        build.save(f"ai_{name}_build.gif")
        query.save(f"ai_{name}_query.gif")
    else:
        build.show()
        query.show()
