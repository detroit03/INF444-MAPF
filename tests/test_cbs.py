from pathlib import Path

from mapf.algorithms import ALGORITHMS
from mapf.algorithms.cbs import solve, solve_bfs, solve_greedy
from mapf.algorithms.independent import solve as independent
from mapf.algorithms.joint_astar import solve as joint_astar
from mapf.generator import generate_instance
from mapf.grid import Grid
from mapf.instance import Instance
from mapf.validate import validate

INSTANCES = Path(__file__).resolve().parent.parent / "instances"


def swap():
    return Instance(Grid(2, 2), ((0, 0), (0, 1)), ((0, 1), (0, 0)))


def test_registered():
    assert ALGORITHMS["cbs"] is solve


def test_corridor_optimal():
    instance = Instance.load(INSTANCES / "corridor.txt")
    result = solve(instance)
    assert validate(instance, result.paths).valid
    assert result.soc == 15


def test_demo_1_optimal():
    instance = Instance.load(INSTANCES / "demo_1_crossing.txt")
    result = solve(instance)
    assert validate(instance, result.paths).valid
    assert result.soc == 29


def test_edge_conflict():
    result = solve(swap(), record_trace=True)
    assert validate(swap(), result.paths).valid
    assert result.soc == 1 + 3
    constraints = [e for e in result.trace if e["event"] == "constraint"]
    assert constraints[:2] == [
        {"event": "constraint", "agent": 0, "cell": (0, 0), "to": (0, 1), "time": 0},
        {"event": "constraint", "agent": 1, "cell": (0, 1), "to": (0, 0), "time": 0},
    ]


def test_yields_from_goal():
    grid = Grid.from_rows(["@.@", "..."])
    instance = Instance(grid, ((1, 1), (1, 0)), ((1, 1), (1, 2)))
    result = solve(instance)
    assert validate(instance, result.paths).valid
    assert result.soc == 2 + 2


def test_starts_on_goals():
    result = solve(Instance(Grid(2, 2), ((0, 0), (1, 1)), ((0, 0), (1, 1))))
    assert result.soc == 0 and result.paths == [[(0, 0)], [(1, 1)]]


def test_no_conflicts_at_root():
    instance = Instance(Grid(2, 4), ((0, 0), (1, 0)), ((0, 3), (1, 3)))
    result = solve(instance, record_trace=True)
    nodes = [e for e in result.trace if e["event"] == "cbs_node"]
    assert nodes == [{"event": "cbs_node", "id": 0, "cost": 6, "conflicts": 0}]
    assert result.paths == independent(instance).paths


def test_matches_joint_astar():
    detours = 0
    for seed in range(40):
        instance = generate_instance(5, 5, 0.2, 2 + seed % 2, seed)
        expected = joint_astar(instance, time_limit=10.0)
        if not expected.success:
            continue
        result = solve(instance, time_limit=10.0)
        assert validate(instance, result.paths).valid
        assert result.soc == expected.soc
        if result.soc > independent(instance).soc:
            detours += 1
    assert detours > 3


def test_unreachable_goal_fails():
    grid = Grid.from_rows([".@.", ".@."])
    result = solve(Instance(grid, ((0, 0),), ((0, 2),)))
    assert not result.success and result.paths is None and not result.timed_out


def test_impossible_swap():
    instance = Instance(Grid(1, 3), ((0, 0), (0, 2)), ((0, 2), (0, 0)))
    result = solve(instance, time_limit=0.2)
    assert not result.success and result.paths is None


def test_trace_is_recorded_on_demand():
    instance = Instance.load(INSTANCES / "corridor.txt")
    assert solve(instance).trace == []
    traced = solve(instance, record_trace=True)
    expansions = [e for e in traced.trace if e["event"] == "expand"]
    nodes = [e for e in traced.trace if e["event"] == "cbs_node"]
    constraints = [e for e in traced.trace if e["event"] == "constraint"]
    assert len(expansions) == traced.expanded
    assert nodes[0]["id"] == 0 and nodes[0]["cost"] == 12
    assert nodes[-1]["cost"] == 15 and nodes[-1]["conflicts"] == 0
    assert constraints[:2] == [
        {"event": "constraint", "agent": 0, "cell": (1, 3), "time": 3},
        {"event": "constraint", "agent": 1, "cell": (1, 3), "time": 3},
    ]
    costs = [node["cost"] for node in nodes]
    assert costs == sorted(costs)  # best-first


def test_time_limit():
    result = solve(Instance.load(INSTANCES / "corridor.txt"), time_limit=0.0)
    assert result.timed_out and not result.success


def test_variants_registered():
    assert ALGORITHMS["greedy_cbs"] is solve_greedy and ALGORITHMS["cbs_bfs"] is solve_bfs


def tree_nodes(result):
    return [e for e in result.trace if e["event"] == "cbs_node"]


def test_nodes_know_their_parent():
    nodes = tree_nodes(solve(Instance.load(INSTANCES / "corridor.txt"), record_trace=True))
    assert "parent" not in nodes[0]
    assert nodes[1] == {"event": "cbs_node", "id": 1, "cost": 13, "conflicts": 1,
                        "parent": 0, "agent": 0, "cell": (1, 3), "time": 3}
    seen = {node["id"] for node in nodes}
    assert all(node["parent"] in seen for node in nodes[1:])


def test_bfs_heuristic_keeps_the_optimum():
    plain_nodes = exact_nodes = 0
    for seed in range(30):
        instance = generate_instance(8, 8, 0.3, 4, seed)
        plain, exact = solve(instance, time_limit=10.0), solve_bfs(instance, time_limit=10.0)
        assert plain.success == exact.success
        if plain.success:
            assert validate(instance, exact.paths).valid and exact.soc == plain.soc
            plain_nodes += plain.expanded
            exact_nodes += exact.expanded
    assert exact_nodes < plain_nodes


def test_greedy_is_valid_but_not_always_optimal():
    worse = plain_nodes = greedy_nodes = 0
    for seed in range(30):
        instance = generate_instance(8, 8, 0.2, 5, seed)
        plain, greedy = solve(instance, time_limit=10.0), solve_greedy(instance, time_limit=10.0)
        if plain.success and greedy.success:
            assert validate(instance, greedy.paths).valid and greedy.soc >= plain.soc
            worse += greedy.soc > plain.soc
            plain_nodes += plain.expanded
            greedy_nodes += greedy.expanded
    assert worse > 0 and greedy_nodes < plain_nodes


def test_greedy_opens_the_node_with_fewest_conflicts():
    instance = Instance.load(INSTANCES / "demo_1_crossing.txt")
    plain = tree_nodes(solve(instance, record_trace=True))
    greedy = tree_nodes(solve_greedy(instance, record_trace=True))
    assert len(greedy) < len(plain)
    assert greedy[-1]["conflicts"] == 0
