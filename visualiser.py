"""Step-by-step visualisation of space-partitioning trees (kd-tree, quadtree).

The tree does not know anything about drawing. It only records steps, and a step
is a pair ``(action, node)``:

    while building    "split"     the node was divided by a line
                      "leaf"      the node became a leaf
    while querying    "cut"       disjoint with the query, subtree rejected
                      "included"  fully inside the query, all points reported
                      "descend"   intersects the query, going to the children

Usage:

    vis = Visualiser(tree)
    vis.build(build_steps).show()
    vis.query(query_steps, x1, x2, y1, y2).save("query.gif")

What is read from the objects:

    tree.points, tree.root
    node.lower_left, node.upper_right    corners of the area
    node.orient, node.val                "x" / "y" and the position of the line
                                         ("xy" and a pair for a quadtree)
    node.left, node.right                or node.children (a list)
    node.start, node.end                 or node.points (a list, needed in leaves only)

A leaf may hold several points. When only some of them are in the query, record
"included": the points outside the query are left out here. Record "cut" when
none of them is in the query.

Keys in the window: left / right = one step, space = play / pause.
"""

import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from matplotlib.widgets import Button, Slider


INK, MUTED, FAINT, PAPER = "#1c1c1a", "#77766f", "#c9c8c1", "#fcfcfb"
CURRENT, CURRENT_FILL = "#2a78d6", "#cfe2f8"

# action -> (fill, edge, hatch)
STYLE = {
    "cut": ("#e6e5e0", "#a3a29b", "////"),
    "included": ("#a9dfc6", "#12805a", None),
    "descend": ("#fdeec4", "#c08a12", None),
}
FOUND = "#0b6b49"

BUILD_ACTIONS = ("split", "leaf")
QUERY_ACTIONS = ("cut", "included", "descend")

MAX_TREE_LEAVES = 64    # above this the tree panel is unreadable, so it is hidden
MAX_LABEL_LEAVES = 16   # above this the tree nodes have no text

TEXT = {
    "pl": {
        "step": "Krok {i} z {n}", "end": "Koniec", "tree": "Drzewo",
        "split": "dzielimy {k} pkt prostą {line}", "leaf": "liść {point}",
        "empty": "pusty liść", "pts": "pkt",
        "cut": "rozłączny z zapytaniem, odcinamy",
        "included": "cały w zapytaniu, dodajemy {k} pkt",
        "descend": "przecina zapytanie, schodzimy głębiej",
        "leaf_cut": "poza zapytaniem, odcinamy",
        "leaf_included": "w zapytaniu, dodajemy do wyniku",
        "build_stats": "proste: {lines}   liście: {leaves}",
        "query_stats": "rozważone węzły: {seen}   odcięte: {cut}   punkty w wyniku: {found}",
        "l_current": "aktualny", "l_descend": "rozważony", "l_cut": "odcięty",
        "l_included": "dodany do wyniku", "l_query": "zapytanie",
        "play": "Start", "pause": "Pauza", "slider": "krok",
    },
    "en": {
        "step": "Step {i} of {n}", "end": "Done", "tree": "Tree",
        "split": "splitting {k} pts with {line}", "leaf": "leaf {point}",
        "empty": "empty leaf", "pts": "pts",
        "cut": "disjoint with the query, cut off",
        "included": "fully inside the query, adding {k} pts",
        "descend": "intersects the query, going deeper",
        "leaf_cut": "outside the query, cut off",
        "leaf_included": "inside the query, added to the result",
        "build_stats": "lines: {lines}   leaves: {leaves}",
        "query_stats": "visited nodes: {seen}   cut off: {cut}   points found: {found}",
        "l_current": "current", "l_descend": "visited", "l_cut": "cut off",
        "l_included": "added to the result", "l_query": "query",
        "play": "Play", "pause": "Pause", "slider": "step",
    },
}


def _num(value):
    return f"{value:.3g}"


def _children(node):
    if hasattr(node, "children"):
        return [child for child in node.children or [] if child is not None]
    return [child for child in (node.left, node.right) if child is not None]


class Visualiser:
    """Prepares animations for one tree."""

    def __init__(self, tree, lang="pl"):
        if tree.root is None:
            raise ValueError("cannot visualise an empty tree")
        self.tree = tree
        self.text = TEXT[lang]
        self.cells = {}      # id(node) -> (x_min, y_min, x_max, y_max)
        self.layout = {}     # id(node) -> (x, depth) in the tree panel
        self.nodes = []
        self.leaves = 0
        root = tree.root
        self._walk(root, (*root.lower_left, *root.upper_right), 0)
        self._set_margins()

    def build(self, steps):
        """Animation of the construction."""
        self._check(steps, BUILD_ACTIONS)
        return Animation(self, steps, self._draw_build)

    def query(self, steps, x1, x2, y1, y2):
        """Animation of a query for x1 <= x <= x2, y1 <= y <= y2."""
        self._check(steps, QUERY_ACTIONS)
        rect = (x1, y1, x2, y2)

        def draw(axes, steps, i):
            self._draw_query(axes, steps, i, rect)

        return Animation(self, steps, draw)

    # ---------------------------------------------------------- preparation

    def _check(self, steps, allowed):
        if not steps:
            raise ValueError("the list of steps is empty")
        for number, step in enumerate(steps):
            if len(step) != 2 or step[0] not in allowed:
                raise ValueError(f"step {number}: expected (action, node) with "
                                 f"action in {allowed}, got {step!r}")
            if id(step[1]) not in self.cells:
                raise ValueError(f"step {number}: this node is not in the tree")

    def _walk(self, node, cell, depth):
        """Finds the full cell and the position in the tree panel of each node.

        A kd-tree leaf may store just its point as the area, so its cell is
        worked out from the parent: the parent's cell cut by the parent's line.
        """
        self.nodes.append(node)
        self.cells[id(node)] = cell
        children = _children(node)
        if not children:
            self.layout[id(node)] = (self.leaves, depth)
            self.leaves += 1
            return
        for number, child in enumerate(children):
            x_min, y_min, x_max, y_max = cell
            if node.orient == "x":
                child_cell = ((x_min, y_min, node.val, y_max),
                              (node.val, y_min, x_max, y_max))[number]
            elif node.orient == "y":
                child_cell = ((x_min, y_min, x_max, node.val),
                              (x_min, node.val, x_max, y_max))[number]
            else:
                child_cell = (*child.lower_left, *child.upper_right)
            self._walk(child, child_cell, depth + 1)
        xs = [self.layout[id(child)][0] for child in children]
        self.layout[id(node)] = (sum(xs) / len(xs), depth)

    def _set_margins(self):
        x_min, y_min, x_max, y_max = self.cells[id(self.tree.root)]
        width, height = x_max - x_min, y_max - y_min
        size = max(width, height) or 1.0
        # points on one line give an area with no width: draw it a bit thicker
        self.min_w = 0.012 * (width or size)
        self.min_h = 0.012 * (height or size)
        pad_x, pad_y = 0.06 * (width or size), 0.06 * (height or size)
        self.x_lim = (x_min - pad_x, x_max + pad_x)
        self.y_lim = (y_min - pad_y, y_max + pad_y)
        self.equal = min(width, height) > 0.3 * size

    def _points(self, node):
        if hasattr(node, "start"):
            return self.tree.points[node.start:node.end]
        children = _children(node)
        if children:
            return [point for child in children for point in self._points(child)]
        return list(node.points or [])

    def _name(self, node):
        if _children(node):
            if node.orient == "xy":
                return f"x = {_num(node.val[0])}, y = {_num(node.val[1])}"
            return f"{node.orient} = {_num(node.val)}"
        points = self._points(node)
        if not points:
            return self.text["empty"]
        if len(points) > 1:
            return self.text["leaf"].format(point=f"({len(points)} {self.text['pts']})")
        x, y = points[0][0], points[0][1]
        return self.text["leaf"].format(point=f"({_num(x)}, {_num(y)})")

    # -------------------------------------------------------------- drawing

    def _draw_build(self, axes, steps, i):
        text = self.text
        done, current = steps[:i + 1], None
        plane = self._plane(axes)
        if i < len(steps):
            action, current = steps[i]
            self._cell(plane, current, CURRENT_FILL, CURRENT, zorder=1)
        for action, node in done:
            if action == "split":
                self._lines(plane, node, *((CURRENT, 2.6) if node is current else (INK, 1.1)))
        self._scatter(plane, self.tree.points, MUTED if current else INK, 22)
        if current:
            self._scatter(plane, self._points(current), CURRENT, 46)

        fills = {id(node): ("#ffffff", INK, None) for _, node in done}
        self._tree(axes, fills, current)

        lines = sum(action == "split" for action, _ in done)
        stats = text["build_stats"].format(lines=lines, leaves=len(done) - lines)
        if current is None:
            message = text["end"]
        elif steps[i][0] == "split":
            message = text["split"].format(k=len(self._points(current)), line=self._name(current))
        else:
            message = self._name(current)
        self._header(axes, i, len(steps), message, stats)
        self._legend(axes, [self._swatch("l_current", CURRENT_FILL, CURRENT)])

    def _draw_query(self, axes, steps, i, rect):
        text = self.text
        done, current = steps[:i + 1], None
        plane = self._plane(axes)
        for action, node in done:
            # a leaf is judged by its point, so its cell may stick out of the query
            clip = rect if action == "included" and not _children(node) else None
            self._cell(plane, node, *STYLE[action], zorder=1, clip=clip)
        for node in self.nodes:
            if _children(node):
                self._lines(plane, node, FAINT, 0.9)
        if i < len(steps):
            current = steps[i][1]
            self._cell(plane, current, CURRENT_FILL, CURRENT, zorder=3, width=2.6)

        found = [p for action, node in done if action == "included" for p in self._points(node)
                 if rect[0] <= p[0] <= rect[2] and rect[1] <= p[1] <= rect[3]]
        self._scatter(plane, self.tree.points, INK, 20)
        self._scatter(plane, found, FOUND, 62)
        plane.add_patch(Rectangle(rect[:2], rect[2] - rect[0], rect[3] - rect[1], fill=False,
                                  edgecolor=INK, linewidth=2, linestyle=(0, (5, 3)), zorder=6))

        self._tree(axes, {id(node): STYLE[action] for action, node in done}, current)

        cut = sum(action == "cut" for action, _ in done)
        stats = text["query_stats"].format(seen=len(done), cut=cut, found=len(found))
        if current is None:
            message = text["end"]
        else:
            action = steps[i][0]
            key = action if _children(current) or action == "descend" else f"leaf_{action}"
            what = text[key].format(k=len(self._points(current)))
            message = f"{self._name(current)}: {what}"
        self._header(axes, i, len(steps), message, stats)
        self._legend(axes, [
            self._swatch("l_current", CURRENT_FILL, CURRENT),
            self._swatch("l_descend", *STYLE["descend"]),
            self._swatch("l_cut", *STYLE["cut"]),
            self._swatch("l_included", *STYLE["included"]),
            Line2D([], [], color=INK, linewidth=2, linestyle=(0, (5, 3)), label=text["l_query"]),
        ])

    def _plane(self, axes):
        plane = axes["plane"]
        plane.clear()
        plane.set_facecolor(PAPER)
        plane.set_xlim(self.x_lim)
        plane.set_ylim(self.y_lim)
        plane.set_aspect("equal" if self.equal else "auto")
        plane.tick_params(colors=MUTED, labelsize=9, length=0)
        for spine in plane.spines.values():
            spine.set_visible(False)
        self._cell(plane, self.tree.root, "none", INK, zorder=2, width=1.6)
        return plane

    def _cell(self, plane, node, fill, edge, hatch=None, zorder=1, width=0.8, clip=None):
        x_min, y_min, x_max, y_max = self.cells[id(node)]
        if clip:
            x_min, y_min = max(x_min, clip[0]), max(y_min, clip[1])
            x_max, y_max = min(x_max, clip[2]), min(y_max, clip[3])
        w, h = max(x_max - x_min, self.min_w), max(y_max - y_min, self.min_h)
        corner = ((x_min + x_max - w) / 2, (y_min + y_max - h) / 2)
        plane.add_patch(Rectangle(corner, w, h, facecolor=fill, edgecolor=edge,
                                  hatch=hatch, linewidth=width, zorder=zorder))

    def _lines(self, plane, node, color, width):
        x_min, y_min, x_max, y_max = self.cells[id(node)]
        style = dict(color=color, linewidth=width, zorder=4, solid_capstyle="butt")
        x, y = node.val if node.orient == "xy" else (node.val, node.val)
        if "x" in node.orient:
            middle, half = (y_min + y_max) / 2, max(y_max - y_min, self.min_h) / 2
            plane.plot([x, x], [middle - half, middle + half], **style)
        if "y" in node.orient:
            middle, half = (x_min + x_max) / 2, max(x_max - x_min, self.min_w) / 2
            plane.plot([middle - half, middle + half], [y, y], **style)

    @staticmethod
    def _scatter(plane, points, color, size):
        if points:
            plane.scatter([p[0] for p in points], [p[1] for p in points], s=size,
                          color=color, edgecolor=PAPER, linewidth=0.8, zorder=5)

    def _tree(self, axes, fills, current):
        ax = axes.get("tree")
        if ax is None:
            return
        ax.clear()
        ax.set_axis_off()
        ax.set_title(self.text["tree"], fontsize=11, color=MUTED, loc="left")
        depth = max(d for _, d in self.layout.values())
        ax.set_xlim(-0.8, self.leaves - 0.2)
        ax.set_ylim(-depth - 0.5, 0.5)
        labels = self.leaves <= MAX_LABEL_LEAVES
        for node in self.nodes:
            x, d = self.layout[id(node)]
            shown = id(node) in fills
            for child in _children(node):
                cx, cd = self.layout[id(child)]
                ax.plot([x, cx], [-d, -cd], color=MUTED if id(child) in fills else FAINT,
                        linewidth=1, zorder=1)
            fill, edge, hatch = fills.get(id(node), (PAPER, FAINT, None))
            width = 1.2
            if node is current:
                fill, edge, hatch, width = CURRENT_FILL, CURRENT, None, 2.4
            if labels:
                leaf = not _children(node)
                points = self._points(node) if leaf else []
                if not leaf:
                    name = self._name(node).replace(", ", "\n")
                elif len(points) > 1:
                    name = f"{len(points)}\n{self.text['pts']}"
                elif points:
                    name = f"{_num(points[0][0])}\n{_num(points[0][1])}"
                else:
                    name = " "
                ax.text(x, -d, name, ha="center", va="center", zorder=3, fontsize=8.5,
                        color=INK if shown else MUTED, linespacing=1.1,
                        bbox=dict(boxstyle="round,pad=0.35", facecolor=fill,
                                  edgecolor=edge, hatch=None, linewidth=width))
            else:
                ax.scatter([x], [-d], s=60, facecolor=fill, edgecolor=edge,
                           linewidth=width, zorder=3)

    def _header(self, axes, i, count, message, stats):
        step = self.text["step"].format(i=min(i + 1, count), n=count)
        axes["title"].set_text(message)
        axes["stats"].set_text(f"{step}   {stats}")

    def _swatch(self, key, fill, edge, hatch=None):
        return Patch(facecolor=fill, edgecolor=edge, hatch=hatch, label=self.text[key])

    @staticmethod
    def _legend(axes, handles):
        figure = axes["figure"]
        for legend in list(figure.legends):
            legend.remove()
        figure.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.045, 0.085),
                      ncols=len(handles), frameon=False, fontsize=9.5, labelcolor=INK)


class Animation:
    """A sequence of frames: one for each step and a final one with the result."""

    def __init__(self, visualiser, steps, draw):
        self.visualiser = visualiser
        self.steps = list(steps)
        self.draw = draw
        self.frames = len(self.steps) + 1

    def show(self, interval=700):
        """Opens a window with a slider and buttons (interval in ms)."""
        figure, axes = self._figure()
        text = self.visualiser.text
        slider = Slider(figure.add_axes((0.36, 0.03, 0.55, 0.03)), text["slider"], 1, self.frames,
                        valinit=1, valstep=1, color=CURRENT)
        buttons = [Button(figure.add_axes((x, 0.02, w, 0.05)), label)
                   for x, w, label in ((0.05, 0.05, "<"), (0.105, 0.09, text["play"]), (0.2, 0.05, ">"))]
        timer = figure.canvas.new_timer(interval=interval)
        state = {"playing": False}

        def refresh(_=None):
            self.draw(axes, self.steps, int(slider.val) - 1)
            figure.canvas.draw_idle()

        def play(on):
            state["playing"] = on
            buttons[1].label.set_text(text["pause"] if on else text["play"])
            (timer.start if on else timer.stop)()
            figure.canvas.draw_idle()

        def move(change):
            play(False)
            slider.set_val(min(max(slider.val + change, 1), self.frames))

        def tick():
            if slider.val < self.frames:
                slider.set_val(slider.val + 1)
            else:
                play(False)

        def toggle(_=None):
            if not state["playing"] and slider.val == self.frames:
                slider.set_val(1)
            play(not state["playing"])

        def key(event):
            if event.key in ("left", "right"):
                move(1 if event.key == "right" else -1)
            elif event.key == " ":
                toggle()

        # the arrow keys would also trigger "back" / "forward" of the toolbar
        manager = getattr(figure.canvas, "manager", None)
        if manager is not None and getattr(manager, "key_press_handler_id", None) is not None:
            figure.canvas.mpl_disconnect(manager.key_press_handler_id)

        slider.on_changed(refresh)
        buttons[0].on_clicked(lambda _: move(-1))
        buttons[1].on_clicked(toggle)
        buttons[2].on_clicked(lambda _: move(1))
        figure.canvas.mpl_connect("key_press_event", key)
        timer.add_callback(tick)
        figure._controls = (slider, buttons, timer)   # keep them alive
        refresh()
        plt.show()

    def save(self, path, fps=1.5):
        """Saves the whole animation, for example as query.gif."""
        figure, axes = self._figure()
        movie = self._movie(figure, axes, fps, hold=2)
        movie.save(path, writer=PillowWriter(fps=fps) if str(path).endswith(".gif") else None, dpi=90)
        plt.close(figure)

    def save_frame(self, path, step=None):
        """Saves one picture: step 1, 2, ... or the final state by default."""
        figure, axes = self._figure()
        self.draw(axes, self.steps, self.frames - 1 if step is None else step - 1)
        figure.savefig(path, dpi=160)
        plt.close(figure)

    def _repr_html_(self):
        """A player for Jupyter: put the animation in the last line of a cell."""
        figure, axes = self._figure()
        html = self._movie(figure, axes, fps=1.5, hold=0).to_jshtml(default_mode="once")
        plt.close(figure)
        return html

    def _movie(self, figure, axes, fps, hold):
        order = list(range(self.frames)) + [self.frames - 1] * int(hold * fps)
        return FuncAnimation(figure, lambda i: self.draw(axes, self.steps, i), frames=order,
                             init_func=lambda: None, interval=1000 / fps)

    def _figure(self):
        with_tree = self.visualiser.leaves <= MAX_TREE_LEAVES
        figure = plt.figure(figsize=(12.5, 6.8) if with_tree else (7.6, 8), facecolor=PAPER)
        bottom, height = 0.18, 0.69
        axes = {"figure": figure}
        if with_tree:
            axes["plane"] = figure.add_axes((0.05, bottom, 0.4, height))
            axes["tree"] = figure.add_axes((0.48, bottom, 0.5, height))
        else:
            axes["plane"] = figure.add_axes((0.08, bottom, 0.86, height))
        axes["title"] = figure.text(0.05, 0.945, "", fontsize=14, color=INK, weight="bold")
        axes["stats"] = figure.text(0.05, 0.905, "", fontsize=10.5, color=MUTED)
        return figure, axes
if __name__ == "__main__":
    from kdtree import KDTree
    build_steps = []
    query_steps = []
    points = [(-1, 4), (7, 5), (4, 3), (-2, 0), (5, 2), (7, -1), (6, 7), (3, 5), (-1, 3)]

    kdtree = KDTree(points, build_steps)
    c = kdtree.root
    def travel(c):
        if c is None:
            return
        print(c.val, c.orient, c.start, c.end)
        travel(c.left)
        travel(c.right)
    travel(c)
    print(kdtree.query(2, 5, 1, 6, query_steps))

    vis = Visualiser(kdtree, lang="en")   # lang="en" daje angielskie napisy


    vis.build(build_steps).show()
    vis.query(query_steps, 2, 5, 1, 6).show()