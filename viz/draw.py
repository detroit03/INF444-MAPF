"""Drawing of the grid, the side panel and the comparison table, in window units."""

from __future__ import annotations

import colorsys
import math
from functools import cache, lru_cache
from pathlib import Path

import pygame

from mapf.grid import Cell, Grid
from viz.comparison import COLUMNS, Comparison
from viz.editor import PROMPTS, Editor
from viz.panel import Panel
from viz.player import Player
from viz.trace_player import TracePlayer, constraint_label, describe, event_cells
from viz.tree import branch, place

ASSETS = Path(__file__).resolve().parent / "assets"
FONT_FILES = {False: ASSETS / "IBMPlexSans-Regular.ttf", True: ASSETS / "IBMPlexSans-SemiBold.ttf"}

HEADER = 40
FOOTER = 52
PANEL_WIDTH = 240
MAX_CELL = 64
MAX_GRID = 576  # with title and menu bars the window must fit a 1280x720 projector
MIN_CELL = 8
MIN_AREA = 540  # width left of the panel
MAX_WIDTH = 1272  # window with the constraint tree, for a 1280 wide screen
MARGIN = 8
GAP = 8  # around the cards
LABEL_CELL = 28  # smallest cell with agent numbers
LINE = 22
PAD = 12
BUTTON = 22
FONT = 17
SMALL = 15
LOG_LINES = 4
SEARCH_ROWS = 3
SUMMARY_ROWS = 8
COLUMN_WIDTHS = (144, 84, 42, 78, 78, 74)  # sum must fit in MIN_AREA - 16 - 2 * PAD
NUMERIC = (2, 3, 4, 5)  # right-aligned table columns
PULSE_SECONDS = 1.2

BACKGROUND = (244, 245, 247)
CARD = (255, 255, 255)
BORDER = (222, 225, 230)
FREE = (255, 255, 255)
OBSTACLE = (72, 76, 84)
GRID_LINE = (226, 229, 234)
TEXT = (28, 31, 36)
HINT = (112, 118, 128)
INFO = (24, 128, 56)
CONFLICT = (214, 39, 40)
CONFLICT_FILL = (253, 210, 210)
CONFLICT_PULSE = (247, 150, 150)
SELECTED = (37, 99, 235)
SELECTED_FILL = (219, 232, 254)
EXPANDED = (205, 222, 245)
BEST = (24, 128, 56)
OKABE_ITO = [(0, 114, 178), (230, 159, 0), (0, 158, 115), (213, 94, 0),
             (86, 180, 233), (204, 121, 167), (176, 150, 0), (0, 0, 0)]  # mustard instead of yellow

HINTS = {
    "play": "space play/pause   left/right step   R restart   P paths   E edit   T search   "
            "C compare   Q quit",
    "search": "space play/pause   left/right event (Shift x10)   Home/End   up/down speed   "
              "V tree   T back   C compare",
    "edit": "click obstacle   S/G start/goal   right-click clear   N random   O open   "
            "Ctrl+S save   E play   T search",
}


@cache
def font(size: int, bold: bool = False) -> pygame.font.Font:
    try:
        return pygame.font.Font(FONT_FILES[bold], size)
    except (FileNotFoundError, OSError):
        return pygame.font.Font(None, round(size * 1.35))  # the default font runs small


@lru_cache(maxsize=4096)
def rendered(s: str, color: tuple, size: int, bold: bool) -> pygame.Surface:
    return font(size, bold).render(s, True, color)


def width(s: str, size: int = SMALL, bold: bool = False) -> int:
    return font(size, bold).size(s)[0]


def fit(s: str, room: float, size: int = SMALL, bold: bool = False) -> str:
    if width(s, size, bold) <= room:
        return s
    while s and width(s + "...", size, bold) > room:
        s = s[:-1]
    return s + "..."


def wrap(s: str, room: float, size: int = SMALL) -> list[str]:
    lines = [""]
    for word in s.split(" "):
        line = f"{lines[-1]} {word}" if lines[-1] else word
        if lines[-1] and width(line, size) > room:
            lines.append("   " + word)
        else:
            lines[-1] = line
    return [fit(line, room, size) for line in lines]


def agent_color(agent: int) -> tuple[int, int, int]:
    if agent < len(OKABE_ITO):
        return OKABE_ITO[agent]
    hue = (agent * 0.618) % 1.0  # golden ratio steps keep neighbours apart
    r, g, b = colorsys.hsv_to_rgb(hue, 0.75, 0.9)
    return int(r * 255), int(g * 255), int(b * 255)


def mix(a: tuple, b: tuple, f: float) -> tuple[int, int, int]:
    return tuple(round(x + (y - x) * f) for x, y in zip(a, b))


def light(color: tuple[int, int, int]) -> tuple[int, int, int]:
    return mix(color, FREE, 0.7)


def label_color(color: tuple[int, int, int]) -> tuple[int, int, int]:
    r, g, b = color
    return TEXT if 0.299 * r + 0.587 * g + 0.114 * b > 150 else FREE


class Canvas:
    """A surface with `scale` pixels per window unit; the only place where units become pixels."""

    def __init__(self, surface: pygame.Surface, scale: float = 1.0):
        self.surface = surface
        self.scale = scale

    @property
    def size(self) -> tuple[int, int]:
        return round(self.surface.get_width() / self.scale), round(self.surface.get_height() / self.scale)

    def px(self, v: float) -> int:
        return round(v * self.scale)

    def line_px(self, v: float) -> int:
        return max(1, round(v * self.scale))

    def point(self, p) -> tuple[int, int]:
        return self.px(p[0]), self.px(p[1])

    def rect(self, r) -> pygame.Rect:
        r = pygame.Rect(r)
        x, y = self.point(r.topleft)
        return pygame.Rect(x, y, self.px(r.right) - x, self.px(r.bottom) - y)

    def fill(self, color) -> None:
        self.surface.fill(color)

    def box(self, r, color, radius: float = 0, line: float = 0) -> None:
        pygame.draw.rect(self.surface, color, self.rect(r), self.line_px(line) if line else 0,
                         self.px(radius))

    def card(self, r) -> None:
        self.box(r, CARD, radius=8)
        self.box(r, BORDER, radius=8, line=1)

    def circle(self, center, radius: float, color, line: float = 0) -> None:
        pygame.draw.aacircle(self.surface, color, self.point(center), max(1, self.px(radius)),
                             self.line_px(line) if line else 0)

    def line(self, a, b, color, line: float = 1) -> None:
        pygame.draw.line(self.surface, color, self.point(a), self.point(b), self.line_px(line))

    def aaline(self, a, b, color, line: float = 1) -> None:
        pygame.draw.aaline(self.surface, color, self.point(a), self.point(b), self.line_px(line))

    def polyline(self, points, color, line: float) -> None:
        points = [self.point(p) for p in points]
        pygame.draw.lines(self.surface, color, False, points, self.line_px(line))
        for p in points:
            pygame.draw.circle(self.surface, color, p, self.line_px(line) // 2)

    def polygon(self, points, color) -> None:
        points = [self.point(p) for p in points]
        pygame.draw.polygon(self.surface, color, points)
        pygame.draw.aalines(self.surface, color, True, points)

    def text(self, s: str, pos, color=TEXT, size: int = SMALL, bold: bool = False,
             anchor: str = "midleft") -> float:
        """Draws s and returns its width in units."""
        image = rendered(s, color, self.px(size), bold)
        self.surface.blit(image, image.get_rect(**{anchor: self.point(pos)}))
        return image.get_width() / self.scale

    def blit(self, image: pygame.Surface, pos) -> None:
        self.surface.blit(image, self.point(pos))


def cell_size(grid: Grid) -> int:
    return max(MIN_CELL, min(MAX_CELL, MAX_GRID // max(grid.height, grid.width)))


def area_width(grid: Grid) -> int:
    return max(grid.width * cell_size(grid) + 2 * MARGIN, MIN_AREA)


def window_size(grid: Grid, algorithms: int, search: bool = False, tree: bool = False) -> tuple[int, int]:
    """With the tree the window takes the full width, the tree sits between grid and panel."""
    middle = max(grid.height * cell_size(grid), PanelLayout(0, 0, algorithms, search).bottom)
    width = MAX_WIDTH if tree else area_width(grid) + PANEL_WIDTH
    return width, HEADER + middle + FOOTER


def grid_origin(grid: Grid) -> tuple[int, int]:
    return (area_width(grid) - grid.width * cell_size(grid)) // 2, HEADER


def cell_at(grid: Grid, pos: tuple[int, int]) -> Cell | None:
    x0, y0 = grid_origin(grid)
    size = cell_size(grid)
    if pos[0] < x0 or pos[1] < y0:
        return None
    cell = ((pos[1] - y0) // size, (pos[0] - x0) // size)
    return cell if grid.in_bounds(cell) else None


class PanelLayout:
    def __init__(self, left: int, top: int, algorithms: int, search: bool = False):
        self.left = left
        self.x = left + GAP + PAD
        self.width = PANEL_WIDTH - 2 * (GAP + PAD)
        self.right = self.x + self.width
        card_x, card_width = left + GAP, PANEL_WIDTH - 2 * GAP
        y = start = top + GAP
        y += PAD
        self.title = y
        y += LINE + 4
        self.rows = [pygame.Rect(self.x - 6, y + i * LINE, self.width + 12, LINE)
                     for i in range(algorithms)]
        y += algorithms * LINE + 8
        self.limit = y
        self.plus = pygame.Rect(self.right - BUTTON, y, BUTTON, BUTTON)
        self.minus = pygame.Rect(self.plus.left - 64 - BUTTON, y, BUTTON, BUTTON)
        y += BUTTON + PAD
        self.cards = [pygame.Rect(card_x, start, card_width, y - start)]
        y += 6
        self.status = y
        y += LINE + 2
        start = y
        y += PAD
        self.block = y
        y += LINE + 4
        self.block_rows = y
        y += (SEARCH_ROWS if search else SUMMARY_ROWS) * LINE + PAD - 4
        self.cards.append(pygame.Rect(card_x, start, card_width, y - start))
        if search:
            y += GAP
            self.cards.append(pygame.Rect(card_x, y, card_width, 0))  # reaches the footer
            y += PAD
            self.log_title = y
            y += LINE + 4
            self.log = y
            y += LOG_LINES * LINE + PAD
        self.bottom = y + GAP - top

    def row_at(self, pos: tuple[int, int]) -> int | None:
        return next((i for i, row in enumerate(self.rows) if row.collidepoint(pos)), None)


def panel_layout(window: tuple[int, int], algorithms: int, search: bool = False) -> PanelLayout:
    return PanelLayout(window[0] - PANEL_WIDTH, HEADER, algorithms, search)


@lru_cache(maxsize=8)
def board_layer(height: int, width: int, obstacles: frozenset, size: int, scale: float) -> pygame.Surface:
    """Free cells, grid lines and obstacles: the part of the board that does not move."""
    canvas = Canvas(pygame.Surface((round(width * size * scale), round(height * size * scale))), scale)
    canvas.fill(FREE)
    for r in range(height):
        for c in range(width):
            canvas.box((c * size, r * size, size, size), GRID_LINE, line=0.5)
    inset = 1 if size >= 16 else 0
    for r, c in obstacles:
        cell = pygame.Rect(c * size, r * size, size, size).inflate(-2 * inset, -2 * inset)
        canvas.box(cell, OBSTACLE, radius=min(4, size // 6))
    return canvas.surface


class Board:
    def __init__(self, canvas: Canvas, grid: Grid):
        self.canvas = canvas
        self.grid = grid
        self.size = cell_size(grid)
        self.x0, self.y0 = grid_origin(grid)

    def rect(self, cell: Cell) -> pygame.Rect:
        r, c = cell
        return pygame.Rect(self.x0 + c * self.size, self.y0 + r * self.size, self.size, self.size)

    def cells(self, colors: dict[Cell, tuple[int, int, int]] | None = None) -> None:
        grid = self.grid
        self.canvas.blit(board_layer(grid.height, grid.width, frozenset(grid.obstacles), self.size,
                                     self.canvas.scale), (self.x0, self.y0))
        for cell, color in (colors or {}).items():
            self.canvas.box(self.rect(cell).inflate(-2, -2), color, radius=min(4, self.size // 6))

    def spot(self, cell: Cell, slot: int = 0, shared: int = 1) -> tuple[tuple[float, float], float]:
        """Centre and radius of an agent; agents on the same cell sit smaller, side by side."""
        x, y = self.rect(cell).center
        radius = self.size * 3 / 8
        if shared > 1:
            angle = math.pi + 2 * math.pi * slot / shared
            offset = self.size / 5 if shared == 2 else self.size / 4
            x, y = x + math.cos(angle) * offset, y + math.sin(angle) * offset
            radius = radius * 3 / 5 if shared == 2 else self.size / 6
        return (x, y), radius

    def spots(self, cells: list[Cell]) -> list[tuple[tuple[float, float], float]]:
        spots = []
        for agent, cell in enumerate(cells):
            same = [a for a, other in enumerate(cells) if other == cell]
            spots.append(self.spot(cell, same.index(agent), len(same)))
        return spots

    def agent(self, agent: int, center, radius: float, conflict: bool = False,
              arrived: bool = False) -> None:
        color = agent_color(agent)
        self.canvas.circle(center, radius, color)
        if arrived:
            self.canvas.circle(center, radius * 0.75, FREE, line=1.5)
        if conflict:
            self.canvas.circle(center, radius + 1, CONFLICT, line=max(2.5, radius / 4))
        if self.size >= LABEL_CELL and radius >= 8:
            self.canvas.text(str(agent), center, label_color(color), SMALL, True, "center")

    def goal(self, agent: int, cell: Cell) -> None:
        """A small flag in the top-right corner, above the agents so it stays visible."""
        box = self.rect(cell)
        side = max(4.0, self.size * 0.26)
        margin = max(1.0, self.size / 12)
        x, y = box.right - margin - side * 0.8, box.top + margin
        color = agent_color(agent)
        self.canvas.line((x, y), (x, y + side * 1.1), color, max(1.0, side / 7))
        self.canvas.polygon([(x, y), (x + side * 0.8, y + side * 0.3), (x, y + side * 0.6)], color)

    def path(self, agent: int, points: list) -> None:
        if len(points) > 1:
            self.canvas.polyline(points, mix(agent_color(agent), FREE, 0.35), max(1.5, self.size / 24))

    def outline(self, cell: Cell, color: tuple[int, int, int], line: float = 2.5) -> None:
        self.canvas.box(self.rect(cell), color, radius=min(4, self.size // 6), line=line)


def header(canvas: Canvas, mode: str, parts: list[tuple[str, str]]) -> None:
    y = HEADER / 2 + 2
    badge = width(mode, 12, True) + 14
    canvas.box((MARGIN, y - 11, badge, 22), SELECTED_FILL, radius=11)
    canvas.text(mode, (MARGIN + badge / 2, y), SELECTED, 12, True, "center")
    x = MARGIN + badge + 14
    for label, value in parts:
        if label:
            x += canvas.text(label, (x, y), HINT) + 5
        x += canvas.text(value, (x, y), TEXT, bold=True) + 18


def footer(canvas: Canvas, message: str, error: bool, line: str, prompt: bool = False) -> None:
    w, h = canvas.size
    top = h - FOOTER
    canvas.line((0, top), (w, top), BORDER)
    if message:
        canvas.text(message, (MARGIN + 4, top + 15), CONFLICT if error else INFO, bold=True)
    x, y = MARGIN + 4, top + 37
    if prompt:
        canvas.text(line, (x, y), TEXT, bold=True)
        return
    for item in line.split("   "):
        key, _, action = item.partition(" ")
        x += canvas.text(key, (x, y), TEXT, 14, True) + 4
        x += canvas.text(action, (x, y), HINT, 14) + 14


def play_status(player: Player) -> list[tuple[str, str]]:
    result = player.result
    if not result.paths:
        return [("", result.algorithm), ("", "time limit" if result.timed_out else "no solution")]
    return [("t", f"{player.t}/{player.end}"), ("SOC", str(result.soc)),
            ("makespan", str(result.makespan)), ("conflicts", str(len(player.conflicts))),
            ("", "playing" if player.playing else "paused")]


def search_status(search: TracePlayer, algorithm: str) -> list[tuple[str, str]]:
    if not search.events:
        return [("", f"{algorithm} recorded no trace events")]
    return [("event", f"{search.t}/{search.end}"), ("expanded", str(search.expansions)),
            ("speed", f"{search.speed:g} ev/s"), ("", "playing" if search.playing else "paused")]


def edit_status(editor: Editor) -> list[tuple[str, str]]:
    parts = [("", editor.name or "untitled"), ("size", f"{editor.height}x{editor.width}"),
             ("agents", str(editor.num_agents))]
    if editor.selected is not None:
        parts.append(("cell", f"{editor.selected[0]},{editor.selected[1]}"))
    return parts


def draw_play(canvas: Canvas, player: Player, pulse: float = 0.0, paths: bool = True) -> None:
    canvas.fill(BACKGROUND)
    header(canvas, "PLAY", play_status(player))
    board = Board(canvas, player.instance.grid)
    conflicts = player.shown_conflicts()
    cells = {cell for c in conflicts for cell in c.cells}
    board.cells(dict.fromkeys(cells, mix(CONFLICT_FILL, CONFLICT_PULSE, pulse)))
    for cell in cells:
        board.outline(cell, CONFLICT, max(3, board.size / 12))
    if not player.result.paths:
        for agent, start in enumerate(player.instance.starts):
            board.agent(agent, *board.spot(start))
        for agent, goal in enumerate(player.instance.goals):
            board.goal(agent, goal)
        return

    k = math.floor(player.shown)
    f = player.shown - k
    now, after = player.positions(k), player.positions(k + 1)
    spots = [((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f), ra + (rb - ra) * f)
             for (a, ra), (b, rb) in zip(board.spots(now), board.spots(after))]
    if paths:
        for agent, path in enumerate(player.result.paths):
            rest = [board.rect(cell).center for cell in path[k + 1:]]
            board.path(agent, [spots[agent][0]] + rest)
    in_conflict = {agent for c in conflicts for agent in c.agents}
    goals = player.instance.goals
    for agent, (center, radius) in enumerate(spots):
        arrived = now[agent] == after[agent] == goals[agent]
        board.agent(agent, center, radius, agent in in_conflict, arrived)
    for agent, goal in enumerate(goals):
        board.goal(agent, goal)


def draw_search(canvas: Canvas, search: TracePlayer, algorithm: str, tree: bool = False) -> None:
    canvas.fill(BACKGROUND)
    header(canvas, "SEARCH", search_status(search, algorithm))
    instance = search.instance
    board = Board(canvas, instance.grid)
    board.cells({cell: EXPANDED if agents[-1] is None else light(agent_color(agents[-1]))
                 for cell, agents in search.expanded.items()})
    for agent, start in enumerate(instance.starts):
        board.agent(agent, *board.spot(start))
    for agent, goal in enumerate(instance.goals):
        board.goal(agent, goal)
    event = search.current or {}
    cells = [cell for cell, _ in event_cells(event)]
    if "to" in event:
        cells.append(tuple(event["to"]))
    for cell in cells:
        if instance.grid.in_bounds(cell):
            board.outline(cell, TEXT if event["event"] == "expand" else CONFLICT)
    if tree:
        w, h = canvas.size
        left = area_width(instance.grid)
        draw_tree(canvas, search, pygame.Rect(left, HEADER + GAP, w - PANEL_WIDTH - GAP - left,
                                              h - HEADER - FOOTER - 2 * GAP))


def draw_tree(canvas: Canvas, search: TracePlayer, box: pygame.Rect) -> None:
    """The constraint tree so far: cost in the node, edge in the colour of the constrained agent."""
    canvas.card(box)
    nodes = search.nodes
    x, y = box.left + PAD, box.top + PAD + LINE / 2
    area = pygame.Rect(x, y + LINE / 2 + 8, box.width - 2 * PAD, box.height - 2 * (PAD + LINE + 8))
    placed = place(nodes, area.width, area.height)
    canvas.text("Constraint tree", (x, y), size=FONT, bold=True)
    canvas.text(f"{len(nodes)} nodes, depth {placed.depth}", (box.right - PAD, y), HINT, anchor="midright")
    tree_legend(canvas, box)

    points = {i: (area.left + px, area.top + py) for i, (px, py) in placed.points.items()}
    r = placed.radius
    dots = r < 5  # too dense for circles
    chosen = branch(nodes)
    for node in nodes[1:]:
        color = agent_color(node["agent"])
        ends = points[node["parent"]], points[node["id"]]
        if node["id"] in chosen:
            canvas.aaline(*ends, color, 2 if dots else 3.5)
        else:
            canvas.aaline(*ends, mix(color, CARD, 0.45), 1 if dots else 1.5)

    size = min(15, round(r))
    costs = r >= 9 and all(width(str(node["cost"]), size, True) <= 2 * r - 4 for node in nodes)
    for node in nodes:
        center = points[node["id"]]
        solved = node["conflicts"] == 0
        current = node is nodes[-1]
        if dots and (current or solved):
            canvas.circle(center, 5, BEST if solved else SELECTED)
            canvas.circle(center, 8, SELECTED if current else BEST, line=2)
        elif dots:
            canvas.circle(center, r, HINT)
        else:
            canvas.circle(center, r, BEST if solved else SELECTED_FILL if current else CARD)
            canvas.circle(center, r, SELECTED if current else BEST if solved else HINT,
                          line=3 if current else 1.5)
        if costs:
            canvas.text(str(node["cost"]), center, FREE if solved else TEXT, size, True, "center")

    # every constraint when the labels fit side by side, otherwise only those of the current node
    labelled = [node for node in nodes[1:] if node["id"] in chosen]
    if placed.dx >= 64 and all(width(constraint_label(node), 12) + 14 <= placed.dx for node in nodes[1:]):
        labelled = nodes[1:]
    if r >= 9 and placed.dy - 2 * r >= 20:
        for node in labelled:
            s = constraint_label(node)
            cx, cy = points[node["id"]]
            pill = pygame.Rect(0, 0, width(s, 12) + 10, 16)
            pill.center = (cx, cy - r - 11)
            pill.clamp_ip(area)
            canvas.box(pill, light(agent_color(node["agent"])), radius=8)
            canvas.text(s, pill.center, TEXT, 12, anchor="center")


def tree_legend(canvas: Canvas, box: pygame.Rect) -> None:
    x, y = box.left + PAD + 8, box.bottom - PAD - LINE / 2
    for fill, ring, name in ((SELECTED_FILL, SELECTED, "current"), (BEST, BEST, "solution"),
                             (CARD, HINT, "has conflicts")):
        canvas.circle((x, y), 7, fill)
        canvas.circle((x, y), 7, ring, line=2)
        x += canvas.text(name, (x + 13, y), HINT, 13) + 33
    canvas.text("edge colour = agent", (box.right - PAD, y), HINT, 13, anchor="midright")


def draw_editor(canvas: Canvas, editor: Editor) -> None:
    canvas.fill(BACKGROUND)
    header(canvas, "EDIT", edit_status(editor))
    board = Board(canvas, editor.grid)
    board.cells()
    for agent, start in enumerate(editor.starts):
        if start is not None:
            board.agent(agent, *board.spot(start))
    for agent, goal in enumerate(editor.goals):
        if goal is not None:
            board.goal(agent, goal)
    if editor.selected is not None:
        board.outline(editor.selected, SELECTED)


def prompt_line(editor: Editor) -> str:
    return f"{PROMPTS[editor.prompt.kind]}: {editor.prompt.text}_"


def search_rows(search: TracePlayer) -> list[tuple[str, str]]:
    """Rows of the search block; g and h belong to the last expanded cell."""
    event = search.current
    expand = search.current_expand or {}
    g, h = expand.get("g"), expand.get("h")
    cells = [cell for cell, _ in event_cells(expand)]
    where = " ".join(f"{r},{c}" for r, c in cells) or "-"
    if "cell" in expand and expand.get("agent") is not None:
        where += f" (agent {expand['agent']})"
    ghf = "- / - / -" if g is None or h is None else f"{g} / {h} / {g + h}"
    return [
        ("type", event["event"] if event else "-"),
        # short label: a joint state of five agents has to fit
        ("cells" if "cells" in expand else "cell", where),
        ("g / h / f", ghf),
    ]


def is_bad(label: str, value: str) -> bool:
    return ((label in ("success", "valid") and value == "no")
            or (label == "time limit hit" and value == "yes")
            or (label == "conflicts" and value not in ("0", "-")))


def value_rows(canvas: Canvas, layout: PanelLayout, values: list[tuple[str, str]], colors=None) -> None:
    for i, (label, value) in enumerate(values):
        y = layout.block_rows + i * LINE + LINE / 2
        canvas.text(label, (layout.x, y), HINT)
        room = layout.width - width(label) - 12
        color = colors[i] if colors else TEXT
        canvas.text(fit(value, room, bold=True), (layout.right, y), color, bold=True, anchor="midright")


def draw_panel(canvas: Canvas, panel: Panel, search: TracePlayer | None = None) -> PanelLayout:
    names = panel.names
    w, h = canvas.size
    layout = panel_layout((w, h), len(names), search is not None)
    canvas.line((layout.left, HEADER - 1), (layout.left, h - FOOTER), BORDER)
    for card in layout.cards:
        if card.height == 0:
            card = pygame.Rect(card.left, card.top, card.width, h - FOOTER - GAP - card.top)
        canvas.card(card)
    x = layout.x

    canvas.text("Algorithm", (x, layout.title + LINE / 2), size=FONT, bold=True)
    keys = f"keys 1-{min(len(names), 9)}"
    canvas.text(keys, (layout.right, layout.title + LINE / 2), HINT, 13, anchor="midright")
    for i, (name, row) in enumerate(zip(names, layout.rows)):
        chosen = name == panel.selected
        if chosen:
            canvas.box(row, SELECTED_FILL, radius=6)
        key = str(i + 1) if i < 9 else " "
        canvas.text(key, (row.left + 8, row.centery), SELECTED if chosen else HINT, bold=True)
        canvas.text(fit(name, layout.width - 24), (row.left + 28, row.centery),
                    TEXT if chosen else HINT, bold=chosen)

    canvas.text("Time limit", (x, layout.plus.centery), HINT)
    for button, glyph in ((layout.minus, "-"), (layout.plus, "+")):
        canvas.box(button, CARD, radius=6)
        canvas.box(button, BORDER, radius=6, line=1)
        canvas.text(glyph, button.center, TEXT, FONT, True, "center")
    canvas.text(f"{panel.time_limit:g} s", ((layout.minus.right + layout.plus.left) / 2, layout.plus.centery),
                TEXT, bold=True, anchor="center")
    if panel.status:
        canvas.text(fit(panel.status, layout.width + PAD), (layout.left + GAP + 4, layout.status + LINE / 2),
                    INFO, bold=True)

    if search is not None:
        draw_search_block(canvas, search, layout)
    elif panel.summary is not None:
        canvas.text("Last run", (x, layout.block + LINE / 2), size=FONT, bold=True)
        canvas.text(fit(panel.summary.algorithm, layout.width - 80, 13), (layout.right, layout.block + LINE / 2),
                    HINT, 13, anchor="midright")
        values = panel.summary.rows()
        value_rows(canvas, layout, values, [CONFLICT if is_bad(*row) else TEXT for row in values])
    return layout


def draw_search_block(canvas: Canvas, search: TracePlayer, layout: PanelLayout) -> None:
    x = layout.x
    canvas.text("Search", (x, layout.block + LINE / 2), size=FONT, bold=True)
    value_rows(canvas, layout, search_rows(search))

    title = ("Restarts" if "restart" in search.kinds else
             "LNS rounds" if "lns_round" in search.kinds else "Constraints / nodes")
    canvas.text(title, (x, layout.log_title + LINE / 2), size=FONT, bold=True)
    canvas.text(str(len(search.log)), (layout.right, layout.log_title + LINE / 2), HINT, 13, anchor="midright")
    room = (canvas.size[1] - FOOTER - PAD - layout.log) // LINE
    blocks = []  # newest last, as many as fit
    for t, event in reversed(search.log):
        lines = wrap(describe(event), layout.width)
        if len(lines) > room:
            break
        room -= len(lines)
        blocks.append((lines, t == search.t - 1))
    y = layout.log + LINE / 2
    for lines, latest in reversed(blocks):
        for line in lines:
            canvas.text(line, (x, y), TEXT if latest else HINT)
            y += LINE


def draw_table(canvas: Canvas, comparison: Comparison, area: int) -> pygame.Rect:
    """Covers the grid, `area` units wide."""
    instance = comparison.instance
    h = canvas.size[1]
    canvas.box((0, HEADER, area, h - HEADER - FOOTER), BACKGROUND)
    rows = comparison.rows
    box = pygame.Rect(GAP, HEADER + GAP, area - 2 * GAP, (len(rows) + 3) * LINE + 2 * PAD + 4)
    canvas.card(box)

    x, y = box.left + PAD, box.top + PAD + LINE / 2
    title = (f"{instance.name or 'map'} {instance.grid.height}x{instance.grid.width}, "
             f"{instance.num_agents} agents, limit {comparison.time_limit:g} s")
    canvas.text(fit(title, box.width - 2 * PAD, FONT, True), (x, y), size=FONT, bold=True)
    progress = "C or Esc to close" if comparison.done else f"{comparison.finished}/{len(rows)} done"
    canvas.text(progress, (x, y + LINE), HINT)

    top = box.top + PAD + 2 * LINE + 4
    best = comparison.best_soc()
    for r, cells in enumerate([list(COLUMNS)] + [row.cells() for row in rows]):
        row = rows[r - 1] if r else None
        cy = top + r * LINE + LINE / 2
        cx = x
        for c, (value, column) in enumerate(zip(cells, COLUMN_WIDTHS)):
            color = HINT if row is None else TEXT
            if row is not None and c == 1:
                if value in ("no", "time limit", "no solution", "error"):
                    color = CONFLICT
                elif row.state != "done":
                    color = HINT
            elif row is not None and c == 2 and row.summary and row.summary.valid \
                    and row.summary.soc == best:
                color = BEST
            value = fit(value, column - 8, bold=c == 0 and row is not None)
            if c in NUMERIC:
                canvas.text(value, (cx + column - 8, cy), color, anchor="midright")
            else:
                canvas.text(value, (cx, cy), color, bold=c == 0 and row is not None)
            cx += column
        if row is None:
            canvas.line((x, top + LINE + 1), (box.right - PAD, top + LINE + 1), BORDER)
    return box
