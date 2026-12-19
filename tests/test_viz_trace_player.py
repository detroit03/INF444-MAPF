import json

import pytest

from mapf.algorithms import ALGORITHMS
from mapf.algorithms.cbs import solve as cbs
from mapf.algorithms.independent import solve as independent
from mapf.instance import Instance
from viz import draw
from viz.trace_player import TracePlayer, describe
from test_viz_player import INSTANCES, corridor, make_app, pg, pixel  # noqa: F401

# shaped like a CBS run: low-level expands, a constraint, high-level nodes,
# one cell expanded twice and an unknown event
FAKE_TRACE = [
    {"event": "cbs_node", "id": 0, "cost": 12, "conflicts": 1},
    {"event": "expand", "agent": 0, "cell": (1, 0), "g": 0, "h": 6},
    {"event": "expand", "agent": 0, "cell": (1, 1), "g": 1, "h": 5},
    {"event": "constraint", "agent": 1, "cell": (1, 3), "time": 3},
    {"event": "expand", "agent": 1, "cell": (1, 6), "g": 0, "h": 6},
    {"event": "expand", "agent": 0, "cell": (1, 1), "g": 1, "h": 5},
    {"event": "note", "text": "anything else"},
    {"event": "cbs_node", "id": 1, "cost": 13, "conflicts": 0, "parent": 0, "agent": 1, "cell": (1, 3),
     "time": 3},
]


def fake(trace=FAKE_TRACE):
    return TracePlayer(corridor(), trace, speed=4.0)


def fake_cbs(instance, time_limit=60.0, record_trace=False):
    result = independent(instance)
    result.algorithm = "fake_cbs"
    result.trace = [dict(e) for e in FAKE_TRACE] if record_trace else []
    return result


def state(player):
    return (player.t, {c: list(a) for c, a in player.expanded.items()}, player.expansions,
            list(player.log), list(player.nodes), player.current, player.current_expand)


def test_events_build_the_state():
    player = fake()
    assert (player.current, player.current_expand, player.expanded, player.log) == (None, None, {}, [])
    player.seek(5)
    assert player.expanded == {(1, 0): [0], (1, 1): [0], (1, 6): [1]}
    assert player.expansions == 3
    player.seek(6)
    assert player.expanded[(1, 1)] == [0, 0]  # expanded twice
    player.seek(8)
    assert [t for t, _ in player.log] == [0, 3, 7]
    assert [e["event"] for _, e in player.log] == ["cbs_node", "constraint", "cbs_node"]
    assert [e["id"] for e in player.nodes] == [0, 1]


def test_g_and_h_come_from_the_last_expand():
    player = fake()
    player.seek(4)  # the constraint
    assert player.current["event"] == "constraint"
    assert player.current_expand == FAKE_TRACE[2]
    rows = dict(draw.search_rows(player))
    assert rows == {"type": "constraint", "cell": "1,1 (agent 0)", "g / h / f": "1 / 5 / 6"}
    assert dict(draw.search_rows(fake()))["g / h / f"] == "- / - / -"


def test_rewinding_gives_the_same_state_as_a_fresh_replay():
    player = fake()
    for target in (8, 6, 2, 7, 0, 5, 3, 1, 4):
        player.seek(target)
        fresh = fake()
        fresh.seek(target)
        assert state(player) == state(fresh)
    player.seek(8)
    while player.t > 0:
        player.step(-1)
        fresh = fake()
        fresh.seek(player.t)
        assert state(player) == state(fresh)


def test_json_trace_and_empty_trace():
    player = fake(json.loads(json.dumps(FAKE_TRACE)))  # cells become lists
    player.seek(8)
    assert set(player.expanded) == {(1, 0), (1, 1), (1, 6)}
    player.seek(0)
    assert player.expanded == {}
    empty = fake([])
    empty.toggle()
    empty.step(1)
    assert (empty.t, empty.playing) == (0, False)


def test_joint_expands_paint_every_agent_cell():
    # joint A* expands a state with one cell per agent
    trace = [
        {"event": "expand", "cells": [(1, 0), (1, 6)], "g": 0, "h": 12},
        {"event": "expand", "cells": [[1, 1], [1, 5]], "g": 2, "h": 8},  # as read from JSON
    ]
    player = fake(trace)
    player.seek(2)
    assert player.expanded == {(1, 0): [0], (1, 6): [1], (1, 1): [0], (1, 5): [1]}
    assert player.expansions == 2
    assert dict(draw.search_rows(player))["cells"] == "1,1 1,5"
    assert dict(draw.search_rows(player))["g / h / f"] == "2 / 8 / 10"
    player.seek(1)
    assert set(player.expanded) == {(1, 0), (1, 6)}
    assert describe(trace[0]) == "expand cells=1,0 1,6 g=0 h=12"


def test_playback_speed():
    player = fake()  # 4 events per second
    player.toggle()
    player.update(0.2)
    assert player.t == 0
    player.update(0.1)
    assert player.t == 1
    player.update(100)
    assert player.t == 8 and not player.playing


def test_describe():
    assert describe(FAKE_TRACE[3]) == "constraint a1 (1,3) t=3"
    assert describe(FAKE_TRACE[0]) == "node 0: cost 12, 1 conflict"
    assert describe(FAKE_TRACE[7]) == "node 1: cost 13, solution"
    edge = {"event": "constraint", "agent": 0, "cell": [1, 2], "to": [1, 3], "time": 3}
    assert describe(edge) == "constraint a0 (1,2)>(1,3) t=3"
    assert describe({"event": "restart", "attempt": 1, "order": [2, 0, 1], "cost": 39}) == "order 2 0 1: cost 39"
    assert describe({"event": "restart", "attempt": 0, "order": [0, 1], "cost": None}) == "order 0 1: no solution"
    assert describe({"event": "lns_round", "round": 0, "cost": 39}) == "first plan: cost 39"
    assert describe({"event": "lns_round", "round": 1, "agents": [4, 0], "cost": 35}) == "replan 4 0: cost 35"
    assert describe(FAKE_TRACE[6]) == "note text=anything else"


@pytest.mark.parametrize("name", list(ALGORITHMS))
def test_real_traces(name):
    instance = Instance.load(INSTANCES / "demo_1_crossing.txt")
    result = ALGORITHMS[name](instance, record_trace=True)
    player = TracePlayer(instance, result.trace)
    player.seek(player.end)
    assert player.expansions == sum(e["event"] == "expand" for e in result.trace)
    painted = {agent for agents in player.expanded.values() for agent in agents}
    assert painted == set(range(len(instance.starts)))
    player.seek(0)
    assert (player.expanded, player.expansions, player.log) == ({}, 0, [])


def test_edge_constraint_outlines_both_cells(pg, tmp_path):
    app = make_app(tmp_path, {"cbs": cbs})
    app.key(pg.K_t)
    edge = next(i for i, e in enumerate(app.search.events) if "to" in e)
    app.search.seek(edge + 1)
    surface = pg.Surface(app.window_size())
    app.draw(surface)
    event = app.search.current
    for cell in (event["cell"], event["to"]):
        assert pixel(surface, app.grid, cell, 1, 1) == draw.CONFLICT


def test_search_mode(pg, tmp_path):
    app = make_app(tmp_path, {"independent": independent, "fake_cbs": fake_cbs})
    app.key(pg.K_t)
    assert app.search.events == app.player.result.trace
    app.key(pg.K_UP)
    speed = app.search.speed
    app.key(pg.K_2)  # another algorithm is traced too
    assert app.search.events == FAKE_TRACE and app.search.speed == speed
    app.key(pg.K_RIGHT, pg.KMOD_SHIFT)
    assert app.search.t == 8
    app.key(pg.K_LEFT)
    app.key(pg.K_HOME)
    assert app.search.t == 0
    app.key(pg.K_END)
    assert app.search.t == 8
    app.key(pg.K_t)
    assert app.search is None


def test_t_from_the_editor(pg, tmp_path):
    app = make_app(tmp_path)
    app.key(pg.K_e)
    app.editor.place("start", (0, 3))
    app.key(pg.K_t)
    assert app.search is None and "no goal" in app.message
    app.editor.clear((0, 3))
    app.editor.toggle_obstacle((0, 3))
    app.key(pg.K_t)
    assert app.editor is None and (0, 3) in app.search.instance.grid.obstacles
    app.key(pg.K_e)
    assert app.editor is not None and app.search is None


def test_draw_search(pg, tmp_path):
    app = make_app(tmp_path, {"fake_cbs": fake_cbs})
    app.key(pg.K_t)
    app.search.seek(5)
    surface = pg.Surface(app.window_size())
    app.draw(surface)
    grid = app.grid
    assert pixel(surface, grid, (1, 1), 6, 6) == draw.light(draw.agent_color(0))
    assert pixel(surface, grid, (1, 2), 6, 6) == draw.FREE
    assert pixel(surface, grid, (1, 6), 1, 1) == draw.TEXT  # current cell outline
    app.search.seek(1)
    app.draw(surface)
    assert pixel(surface, grid, (1, 1), 6, 6) == draw.FREE

    layout = draw.panel_layout(app.window_size(), 1, search=True)
    room = (app.window_size()[1] - draw.FOOTER - draw.PAD - layout.log) // draw.LINE
    assert room >= draw.LOG_LINES
    assert "recorded no trace" in draw.search_status(fake([]), "x")[0][1]


@pytest.mark.parametrize("name", ["cbs", "prioritized_restarts", "lns"])
def test_log_lines_fit_the_panel(pg, name):
    instance = Instance.load(INSTANCES / "demo_3_cbs.txt")
    trace = ALGORITHMS[name](instance, record_trace=True).trace
    player = TracePlayer(instance, trace)
    player.seek(player.end)
    room = draw.PANEL_WIDTH - 2 * (draw.GAP + draw.PAD)
    assert player.log and all(draw.width(describe(event)) <= room for _, event in player.log)


def test_tree_key(pg, tmp_path):
    app = make_app(tmp_path, {"independent": independent, "cbs": cbs})
    narrow = app.window_size()
    app.key(pg.K_t)
    app.key(pg.K_v)
    assert not app.tree and "no constraint tree" in app.message
    app.key(pg.K_2)
    app.key(pg.K_v)
    assert app.tree and app.window_size()[0] == draw.MAX_WIDTH
    surface = pg.Surface(app.window_size())
    for t in (0, app.search.end // 2, app.search.end):
        app.search.seek(t)
        app.draw(surface)
    solution = app.search.nodes[-1]
    assert solution["conflicts"] == 0
    left, right = draw.area_width(app.grid), draw.MAX_WIDTH - draw.PANEL_WIDTH
    colours = {tuple(surface.get_at((x, y)))[:3] for x in range(left, right)
               for y in range(draw.HEADER, surface.get_height() - draw.FOOTER)}
    assert {draw.BEST, draw.SELECTED, draw.agent_color(solution["agent"])} <= colours
    app.key(pg.K_1)  # no tree in this trace: the window is narrow again
    assert app.window_size()[0] == narrow[0]
    app.key(pg.K_2)
    app.key(pg.K_v)
    assert not app.tree and app.window_size()[0] == narrow[0]


def test_long_log_lines_wrap(pg):
    s = "4. constraint agent=1 cell=1,3 time=3"
    lines = draw.wrap(s, 150)
    assert len(lines) > 1 and all(draw.font(draw.SMALL).size(line)[0] <= 150 for line in lines)
    assert " ".join(line.strip() for line in lines) == s
