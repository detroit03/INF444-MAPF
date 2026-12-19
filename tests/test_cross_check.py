from pathlib import Path

import pytest

from mapf.algorithms import ALGORITHMS
from mapf.generator import generate_instance
from mapf.instance import Instance
from mapf.validate import validate

INSTANCES = Path(__file__).resolve().parent.parent / "instances"
COLLISION_FREE = ("prioritized", "joint_astar", "cbs",
                  "prioritized_restarts", "lns", "greedy_cbs", "cbs_bfs")
TIME_LIMIT = 5.0


def small_instances():
    for size in (4, 6, 8):
        for density in (0.1, 0.2, 0.3):
            for agents in (2, 3):
                for seed in range(3):
                    yield generate_instance(size, size, density, agents, seed)


def test_solvers_registered():
    assert list(ALGORITHMS) == ["independent", "prioritized", "joint_astar", "cbs",
                                "prioritized_restarts", "lns", "greedy_cbs", "cbs_bfs"]


def test_cbs_matches_joint_astar():
    compared = 0
    for instance in small_instances():
        joint = ALGORITHMS["joint_astar"](instance, time_limit=TIME_LIMIT)
        cbs = ALGORITHMS["cbs"](instance, time_limit=TIME_LIMIT)
        if joint.success and cbs.success:
            compared += 1
            assert cbs.soc == joint.soc, instance.name
        elif not joint.success and not joint.timed_out:  # joint A* proved there is no solution
            assert not cbs.success, instance.name
    assert compared > 40  # out of 54


def test_costs_are_ordered():
    for instance in small_instances():
        lower_bound = ALGORITHMS["independent"](instance).soc
        optimal = ALGORITHMS["cbs"](instance, time_limit=TIME_LIMIT)
        prioritized = ALGORITHMS["prioritized"](instance)
        if optimal.success:
            assert lower_bound <= optimal.soc, instance.name
            if prioritized.success:
                assert optimal.soc <= prioritized.soc, instance.name
            assert ALGORITHMS["cbs_bfs"](instance, time_limit=TIME_LIMIT).soc == optimal.soc
            for name in ("prioritized_restarts", "lns", "greedy_cbs"):
                result = ALGORITHMS[name](instance, time_limit=TIME_LIMIT)
                if result.success:
                    assert optimal.soc <= result.soc, (instance.name, name)


@pytest.mark.parametrize("name", COLLISION_FREE)
def test_solutions_are_valid(name):
    solved = 0
    for instance in small_instances():
        result = ALGORITHMS[name](instance, time_limit=TIME_LIMIT)
        if result.success:
            solved += 1
            report = validate(instance, result.paths)
            assert report.valid, (instance.name, report)
    assert solved > 30  # out of 54


@pytest.mark.parametrize("name", sorted(ALGORITHMS))
@pytest.mark.parametrize("file", ["corridor.txt", "demo_1_crossing.txt"])
def test_trace_does_not_alter_result(name, file):
    instance = Instance.load(INSTANCES / file)
    plain = ALGORITHMS[name](instance)
    traced = ALGORITHMS[name](instance, record_trace=True)
    assert plain.paths == traced.paths
    assert (plain.expanded, plain.generated) == (traced.expanded, traced.generated)
    assert plain.trace == [] and traced.trace
