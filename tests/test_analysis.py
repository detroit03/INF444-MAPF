import csv
import json

import pytest

from experiments.analysis import load_rows, summarize
from experiments.metrics import effective_branching_factor
from experiments.plots import make_figures, style
from experiments.run import FIELDS

ALGORITHMS = ["independent", "joint_astar", "prioritized", "cbs"]
CONFIG = {"name": "synthetic", "sizes": [[6, 6]], "densities": [0.1],
          "agents": [2, 3, 4], "seeds": [0, 1], "time_limit": 5.0, "algorithms": []}


def row(algorithm, agents, seed, *, valid=True, soc=None, lower_bound=10, success=None,
        runtime=0.01, expanded=100, generated=300, makespan=6, conflicts=0):
    success = valid if success is None else success
    return {
        "algorithm": algorithm, "height": 6, "width": 6, "density": 0.1,
        "agents": agents, "seed": seed, "success": success, "valid": valid,
        "timed_out": not success, "conflicts": conflicts if success else "",
        "soc": soc if success else "", "makespan": makespan if success else "",
        "soc_lower_bound": lower_bound, "expanded": expanded, "generated": generated,
        "runtime": runtime, "peak_memory": 0, "error": "",
    }


def write_experiment(tmp_path, rows):
    path = tmp_path / "synthetic.csv"
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    path.with_suffix(".json").write_text(json.dumps({"config": CONFIG, "algorithms": ALGORITHMS}))
    return path


@pytest.fixture
def experiment(tmp_path):
    rows = [
        # Independent A*: always answers, valid only without conflicts.
        row("independent", 2, 0, soc=10, conflicts=0),
        row("independent", 2, 1, soc=12, lower_bound=12, valid=False, success=True, conflicts=2),
        row("independent", 3, 0, soc=15, lower_bound=15, valid=False, success=True, conflicts=1),
        row("independent", 3, 1, soc=16, lower_bound=16, valid=False, success=True, conflicts=3),
        row("independent", 4, 0, soc=20, lower_bound=20, valid=False, success=True, conflicts=4),
        row("independent", 4, 1, soc=21, lower_bound=21, valid=False, success=True, conflicts=5),
        # Joint A*: solves k=2, fails on every seed at k=3, so k=4 was skipped.
        row("joint_astar", 2, 0, soc=10, generated=62, makespan=5),
        row("joint_astar", 2, 1, soc=13, lower_bound=12, generated=62, makespan=5),
        row("joint_astar", 3, 0, valid=False, lower_bound=15),
        row("joint_astar", 3, 1, valid=False, lower_bound=16),
        # Prioritized planning: 10 % above the optimum on seed 1.
        row("prioritized", 2, 0, soc=10),
        row("prioritized", 2, 1, soc=13, lower_bound=12),
        # CBS gives the optimum on k=2; it misses k=3 seed 1.
        row("cbs", 2, 0, soc=10),
        row("cbs", 2, 1, soc=13, lower_bound=12),
        row("cbs", 3, 0, soc=18, lower_bound=15),
        row("cbs", 3, 1, valid=False, lower_bound=16),
    ]
    # Prioritized planning on k=3: seed 0 is compared to CBS, seed 1 only to the bound.
    rows += [row("prioritized", 3, 0, soc=27, lower_bound=15),
             row("prioritized", 3, 1, soc=20, lower_bound=16)]
    return write_experiment(tmp_path, rows)


def lines(experiment):
    from experiments.analysis import load_metadata
    summary = summarize(load_rows(experiment), load_metadata(experiment))
    return {(s["algorithm"], s["agents"]): s for s in summary}


def test_success_rate_counts_only_valid_solutions(experiment):
    summary = lines(experiment)
    assert summary[("independent", 2)]["success_rate"] == 0.5
    assert summary[("cbs", 3)]["success_rate"] == 0.5


def test_skipped_agent_counts_are_failures(experiment):
    skipped = lines(experiment)[("joint_astar", 4)]
    assert skipped["skipped"] and skipped["runs"] == 0
    assert skipped["success_rate"] == 0.0


def test_cost_gap_uses_cbs_then_the_lower_bound(experiment):
    summary = lines(experiment)
    assert summary[("prioritized", 2)]["mean_gap_pct"] == 0.0
    # Seed 0: 27 vs CBS 18 -> +50 %. Seed 1: 20 vs lower bound 16 -> +25 %.
    assert summary[("prioritized", 3)]["mean_gap_pct"] == pytest.approx(37.5)
    assert summary[("prioritized", 3)]["optimal_reference_share"] == 0.5


def test_effective_branching_factor_only_for_joint_a_star(experiment):
    summary = lines(experiment)
    assert summary[("joint_astar", 2)]["b_star"] == pytest.approx(effective_branching_factor(62, 5))
    assert summary[("cbs", 2)]["b_star"] is None


def test_runtime_median_and_conflicts(experiment):
    line = lines(experiment)[("independent", 3)]
    assert line["median_runtime_ms"] == pytest.approx(10.0)
    assert line["mean_conflicts"] == 2.0


def test_figures_and_summary_are_written(experiment, tmp_path):
    written = make_figures(experiment, tmp_path / "figures")
    names = {p.name for p in written}
    for figure in ("success_rate", "runtime", "expanded_nodes", "cost_gap",
                   "branching_factor", "independent_conflicts", "success_rate_d10"):
        assert f"{figure}.pdf" in names and f"{figure}.png" in names
    assert (tmp_path / "figures" / "summary.csv").exists()


def test_each_algorithm_keeps_its_style():
    assert style("cbs", ["cbs"]) == style("cbs", ALGORITHMS)
    assert style("independent", ALGORITHMS)["color"] != style("cbs", ALGORITHMS)["color"]
    assert style("new_method", ALGORITHMS + ["new_method"])["label"] == "new_method"
