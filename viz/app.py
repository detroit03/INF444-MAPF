"""Pygame window: modes, input and the main loop. Keys are listed in README.md."""

from __future__ import annotations

import math
import queue
import threading
from pathlib import Path

import pygame

from mapf.grid import Grid
from mapf.instance import Instance
from viz import draw
from viz.comparison import Comparison, compare
from viz.editor import DIRECTORY, Editor, EditorError
from viz.panel import Panel
from viz.player import Player
from viz.trace_player import TracePlayer

FPS = 60
BUSY_FPS = 10  # the worker thread shares the GIL with drawing
MESSAGE_SECONDS = 3.0

DIGITS = {getattr(pygame, f"K_{d}"): d - 1 for d in range(1, 10)}
DIGITS.update({getattr(pygame, f"K_KP{d}"): d - 1 for d in range(1, 10)})
SHORTER = {pygame.K_MINUS, pygame.K_KP_MINUS, "-"}
# characters too: on a Turkish Q keyboard + is Shift+4
LONGER = {pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS, pygame.K_KP_MULTIPLY, "+", "=", "*"}


class App:
    """One worker thread at a time; it only queues results, update() applies them."""

    def __init__(self, player: Player, panel: Panel, directory: Path = DIRECTORY,
                 background: bool = True):
        self.player = player
        self.panel = panel
        self.directory = Path(directory)
        self.background = background
        self.editor: Editor | None = None
        self.search: TracePlayer | None = None
        self.comparison: Comparison | None = None
        self.show_table = False
        self.show_paths = True
        self.show_tree = False
        self.clock = 0.0
        self.message = ""
        self.error = False
        self.message_left = 0.0
        self.results: queue.Queue = queue.Queue()
        self.worker: threading.Thread | None = None

    @property
    def busy(self) -> bool:
        return self.worker is not None and self.worker.is_alive()

    @property
    def typing(self) -> bool:
        return self.editor is not None and self.editor.prompt is not None

    @property
    def grid(self) -> Grid:
        return self.editor.grid if self.editor else self.player.instance.grid

    @property
    def tree(self) -> bool:
        return self.show_tree and self.search is not None and "cbs_node" in self.search.kinds

    def window_size(self) -> tuple[int, int]:
        return draw.window_size(self.grid, len(self.panel.names), self.search is not None, self.tree)

    def title(self) -> str:
        name = self.editor.name if self.editor else self.player.instance.name
        return f"MAPF - {name or 'untitled'}"

    def notify(self, message: str, error: bool = True) -> None:
        self.message, self.error, self.message_left = message, error, MESSAGE_SECONDS

    def start(self, job, *args) -> None:
        if self.background:
            self.worker = threading.Thread(target=job, args=args, daemon=True)
            self.worker.start()
        else:
            job(*args)
            self.collect()

    def wait(self) -> None:
        if self.worker is not None:
            self.worker.join()
        self.collect()

    def collect(self) -> None:
        while not self.results.empty():
            message = self.results.get()
            if message[0] == "solved":
                self.show_solution(*message[1:])
            elif message[0] == "failed":
                self.panel.status = f"error: {message[1]}"
            else:
                self.comparison.apply(message)

    def solve(self, instance: Instance, trace: bool = False) -> None:
        if self.busy:
            self.notify("still working, please wait")
            return
        self.player.playing = False
        self.panel.status = f"solving with {self.panel.selected}..."
        self.start(self.solve_job, instance, trace)

    def solve_job(self, instance: Instance, trace: bool) -> None:
        try:
            result, summary = self.panel.run(instance, trace)
            self.results.put(("solved", instance, result, summary, trace))
        except Exception as error:  # a broken solver must not leave the window busy
            self.results.put(("failed", str(error)))

    def show_solution(self, instance, result, summary, trace) -> None:
        self.panel.status = ""
        self.panel.summary = summary
        self.player = Player(instance, result, self.player.speed)
        self.editor = None
        if trace:
            speed = self.search.speed if self.search else 16.0
            self.search = TracePlayer(instance, result.trace, speed)
        else:
            self.search = None

    def edited(self) -> Instance | None:
        try:
            return self.editor.to_instance()
        except EditorError as error:
            self.notify(str(error))
            return None

    def current(self) -> Instance | None:
        return self.edited() if self.editor else self.player.instance

    def toggle_edit(self) -> None:
        if self.editor is None:
            self.player.playing = False
            self.search = None
            self.editor = Editor.from_instance(self.player.instance, self.directory)
        elif instance := self.edited():
            self.solve(instance)

    def toggle_search(self) -> None:
        if self.search is not None:
            self.search = None
        elif instance := self.current():
            self.solve(instance, trace=True)

    def toggle_tree(self) -> None:
        if "cbs_node" in self.search.kinds:
            self.show_tree = not self.show_tree
        else:
            self.notify("no constraint tree, pick a CBS solver")

    def toggle_table(self) -> None:
        if self.show_table or (self.comparison and not self.comparison.done):
            self.show_table = not self.show_table
            return
        if self.busy:
            self.notify("still working, please wait")
            return
        instance = self.current()
        if instance is None:
            return
        algorithms = dict(self.panel.algorithms)
        self.comparison = Comparison(instance, list(algorithms), self.panel.time_limit)
        self.show_table = True
        self.start(compare, instance, algorithms, self.panel.time_limit, self.results.put)

    def choose(self, index: int) -> None:
        if self.busy:
            self.notify("still working, please wait")
        elif self.panel.select(index):
            if self.editor:
                self.panel.status = "press E to solve, T to search"
            else:
                self.solve(self.player.instance, trace=self.search is not None)

    def open_demo(self, number: int) -> None:
        paths = sorted(self.directory.glob(f"demo_{number}_*.txt"))
        if not paths:
            self.notify(f"instances/demo_{number}_*.txt not found")
            return
        try:
            instance = Instance.load(paths[0])
        except ValueError as error:  # a broken file must not close the window during a demo
            self.notify(f"cannot open {paths[0].name}: {error}")
            return
        if self.editor:
            self.editor.set_instance(instance)
            self.notify(f"opened {paths[0].name}", error=False)
        else:
            self.solve(instance, trace=self.search is not None)

    def key(self, key: int, mod: int = 0, char: str = "") -> bool:
        """Handles a key press; returns False when the window should close."""
        if self.typing:
            self.prompt_key(key)
        elif key == pygame.K_ESCAPE and self.show_table:
            self.show_table = False
        elif key in (pygame.K_ESCAPE, pygame.K_q):
            return False
        elif key == pygame.K_c:
            self.toggle_table()
        elif key == pygame.K_p and self.editor is None:
            self.show_paths = not self.show_paths
        elif key == pygame.K_v and self.search is not None:
            self.toggle_tree()
        elif self.busy:
            if self.editor is None:
                self.playback_key(self.search or self.player, key, mod)
        elif key == pygame.K_e:
            self.toggle_edit()
        elif key == pygame.K_t:
            self.toggle_search()
        elif char in SHORTER or key in SHORTER:
            self.panel.shorter()
        elif char in LONGER or key in LONGER:
            self.panel.longer()
        elif key in DIGITS:
            self.choose(DIGITS[key])
        elif pygame.K_F1 <= key <= pygame.K_F4:
            self.open_demo(key - pygame.K_F1 + 1)
        elif self.editor:
            self.editor_key(key, mod)
        else:
            self.playback_key(self.search or self.player, key, mod)
        return True

    def playback_key(self, playback, key: int, mod: int) -> None:
        jump = 10 if mod & pygame.KMOD_SHIFT else 1
        if key == pygame.K_SPACE:
            playback.toggle()
        elif key == pygame.K_RIGHT:
            playback.step(jump)
        elif key == pygame.K_LEFT:
            playback.step(-jump)
        elif key in (pygame.K_r, pygame.K_HOME):
            playback.reset()
        elif key == pygame.K_END:
            playback.step(playback.end)
        elif key == pygame.K_UP:
            playback.faster()
        elif key == pygame.K_DOWN:
            playback.slower()

    def editor_key(self, key: int, mod: int) -> None:
        editor = self.editor
        try:
            if key == pygame.K_s and mod & (pygame.KMOD_CTRL | pygame.KMOD_META):
                editor.open_prompt("save")
            elif key == pygame.K_s:
                editor.place("start")
            elif key == pygame.K_g:
                editor.place("goal")
            elif key in (pygame.K_DELETE, pygame.K_BACKSPACE):
                editor.clear(editor.selected)
            elif key == pygame.K_o:
                editor.open_prompt("open")
            elif key == pygame.K_n:
                editor.open_prompt("generate")
        except EditorError as error:
            self.notify(str(error))

    def prompt_key(self, key: int) -> None:
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            try:
                self.notify(self.editor.submit(), error=False)
            except EditorError as error:
                self.notify(str(error))
        elif key == pygame.K_ESCAPE:
            self.editor.prompt = None
        elif key == pygame.K_BACKSPACE:
            self.editor.prompt.text = self.editor.prompt.text[:-1]

    def text(self, chars: str) -> None:
        if self.typing:
            self.editor.prompt.text += chars

    def mouse(self, pos: tuple[int, int], button: int | None = None, mod: int = 0) -> None:
        """Mouse move (button None) or click (1 left, 3 right, Ctrl+left is right)."""
        if button == 1 and mod & pygame.KMOD_CTRL:
            button = 3
        layout = draw.panel_layout(self.window_size(), len(self.panel.names), self.search is not None)
        if pos[0] >= layout.left:
            if button == 1 and not self.busy:
                self.panel_click(layout, pos)
            return
        if self.editor is None or self.show_table or self.busy or self.typing:
            return
        cell = draw.cell_at(self.grid, pos)
        self.editor.select(cell)
        try:
            if cell is not None and button == 1:
                self.editor.toggle_obstacle(cell)
            elif cell is not None and button == 3:
                self.editor.clear(cell)
        except EditorError as error:
            self.notify(str(error))

    def panel_click(self, layout: draw.PanelLayout, pos: tuple[int, int]) -> None:
        index = layout.row_at(pos)
        if index is not None:
            self.choose(index)
        elif layout.minus.collidepoint(pos):
            self.panel.shorter()
        elif layout.plus.collidepoint(pos):
            self.panel.longer()

    def update(self, dt: float) -> None:
        self.clock += dt
        self.collect()
        if self.message_left > 0:
            self.message_left -= dt
            if self.message_left <= 0:
                self.message = ""
        if self.editor is None:
            (self.search or self.player).update(dt)

    def draw(self, surface: pygame.Surface, scale: float = 1.0) -> None:
        canvas = draw.Canvas(surface, scale)
        if self.editor:
            draw.draw_editor(canvas, self.editor)
        elif self.search:
            algorithm = self.panel.summary.algorithm if self.panel.summary else self.panel.selected
            draw.draw_search(canvas, self.search, algorithm, self.tree)
        else:
            pulse = (1 - math.cos(2 * math.pi * self.clock / draw.PULSE_SECONDS)) / 2
            draw.draw_play(canvas, self.player, pulse, self.show_paths)
        draw.draw_panel(canvas, self.panel, self.search)
        if self.show_table:
            draw.draw_table(canvas, self.comparison, draw.area_width(self.grid))
        if self.typing:
            draw.footer(canvas, self.message, self.error, draw.prompt_line(self.editor), prompt=True)
        else:
            mode = "edit" if self.editor else "search" if self.search else "play"
            draw.footer(canvas, self.message, self.error, draw.HINTS[mode])


def run(player: Player, panel: Panel) -> None:
    app = App(player, panel)
    pygame.init()
    draw.font.cache_clear()
    draw.rendered.cache_clear()
    try:
        size = app.window_size()
        window = pygame.Window(app.title(), size, pygame.WINDOWPOS_CENTERED, allow_high_dpi=True)
        title = app.title()
        pygame.key.start_text_input()
        opened = False  # the key that opened a prompt also sends its text, which is dropped
        clock = pygame.time.Clock()
        running = True
        while running:
            dt = clock.tick(BUSY_FPS if app.busy else FPS) / 1000
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    typing = app.typing
                    running = app.key(event.key, event.mod, event.unicode) and running
                    opened = app.typing and not typing
                elif event.type == pygame.TEXTINPUT:
                    if not opened:
                        app.text(event.text)
                    opened = False
                elif event.type == pygame.MOUSEMOTION:
                    app.mouse(event.pos)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
                    app.mouse(event.pos, event.button, pygame.key.get_mods())
            app.update(dt)
            if app.title() != title:
                title = window.title = app.title()
            if app.window_size() != size:
                x, y = window.position
                grown = app.window_size()[0] - size[0]
                size = window.size = app.window_size()
                window.position = (x - grown // 2, y)  # grows to both sides, the tree view is as wide as the screen
            # on a high DPI screen the surface has more pixels than the window has units
            surface = window.get_surface()
            app.draw(surface, surface.get_width() / size[0])
            window.flip()
    finally:
        pygame.quit()
