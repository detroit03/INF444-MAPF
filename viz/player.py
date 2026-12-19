"""Step-by-step playback of a solution."""

from __future__ import annotations

from mapf.grid import Cell
from mapf.instance import Instance
from mapf.result import Result, position_at
from mapf.validate import Conflict, find_conflicts

MIN_SPEED = 0.25
MAX_SPEED = 2048.0
STEP_SECONDS = 0.15  # length of the slide after a single step


class Playback:
    """Position t between 0 and end that can be played, paused and stepped."""

    def __init__(self, speed: float):
        self.t = 0
        self.speed = speed  # steps per second
        self.playing = False
        self.elapsed = 0.0

    @property
    def end(self) -> int:
        raise NotImplementedError

    def seek(self, t: int) -> None:
        self.t = min(max(t, 0), self.end)

    def toggle(self) -> None:
        if self.playing:
            self.playing = False
            return
        if self.t == self.end:
            self.seek(0)
        self.playing = self.end > 0
        self.elapsed = 0.0

    def step(self, delta: int) -> None:
        self.playing = False
        self.seek(self.t + delta)

    def reset(self) -> None:
        self.playing = False
        self.seek(0)

    def faster(self) -> None:
        self.speed = min(self.speed * 2, MAX_SPEED)

    def slower(self) -> None:
        self.speed = max(self.speed / 2, MIN_SPEED)

    def update(self, dt: float) -> None:
        if not self.playing:
            return
        self.elapsed += dt
        steps = int(self.elapsed * self.speed)
        if steps:
            self.elapsed -= steps / self.speed
            self.seek(self.t + steps)
        if self.t == self.end:
            self.playing = False


class Player(Playback):
    """shown is the time that is drawn: it follows t smoothly and is never used by the logic."""

    def __init__(self, instance: Instance, result: Result, speed: float = 2.0):
        super().__init__(speed)
        self.instance = instance
        self.result = result
        self.conflicts = find_conflicts(result.paths) if result.paths else []
        self.shown = 0.0

    def update(self, dt: float) -> None:
        super().update(dt)
        gap = self.t - self.shown
        if abs(gap) > 2:
            self.shown = float(self.t)
            return
        rate = self.speed if self.playing else 1 / STEP_SECONDS
        self.shown += max(-rate * dt, min(rate * dt, gap))

    @property
    def end(self) -> int:
        if not self.result.paths:
            return 0
        return max(len(path) for path in self.result.paths) - 1

    def positions(self, t: int | None = None) -> list[Cell]:
        if not self.result.paths:
            return []
        return [position_at(path, self.t if t is None else t) for path in self.result.paths]

    def current_conflicts(self) -> list[Conflict]:
        # an edge conflict (swap between t and t+1) is shown at t
        return [c for c in self.conflicts if c.time == self.t]

    def shown_conflicts(self) -> list[Conflict]:
        """Vertex conflicts around the moment the agents meet, edge conflicts during the swap."""
        s = self.shown
        return [c for c in self.conflicts
                if (abs(s - c.time) < 0.5 if c.kind == "vertex" else c.time <= s < c.time + 1)]
