"""Checks that a set of paths is a valid MAPF solution.

Two kinds of problems are reported:
- errors: a path that is wrong on its own (bad start or end cell, a jump
  between non-adjacent cells, a step onto an obstacle);
- conflicts between two agents:
    vertex conflict  both agents occupy the same cell at time t;
    edge conflict    the agents swap cells between t and t+1.

An agent stays on its last cell after its path ends, so it can still be hit
by another agent later. Following another agent into the cell it just left
is allowed, as in the standard MAPF definition.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from mapf.grid import Cell, manhattan
from mapf.instance import Instance
from mapf.result import Path, position_at


@dataclass(frozen=True)
class Conflict:
    kind: str                # "vertex" or "edge"
    agents: tuple[int, int]  # always (smaller index, larger index)
    time: int                # vertex: time t; edge: move from t to t+1
    cells: tuple[Cell, ...]  # vertex: (cell,); edge: cells of the first agent at t and t+1


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    conflicts: list[Conflict] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not self.errors and not self.conflicts


def validate(instance: Instance, paths: list[Path] | None) -> Report:
    report = Report()
    if paths is None:
        report.errors.append("no paths")
        return report
    if len(paths) != instance.num_agents:
        report.errors.append(f"{len(paths)} paths for {instance.num_agents} agents")
        return report

    for agent, path in enumerate(paths):
        report.errors += _path_errors(instance, agent, path)
    if not report.errors:
        report.conflicts = find_conflicts(paths)
    return report


def find_conflicts(paths: list[Path]) -> list[Conflict]:
    """All vertex and edge conflicts, ordered by time."""
    conflicts = []
    horizon = max((len(p) for p in paths), default=0)

    for t in range(horizon):
        occupied: dict[Cell, list[int]] = {}
        for agent, path in enumerate(paths):
            cell = position_at(path, t)
            for other in occupied.setdefault(cell, []):
                conflicts.append(Conflict("vertex", (other, agent), t, (cell,)))
            occupied[cell].append(agent)

        if t + 1 < horizon:
            moves: dict[tuple[Cell, Cell], int] = {}
            for agent, path in enumerate(paths):
                here, there = position_at(path, t), position_at(path, t + 1)
                if here == there:
                    continue
                other = moves.get((there, here))
                if other is not None:
                    conflicts.append(Conflict("edge", (other, agent), t, (there, here)))
                moves[(here, there)] = agent

    return conflicts


def _path_errors(instance: Instance, agent: int, path: Path) -> list[str]:
    if not path:
        return [f"agent {agent}: empty path"]
    errors = []
    if path[0] != instance.starts[agent]:
        errors.append(f"agent {agent}: starts at {path[0]}, expected {instance.starts[agent]}")
    if path[-1] != instance.goals[agent]:
        errors.append(f"agent {agent}: ends at {path[-1]}, expected {instance.goals[agent]}")
    for t, (here, there) in enumerate(zip(path, path[1:])):
        if not instance.grid.is_free(there):
            errors.append(f"agent {agent}: blocked cell {there} at t={t + 1}")
        elif manhattan(here, there) > 1:
            errors.append(f"agent {agent}: jump from {here} to {there} at t={t}")
    return errors
