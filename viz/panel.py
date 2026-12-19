"""Algorithm choice, time limit and the summary of the last run."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from mapf.instance import Instance
from mapf.result import Result
from mapf.validate import find_conflicts, validate

Solver = Callable[..., Result]


def duration(ms: float) -> str:
    return f"{ms / 1000:.2f} s" if ms >= 1000 else f"{ms:.1f} ms"

TIME_LIMITS = (0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 30.0, 60.0, 120.0, 300.0)


@dataclass(frozen=True)
class RunSummary:
    algorithm: str
    time_limit: float
    success: bool
    valid: bool | None  # None without paths
    soc: int | None
    makespan: int | None
    expanded: int
    runtime_ms: float
    conflicts: int | None
    timed_out: bool

    @classmethod
    def of(cls, instance: Instance, result: Result, time_limit: float, algorithm: str) -> RunSummary:
        paths = result.paths
        return cls(
            algorithm=algorithm,
            time_limit=time_limit,
            success=result.success,
            valid=validate(instance, paths).valid if paths is not None else None,
            soc=result.soc,
            makespan=result.makespan,
            expanded=result.expanded,
            runtime_ms=result.runtime * 1000,
            # validate() skips conflicts when a path is broken, so count them here
            conflicts=len(find_conflicts(paths)) if paths is not None else None,
            timed_out=result.timed_out,
        )

    def rows(self) -> list[tuple[str, str]]:
        def text(value) -> str:
            if value is None:
                return "-"
            if isinstance(value, bool):
                return "yes" if value else "no"
            return str(value)

        return [
            ("success", text(self.success)),
            ("valid", text(self.valid)),
            ("SOC", text(self.soc)),
            ("makespan", text(self.makespan)),
            ("expanded", text(self.expanded)),
            ("time", duration(self.runtime_ms)),
            ("conflicts", text(self.conflicts)),
            ("time limit hit", text(self.timed_out)),
        ]


class Panel:
    def __init__(self, algorithms: dict[str, Solver], selected: str | None = None,
                 time_limit: float = 10.0):
        self.algorithms = algorithms
        self.selected = selected or next(iter(algorithms))
        self.time_limit = time_limit
        self.summary: RunSummary | None = None
        self.status = ""

    @property
    def names(self) -> list[str]:
        # read every time so that newly registered algorithms show up
        return list(self.algorithms)

    def select(self, index: int) -> bool:
        if not 0 <= index < len(self.names):
            return False
        self.selected = self.names[index]
        return True

    def longer(self) -> None:
        self.time_limit = next((v for v in TIME_LIMITS if v > self.time_limit), self.time_limit)

    def shorter(self) -> None:
        self.time_limit = next((v for v in reversed(TIME_LIMITS) if v < self.time_limit),
                               self.time_limit)

    def run(self, instance: Instance, trace: bool = False) -> tuple[Result, RunSummary]:
        name, limit = self.selected, self.time_limit
        result = self.algorithms[name](instance, time_limit=limit, record_trace=trace)
        return result, RunSummary.of(instance, result, limit, name)
