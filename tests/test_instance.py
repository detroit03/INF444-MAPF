from pathlib import Path

import pytest

from mapf.grid import Grid
from mapf.instance import Instance

INSTANCES = Path(__file__).resolve().parent.parent / "instances"


def test_text_round_trip():
    grid = Grid.from_rows(["....", ".@@.", "...."])
    instance = Instance(grid, ((0, 0), (2, 3)), ((2, 3), (0, 0)))
    assert Instance.from_text(instance.to_text()) == instance


def test_save_and_load(tmp_path):
    grid = Grid.from_rows(["...", "..."])
    instance = Instance(grid, ((0, 0),), ((1, 2),))
    file = tmp_path / "small.txt"
    instance.save(file)
    loaded = Instance.load(file)
    assert loaded.name == "small"
    assert (loaded.grid, loaded.starts, loaded.goals) == (grid, ((0, 0),), ((1, 2),))


def test_corridor_file_loads():
    instance = Instance.load(INSTANCES / "corridor.txt")
    assert instance.num_agents == 2
    assert instance.grid.height == 3 and instance.grid.width == 7


@pytest.mark.parametrize(
    "starts, goals",
    [
        (((0, 0), (0, 0)), ((1, 1), (1, 2))),  # shared start
        (((0, 0), (0, 1)), ((1, 1), (1, 1))),  # shared goal
        (((0, 1),), ((1, 1),)),                 # start on an obstacle
        (((0, 0),), ((5, 5),)),                 # goal outside the grid
        (((0, 0),), ()),                        # missing goal
    ],
)
def test_invalid_instances_are_rejected(starts, goals):
    grid = Grid.from_rows([".@.", "..."])
    with pytest.raises(ValueError):
        Instance(grid, starts, goals)


def test_truncated_file_is_rejected():
    with pytest.raises(ValueError):
        Instance.from_text("height 2\nwidth 2\nmap\n..\n")
