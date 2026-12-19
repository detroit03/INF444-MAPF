"""Single-agent A* on the grid, with the Manhattan distance as heuristic.

On a 4-connected grid with unit costs the Manhattan distance never
overestimates the true distance and satisfies h(n) <= 1 + h(n') for every
neighbour n', so it is admissible and consistent. A node therefore never
needs to be reopened once it has been expanded.
"""

from __future__ import annotations

import heapq
from itertools import count

from mapf.grid import Cell, Grid, manhattan
from mapf.result import Path
from mapf.search import Deadline, SearchStats


def astar(
    grid: Grid,
    start: Cell,
    goal: Cell,
    stats: SearchStats | None = None,
    deadline: Deadline | None = None,
    agent: int | None = None,
) -> Path | None:
    """Return a shortest path from start to goal, or None if goal is unreachable."""
    stats = stats if stats is not None else SearchStats()
    tie = count()  # keeps heap entries comparable without comparing cells

    g = {start: 0}
    parent: dict[Cell, Cell | None] = {start: None}
    closed: set[Cell] = set()
    h0 = manhattan(start, goal)
    # Among equal f, prefer the larger g (smaller h): it is closer to the goal.
    frontier = [(h0, h0, next(tie), start)]
    stats.generated += 1

    while frontier:
        if deadline is not None:
            deadline.check()
        _, h, _, cell = heapq.heappop(frontier)
        if cell in closed:
            continue
        closed.add(cell)
        stats.expanded += 1
        stats.log("expand", agent=agent, cell=cell, g=g[cell], h=h)

        if cell == goal:
            return _reconstruct(parent, goal)

        for nxt in grid.neighbors(cell):
            new_g = g[cell] + 1
            if nxt not in closed and new_g < g.get(nxt, float("inf")):
                g[nxt] = new_g
                parent[nxt] = cell
                h_next = manhattan(nxt, goal)
                heapq.heappush(frontier, (new_g + h_next, h_next, next(tie), nxt))
                stats.generated += 1

    return None


def _reconstruct(parent: dict[Cell, Cell | None], goal: Cell) -> Path:
    path = []
    cell: Cell | None = goal
    while cell is not None:
        path.append(cell)
        cell = parent[cell]
    path.reverse()
    return path
