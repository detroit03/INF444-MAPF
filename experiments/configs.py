"""Experiment settings.

FULL follows the submitted project plan: grids from 8x8 to 32x32, 10 to 30 %
obstacles, a growing number of agents up to 30 and 60 s per instance.
PILOT is a small version used to check the pipeline before the full run.
VARIANTS runs the solvers added after the full run on the same instances,
next to the two solvers they are derived from, so that each variant and its
baseline are measured on the same machine.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace


@dataclass(frozen=True)
class Config:
    name: str
    sizes: tuple[tuple[int, int], ...]
    densities: tuple[float, ...]
    agents: tuple[int, ...]  # tried in increasing order
    seeds: tuple[int, ...]
    time_limit: float
    algorithms: tuple[str, ...] = field(default=())  # empty: every registered solver
    # Most runs allowed at the same time for a memory-hungry solver: joint A*
    # can grow to several gigabytes within the time limit.
    worker_limits: tuple[tuple[str, int], ...] = field(default=())


PILOT = Config(
    name="pilot",
    sizes=((8, 8), (16, 16)),
    densities=(0.1, 0.3),
    agents=(2, 4, 6, 8),
    seeds=tuple(range(5)),
    time_limit=10.0,
)

FULL = Config(
    name="full",
    sizes=((8, 8), (16, 16), (32, 32)),
    densities=(0.1, 0.2, 0.3),
    agents=(2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 25, 30),
    seeds=tuple(range(10)),
    time_limit=60.0,
    algorithms=("independent", "prioritized", "joint_astar", "cbs"),
    worker_limits=(("joint_astar", 2),),
)

VARIANTS = replace(
    FULL,
    name="variants",
    algorithms=("prioritized", "prioritized_restarts", "lns", "cbs", "greedy_cbs", "cbs_bfs"),
    worker_limits=(),
)

CONFIGS = {config.name: config for config in (PILOT, FULL, VARIANTS)}
