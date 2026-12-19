from pathlib import Path

from mapf.algorithms.independent import solve
from mapf.generator import generate_instance
from mapf.grid import Grid
from mapf.instance import Instance
from mapf.validate import Conflict, find_conflicts, validate

INSTANCES = Path(__file__).resolve().parent.parent / "instances"


def corridor():
    return Instance.load(INSTANCES / "corridor.txt")


def test_hand_made_corridor_solution_is_valid():
    # Agent 0 steps into the side pocket at t=4 and lets agent 1 pass.
    paths = [
        [(1, 0), (1, 1), (1, 2), (1, 3), (0, 3), (1, 3), (1, 4), (1, 5), (1, 6)],
        [(1, 6), (1, 5), (1, 4), (1, 4), (1, 3), (1, 2), (1, 1), (1, 0)],
    ]
    report = validate(corridor(), paths)
    assert report.valid, report


def test_independent_paths_collide_in_the_corridor():
    report = validate(corridor(), solve(corridor()).paths)
    assert not report.errors
    assert report.conflicts[0] == Conflict("vertex", (0, 1), 3, ((1, 3),))


def test_edge_conflict():
    paths = [[(0, 0), (0, 1)], [(0, 1), (0, 0)]]
    assert find_conflicts(paths) == [Conflict("edge", (0, 1), 0, ((0, 0), (0, 1)))]


def test_agent_waiting_on_its_goal_can_be_hit():
    paths = [[(0, 0), (0, 1)], [(1, 1), (1, 1), (0, 1)]]
    assert find_conflicts(paths) == [Conflict("vertex", (0, 1), 2, ((0, 1),))]


def test_following_is_allowed():
    paths = [[(0, 1), (0, 2)], [(0, 0), (0, 1)]]
    assert find_conflicts(paths) == []


def test_three_agents_on_one_cell_give_three_conflicts():
    paths = [[(0, 0), (1, 1)], [(1, 0), (1, 1)], [(1, 2), (1, 1)]]
    pairs = {c.agents for c in find_conflicts(paths)}
    assert pairs == {(0, 1), (0, 2), (1, 2)}


def test_path_errors_are_reported():
    grid = Grid.from_rows(["...", ".@.", "..."])
    instance = Instance(grid, ((0, 0), (2, 0)), ((0, 2), (2, 2)))
    paths = [
        [(0, 1), (0, 2)],                          # wrong start
        [(2, 0), (1, 0), (1, 1), (1, 2), (2, 2)],  # crosses the obstacle
    ]
    report = validate(instance, paths)
    assert report.errors == [
        "agent 0: starts at (0, 1), expected (0, 0)",
        "agent 1: blocked cell (1, 1) at t=2",
    ]
    assert not report.valid


def test_jump_and_wrong_end():
    grid = Grid.from_rows(["...."])
    instance = Instance(grid, ((0, 0),), ((0, 3),))
    report = validate(instance, [[(0, 0), (0, 2)]])
    assert any("jump" in e for e in report.errors)
    assert any("ends at" in e for e in report.errors)


def test_missing_paths():
    assert validate(corridor(), None).errors == ["no paths"]
    assert validate(corridor(), [[(1, 0)]]).errors == ["1 paths for 2 agents"]


def test_independent_a_star_paths_are_always_well_formed():
    for seed in range(30):
        instance = generate_instance(12, 12, 0.2, 6, seed)
        report = validate(instance, solve(instance).paths)
        assert not report.errors
