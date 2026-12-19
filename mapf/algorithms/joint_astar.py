"""Joint-state A*: plans all agents simultaneously.

A state tracks each agent's cell and whether it has permanently stopped at its
goal (`done`). Non-done agents pay 1 per step so `g` matches sum-of-costs.
Optimal and complete, with branching factor exponential in the agent count.
"""

from __future__ import annotations

import heapq
import time
from itertools import count
from typing import Iterator

from mapf.grid import Cell, Grid, manhattan
from mapf.instance import Instance
from mapf.result import Path, Result
from mapf.search import Deadline, SearchStats, SearchTimeout

NAME = "joint_astar"

Cells = tuple[Cell, ...]
State = tuple[Cells, tuple[bool, ...]]  # (cell of each agent, agent is done)


def solve(instance: Instance, time_limit: float | None = 60.0, record_trace: bool = False) -> Result:
    stats = SearchStats(record_trace=record_trace)
    start_time = time.perf_counter()
    paths = None
    timed_out = False

    try:
        paths = _search(instance, stats, Deadline(time_limit))
    except SearchTimeout:
        timed_out = True

    return Result(
        algorithm=NAME,
        paths=paths,
        success=paths is not None,
        expanded=stats.expanded,
        generated=stats.generated,
        runtime=time.perf_counter() - start_time,
        timed_out=timed_out,
        trace=stats.trace,
    )


def _search(instance: Instance, stats: SearchStats, deadline: Deadline) -> list[Path] | None:
    goals = instance.goals
    tie = count()
    g: dict[State, int] = {}
    parent: dict[State, State | None] = {}
    closed: set[State] = set()
    frontier = []

    for root in _roots(instance):
        g[root], parent[root] = 0, None
        h = _heuristic(root, goals)
        heapq.heappush(frontier, (h, h, next(tie), root))
        stats.generated += 1

    while frontier:
        deadline.check()
        _, h, _, state = heapq.heappop(frontier)
        if state in closed:
            continue
        closed.add(state)
        cells, done = state
        stats.expanded += 1
        stats.log("expand", cells=list(cells), g=g[state], h=h)

        if all(done):
            return _reconstruct(parent, state)

        step_cost = done.count(False)
        new_g = g[state] + step_cost
        for nxt in _successors(instance.grid, goals, state, deadline):
            if nxt not in closed and new_g < g.get(nxt, float("inf")):
                g[nxt] = new_g
                parent[nxt] = state
                h_next = _heuristic(nxt, goals)
                heapq.heappush(frontier, (new_g + h_next, h_next, next(tie), nxt))
                stats.generated += 1

    return None


def _heuristic(state: State, goals: Cells) -> int:
    # non-done agent already on its goal must step out and come back (min cost 2)
    cells, done = state
    return sum(
        2 if cell == goal else manhattan(cell, goal)
        for cell, goal, is_done in zip(cells, goals, done)
        if not is_done
    )


def _roots(instance: Instance) -> Iterator[State]:
    dones: list[tuple[bool, ...]] = [()]
    for start, goal in zip(instance.starts, instance.goals):
        options = (True, False) if start == goal else (False,)
        dones = [done + (option,) for done in dones for option in options]
    for done in dones:
        yield instance.starts, done


def _successors(grid: Grid, goals: Cells, state: State, deadline: Deadline) -> Iterator[State]:
    cells, done = state
    agent_at = {cell: agent for agent, cell in enumerate(cells)}

    def extend(targets: Cells, new_done: tuple[bool, ...]) -> Iterator[State]:
        deadline.check()
        agent = len(targets)
        if agent == len(cells):
            yield targets, new_done
            return
        here = cells[agent]
        if done[agent]:
            options = (here,)
        else:
            options = (here, *grid.neighbors(here))
        for target in options:
            if target in targets:
                continue
            other = agent_at.get(target)
            if other is not None and other < agent and targets[other] == here:
                continue  # edge swap
            # decide whether to finish right when stepping onto goal
            if target == goals[agent] and target != here:
                yield from extend(targets + (target,), new_done + (True,))
            yield from extend(targets + (target,), new_done + (done[agent],))

    return extend((), ())


def _reconstruct(parent: dict[State, State | None], last: State) -> list[Path]:
    steps = []
    state: State | None = last
    while state is not None:
        steps.append(state[0])
        state = parent[state]
    steps.reverse()
    return [list(path) for path in zip(*steps)]
