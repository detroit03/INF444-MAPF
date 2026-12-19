import pytest

from mapf.generator import generate_instance
from mapf.instance import Instance
from viz import draw
from viz.editor import Editor, EditorError, parse_settings
from test_viz_player import corridor, make_app, pg, pixel  # noqa: F401


def empty(tmp_path):
    return Editor(3, 4, directory=tmp_path)


def test_obstacles_toggle_but_not_on_starts_or_goals(tmp_path):
    editor = empty(tmp_path)
    editor.toggle_obstacle((1, 2))
    assert editor.obstacles == {(1, 2)}
    editor.toggle_obstacle((1, 2))
    assert editor.obstacles == set()
    editor.place("start", (0, 0))
    editor.place("goal", (2, 3))
    for cell in ((0, 0), (2, 3)):
        with pytest.raises(EditorError, match="start or goal"):
            editor.toggle_obstacle(cell)


def test_agents_are_numbered_in_placement_order(tmp_path):
    editor = empty(tmp_path)
    editor.place("goal", (2, 3))  # a goal first also creates agent 0
    editor.place("start", (0, 0))
    editor.place("start", (0, 1))
    editor.select((2, 2))
    editor.place("goal")          # on the selected cell
    assert editor.starts == [(0, 0), (0, 1)]
    assert editor.goals == [(2, 3), (2, 2)]
    editor.place("start", (2, 2))  # a start may share a cell with a goal


@pytest.mark.parametrize("cell, message", [
    (None, "point at a cell"),
    ((1, 1), "obstacle"),
    ((0, 0), r"\(0,0\) is already the start of agent 0"),
])
def test_bad_starts_are_refused(tmp_path, cell, message):
    editor = empty(tmp_path)
    editor.toggle_obstacle((1, 1))
    editor.place("start", (0, 0))
    editor.select((9, 9))  # outside: nothing selected
    with pytest.raises(EditorError, match=message):
        editor.place("start", cell)
    assert editor.starts == [(0, 0)]


def test_clear_drops_empty_agents_and_refills_gaps(tmp_path):
    editor = empty(tmp_path)
    for col in range(3):
        editor.place("start", (0, col))
        editor.place("goal", (2, col))
    editor.clear((0, 0))
    assert editor.starts == [None, (0, 1), (0, 2)]  # agent 0 keeps its goal
    editor.clear((2, 0))
    assert editor.starts == [(0, 1), (0, 2)] and editor.goals == [(2, 1), (2, 2)]
    editor.clear((0, 1))
    editor.place("start", (1, 1))
    assert editor.starts == [(1, 1), (0, 2)]


def test_to_instance(tmp_path):
    assert Editor.from_instance(corridor(), tmp_path).to_instance() == corridor()
    editor = empty(tmp_path)
    with pytest.raises(EditorError, match="no agents"):
        editor.to_instance()
    editor.place("start", (0, 0))
    with pytest.raises(EditorError, match="agent 0 has no goal"):
        editor.to_instance()


def test_save_and_load(tmp_path):
    editor = Editor.from_instance(corridor(), tmp_path)
    assert editor.save("copy") == tmp_path / "copy.txt"
    assert editor.name == "copy"
    other = empty(tmp_path)
    other.load("copy.txt")
    assert (other.grid, other.starts, other.name) == (corridor().grid, list(corridor().starts), "copy")


def test_bad_file_names_and_files(tmp_path):
    editor = Editor.from_instance(corridor(), tmp_path)
    for name in ("../x", "sub/x", ".hidden", "  "):
        with pytest.raises(EditorError, match="file name only"):
            editor.save(name)
    with pytest.raises(EditorError, match="not found"):
        editor.load("missing")
    (tmp_path / "broken.txt").write_text("height 3\n")
    with pytest.raises(EditorError, match="cannot open"):
        editor.load("broken")
    assert editor.to_instance() == corridor()


def test_generate(tmp_path):
    editor = empty(tmp_path)
    editor.generate("8 10 0.1 3 7")
    assert editor.to_instance() == generate_instance(8, 10, 0.1, 3, 7)
    assert editor.settings == "8 10 0.1 3 7"
    with pytest.raises(EditorError):
        editor.generate("2 2 0 3 0")  # 6 free cells needed
    assert editor.height == 8


@pytest.mark.parametrize("text", ["", "8 8 0.2 3", "8 8 x 3 0", "0 8 0.2 3 0",
                                  "8 8 1.0 3 0", "8 8 0.2 0 0", "101 8 0.2 3 0"])
def test_bad_generator_settings(text):
    with pytest.raises(EditorError):
        parse_settings(text)


def test_prompts(tmp_path):
    (tmp_path / "corridor.txt").write_text("keep me")
    editor = Editor.from_instance(corridor(), tmp_path)
    editor.open_prompt("save")
    assert editor.prompt.text == "corridor"
    with pytest.raises(EditorError, match="Enter again"):
        editor.submit()
    editor.prompt.text = "other"  # a new name is saved at once
    editor.submit()
    assert (tmp_path / "corridor.txt").read_text() == "keep me"

    editor.open_prompt("save")
    editor.prompt.text = "corridor"
    with pytest.raises(EditorError):
        editor.submit()
    assert editor.submit() == "saved corridor.txt"
    assert Instance.load(tmp_path / "corridor.txt").grid == corridor().grid

    editor.open_prompt("generate")
    assert editor.prompt.text == editor.settings
    editor.prompt.text = "oops"
    with pytest.raises(EditorError):
        editor.submit()
    assert editor.prompt is not None  # stays open after a mistake


def test_edit_mode_and_back(pg, tmp_path):
    app = make_app(tmp_path)
    app.key(pg.K_e)
    assert app.editor.to_instance() == corridor()
    app.editor.toggle_obstacle((0, 3))
    app.key(pg.K_e)
    assert app.editor is None
    assert (0, 3) in app.player.instance.grid.obstacles

    app.key(pg.K_e)
    app.editor.place("start", (1, 3))
    app.key(pg.K_e)
    assert app.editor is not None and app.message == "agent 2 has no goal"


def test_mouse_in_the_editor(pg, tmp_path):
    app = make_app(tmp_path)
    app.key(pg.K_e)
    x0, y0 = draw.grid_origin(app.grid)
    size = draw.cell_size(app.grid)
    pos = (x0 + 2 * size + 5, y0 + size + 5)  # cell (1, 2)
    app.mouse(pos)
    assert app.editor.selected == (1, 2)
    app.mouse(pos, 1)
    assert (1, 2) in app.editor.obstacles
    app.mouse(pos, 1)
    app.key(pg.K_s)
    assert app.editor.starts[-1] == (1, 2)
    app.mouse(pos, 1)
    assert "start or goal" in app.message
    app.mouse(pos, 1, pg.KMOD_CTRL)  # same as a right click
    assert (1, 2) not in app.editor.starts and (1, 2) not in app.editor.obstacles


def test_prompt_keys(pg, tmp_path):
    app = make_app(tmp_path)
    app.key(pg.K_e)
    app.key(pg.K_s, pg.KMOD_CTRL)
    assert app.typing
    app.key(pg.K_e)  # typed, not a mode switch
    app.key(pg.K_q)
    app.text("_v2")
    app.key(pg.K_BACKSPACE)
    app.text("2")
    app.key(pg.K_RETURN)
    assert (tmp_path / "corridor_v2.txt").exists()
    assert app.message == "saved corridor_v2.txt" and not app.error

    app.key(pg.K_n)
    assert app.editor.prompt.kind == "generate"
    assert app.key(pg.K_ESCAPE)  # closes the prompt, not the window
    assert not app.typing
    app.key(pg.K_o)
    app.editor.prompt.text = "missing"
    app.key(pg.K_RETURN)
    assert app.typing and app.error


def test_warning_is_drawn_and_fades(pg, tmp_path):
    app = make_app(tmp_path)
    app.key(pg.K_e)
    app.key(pg.K_g)  # nothing selected
    surface = pg.Surface(app.window_size())
    app.draw(surface)
    top = surface.get_height() - draw.FOOTER
    colours = {tuple(surface.get_at((x, y)))[:3] for x in range(300) for y in range(top, top + 22)}
    assert draw.CONFLICT in colours
    app.update(3.1)
    assert app.message == ""
