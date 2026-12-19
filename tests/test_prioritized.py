import random
from pathlib import Path

from mapf.algorithms import ALGORITHMS
from mapf.algorithms.independent import solve as independent
from mapf.algorithms.prioritized import ORDERS, orders, solve, solve_restarts
from mapf.generator import generate_instance
from mapf.grid import Grid
from mapf.instance import Instance
from mapf.validate import validate

INSTANCES = Path(__file__).resolve().parent.parent / "instances"


def pocket_corridor():
    return Grid.from_rows(["@@.@", "...."])


def test_registered():
    assert ALGORITHMS["prioritized"] is solve


def test_uses_pocket():
    instance = Instance(pocket_corridor(), ((1, 0), (1, 3)), ((1, 3), (1, 0)))
    result = solve(instance)
    assert validate(instance, result.paths).valid
    assert result.soc == 3 + 5


def test_order_matters():
    # agents swapped: agent 0 doesn't yield
    instance = Instance(pocket_corridor(), ((1, 3), (1, 0)), ((1, 0), (1, 3)))
    result = solve(instance)
    assert not result.success and result.paths is None and not result.timed_out


def test_corridor_fails():
    result = solve(Instance.load(INSTANCES / "corridor.txt"))
    assert not result.success and not result.timed_out


def test_demo_1():
    instance = Instance.load(INSTANCES / "demo_1_crossing.txt")
    result = solve(instance)
    assert validate(instance, result.paths).valid
    assert result.soc > independent(instance).soc


def test_parked_agent():
    grid = Grid.from_rows(["...", "..."])
    instance = Instance(grid, ((0, 1), (0, 0)), ((0, 1), (0, 2)))
    result = solve(instance)
    assert validate(instance, result.paths).valid
    assert result.paths[0] == [(0, 1)] and result.soc == 4


def test_waits_for_goal_to_clear():
    grid = Grid.from_rows(["....", "@@.@"])
    instance = Instance(grid, ((0, 0), (1, 2)), ((0, 3), (0, 2)))
    result = solve(instance)
    assert validate(instance, result.paths).valid
    assert result.soc == 3 + 3


def test_random_instances():
    solved = 0
    for seed in range(60):
        instance = generate_instance(8, 8, 0.2, 2 + seed % 7, seed)
        result = solve(instance)
        if result.success:
            solved += 1
            assert validate(instance, result.paths).valid
            assert result.soc >= independent(instance).soc
    assert solved > 30


def test_trace_is_recorded_on_demand():
    instance = Instance.load(INSTANCES / "demo_1_crossing.txt")
    assert solve(instance).trace == []
    traced = solve(instance, record_trace=True)
    assert len(traced.trace) == traced.expanded
    assert {e["agent"] for e in traced.trace} == {0, 1, 2, 3}


def test_time_limit():
    result = solve(Instance(Grid(20, 20), ((0, 0),), ((19, 19),)), time_limit=0.0)
    assert result.timed_out and not result.success


def test_restarts_registered():
    assert ALGORITHMS["prioritized_restarts"] is solve_restarts


def test_orders_are_exhaustive_when_few():
    assert list(orders(3, random.Random(0))) == [
        (0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)]


def test_orders_are_random_when_many():
    drawn = list(orders(6, random.Random(0)))
    assert len(drawn) == ORDERS and drawn[0] == (0, 1, 2, 3, 4, 5)
    assert all(sorted(order) == [0, 1, 2, 3, 4, 5] for order in drawn)


def test_restarts_find_the_other_order():
    # same instance as test_order_matters
    instance = Instance(pocket_corridor(), ((1, 3), (1, 0)), ((1, 0), (1, 3)))
    result = solve_restarts(instance, record_trace=True)
    assert validate(instance, result.paths).valid and result.soc == 3 + 5
    restarts = [e for e in result.trace if e["event"] == "restart"]
    assert restarts == [
        {"event": "restart", "attempt": 0, "order": [0, 1], "cost": None},
        {"event": "restart", "attempt": 1, "order": [1, 0], "cost": 8},
    ]


def test_restarts_are_still_incomplete():
    result = solve_restarts(Instance.load(INSTANCES / "corridor.txt"))
    assert not result.success and not result.timed_out


def test_restarts_never_cost_more():
    improved = 0
    for seed in range(40):
        instance = generate_instance(8, 8, 0.2, 2 + seed % 7, seed)
        first, best = solve(instance), solve_restarts(instance)
        if first.success:
            assert validate(instance, best.paths).valid and best.soc <= first.soc
            improved += best.soc < first.soc
    assert improved > 3


def test_restarts_time_limit():
    result = solve_restarts(Instance(Grid(20, 20), ((0, 0),), ((19, 19),)), time_limit=0.0)
    assert result.timed_out and not result.success
