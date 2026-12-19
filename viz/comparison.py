"""Every algorithm on one instance, collected into a table row by row."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from mapf.instance import Instance
from viz.panel import RunSummary, Solver, duration

COLUMNS = ("method", "valid", "SOC", "makespan", "expanded", "time")


def compare(instance: Instance, algorithms: dict[str, Solver], time_limit: float,
            send: Callable[[tuple], None]) -> None:
    """Runs the algorithms one after the other and sends ("start" | "done" | "error", name, ...)."""
    for name, solver in algorithms.items():
        send(("start", name))
        try:
            result = solver(instance, time_limit=time_limit)
            send(("done", name, RunSummary.of(instance, result, time_limit, name)))
        except Exception as error:
            send(("error", name, str(error)))


@dataclass
class Row:
    name: str
    state: str = "waiting"  # waiting, running, done, error
    summary: RunSummary | None = None

    def outcome(self) -> str:
        if self.state != "done":
            return {"running": "running..."}.get(self.state, self.state)
        if self.summary.timed_out:
            return "time limit"
        if not self.summary.success:
            return "no solution"
        return "yes" if self.summary.valid else "no"

    def cells(self) -> list[str]:
        s = self.summary
        if s is None:
            return [self.name, self.outcome(), "", "", "", ""]
        soc = "-" if s.soc is None else str(s.soc)
        makespan = "-" if s.makespan is None else str(s.makespan)
        return [self.name, self.outcome(), soc, makespan, str(s.expanded), duration(s.runtime_ms)]


class Comparison:
    def __init__(self, instance: Instance, names: list[str], time_limit: float):
        self.instance = instance
        self.time_limit = time_limit
        self.rows = [Row(name) for name in names]

    def row(self, name: str) -> Row:
        return next(row for row in self.rows if row.name == name)

    def apply(self, message: tuple) -> None:
        kind, name = message[0], message[1]
        row = self.row(name)
        if kind == "start":
            row.state = "running"
        elif kind == "done":
            row.state, row.summary = "done", message[2]
        else:
            row.state = "error"

    @property
    def finished(self) -> int:
        return sum(row.state in ("done", "error") for row in self.rows)

    @property
    def done(self) -> bool:
        return self.finished == len(self.rows)

    def best_soc(self) -> int | None:
        socs = [row.summary.soc for row in self.rows if row.summary and row.summary.valid]
        return min(socs, default=None)
