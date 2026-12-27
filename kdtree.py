from random import randint

class Node:
    def __init__(self, val: float, orient: str, lower_left: tuple, upper_right: tuple, start: int, end: int):
        self.val: float = val
        self.orient: str = orient
        # area 
        self.lower_left: tuple = lower_left
        self.upper_right: tuple = upper_right
        # indices of points [start, end)
        self.start: int = start
        self.end: int = end
        # children
        self.left: object = None
        self.right: object = None

class KDTree:
    def __init__(self, points: list, build_steps: list | None = None):
        self.points = list(points)
        self.lower_left, self.upper_right = self._bounding_box()
        self.build_steps = build_steps
        self.root = self._build(self.lower_left, self.upper_right, 0, len(points))

    def query(self, x1: float, x2: float, y1: float, y2: float, query_steps: list | None = None):
        if x1 > x2 or y1 > y2:
            raise ValueError("Please provide correct arguments: x1 x2 y1 y2 where x1 <= x2 and y1 <= y2")
        
        inside = []
        def traverse(node: Node):
            if node is None:
                return

            # disjoint
            if node.lower_left[0] > x2 or node.lower_left[1] > y2 or node.upper_right[0] < x1 or node.upper_right[1] < y1:
                if query_steps is not None:
                    query_steps.append(("cut", node))

                return
            # included
            elif node.lower_left[0] >= x1 and node.upper_right[0] <= x2 and node.lower_left[1] >= y1 and node.upper_right[1] <= y2:
                if query_steps is not None:
                    query_steps.append(("included", node))

                inside.extend(self.points[node.start:node.end])
            # intersecting
            else:
                if query_steps is not None:
                    query_steps.append(("descend", node))

                traverse(node.left)
                traverse(node.right)

        traverse(self.root)

        return inside


    def _build(self, lower_left: tuple, upper_right: tuple, l: int, r: int, orient: str = "x"):
        if r <= l:
            return None
        
        o = 0 if orient == "x" else 1
        next_orient = "x" if orient == "y" else "y"

        if r == l + 1:
            node = Node(self.points[l], "point", self.points[l], self.points[l], l, r)
            if self.build_steps is not None:
                self.build_steps.append(("leaf", node))

            return node

        median = (l + r) // 2
        self._quickselect(median, o, l, r)

        line = self.points[median][o]
        new_node = Node(line, orient, lower_left, upper_right, l, r)
        if self.build_steps is not None:
            self.build_steps.append(("split", new_node))

        new_upper_right = (line, upper_right[1]) if orient == "x" else (upper_right[0], line)
        new_lower_left = (line, lower_left[1]) if orient == "x" else (lower_left[0], line)

        new_node.left = self._build(lower_left, new_upper_right, l, median, next_orient)
        new_node.right = self._build(new_lower_left, upper_right, median, r, next_orient)

        return new_node
    

    def _quickselect(self, median: int, o: int, l: int, r: int):
        less = eql = l

        idx = randint(l, r - 1)
        pivot = self.points[idx][o]

        self.points[idx], self.points[r - 1] = self.points[r - 1], self.points[idx]

        for i in range(l, r):
            if self.points[i][o] < pivot:
                self.points[eql], self.points[i] = self.points[i], self.points[eql]
                self.points[less], self.points[eql] = self.points[eql], self.points[less]
                less += 1
                eql += 1
            elif self.points[i][o] == pivot:
                self.points[eql], self.points[i] = self.points[i], self.points[eql]
                eql += 1

        if self.points[median][o] == pivot:
            return median
        elif self.points[median][o] < pivot:
            return self._quickselect(median, o, l, less)
        else:
            return self._quickselect(median, o, eql, r)

            
    def _bounding_box(self):
        lower_left = (float("inf"), float("inf"))
        upper_right = (float("-inf"), float("-inf"))

        for x, y in self.points:
            if x < lower_left[0]:
                lower_left = (x, lower_left[1])
            if y < lower_left[1]:
                lower_left = (lower_left[0], y)
            if x > upper_right[0]:
                upper_right = (x, upper_right[1])
            if y > upper_right[1]:
                upper_right = (upper_right[0], y)

        return lower_left, upper_right


if __name__ == "__main__":
    points = [(-1, 4), (7, 5), (4, 3), (-2, 0), (5, 2), (7, -1), (6, 7), (3, 5), (-1, 3)]

    kdtree = KDTree(points)
    c = kdtree.root
    def travel(c):
        if c is None:
            return
        print(c.val, c.orient, c.start, c.end)
        travel(c.left)
        travel(c.right)
    travel(c)
    print(kdtree.query(2, 5, 1, 6))



