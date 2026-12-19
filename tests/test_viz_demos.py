import pytest

from mapf.algorithms import ALGORITHMS
from mapf.instance import Instance
from mapf.validate import validate
from test_viz_player import INSTANCES

# per method: SOC of a valid solution, "invalid" (conflicts) or None (no solution)
EXPECTED = {
    "demo_1_crossing": {"independent": "invalid", "prioritized": 29, "joint_astar": 29, "cbs": 29,
                       "prioritized_restarts": 29, "lns": 29, "greedy_cbs": 29, "cbs_bfs": 29},
    "demo_2_corridor": {"independent": "invalid", "prioritized": None, "joint_astar": 15,
                         "cbs": 15, "prioritized_restarts": None, "lns": None,
                         "greedy_cbs": 15, "cbs_bfs": 15},
    "demo_3_cbs": {"independent": "invalid", "prioritized": 39, "joint_astar": 35, "cbs": 35,
                   "prioritized_restarts": 35, "lns": 35, "greedy_cbs": 35, "cbs_bfs": 35},
    # joint_astar is left out: with 8 agents it only stops at the time limit
    "demo_4_warehouse": {"independent": "invalid", "prioritized": 79, "prioritized_restarts": 73,
                        "greedy_cbs": 69, "lns": 66, "cbs": 66, "cbs_bfs": 66},
}


@pytest.mark.parametrize("name", list(EXPECTED))
def test_demo_results(name):
    instance = Instance.load(INSTANCES / f"{name}.txt")
    for method, expected in EXPECTED[name].items():
        result = ALGORITHMS[method](instance, time_limit=60)
        if expected is None:
            assert not result.success and not result.timed_out
        elif expected == "invalid":
            assert result.success and not validate(instance, result.paths).valid
        else:
            assert validate(instance, result.paths).valid and result.soc == expected, method


def test_demo_2_uses_the_pocket():
    instance = Instance.load(INSTANCES / "demo_2_corridor.txt")
    for method in ("joint_astar", "cbs"):
        paths = ALGORITHMS[method](instance).paths
        assert any((0, 3) in path for path in paths)
