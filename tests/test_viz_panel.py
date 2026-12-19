import threading

import pytest

from mapf.algorithms import ALGORITHMS
from mapf.algorithms.independent import solve as independent
from mapf.grid import Grid
from mapf.result import Result
from viz import draw
from viz.panel import TIME_LIMITS, Panel, RunSummary, duration
from test_viz_player import corridor, make_app, pg, pocket  # noqa: F401


def gives_up(instance, time_limit=60.0, record_trace=False):
    return Result("gives_up", None, success=False, timed_out=True)


def broken(instance, time_limit=60.0, record_trace=False):
    raise RuntimeError("boom")


def test_lists_the_registry_and_new_algorithms():
    assert Panel(ALGORITHMS).names == list(ALGORITHMS)
    registry = {"independent": independent}
    panel = Panel(registry)
    registry["later"] = gives_up
    assert panel.names == ["independent", "later"]
    assert panel.select(1) and panel.selected == "later"
    assert not panel.select(2) and not panel.select(-1)
    assert panel.selected == "later"


def test_time_limit_steps():
    panel = Panel(ALGORITHMS)
    assert panel.time_limit == 10.0
    panel.longer()
    assert panel.time_limit == 20.0
    for _ in range(20):
        panel.shorter()
    assert panel.time_limit == TIME_LIMITS[0]
    for _ in range(20):
        panel.longer()
    assert panel.time_limit == TIME_LIMITS[-1]
    odd = Panel(ALGORITHMS, time_limit=7.0)  # off the list: next value of the list
    odd.longer()
    assert odd.time_limit == 10.0


def test_run_passes_time_limit_and_trace():
    seen = []

    def spy(instance, time_limit=60.0, record_trace=False):
        seen.append((time_limit, record_trace))
        return pocket(instance)

    _, summary = Panel({"spy": spy}, time_limit=2.0).run(corridor(), trace=True)
    assert seen == [(2.0, True)]
    assert (summary.algorithm, summary.time_limit) == ("spy", 2.0)


def test_summaries():
    instance = corridor()
    rows = dict(RunSummary.of(instance, independent(instance), 10.0, "independent").rows())
    assert (rows["valid"], rows["SOC"], rows["conflicts"]) == ("no", "12", "1")
    assert dict(RunSummary.of(instance, pocket(instance), 10.0, "pocket").rows()) == {
        "success": "yes", "valid": "yes", "SOC": "15", "makespan": "8",
        "expanded": "5", "time": "2.0 ms", "conflicts": "0", "time limit hit": "no",
    }
    assert duration(2336.31) == "2.34 s"
    rows = dict(RunSummary.of(instance, gives_up(instance), 1.0, "gives_up").rows())
    assert (rows["success"], rows["valid"], rows["SOC"], rows["time limit hit"]) == ("no", "-", "-", "yes")
    # a broken path is not valid, but its swap is still counted
    bad = Result("bad", [[(1, 0), (1, 1)], [(1, 1), (1, 0)]], success=True)
    summary = RunSummary.of(instance, bad, 1.0, "bad")
    assert (summary.valid, summary.conflicts) == (False, 1)


def test_digits_select_and_solve(pg, tmp_path):
    app = make_app(tmp_path)
    app.key(pg.K_2)
    assert app.player.result.algorithm == "pocket"
    assert app.panel.summary.valid and app.panel.status == ""
    app.key(pg.K_KP1)
    assert app.panel.selected == "independent"
    app.key(pg.K_9)  # no such algorithm
    assert app.panel.selected == "independent"
    app.key(pg.K_e)
    app.key(pg.K_2)  # in the editor: only selects
    assert app.editor is not None and app.panel.status == "press E to solve, T to search"


def test_time_limit_keys_and_panel_clicks(pg, tmp_path):
    app = make_app(tmp_path)
    app.key(pg.K_EQUALS)
    assert app.panel.time_limit == 20.0
    app.key(pg.K_MINUS)
    layout = draw.panel_layout(app.window_size(), 2)
    app.mouse(layout.minus.center, 1)
    assert app.panel.time_limit == 5.0
    app.mouse(layout.plus.center, 1)
    assert app.panel.time_limit == 10.0
    app.key(pg.K_4, pg.KMOD_SHIFT, "+")  # Turkish Q keyboard
    assert app.panel.time_limit == 20.0 and app.panel.selected == "independent"
    app.key(pg.K_KP_MULTIPLY)
    assert app.panel.time_limit == 30.0
    app.mouse(layout.rows[1].center, 3)  # right click does nothing
    assert app.panel.selected == "independent"
    app.mouse(layout.rows[1].center, 1)
    assert app.player.result.algorithm == "pocket"


def test_failing_solver_keeps_the_previous_solution(pg, tmp_path):
    app = make_app(tmp_path, {"independent": independent, "broken": broken})
    before = app.player
    app.key(pg.K_2)
    assert app.player is before and app.panel.status == "error: boom"


def test_background_solve_keeps_the_window_working(pg, tmp_path):
    release = threading.Event()

    def slow(instance, time_limit=60.0, record_trace=False):
        release.wait(5)
        return pocket(instance)

    app = make_app(tmp_path, {"independent": independent, "slow": slow}, background=True)
    app.key(pg.K_2)
    assert app.busy and app.panel.status == "solving with slow..."
    app.update(0.1)
    app.key(pg.K_RIGHT)  # playback still works
    assert app.player.t == 1
    app.key(pg.K_1)      # a new solve does not start
    assert app.panel.selected == "slow"
    assert not app.key(pg.K_q)
    release.set()
    app.wait()
    assert not app.busy and app.player.result.algorithm == "pocket"


@pytest.mark.parametrize("height, width", [(3, 7), (7, 7), (16, 16), (8, 40)])
def test_every_solver_fits_a_720p_screen(pg, height, width):
    grid = Grid(height, width)
    count = len(ALGORITHMS)
    for search, tree in ((False, False), (True, False), (True, True)):
        w, h = draw.window_size(grid, count, search, tree)
        assert w <= 1280 and h <= draw.HEADER + draw.MAX_GRID + draw.FOOTER
        assert draw.panel_layout((w, h), count, search).bottom <= h - draw.HEADER - draw.FOOTER
    layout = draw.panel_layout(draw.window_size(grid, count), count)
    for name in ALGORITHMS:
        assert draw.width(name, bold=True) <= layout.width - 24
        assert draw.width(name, bold=True) <= draw.COLUMN_WIDTHS[0] - 8
        assert draw.width(name, 13) <= layout.width - 80


def test_draw_panel(pg, tmp_path):
    app = make_app(tmp_path)
    surface = pg.Surface(app.window_size())
    layout = draw.draw_panel(draw.Canvas(surface), app.panel)
    valid = [(x, y) for x in range(layout.x, layout.right)
             for y in range(layout.block_rows + draw.LINE, layout.block_rows + 2 * draw.LINE)]
    assert draw.CONFLICT in {tuple(surface.get_at(p))[:3] for p in valid}  # "no"
    row = layout.rows[0]
    assert tuple(surface.get_at((row.left + 2, row.centery)))[:3] == draw.SELECTED_FILL
