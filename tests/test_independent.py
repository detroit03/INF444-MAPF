from pathlib import Path

from mapf.algorithms import ALGORITHMS
from mapf.algorithms.independent import solve
from mapf.grid import Grid
from mapf.instance import Instance
from mapf.result import position_at

INSTANCES = Path(__file__).resolve().parent.parent / "instances"


def has_conflict(paths):
    horizon = max(len(p) for p in paths)
    for t in range(horizon):
        for i in range(len(paths)):
            for j in range(i + 1, len(paths)):
                a_now, b_now = position_at(paths[i], t), position_at(paths[j], t)
                if a_now == b_now:
                    return True
                if t + 1 < horizon:
                    a_next, b_next = position_at(paths[i], t + 1), position_at(paths[j], t + 1)
                    if a_now == b_next and b_now == a_next:
                        return True
    return False


def test_registered():
    assert ALGORITHMS["independent"] is solve


def test_corridor_paths_are_optimal_but_conflicting():
    result = solve(Instance.load(INSTANCES / "corridor.txt"))
    assert result.success and not result.timed_out
    assert result.soc == 12 and result.makespan == 6
    assert has_conflict(result.paths)


def test_unreachable_goal_fails():
    grid = Grid.from_rows([".@.", ".@."])
    result = solve(Instance(grid, ((0, 0),), ((0, 2),)))
    assert not result.success and result.paths is None


def test_trace_is_recorded_on_demand():
    instance = Instance.load(INSTANCES / "corridor.txt")
    assert solve(instance).trace == []
    traced = solve(instance, record_trace=True)
    assert len(traced.trace) == traced.expanded
    assert {e["agent"] for e in traced.trace} == {0, 1}


def test_time_limit():
    grid = Grid(60, 60)
    result = solve(Instance(grid, ((0, 0),), ((59, 59),)), time_limit=0.0)
    assert result.timed_out and not result.success
