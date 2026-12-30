"""Charts for the report: kd-tree against quadtree. Saved in the folder wykresy/."""
import random
from pathlib import Path

import matplotlib.pyplot as plt

from compare import best_time, clusters, diagonal, outlier, queries, stats, uniform
from kdtree import KDTree
from quadtree import QuadTree

OUT = Path(__file__).parent / "wykresy"
TREES = (("kd-drzewo", KDTree, "#2a78d6"), ("quadtree", QuadTree, "#eb6834"))
SIZES = (1_000, 4_000, 16_000, 64_000)
INK, MUTED, GRID = "#1c1c1a", "#77766f", "#e6e5e0"


def panels(count, title):
    figure, axes = plt.subplots(1, count, figsize=(5.2 * count, 4.2), layout="constrained", squeeze=False)
    figure.suptitle(title, fontsize=13, color=INK, weight="bold")
    for ax in axes[0]:
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color(MUTED)
        ax.tick_params(colors=MUTED, which="both")
        ax.grid(axis="y", color=GRID)
        ax.set_axisbelow(True)
    return figure, axes[0]


def log_x(ax, values):
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(values, [f"{v:,}".replace(",", " ") for v in values])
    ax.minorticks_off()
    ax.set_xlabel("liczba punktów n", color=INK)


def save(figure, name):
    figure.savefig(OUT / name, dpi=160)
    plt.close(figure)
    print("saved", name)


def small_queries(n, k=50, count=200):
    """Squares with about k points of a uniform set, whatever n is."""
    side = 1000 * (k / n) ** 0.5
    corners = [(random.uniform(0, 1000 - side), random.uniform(0, 1000 - side)) for _ in range(count)]
    return [(x, x + side, y, y + side) for x, y in corners]


def times():
    """Build and query time for uniform points."""
    figure, (left, right) = panels(2, "Punkty jednostajne: czas budowy i zapytania")
    data = [(uniform(n), small_queries(n)) for n in SIZES]
    for name, cls, color in TREES:
        build, query = [], []
        for points, rects in data:
            seconds, tree = best_time(lambda: cls(points), repeats=5)
            build.append(seconds * 1000)
            seconds, _ = best_time(lambda: [tree.query(*rect) for rect in rects], repeats=15)
            query.append(seconds / len(rects) * 1000)
        print(name, "build ms", [round(v, 1) for v in build], "query ms", [round(v, 3) for v in query])
        left.plot(SIZES, build, "o-", color=color, linewidth=2, label=name)
        right.plot(SIZES, query, "o-", color=color, linewidth=2, label=name)
    left.set_title("budowa [ms]", color=INK, fontsize=11)
    right.set_title("zapytanie o ok. 50 punktów [ms]", color=INK, fontsize=11)
    for ax in (left, right):
        log_x(ax, SIZES)
        ax.legend(frameon=False)
    right.set_yscale("linear")
    right.set_ylim(0, right.get_ylim()[1] * 1.1)
    save(figure, "ai_1_czasy.png")


def shapes(n=20_000):
    """Size and depth of the trees for different distributions."""
    sets = (("jednostajne", uniform), ("klastry", clusters), ("przekątna", diagonal), ("odstający", outlier))
    figure, (left, right) = panels(2, f"Rozkład punktów a kształt drzewa (n = {n:,})".replace(",", " "))
    data = [make(n) for _, make in sets]
    for shift, (name, cls, color) in zip((-0.2, 0.2), TREES):
        result = [stats(cls(points).root) for points in data]
        print(name, "nodes, depth", result)
        for ax, values in ((left, [r[0] / 1000 for r in result]), (right, [r[1] for r in result])):
            bars = ax.bar([i + shift for i in range(len(sets))], values, 0.36, color=color, label=name)
            ax.bar_label(bars, fmt="%.0f", color=INK, fontsize=9, padding=2)
    left.set_title("liczba węzłów [tys.]", color=INK, fontsize=11)
    right.set_title("głębokość drzewa", color=INK, fontsize=11)
    for ax in (left, right):
        ax.set_xticks(range(len(sets)), [name for name, _ in sets])
        ax.margins(y=0.2)
        ax.legend(frameon=False, loc="upper left")
    save(figure, "ai_2_ksztalt.png")


def strip():
    """Visited nodes for a very thin vertical query that finds nothing."""
    figure, (ax,) = panels(1, "Wąski pionowy pasek, 0 punktów w wyniku")
    data = [uniform(n) for n in SIZES]
    xs = [random.uniform(0, 1000) for _ in range(50)]
    for name, cls, color in TREES:
        visited = []
        for points in data:
            tree, steps = cls(points), []
            for x in xs:
                tree.query(x, x + 1e-9, 0, 1000, steps)
            visited.append(len(steps) / len(xs))
        print(name, "visited", [round(v) for v in visited])
        ax.plot(SIZES, visited, "o-", color=color, linewidth=2, label=name)
    ax.plot(SIZES, [2 * n ** 0.5 for n in SIZES], "--", color=MUTED, linewidth=1.5, label="2√n (dla porównania)")
    ax.set_title("średnia liczba odwiedzonych węzłów", color=INK, fontsize=11)
    log_x(ax, SIZES)
    ax.legend(frameon=False)
    save(figure, "ai_3_pasek.png")


def capacity(n=20_000):
    """Quadtree only: how many points a leaf may hold."""
    figure, (left, right) = panels(2, f"Quadtree: wpływ max_capacity (n = {n:,})".replace(",", " "))
    points, rects = uniform(n), small_queries(n)
    limits = (1, 2, 4, 8, 16, 32, 64)
    nodes, query = [], []
    for limit in limits:
        tree = QuadTree(points, max_capacity=limit)
        nodes.append(stats(tree.root)[0] / 1000)
        seconds, _ = best_time(lambda: [tree.query(*rect) for rect in rects], repeats=15)
        query.append(seconds / len(rects) * 1000)
    print("capacity nodes", [round(v, 1) for v in nodes], "query ms", [round(v, 3) for v in query])
    for ax, values, title in ((left, nodes, "liczba węzłów [tys.]"),
                              (right, query, "zapytanie o ok. 50 punktów [ms]")):
        ax.plot(range(len(limits)), values, "o-", color=TREES[1][2], linewidth=2)
        ax.set_xticks(range(len(limits)), limits)
        ax.set_xlabel("max_capacity", color=INK)
        ax.set_ylim(0, max(values) * 1.1)
        ax.set_title(title, color=INK, fontsize=11)
    save(figure, "ai_4_pojemnosc.png")


if __name__ == "__main__":
    random.seed(1)
    OUT.mkdir(exist_ok=True)
    times()
    shapes()
    strip()
    capacity()
