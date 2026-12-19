"""4-connected grid map with static obstacles."""

from __future__ import annotations

from collections import deque
from typing import Iterable, Iterator

Cell = tuple[int, int]  # (row, col)

FREE = "."
OBSTACLE = "@"

# Unit moves of the 4-connected grid. Waiting is not a move here: algorithms
# that reason over time add it themselves.
MOVES: tuple[Cell, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))


class Grid:
    def __init__(self, height: int, width: int, obstacles: Iterable[Cell] = ()):
        if height <= 0 or width <= 0:
            raise ValueError("grid dimensions must be positive")
        self.height = height
        self.width = width
        self.obstacles = frozenset(obstacles)
        for cell in self.obstacles:
            if not self.in_bounds(cell):
                raise ValueError(f"obstacle {cell} is outside the grid")

    @classmethod
    def from_rows(cls, rows: list[str]) -> Grid:
        """Build a grid from text rows where '.' is free and '@' is an obstacle."""
        if not rows or any(len(row) != len(rows[0]) for row in rows):
            raise ValueError("map rows must be non-empty and of equal length")
        obstacles = []
        for r, row in enumerate(rows):
            for c, char in enumerate(row):
                if char == OBSTACLE:
                    obstacles.append((r, c))
                elif char != FREE:
                    raise ValueError(f"unknown map symbol {char!r} at {(r, c)}")
        return cls(len(rows), len(rows[0]), obstacles)

    def to_rows(self) -> list[str]:
        return [
            "".join(OBSTACLE if (r, c) in self.obstacles else FREE for c in range(self.width))
            for r in range(self.height)
        ]

    def in_bounds(self, cell: Cell) -> bool:
        r, c = cell
        return 0 <= r < self.height and 0 <= c < self.width

    def is_free(self, cell: Cell) -> bool:
        return self.in_bounds(cell) and cell not in self.obstacles

    def neighbors(self, cell: Cell) -> Iterator[Cell]:
        r, c = cell
        for dr, dc in MOVES:
            nxt = (r + dr, c + dc)
            if self.is_free(nxt):
                yield nxt

    def free_cells(self) -> list[Cell]:
        return [
            (r, c)
            for r in range(self.height)
            for c in range(self.width)
            if (r, c) not in self.obstacles
        ]

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, Grid)
            and (self.height, self.width, self.obstacles)
            == (other.height, other.width, other.obstacles)
        )

    def __hash__(self) -> int:
        return hash((self.height, self.width, self.obstacles))

    def __repr__(self) -> str:
        return f"Grid({self.height}x{self.width}, {len(self.obstacles)} obstacles)"


def manhattan(a: Cell, b: Cell) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def bfs_distances(grid: Grid, goal: Cell) -> dict[Cell, int]:
    """Exact distance to goal from every cell that can reach it, other agents ignored."""
    distances = {goal: 0}
    queue = deque([goal])
    while queue:
        cell = queue.popleft()
        for nxt in grid.neighbors(cell):
            if nxt not in distances:
                distances[nxt] = distances[cell] + 1
                queue.append(nxt)
    return distances
