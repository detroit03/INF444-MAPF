from pathlib import Path

from mapf.algorithms import ALGORITHMS, lns
from mapf.algorithms.independent import solve as independent
from mapf.algorithms.lns import solve
from mapf.algorithms.prioritized import solve as prioritized
from mapf.generator import generate_instance
from mapf.grid import Grid
from mapf.instance import Instance
from mapf.validate import validate

INSTANCES = Path(__file__).resolve().parent.parent / "instances"


def rounds(result):
    return [e for e in result.trace if e["event"] == "lns_round"]


def test_registered():
    assert ALGORITHMS["lns"] is solve


def test_improves_the_first_solution():
    instance = Instance.load(INSTANCES / "demo_3_cbs.txt")
    result = solve(instance, record_trace=True)
    assert validate(instance, result.paths).valid
    assert prioritized(instance).soc == 39 and result.soc == 35
    costs = [e["cost"] for e in rounds(result)]
    assert costs[0] == 39 and costs == sorted(costs, reverse=True)


def test_stops_at_the_lower_bound():
    instance = Instance(Grid(2, 4), ((0, 0), (1, 0)), ((0, 3), (1, 3)))
    result = solve(instance, record_trace=True)
    assert rounds(result) == [{"event": "lns_round", "round": 0, "cost": 6}]
    assert result.paths == independent(instance).paths


def test_never_costs_more_than_prioritized():
    improved = 0
    for seed in range(40):
        instance = generate_instance(8, 8, 0.2, 2 + seed % 7, seed)
        first, result = prioritized(instance), solve(instance)
        if first.success:
            assert validate(instance, result.paths).valid and result.soc <= first.soc
            improved += result.soc < first.soc
    assert improved > 3


def test_needs_a_first_solution():
    result = solve(Instance.load(INSTANCES / "corridor.txt"))
    assert not result.success and not result.timed_out


def test_time_limit():
    result = solve(Instance(Grid(20, 20), ((0, 0),), ((19, 19),)), time_limit=0.0)
    assert result.timed_out and not result.success


def test_keeps_the_best_solution_at_the_time_limit(monkeypatch):
    monkeypatch.setattr(lns, "ROUNDS", 10**9)
    instance = Instance.load(INSTANCES / "demo_1_crossing.txt")
    result = solve(instance, time_limit=0.2)
    assert result.success and not result.timed_out
    assert validate(instance, result.paths).valid
