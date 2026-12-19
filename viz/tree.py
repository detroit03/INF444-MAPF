"""Layout of the CBS constraint tree built from the cbs_node events of a trace."""

from __future__ import annotations

from dataclasses import dataclass

from viz.trace_player import Event

MAX_DX = 132
MAX_DY = 92
MAX_RADIUS = 17


@dataclass(frozen=True)
class Layout:
    points: dict[int, tuple[float, float]]  # node id -> centre
    radius: float
    dx: float  # between two leaves
    dy: float  # between two levels
    depth: int


def slots(nodes: list[Event]) -> dict[int, tuple[float, int]]:
    """(column, depth) per node: leaves take the columns 0, 1, 2..., a parent sits above its children."""
    children: dict[int, list[int]] = {node["id"]: [] for node in nodes}
    for node in sorted(nodes[1:], key=lambda node: node["id"]):
        children[node["parent"]].append(node["id"])
    depth: dict[int, int] = {}
    column: dict[int, float] = {}
    stack = [(node["id"], 0) for node in nodes[:1]]
    while stack:
        i, d = stack.pop()
        depth[i] = d
        if not children[i]:
            column[i] = float(len(column))
        stack += [(child, d + 1) for child in reversed(children[i])]
    for i in reversed(list(depth)):  # children come after their parent
        if children[i]:
            column[i] = (column[children[i][0]] + column[children[i][-1]]) / 2
    return {i: (column[i], depth[i]) for i in depth}


def place(nodes: list[Event], width: float, height: float) -> Layout:
    """Fits the tree into a width x height box, root on top; small trees are not stretched."""
    placed = slots(nodes)
    leaves = max((column for column, _ in placed.values()), default=0) + 1
    depth = max((d for _, d in placed.values()), default=0)
    dx = min(width / leaves, MAX_DX)
    dy = min(height / (depth + 1), MAX_DY)
    left = (width - dx * leaves) / 2
    points = {i: (left + (column + 0.5) * dx, (d + 0.5) * dy) for i, (column, d) in placed.items()}
    return Layout(points, min(MAX_RADIUS, 0.4 * dx, 0.28 * dy), dx, dy, depth)


def branch(nodes: list[Event]) -> set[int]:
    """Ids on the way from the newest node up to the root."""
    parents = {node["id"]: node.get("parent") for node in nodes}
    ids: set[int] = set()
    i = nodes[-1]["id"] if nodes else None
    while i is not None:
        ids.add(i)
        i = parents[i]
    return ids
