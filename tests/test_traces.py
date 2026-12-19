"""Real search traces of every solver, replayed by the interface."""

from pathlib import Path

import pytest

from mapf.algorithms import ALGORITHMS
from mapf.instance import Instance
from viz.trace_player import LOG_EVENTS, TracePlayer, describe, event_cells
from test_viz_player import make_app, pg  # noqa: F401

INSTANCES = Path(__file__).resolve().parent.parent / "instances"
FILES = ("corridor.txt", "demo_1_crossing.txt")


@pytest.mark.parametrize("name", sorted(ALGORITHMS))
@pytest.mark.parametrize("file", FILES)
def test_trace_plays_forward_and_back(name, file):
    instance = Instance.load(INSTANCES / file)
    result = ALGORITHMS[name](instance, record_trace=True)
    player = TracePlayer(instance, result.trace)
    player.seek(player.end)
    assert player.expansions == result.expanded
    assert len(player.log) == sum(e["event"] in LOG_EVENTS for e in result.trace)
    assert len(player.nodes) == sum(e["event"] == "cbs_node" for e in result.trace)
    assert all(instance.grid.is_free(cell) for cell in player.expanded)
    player.seek(0)
    assert player.expanded == {} and player.log == [] and player.nodes == [] and player.expansions == 0


@pytest.mark.parametrize("name", sorted(ALGORITHMS))
@pytest.mark.parametrize("file", FILES)
def test_events_follow_the_documented_format(name, file):
    instance = Instance.load(INSTANCES / file)
    for event in ALGORITHMS[name](instance, record_trace=True).trace:
        assert describe(event)
        if event["event"] == "expand":
            cells = event_cells(event)
            assert len(cells) == (instance.num_agents if name == "joint_astar" else 1)
            assert event["g"] >= 0 and event["h"] >= 0
        elif event["event"] == "constraint":
            assert {"agent", "cell", "time"} <= event.keys()
        elif event["event"] == "cbs_node":
            assert {"id", "cost", "conflicts"} <= event.keys()
            assert event["id"] == 0 or {"parent", "agent", "cell", "time"} <= event.keys()
        else:
            assert event["event"] in ("restart", "lns_round")


@pytest.mark.parametrize("index", range(len(ALGORITHMS)))
def test_search_mode_draws_every_solver(pg, tmp_path, index):
    app = make_app(tmp_path, dict(ALGORITHMS))
    app.key(pg.K_1 + index)
    app.key(pg.K_t)
    assert app.search is not None and app.search.end > 0
    surface = pg.Surface(app.window_size())
    for t in (0, app.search.end // 2, app.search.end):
        app.search.seek(t)
        app.draw(surface)
