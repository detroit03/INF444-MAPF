"""Common output of every MAPF algorithm.

A path lists the cell occupied by an agent at t = 0, 1, 2, ...
After its last step, an agent stays on its final cell forever.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from mapf.grid import Cell

Path = list[Cell]


def position_at(path: Path, t: int) -> Cell:
    return path[t] if t < len(path) else path[-1]


def path_cost(path: Path) -> int:
    """Number of actions until the agent reaches its final cell for good.

    Trailing waits on the final cell are free, as in the sum-of-costs definition.
    """
    end = len(path) - 1
    while end > 0 and path[end - 1] == path[-1]:
        end -= 1
    return end


@dataclass
class Result:
    algorithm: str
    # One path per agent, or None when the algorithm found no answer in time.
    paths: list[Path] | None
    # True when every agent received a path within the time limit. It does NOT
    # mean the paths are conflict-free: independent A* ignores the other agents.
    success: bool
    expanded: int = 0
    generated: int = 0
    runtime: float = 0.0  # seconds
    peak_memory: int = 0  # bytes, filled by the experiment runner
    timed_out: bool = False
    # Search events for the visualisation, recorded only when asked for.
    trace: list[dict[str, Any]] = field(default_factory=list)

    @property
    def soc(self) -> int | None:
        """Sum of costs."""
        if self.paths is None:
            return None
        return sum(path_cost(p) for p in self.paths)

    @property
    def makespan(self) -> int | None:
        """Time step at which the last agent reaches its final cell."""
        if self.paths is None:
            return None
        return max((path_cost(p) for p in self.paths), default=0)
