"""Baseline: plan each agent alone with A*, ignoring the other agents.

The returned paths are individually optimal, so their sum of costs is a lower
bound of the optimal MAPF cost, but they may contain conflicts.
"""

from __future__ import annotations

import time

from mapf.algorithms.astar import astar
from mapf.instance import Instance
from mapf.result import Result
from mapf.search import Deadline, SearchStats, SearchTimeout

NAME = "independent"


def solve(instance: Instance, time_limit: float | None = 60.0, record_trace: bool = False) -> Result:
    stats = SearchStats(record_trace=record_trace)
    deadline = Deadline(time_limit)
    start_time = time.perf_counter()
    paths = []
    timed_out = False

    try:
        for agent, (start, goal) in enumerate(zip(instance.starts, instance.goals)):
            path = astar(instance.grid, start, goal, stats, deadline, agent)
            if path is None:
                paths = None
                break
            paths.append(path)
    except SearchTimeout:
        paths, timed_out = None, True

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
