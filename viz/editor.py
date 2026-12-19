"""Map editor: obstacles, starts and goals, files and random maps."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from mapf.generator import generate_instance
from mapf.grid import Cell, Grid
from mapf.instance import Instance

DIRECTORY = Path(__file__).resolve().parent.parent / "instances"
MAX_SIDE = 100
SETTINGS = "height width density agents seed"
PROMPTS = {
    "save": "Save as (in instances/)",
    "open": "Open (from instances/)",
    "generate": f"Random map ({SETTINGS})",
}


class EditorError(ValueError):
    pass


def parse_settings(text: str) -> tuple[int, int, float, int, int]:
    parts = text.split()
    try:
        height, width, density, agents, seed = parts
        height, width, agents, seed = int(height), int(width), int(agents), int(seed)
        density = float(density)
    except ValueError:
        raise EditorError(f"expected 5 numbers: {SETTINGS}") from None
    if not (1 <= height <= MAX_SIDE and 1 <= width <= MAX_SIDE):
        raise EditorError(f"height and width must be between 1 and {MAX_SIDE}")
    if not 0 <= density < 1:
        raise EditorError("density must be in [0, 1)")
    if agents < 1:
        raise EditorError("at least one agent is required")
    return height, width, density, agents, seed


@dataclass
class Prompt:
    kind: str
    text: str
    confirm: str | None = None  # file name to overwrite on the next Enter


class Editor:
    """Agents get numbers in placement order: a start goes to the first agent without one."""

    def __init__(self, height: int, width: int, obstacles=(), starts=(), goals=(),
                 name: str = "", directory: Path = DIRECTORY):
        self.height = height
        self.width = width
        self.obstacles: set[Cell] = set(obstacles)
        self.starts: list[Cell | None] = list(starts)
        self.goals: list[Cell | None] = list(goals)
        self.name = name
        self.directory = Path(directory)
        self.selected: Cell | None = None
        self.prompt: Prompt | None = None
        self.settings = "16 16 0.2 6 0"

    @classmethod
    def from_instance(cls, instance: Instance, directory: Path = DIRECTORY) -> Editor:
        editor = cls(1, 1, directory=directory)
        editor.set_instance(instance)
        return editor

    def set_instance(self, instance: Instance) -> None:
        self.height, self.width = instance.grid.height, instance.grid.width
        self.obstacles = set(instance.grid.obstacles)
        self.starts = list(instance.starts)
        self.goals = list(instance.goals)
        self.name = instance.name
        self.selected = None

    @property
    def grid(self) -> Grid:
        return Grid(self.height, self.width, self.obstacles)

    @property
    def num_agents(self) -> int:
        return len(self.starts)

    def select(self, cell: Cell | None) -> None:
        inside = cell is not None and 0 <= cell[0] < self.height and 0 <= cell[1] < self.width
        self.selected = cell if inside else None

    def toggle_obstacle(self, cell: Cell) -> None:
        if cell in self.obstacles:
            self.obstacles.remove(cell)
        elif cell in self.starts or cell in self.goals:
            raise EditorError(f"{fmt(cell)} has a start or goal, right click to clear it")
        else:
            self.obstacles.add(cell)

    def place(self, kind: str, cell: Cell | None = None) -> None:
        cells = self.starts if kind == "start" else self.goals
        cell = cell if cell is not None else self.selected
        if cell is None:
            raise EditorError(f"point at a cell to place a {kind}")
        if cell in self.obstacles:
            raise EditorError(f"{fmt(cell)} is an obstacle")
        if cell in cells:
            raise EditorError(f"{fmt(cell)} is already the {kind} of agent {cells.index(cell)}")
        if None not in cells:
            self.starts.append(None)
            self.goals.append(None)
        cells[cells.index(None)] = cell

    def clear(self, cell: Cell | None = None) -> None:
        """Removes the start and goal on the cell; agents left with neither are dropped."""
        for cells in (self.starts, self.goals):
            if cell is not None and cell in cells:
                cells[cells.index(cell)] = None
        pairs = [(s, g) for s, g in zip(self.starts, self.goals) if (s, g) != (None, None)]
        self.starts = [s for s, _ in pairs]
        self.goals = [g for _, g in pairs]

    def to_instance(self) -> Instance:
        if not self.starts:
            raise EditorError("no agents: press S and G to place a start and a goal")
        for agent, (start, goal) in enumerate(zip(self.starts, self.goals)):
            if start is None or goal is None:
                raise EditorError(f"agent {agent} has no {'start' if start is None else 'goal'}")
        return Instance(self.grid, tuple(self.starts), tuple(self.goals), self.name)

    def path_for(self, name: str) -> Path:
        name = name.strip()
        if not name or "/" in name or "\\" in name or name.startswith("."):
            raise EditorError("give a file name only, without folders")
        return self.directory / (name if name.endswith(".txt") else name + ".txt")

    def save(self, name: str) -> Path:
        instance = self.to_instance()
        path = self.path_for(name)
        self.directory.mkdir(parents=True, exist_ok=True)
        instance.save(path)
        self.name = path.stem
        return path

    def load(self, name: str) -> Path:
        path = self.path_for(name)
        if not path.exists():
            raise EditorError(f"{path.name} not found")
        try:
            self.set_instance(Instance.load(path))
        except ValueError as error:
            raise EditorError(f"cannot open {path.name}: {error}") from None
        return path

    def generate(self, text: str) -> Instance:
        settings = parse_settings(text)
        try:
            instance = generate_instance(*settings)
        except ValueError as error:
            raise EditorError(str(error)) from None
        self.settings = text
        self.set_instance(instance)
        return instance

    def open_prompt(self, kind: str) -> None:
        self.prompt = Prompt(kind, self.settings if kind == "generate" else self.name)

    def submit(self) -> str:
        """Runs the prompt and returns a message; on EditorError the prompt stays open."""
        prompt = self.prompt
        if prompt.kind == "save":
            path = self.path_for(prompt.text)
            if path.exists() and prompt.confirm != prompt.text:
                prompt.confirm = prompt.text
                raise EditorError(f"{path.name} already exists, press Enter again to overwrite it")
            message = f"saved {self.save(prompt.text).name}"
        elif prompt.kind == "open":
            message = f"opened {self.load(prompt.text).name}"
        else:
            message = f"generated {self.generate(prompt.text).name}"
        self.prompt = None
        return message


def fmt(cell: Cell) -> str:
    return f"({cell[0]},{cell[1]})"
