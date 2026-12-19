import threading

from mapf.algorithms import ALGORITHMS
from mapf.algorithms.independent import solve as independent
from mapf.result import Result
from viz import draw
from viz.comparison import Comparison, compare
from test_viz_panel import broken, gives_up
from test_viz_player import corridor, make_app, pg, pocket  # noqa: F401


def run(algorithms, time_limit=10.0):
    table = Comparison(corridor(), list(algorithms), time_limit)
    messages = []
    compare(corridor(), algorithms, time_limit, messages.append)
    for message in messages:
        table.apply(message)
    return table, messages


def test_runs_each_algorithm_in_turn_and_survives_errors():
    seen = []

    def spy(instance, time_limit=60.0, record_trace=False):
        seen.append((instance, time_limit, record_trace))
        return pocket(instance)

    table, messages = run({"spy": spy, "broken": broken, "pocket": pocket}, 2.5)
    assert [m[:2] for m in messages] == [("start", "spy"), ("done", "spy"), ("start", "broken"),
                                         ("error", "broken"), ("start", "pocket"), ("done", "pocket")]
    assert seen == [(corridor(), 2.5, False)]
    assert table.done and table.row("broken").outcome() == "error"
    assert run(ALGORITHMS)[0].done


def test_rows_fill_one_by_one():
    table = Comparison(corridor(), ["independent", "pocket"], 10.0)
    messages = []
    compare(corridor(), {"independent": independent, "pocket": pocket}, 10.0, messages.append)
    assert [row.cells() for row in table.rows] == [["independent", "waiting", "", "", "", ""],
                                                   ["pocket", "waiting", "", "", "", ""]]
    table.apply(messages[0])
    assert table.row("independent").outcome() == "running..."
    table.apply(messages[1])
    assert table.finished == 1 and not table.done
    assert table.row("independent").cells()[:5] == ["independent", "no", "12", "6", "14"]
    for message in messages[2:]:
        table.apply(message)
    assert table.row("pocket").cells() == ["pocket", "yes", "15", "8", "5", "2.0 ms"]
    assert table.best_soc() == 15  # independent has 12 but is not valid


def test_outcomes_without_a_solution():
    def unsolvable(instance, time_limit=60.0, record_trace=False):
        return Result("unsolvable", None, success=False)

    table, _ = run({"gives_up": gives_up, "unsolvable": unsolvable})
    assert table.row("gives_up").cells()[:4] == ["gives_up", "time limit", "-", "-"]
    assert table.row("unsolvable").outcome() == "no solution"
    assert table.best_soc() is None


def test_c_runs_all_and_esc_closes(pg, tmp_path):
    app = make_app(tmp_path)
    app.key(pg.K_MINUS)
    app.key(pg.K_c)
    assert app.show_table and app.comparison.done
    assert [row.outcome() for row in app.comparison.rows] == ["no", "yes"]
    assert {row.summary.time_limit for row in app.comparison.rows} == {5.0}
    first = app.comparison
    app.key(pg.K_c)
    assert not app.show_table
    app.key(pg.K_c)  # runs a fresh comparison
    assert app.comparison is not first
    assert app.key(pg.K_ESCAPE) and not app.show_table
    assert not app.key(pg.K_ESCAPE)


def test_compares_the_edited_map(pg, tmp_path):
    app = make_app(tmp_path)
    app.key(pg.K_e)
    app.editor.place("start", (0, 3))
    app.key(pg.K_c)
    assert app.comparison is None and "no goal" in app.message
    app.editor.clear((0, 3))
    app.editor.toggle_obstacle((0, 3))
    app.key(pg.K_c)
    assert (0, 3) in app.comparison.instance.grid.obstacles and app.editor is not None
    x0, y0 = draw.grid_origin(app.grid)
    size = draw.cell_size(app.grid)
    app.mouse((x0 + 2 * size + 5, y0 + size + 5), 1)  # the table covers the grid
    assert (1, 2) not in app.editor.obstacles


def test_background_comparison_fills_row_by_row(pg, tmp_path):
    gates = {"first": threading.Event(), "second": threading.Event()}

    def gated(name):
        def solver(instance, time_limit=60.0, record_trace=False):
            gates[name].wait(5)
            return pocket(instance)
        return solver

    app = make_app(tmp_path, {"first": gated("first"), "second": gated("second")}, background=True)
    app.key(pg.K_c)

    def settle(state):
        for _ in range(500):
            app.update(0)
            if app.comparison.row("first").state == state:
                return
            threading.Event().wait(0.01)

    settle("running")
    assert app.comparison.row("second").state == "waiting"
    app.key(pg.K_RIGHT)
    assert app.player.t == 1  # the window keeps working
    app.key(pg.K_2)
    assert app.panel.selected == "first"  # no solve while comparing
    app.key(pg.K_c)
    app.key(pg.K_c)  # hides and shows the running table, no restart
    assert app.show_table
    gates["first"].set()
    settle("done")
    assert not app.comparison.done
    gates["second"].set()
    app.wait()
    assert app.comparison.done and not app.busy


def test_no_comparison_while_solving(pg, tmp_path):
    release = threading.Event()

    def slow(instance, time_limit=60.0, record_trace=False):
        release.wait(5)
        return pocket(instance)

    app = make_app(tmp_path, {"independent": independent, "slow": slow}, background=True)
    app.key(pg.K_2)
    app.key(pg.K_c)
    assert app.comparison is None and app.message == "still working, please wait"
    release.set()
    app.wait()


def test_draw_table(pg, tmp_path):
    app = make_app(tmp_path, {"independent": independent, "pocket": pocket, "broken": broken})
    app.key(pg.K_c)
    surface = pg.Surface(app.window_size())
    app.draw(surface)
    box = draw.draw_table(draw.Canvas(surface), app.comparison, draw.area_width(app.grid))
    assert box.right <= surface.get_width() - draw.PANEL_WIDTH
    assert sum(draw.COLUMN_WIDTHS) <= box.width - 2 * draw.PAD
    colours = {tuple(surface.get_at((x, y)))[:3]
               for x in range(box.left, box.right, 2) for y in range(box.top, box.bottom, 2)}
    assert draw.CONFLICT in colours and draw.BEST in colours
