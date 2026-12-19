import os
from pathlib import Path

import pygame
import pytest

from mapf.algorithms.independent import solve as independent
from mapf.grid import Grid
from mapf.instance import Instance
from mapf.result import Result
from mapf.validate import Conflict
from viz import draw
from viz.app import App
from viz.panel import Panel, RunSummary
from viz.player import MAX_SPEED, MIN_SPEED, STEP_SECONDS, Player

INSTANCES = Path(__file__).resolve().parent.parent / "instances"

# agent 0 waits in the side pocket while agent 1 passes: valid, SOC 15, makespan 8
POCKET = [
    [(1, 0), (1, 1), (1, 2), (1, 3), (0, 3), (1, 3), (1, 4), (1, 5), (1, 6)],
    [(1, 6), (1, 5), (1, 4), (1, 4), (1, 3), (1, 2), (1, 1), (1, 0)],
]


def corridor():
    return Instance.load(INSTANCES / "corridor.txt")


def pocket(instance, time_limit=60.0, record_trace=False):
    return Result("pocket", [list(p) for p in POCKET], success=True, expanded=5, runtime=0.002)


def make_app(tmp_path, algorithms=None, background=False):
    instance = corridor()
    panel = Panel(algorithms or {"independent": independent, "pocket": pocket})
    result = independent(instance)
    panel.summary = RunSummary.of(instance, result, panel.time_limit, "independent")
    return App(Player(instance, result), panel, tmp_path, background)


@pytest.fixture
def pg():
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    pygame.init()
    draw.font.cache_clear()
    return pygame


def pixel(surface, grid, cell, dx=3, dy=3):
    x0, y0 = draw.grid_origin(grid)
    size = draw.cell_size(grid)
    return tuple(surface.get_at((x0 + cell[1] * size + dx, y0 + cell[0] * size + dy)))[:3]


def corridor_player(speed=2.0):
    return Player(corridor(), independent(corridor()), speed)


def test_player_moves_from_starts_to_goals_within_bounds():
    player = corridor_player()
    assert player.positions() == list(player.instance.starts)
    assert player.end == 6
    player.step(20)
    assert player.t == 6 and player.positions() == list(player.instance.goals)
    player.step(-100)
    assert player.t == 0


def test_update_follows_the_speed_and_stops_at_the_end():
    player = corridor_player(speed=2.0)
    player.update(10)
    assert player.t == 0  # paused
    player.toggle()
    player.update(0.4)
    assert player.t == 0
    player.update(0.2)
    assert player.t == 1
    player.update(1.0)
    assert player.t == 3
    player.update(100)
    assert player.t == player.end and not player.playing
    player.toggle()
    assert player.playing and player.t == 0  # play from the end starts over


def test_step_and_reset_pause_playback():
    player = corridor_player()
    for action in (lambda: player.step(1), lambda: player.step(-1), player.reset):
        player.toggle()
        action()
        assert not player.playing
    assert player.t == 0


def test_speed_stays_within_bounds():
    player = corridor_player(speed=4.0)
    player.faster()
    assert player.speed == 8.0
    for _ in range(30):
        player.faster()
    assert player.speed == MAX_SPEED
    for _ in range(30):
        player.slower()
    assert player.speed == MIN_SPEED


def test_without_paths_nothing_moves():
    player = Player(corridor(), Result("none", None, success=False))
    player.toggle()
    player.step(3)
    assert (player.t, player.playing, player.positions(), player.conflicts) == (0, False, [], [])


def test_conflicts_are_shown_at_their_step():
    player = corridor_player()
    for t in range(player.end + 1):
        player.seek(t)
        expected = [Conflict("vertex", (0, 1), 3, ((1, 3),))] if t == 3 else []
        assert player.current_conflicts() == expected

    instance = Instance(Grid(1, 2), ((0, 0), (0, 1)), ((0, 1), (0, 0)))
    swap = Player(instance, Result("swap", [[(0, 0), (0, 1)], [(0, 1), (0, 0)]], success=True))
    assert swap.current_conflicts() == [Conflict("edge", (0, 1), 0, ((0, 0), (0, 1)))]
    swap.step(1)
    assert swap.current_conflicts() == []


def test_draw_play(pg):
    player = corridor_player()
    grid = player.instance.grid
    surface = pg.Surface(draw.window_size(grid, 1))
    draw.draw_play(draw.Canvas(surface), player)
    size = draw.cell_size(grid)
    assert pixel(surface, grid, (1, 3), size // 2, size // 4) == draw.FREE
    assert pixel(surface, grid, (0, 0), size // 2, size // 2) == draw.OBSTACLE
    for agent, cell in enumerate(player.positions()):
        # below the centre: the number is written on the centre
        assert pixel(surface, grid, cell, size // 2, size * 3 // 4) == draw.agent_color(agent)

    player.seek(3)
    player.update(1.0)
    draw.draw_play(draw.Canvas(surface), player)
    assert pixel(surface, grid, (1, 3), size // 2, 2) == draw.CONFLICT
    assert pixel(surface, grid, (1, 3), size // 2, size // 6) == draw.CONFLICT_FILL
    # both agents are on (1, 3): each one keeps a visible part of the cell
    shift = size // 5 + size // 8  # past the centre of each small circle, beside its number
    left = pixel(surface, grid, (1, 3), size // 2 - shift, size // 2)
    right = pixel(surface, grid, (1, 3), size // 2 + shift, size // 2)
    assert (left, right) == (draw.agent_color(0), draw.agent_color(1))
    assert draw.play_status(player)[:3] == [("t", "3/6"), ("SOC", "12"), ("makespan", "6")]

    # without a solution the agents wait on their starts
    draw.draw_play(draw.Canvas(surface), Player(corridor(), Result("none", None, success=False)))
    for agent, cell in enumerate(player.instance.starts):
        assert pixel(surface, grid, cell, size // 2, size * 3 // 4) == draw.agent_color(agent)


def test_narrow_map_is_centred_in_a_wide_enough_window():
    grid = corridor().grid
    size = draw.cell_size(grid)
    assert draw.window_size(grid, 1)[0] == draw.MIN_AREA + draw.PANEL_WIDTH
    x0, y0 = draw.grid_origin(grid)
    assert x0 == (draw.MIN_AREA - 7 * size) // 2
    assert draw.cell_at(grid, (x0 + 2 * size + 5, y0 + size + 5)) == (1, 2)
    assert draw.cell_at(grid, (x0 - 1, y0)) is None


def test_play_keys(pg, tmp_path):
    app = make_app(tmp_path)
    player = app.player
    app.key(pg.K_RIGHT)
    assert player.t == 1
    app.key(pg.K_LEFT)
    assert player.t == 0
    app.key(pg.K_RIGHT, pg.KMOD_SHIFT)
    assert player.t == player.end
    app.key(pg.K_r)
    app.key(pg.K_END)
    assert player.t == player.end
    app.key(pg.K_HOME)
    app.key(pg.K_UP)
    assert player.t == 0 and player.speed == 4.0
    app.key(pg.K_SPACE)
    assert player.playing
    assert not app.key(pg.K_q)


def test_demo_keys(pg, tmp_path):
    (tmp_path / "demo_1_test.txt").write_text((INSTANCES / "demo_1_crossing.txt").read_text())
    app = make_app(tmp_path)
    app.key(pg.K_F1)
    assert app.player.instance.name == "demo_1_test"
    assert len(app.player.current_conflicts()) == 0 and len(app.player.conflicts) == 6
    app.key(pg.K_F2)
    assert app.message == "instances/demo_2_*.txt not found" and app.error
    (tmp_path / "demo_3_broken.txt").write_text("height 3\n")
    app.key(pg.K_F3)
    assert app.message.startswith("cannot open demo_3_broken.txt")
    app.key(pg.K_F4)
    assert app.message == "instances/demo_4_*.txt not found"
    app.key(pg.K_e)
    app.editor.toggle_obstacle((1, 3))
    app.key(pg.K_F1)  # in the editor the file replaces the edited map
    assert app.editor.name == "demo_1_test" and (1, 3) not in app.editor.obstacles


def test_shown_time_slides_after_a_step_and_jumps_after_a_seek():
    player = corridor_player()
    player.step(1)
    player.update(STEP_SECONDS / 2)
    assert player.t == 1 and 0.4 < player.shown < 0.6
    player.update(1.0)
    assert player.shown == 1.0
    player.seek(5)
    player.update(0.0)
    assert player.shown == 5.0


def test_conflicts_are_shown_around_the_meeting(pg):
    player = corridor_player()
    player.shown = 2.6  # agents are still sliding towards (1, 3)
    assert [c.time for c in player.shown_conflicts()] == [3]
    player.shown = 3.6
    assert player.shown_conflicts() == []


def test_agents_are_drawn_between_cells(pg):
    player = corridor_player()
    grid = player.instance.grid
    size = draw.cell_size(grid)
    surface = pg.Surface(draw.window_size(grid, 1))
    player.shown = 0.5  # agent 0 halfway from (1, 0) to (1, 1)
    draw.draw_play(draw.Canvas(surface), player, paths=False)
    assert pixel(surface, grid, (1, 1), 0, size // 2 + 12) == draw.agent_color(0)
    assert pixel(surface, grid, (1, 0), 4, size // 2) == draw.FREE


def test_canvas_scales_units_to_pixels(pg):
    canvas = draw.Canvas(pg.Surface((200, 100)), 2.0)
    assert canvas.size == (100, 50)
    assert canvas.rect((10, 5, 20, 8)) == pg.Rect(20, 10, 40, 16)
    canvas.box((10, 5, 20, 8), draw.CONFLICT)
    assert tuple(canvas.surface.get_at((21, 11)))[:3] == draw.CONFLICT
    assert tuple(canvas.surface.get_at((19, 11)))[:3] != draw.CONFLICT
