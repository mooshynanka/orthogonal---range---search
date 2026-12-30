from quadtree import QuadTree
from visualiser import Visualiser

points = [(-1, 4), (7, 5), (4, 3), (-2, 0), (5, 2), (7, -1), (6, 7), (3, 5), (-1, 3)]
rect = (2, 5, 1, 6)   # x1, x2, y1, y2

build_steps, query_steps = [], []
tree = QuadTree(points, build_steps)      # fills build_steps
print(tree.query(*rect, query_steps))     # fills query_steps

vis = Visualiser(tree)
vis.build(build_steps).show()
vis.query(query_steps, *rect).show()