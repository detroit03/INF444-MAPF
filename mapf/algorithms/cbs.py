"""Conflict-Based Search (CBS), optimal for sum-of-costs.

High level: best-first search over constraint-tree nodes ordered by SOC.
Splitting a conflict creates two child nodes, each adding a constraint for one
of the two colliding agents and replanning only that agent via space-time A*.
Unsolvable instances with reachable goals may grow forever until `time_limit`.

Two variants change one thing each:
- greedy CBS orders the nodes by number of conflicts first, as greedy
  best-first search does with its heuristic: faster, no longer optimal;
- CBS with exact distances replaces the Manhattan heuristic of the low level
  by the true distance to the goal, still optimal.
"""

from __future__ import annotations

import heapq
import time
from dataclasses import dataclass

from mapf.algorithms.spacetime import Constraints, spacetime_astar
from mapf.grid import Cell, bfs_distances
from mapf.instance import Instance
from mapf.result import Path, Result, path_cost
from mapf.search import Deadline, SearchStats, SearchTimeout
from mapf.validate import Conflict, find_conflicts

NAME = "cbs"
GREEDY = "greedy_cbs"
BFS = "cbs_bfs"

Distances = list[dict[Cell, int]] | None  # per agent, None for Manhattan


@dataclass(frozen=True)
class Constraint:
    agent: int
    time: int
    cell: Cell
    target: Cell | None = None  # set for an edge: no move from cell to target


@dataclass(frozen=True)
class Node:
    id: int
    parent: int | None
    constraints: tuple[Constraint, ...]
    paths: list[Path]
    conflicts: list[Conflict]

    @property
    def cost(self) -> int:
        return sum(path_cost(path) for path in self.paths)


def solve(instance: Instance, time_limit: float | None = 60.0, record_trace: bool = False) -> Result:
    return _solve(NAME, instance, time_limit, record_trace)


def solve_greedy(instance: Instance, time_limit: float | None = 60.0,
                 record_trace: bool = False) -> Result:
    return _solve(GREEDY, instance, time_limit, record_trace, greedy=True)


def solve_bfs(instance: Instance, time_limit: float | None = 60.0,
              record_trace: bool = False) -> Result:
    return _solve(BFS, instance, time_limit, record_trace, exact=True)


def _solve(name: str, instance: Instance, time_limit: float | None, record_trace: bool,
           greedy: bool = False, exact: bool = False) -> Result:
    stats = SearchStats(record_trace=record_trace)
    start_time = time.perf_counter()
    paths = None
    timed_out = False

    try:
        paths = _search(instance, stats, Deadline(time_limit), greedy, exact)
    except SearchTimeout:
        timed_out = True

    return Result(
        algorithm=name,
        paths=paths,
        success=paths is not None,
        expanded=stats.expanded,  # low-level nodes
        generated=stats.generated,
        runtime=time.perf_counter() - start_time,
        timed_out=timed_out,
        trace=stats.trace,
    )


def _search(instance: Instance, stats: SearchStats, deadline: Deadline,
            greedy: bool, exact: bool) -> list[Path] | None:
    distances = None
    if exact:
        distances = [bfs_distances(instance.grid, goal) for goal in instance.goals]

    root_paths = []
    for agent in range(instance.num_agents):
        path = _plan(instance, agent, (), stats, deadline, distances)
        if path is None:
            return None
        root_paths.append(path)

    root = Node(0, None, (), root_paths, find_conflicts(root_paths))
    next_id = 1
    frontier = [(*_priority(root, greedy), 0, root)]

    while frontier:
        deadline.check()
        *_, node = heapq.heappop(frontier)
        if stats.record_trace:
            _log_node(stats, node)
        if not node.conflicts:
            return node.paths

        for constraint in _split(node.conflicts[0]):
            _log_constraint(stats, constraint)
            constraints = node.constraints + (constraint,)
            path = _plan(instance, constraint.agent, constraints, stats, deadline, distances)
            if path is None:
                continue
            paths = list(node.paths)
            paths[constraint.agent] = path
            child = Node(next_id, node.id, constraints, paths, find_conflicts(paths))
            heapq.heappush(frontier, (*_priority(child, greedy), next_id, child))
            next_id += 1

    return None


def _priority(node: Node, greedy: bool) -> tuple[int, int]:
    # CBS: cost first, ties by fewer conflicts. Greedy: the other way round.
    if greedy:
        return len(node.conflicts), node.cost
    return node.cost, len(node.conflicts)


def _split(conflict: Conflict) -> tuple[Constraint, Constraint]:
    first, second = conflict.agents
    if conflict.kind == "vertex":
        (cell,) = conflict.cells
        return Constraint(first, conflict.time, cell), Constraint(second, conflict.time, cell)
    # conflict.cells has first agent's move (here -> there); second moves opposite
    here, there = conflict.cells
    return (
        Constraint(first, conflict.time, here, there),
        Constraint(second, conflict.time, there, here),
    )


def _plan(
    instance: Instance,
    agent: int,
    constraints: tuple[Constraint, ...],
    stats: SearchStats,
    deadline: Deadline,
    distances: Distances = None,
) -> Path | None:
    own = Constraints()
    for c in constraints:
        if c.agent != agent:
            continue
        if c.target is None:
            own.add_vertex(c.cell, c.time)
        else:
            own.add_edge(c.cell, c.target, c.time)
    return spacetime_astar(
        instance.grid, instance.starts[agent], instance.goals[agent], own, stats, deadline, agent,
        distances[agent] if distances else None,
    )


def _log_node(stats: SearchStats, node: Node) -> None:
    # a child also carries its parent and the constraint that created it
    data = {"id": node.id, "cost": node.cost, "conflicts": len(node.conflicts)}
    if node.parent is not None:
        c = node.constraints[-1]
        data.update(parent=node.parent, agent=c.agent, cell=c.cell, time=c.time)
        if c.target is not None:
            data["to"] = c.target
    stats.log("cbs_node", **data)


def _log_constraint(stats: SearchStats, c: Constraint) -> None:
    if c.target is None:
        stats.log("constraint", agent=c.agent, cell=c.cell, time=c.time)
    else:
        stats.log("constraint", agent=c.agent, cell=c.cell, to=c.target, time=c.time)
