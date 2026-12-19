"""Step-by-step playback of a search trace (Result.trace), with rewinding."""

from __future__ import annotations

from typing import Any

from mapf.grid import Cell
from mapf.instance import Instance
from viz.player import Playback

Event = dict[str, Any]

LOG_EVENTS = ("constraint", "cbs_node", "restart", "lns_round")


def event_cells(event: Event) -> list[tuple[Cell, int | None]]:
    """(cell, agent) pairs of an event: "cells" (joint A*, one per agent) or "cell"."""
    # tuple(): traces read back from JSON hold lists
    if "cells" in event:
        return [(tuple(cell), agent) for agent, cell in enumerate(event["cells"])]
    if "cell" in event:
        return [(tuple(event["cell"]), event.get("agent"))]
    return []


def constraint_label(event: Event) -> str:
    """a1 (1,3) t=3, with (1,2)>(1,3) for an edge; cbs_node events carry the same fields."""
    where = "({},{})".format(*event["cell"])
    if "to" in event:
        where += ">({},{})".format(*event["to"])
    return f"a{event['agent']} {where} t={event['time']}"


def describe(event: Event) -> str:
    """One line for the panel list; other events are written as key=value."""
    kind = event.get("event", "?")
    if kind == "constraint":
        return f"constraint {constraint_label(event)}"
    if kind == "cbs_node":
        left = event["conflicts"]
        state = "solution" if left == 0 else f"{left} conflict" + "s" * (left > 1)
        return f"node {event['id']}: cost {event['cost']}, {state}"
    if kind == "restart":
        cost = "no solution" if event["cost"] is None else f"cost {event['cost']}"
        return f"order {' '.join(map(str, event['order']))}: {cost}"
    if kind == "lns_round":
        agents = event.get("agents")  # round 0 is the first plan
        what = "replan " + " ".join(map(str, agents)) if agents else "first plan"
        return f"{what}: cost {event['cost']}"
    fields = [str(kind)]
    for key, value in event.items():
        if key in ("cell", "to"):
            value = f"{value[0]},{value[1]}"
        elif key == "cells":
            value = " ".join(f"{r},{c}" for r, c in value)
        if key != "event":
            fields.append(f"{key}={value}")
    return " ".join(fields)


class TracePlayer(Playback):
    """t is the number of events applied so far; seek() applies or undoes them."""

    def __init__(self, instance: Instance, trace: list[Event], speed: float = 16.0):
        super().__init__(speed)
        self.instance = instance
        self.events = trace
        self.expanded: dict[Cell, list[int | None]] = {}  # agents that expanded the cell, in order
        self.expansions = 0
        self.log: list[tuple[int, Event]] = []
        self.nodes: list[Event] = []  # cbs_node events, the constraint tree so far
        self.kinds = {event.get("event") for event in trace}
        self.last_expand: list[int | None] = [None]
        for i, event in enumerate(trace):
            self.last_expand.append(i if event.get("event") == "expand" else self.last_expand[-1])

    @property
    def end(self) -> int:
        return len(self.events)

    @property
    def current(self) -> Event | None:
        return self.events[self.t - 1] if self.t > 0 else None

    @property
    def current_expand(self) -> Event | None:
        i = self.last_expand[self.t]
        return self.events[i] if i is not None else None

    def seek(self, t: int) -> None:
        t = min(max(t, 0), self.end)
        while self.t < t:
            self.apply(self.events[self.t], undo=False)
            self.t += 1
        while self.t > t:
            self.t -= 1
            self.apply(self.events[self.t], undo=True)

    def apply(self, event: Event, undo: bool) -> None:
        kind = event.get("event")
        if kind == "expand":
            for cell, agent in event_cells(event):
                if undo:
                    self.expanded[cell].pop()
                    if not self.expanded[cell]:
                        del self.expanded[cell]
                else:
                    self.expanded.setdefault(cell, []).append(agent)
            self.expansions += -1 if undo else 1
        elif kind in LOG_EVENTS:
            if undo:
                self.log.pop()
            else:
                self.log.append((self.t, event))
            if kind == "cbs_node" and undo:
                self.nodes.pop()
            elif kind == "cbs_node":
                self.nodes.append(event)
