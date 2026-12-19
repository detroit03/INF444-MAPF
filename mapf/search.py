"""Tools shared by the search algorithms: counters, time limit, trace."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any


class SearchTimeout(Exception):
    pass


class Deadline:
    def __init__(self, time_limit: float | None):
        self.end = None if time_limit is None else time.perf_counter() + time_limit

    def check(self) -> None:
        if self.end is not None and time.perf_counter() > self.end:
            raise SearchTimeout


@dataclass
class SearchStats:
    expanded: int = 0
    generated: int = 0
    record_trace: bool = False
    trace: list[dict[str, Any]] = field(default_factory=list)

    def log(self, event: str, **data: Any) -> None:
        if self.record_trace:
            self.trace.append({"event": event, **data})
