"""A MAPF problem instance and its text file format.

File format (lines starting with '#' are comments):

    height 4
    width 6
    map
    ......
    .@@@..
    ......
    ......
    agents 2
    0 0 3 5
    3 0 0 5

Each agent line gives: start_row start_col goal_row goal_col.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from mapf.grid import Cell, Grid


@dataclass(frozen=True)
class Instance:
    grid: Grid
    starts: tuple[Cell, ...]
    goals: tuple[Cell, ...]
    name: str = ""

    def __post_init__(self) -> None:
        if len(self.starts) != len(self.goals):
            raise ValueError("starts and goals must have the same length")
        if len(set(self.starts)) != len(self.starts):
            raise ValueError("two agents share a start cell")
        if len(set(self.goals)) != len(self.goals):
            raise ValueError("two agents share a goal cell")
        for cell in self.starts + self.goals:
            if not self.grid.is_free(cell):
                raise ValueError(f"cell {cell} is blocked or outside the grid")

    @property
    def num_agents(self) -> int:
        return len(self.starts)

    def to_text(self) -> str:
        lines = [f"height {self.grid.height}", f"width {self.grid.width}", "map"]
        lines += self.grid.to_rows()
        lines.append(f"agents {self.num_agents}")
        for (sr, sc), (gr, gc) in zip(self.starts, self.goals):
            lines.append(f"{sr} {sc} {gr} {gc}")
        return "\n".join(lines) + "\n"

    @classmethod
    def from_text(cls, text: str, name: str = "") -> Instance:
        lines = [
            line.strip()
            for line in text.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
        try:
            height = _read_value(lines[0], "height")
            width = _read_value(lines[1], "width")
            if lines[2] != "map":
                raise ValueError("expected 'map'")
            rows = lines[3 : 3 + height]
            num_agents = _read_value(lines[3 + height], "agents")
            agent_lines = lines[4 + height : 4 + height + num_agents]
        except IndexError:
            raise ValueError("instance file is truncated") from None

        if len(rows) != height or any(len(row) != width for row in rows):
            raise ValueError("map size does not match height and width")
        if len(agent_lines) != num_agents:
            raise ValueError("fewer agent lines than announced")

        starts, goals = [], []
        for line in agent_lines:
            sr, sc, gr, gc = (int(v) for v in line.split())
            starts.append((sr, sc))
            goals.append((gr, gc))
        return cls(Grid.from_rows(rows), tuple(starts), tuple(goals), name)

    def save(self, path: str | Path) -> None:
        Path(path).write_text(self.to_text(), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> Instance:
        path = Path(path)
        return cls.from_text(path.read_text(encoding="utf-8"), name=path.stem)


def _read_value(line: str, key: str) -> int:
    parts = line.split()
    if len(parts) != 2 or parts[0] != key:
        raise ValueError(f"expected '{key} <int>', got {line!r}")
    return int(parts[1])
