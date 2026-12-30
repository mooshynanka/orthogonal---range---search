class QuadNode:
    def __init__(self, lower_left: tuple, upper_right: tuple,
                 start: int, end: int):
        #area
        self.lower_left: tuple = lower_left
        self.upper_right: tuple = upper_right
        #point indices
        self.start: int = start
        self.end: int = end
        #split xy and (x_mid, y_mid) into inner nodes
        self.orient: str = "leaf"
        self.val: tuple | None = None
        #children: SW, SE, NW, NE
        self.children: list = []
class QuadTree:
    def __init__(self, points: list,
                 build_steps: list | None = None,
                 max_capacity: int = 1):
        self.points = [tuple(p) for p in points]
        self.max_capacity = max_capacity
        self.build_steps = build_steps
        self.root = None
        if self.points:
            lower_left, upper_right = self._bounding_box()
            self.root = self._build(lower_left, upper_right, 0, len(self.points))
    def _bounding_box(self):
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        return (min(xs), min(ys)), (max(xs), max(ys))
    def _partition(self, o: int, line: float, l: int, r: int):
        """Moves points with p[o] <= line to the front of [l, r). returns border"""
        border = l
        for i in range(l, r):
            if self.points[i][o] <=line:
                self.points[border], self.points[i] = self.points[i], self.points[border]
                border += 1 
        return border
    def _is_leaf(self, l: int, r: int):
        return len(set(self.points[l:r])) <= self.max_capacity
    def _build(self, lower_left: tuple, upper_right: tuple, l: int, r: int):
        node = QuadNode(lower_left, upper_right, l, r)
        if self._is_leaf(l, r):
            if self.build_steps is not None:
                self.build_steps.append(("leaf", node))
            return node
        #center of node (rectangle)
        (x1, y1), (x2, y2) = lower_left, upper_right
        x_mid, y_mid = (x1 + x2) / 2, (y1 + y2) / 2
        node.orient, node.val = "xy", (x_mid, y_mid)
        if self.build_steps is not None:
            self.build_steps.append(("split", node))
        #first vertically
        m = self._partition(1, y_mid, l, r)
        bottom = self._partition(0, x_mid, l, m)
        top = self._partition(0, x_mid, m, r)

        node.children = [
            self._build((x1, y1), (x_mid, y_mid), l, bottom),
            self._build((x_mid, y1), (x2, y_mid), bottom, m),
            self._build((x1, y_mid), (x_mid, y2), m, top),
            self._build((x_mid, y_mid), (x2, y2), top, r),
        ]
        return node
    def query(self, x1: float, x2: float, y1: float, y2: float, 
              query_steps: list | None = None):
        if x1 > x2 or y1 > y2:
            raise ValueError("incorrect arguments. must be: x1 <= x2 and y1 <= y2")
        inside = []
        def record(action: str, node: QuadNode):
            if query_steps is not None:
                query_steps.append((action, node))
        def traverse(node: QuadNode):
            (left, bottom), (right, top) = node.lower_left, node.upper_right
            if node.start == node.end or left > x2 or right < x1 or bottom > y2 or top<y1:
                record("cut", node)
            #included
            elif x1 <= left and right <= x2 and y1 <= bottom and top <= y2:
                record("included", node)
                inside.extend(
                    self.points[node.start:node.end])
            elif not node.children:
                found = [p for p in self.points[node.start:node.end]
                if x1 <= p[0] <= x2 and y1 <= p[1] <= y2]
                record("included" if found else "cut", node)
                inside.extend(found)
            #intersection in inner node
            else:
                record("descend", node)
                for child in node.children:
                    traverse(child)
        if self.root is not None:
            traverse(self.root)
        return inside
    def count(self, x1: float, x2: float, y1: float, y2: float):
        """number of points in query without creating a list"""
        if x1>x2 or y1 > y2:
            raise ValueError("incorrect arguments. must be: x1 <= x2 and y1 <= y2")
        def traverse(node: QuadNode):
            (left, bottom), (right, top) = node.lower_left, node.upper_right
            if node.start == node.end or left > x2 or right<x1 or top < y1 or bottom > y2:
                return 0
            if x1 <= left and right <= x2 and y1 <= bottom and top <= y2:
                return node.end - node.start
            if not node.children:
                return sum(x1 <= x <= x2 and y1 <= y <= y2 for x, y 
                           in self.points[node.start:node.end])
            return sum(traverse(child) for child in node.children)
        return traverse(self.root) if self.root is not None else 0
if __name__ == "__main__":
    points = [(-1, 4), (7, 5), (4, 3), (-2, 0), (5, 2), (7, -1), (6, 7), (3, 5), (-1, 3)]
    tree = QuadTree(points)
    print(tree.root.val)
    for name, child in zip(("SW", "SE", "NW", "NE"), tree.root.children):
        print(name, child.start, child.end, tree.points[child.start:child.end])
    print(tree.query(2, 5, 1, 6))