"""Prioritized planning: agents are planned one after the other.

Each agent avoids the paths already fixed for the agents before it. Fast, but
neither complete nor optimal: an earlier agent never makes way for a later one.

`solve` plans in index order. `solve_restarts` tries several orders and keeps
the cheapest solution, like random-restart search: every order when there are
few of them, the index order followed by random ones otherwise.
"""

from __future__ import annotations

import random
import time
from itertools import permutations
from math import factorial
from typing import Iterable, Iterator

from mapf.algorithms.spacetime import Constraints, spacetime_astar
from mapf.instance import Instance
from mapf.result import Path, Result, path_cost
from mapf.search import Deadline, SearchStats, SearchTimeout

NAME = "prioritized"
RESTARTS = "prioritized_restarts"
ORDERS = 20  # orders tried by solve_restarts
SEED = 0

Order = tuple[int, ...]


def solve(instance: Instance, time_limit: float | None = 60.0, record_trace: bool = False) -> Result:
    stats = SearchStats(record_trace=record_trace)
    deadline = Deadline(time_limit)
    start_time = time.perf_counter()
    paths = None
    timed_out = False

    try:
        paths = plan_in_order(instance, range(instance.num_agents), stats, deadline)
    except SearchTimeout:
        timed_out = True

    return _result(NAME, paths, stats, start_time, timed_out)


def solve_restarts(instance: Instance, time_limit: float | None = 60.0,
                   record_trace: bool = False) -> Result:
    stats = SearchStats(record_trace=record_trace)
    deadline = Deadline(time_limit)
    start_time = time.perf_counter()
    best = None
    best_cost = None
    timed_out = False

    try:
        for attempt, order in enumerate(orders(instance.num_agents, random.Random(SEED))):
            paths = plan_in_order(instance, order, stats, deadline)
            cost = None if paths is None else sum(path_cost(path) for path in paths)
            stats.log("restart", attempt=attempt, order=list(order), cost=cost)
            if cost is not None and (best_cost is None or cost < best_cost):
                best, best_cost = paths, cost
    except SearchTimeout:
        timed_out = best is None  # anytime: a solution found before the limit is still returned

    return _result(RESTARTS, best, stats, start_time, timed_out)


def orders(num_agents: int, rng: random.Random, limit: int = ORDERS) -> Iterator[Order]:
    """At most `limit` priority orders, the index order first."""
    if factorial(num_agents) <= limit:
        yield from permutations(range(num_agents))
        return
    order = list(range(num_agents))
    for _ in range(limit):
        yield tuple(order)
        rng.shuffle(order)


def plan_in_order(instance: Instance, order: Iterable[int], stats: SearchStats, deadline: Deadline,
                  fixed: dict[int, Path] | None = None) -> list[Path] | None:
    """Plan the agents of `order` one by one, around each other and the `fixed` paths.

    Returns one path per agent, or None when an agent finds no path.
    """
    constraints = Constraints()
    paths = dict(fixed or {})
    for path in paths.values():
        _reserve(constraints, path)

    for agent in order:
        path = spacetime_astar(instance.grid, instance.starts[agent], instance.goals[agent],
                               constraints, stats, deadline, agent)
        if path is None:
            return None
        paths[agent] = path
        _reserve(constraints, path)
    return [paths[agent] for agent in range(instance.num_agents)]


def _reserve(constraints: Constraints, path: Path) -> None:
    for t, (here, there) in enumerate(zip(path, path[1:])):
        constraints.add_vertex(here, t)
        if here != there:
            constraints.add_edge(there, here, t)  # no swap
    constraints.block_from(path[-1], len(path) - 1)


def _result(name: str, paths: list[Path] | None, stats: SearchStats, start_time: float,
            timed_out: bool) -> Result:
    return Result(
        algorithm=name,
        paths=paths,
        success=paths is not None,
        expanded=stats.expanded,
        generated=stats.generated,
        runtime=time.perf_counter() - start_time,
        timed_out=timed_out,
        trace=stats.trace,
    )
