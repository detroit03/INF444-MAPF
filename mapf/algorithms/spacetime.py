"""Single-agent A* in space-time with vertex and edge constraints.

States are (cell, t) where waiting costs 1. After the last constraint (horizon),
time steps are clamped to horizon so the state space stays finite.

The heuristic is the Manhattan distance, or the exact distances to the goal
when a table from bfs_distances is given. Both ignore the other agents, so
both are admissible and consistent; the exact one dominates.
"""

from __future__ import annotations

import heapq
from functools import partial
from itertools import count

from mapf.grid import Cell, Grid, manhattan
from mapf.result import Path
from mapf.search import Deadline, SearchStats

State = tuple[Cell, int]  # (cell, min(t, horizon))


class Constraints:
    """Vertex and edge constraints for a single agent."""

    def __init__(self) -> None:
        self.vertices: set[tuple[Cell, int]] = set()
        self.edges: set[tuple[Cell, Cell, int]] = set()
        self.horizon = 0
        self.last_visit: dict[Cell, int] = {}
        self.blocked_from: dict[Cell, int] = {}

    def add_vertex(self, cell: Cell, time: int) -> None:
        self.vertices.add((cell, time))
        self.horizon = max(self.horizon, time)
        self.last_visit[cell] = max(self.last_visit.get(cell, -1), time)

    def add_edge(self, source: Cell, target: Cell, time: int) -> None:
        self.edges.add((source, target, time))
        self.horizon = max(self.horizon, time + 1)

    def block_from(self, cell: Cell, time: int) -> None:
        self.blocked_from[cell] = min(self.blocked_from.get(cell, time), time)
        self.horizon = max(self.horizon, time)

    def forbids(self, cell: Cell, time: int) -> bool:
        return (cell, time) in self.vertices or time >= self.blocked_from.get(cell, time + 1)

    def allows(self, source: Cell, target: Cell, time: int) -> bool:
        return not self.forbids(target, time + 1) and (source, target, time) not in self.edges

    def can_stay(self, cell: Cell, time: int) -> bool:
        return cell not in self.blocked_from and time > self.last_visit.get(cell, -1)


def spacetime_astar(
    grid: Grid,
    start: Cell,
    goal: Cell,
    constraints: Constraints | None = None,
    stats: SearchStats | None = None,
    deadline: Deadline | None = None,
    agent: int | None = None,
    distances: dict[Cell, int] | None = None,
) -> Path | None:
    """Find a shortest valid path under constraints, or None if unreachable."""
    constraints = constraints if constraints is not None else Constraints()
    stats = stats if stats is not None else SearchStats()
    horizon = constraints.horizon
    if constraints.forbids(start, 0):
        return None
    if distances is None:
        heuristic = partial(manhattan, goal)
    elif start in distances:
        heuristic = distances.__getitem__
    else:
        return None
    tie = count()

    root: State = (start, 0)
    g = {root: 0}
    parent: dict[State, State | None] = {root: None}
    closed: set[State] = set()
    h0 = heuristic(start)
    # break f ties by smaller h (larger g)
    frontier = [(h0, h0, next(tie), root)]
    stats.generated += 1

    while frontier:
        if deadline is not None:
            deadline.check()
        _, h, _, state = heapq.heappop(frontier)
        if state in closed:
            continue
        closed.add(state)
        cell, time = state[0], g[state]
        stats.expanded += 1
        stats.log("expand", agent=agent, cell=cell, g=time, h=h)

        # only finish if no later constraint blocks the goal
        if cell == goal and constraints.can_stay(cell, time):
            return _reconstruct(parent, state)

        for nxt in (cell, *grid.neighbors(cell)):
            if not constraints.allows(cell, nxt, time):
                continue
            new_g = time + 1
            nxt_state = (nxt, min(new_g, horizon))
            if nxt_state not in closed and new_g < g.get(nxt_state, float("inf")):
                g[nxt_state] = new_g
                parent[nxt_state] = state
                h_next = heuristic(nxt)
                heapq.heappush(frontier, (new_g + h_next, h_next, next(tie), nxt_state))
                stats.generated += 1

    return None


def _reconstruct(parent: dict[State, State | None], last: State) -> Path:
    path = []
    state: State | None = last
    while state is not None:
        path.append(state[0])
        state = parent[state]
    path.reverse()
    return path
