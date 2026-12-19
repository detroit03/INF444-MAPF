import csv
import json

import pytest

from experiments.configs import Config
from experiments.metrics import effective_branching_factor
from experiments.run import FIELDS, run_experiment, run_one
from mapf.algorithms import ALGORITHMS
from mapf.result import Result

TINY = Config(
    name="tiny",
    sizes=((6, 6),),
    densities=(0.1,),
    agents=(2, 3),
    seeds=(0, 1),
    time_limit=5.0,
)


def never_solves(instance, time_limit=60.0, record_trace=False):
    return Result("never", None, False)


def quiet(*_):
    pass


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def test_run_one_independent():
    row = run_one("independent", 8, 8, 0.2, 4, seed=3, time_limit=5.0)
    assert row["success"] is True
    assert row["soc"] == row["soc_lower_bound"]
    assert row["valid"] == (row["conflicts"] == 0)
    assert row["error"] is None


def test_csv_and_metadata(tmp_path):
    output = tmp_path / "tiny.csv"
    rows = run_experiment(TINY, output, workers=0, log=quiet)
    assert len(rows) == 4 * len(ALGORITHMS)  # 2 agent counts x 2 seeds per solver
    lines = read_csv(output)
    assert list(lines[0]) == FIELDS
    runs = [("2", "0"), ("2", "1"), ("3", "0"), ("3", "1")]
    for name in ALGORITHMS:
        assert [(r["agents"], r["seed"]) for r in lines if r["algorithm"] == name] == runs
    metadata = json.loads(output.with_suffix(".json").read_text())
    assert metadata["config"]["name"] == "tiny"
    assert metadata["algorithms"] == list(ALGORITHMS)


def test_parallel_run_gives_the_same_rows(tmp_path):
    inline = run_experiment(TINY, tmp_path / "a.csv", workers=0, log=quiet)
    parallel = run_experiment(TINY, tmp_path / "b.csv", workers=2, log=quiet)
    ignore = {"runtime", "peak_memory"}
    strip = lambda rows: [{k: v for k, v in r.items() if k not in ignore} for r in rows]
    assert strip(inline) == strip(parallel)


def test_larger_agent_counts_are_skipped_after_a_full_failure(tmp_path, monkeypatch):
    monkeypatch.setitem(ALGORITHMS, "never", never_solves)
    rows = run_experiment(TINY, tmp_path / "x.csv", workers=0, algorithms=["never"], log=quiet)
    assert {r["agents"] for r in rows} == {2}


def test_too_many_agents_for_the_grid_are_skipped(tmp_path):
    config = Config("crowded", ((4, 4),), (0.0,), (2, 6, 9), (0,), 5.0)
    rows = run_experiment(config, tmp_path / "x.csv", workers=0, log=quiet)
    assert {r["agents"] for r in rows} == {2, 6}  # 9 agents need 18 cells, the grid has 16


def test_unknown_algorithm(tmp_path):
    with pytest.raises(ValueError):
        run_experiment(TINY, tmp_path / "x.csv", workers=0, algorithms=["nope"], log=quiet)


def test_crashing_solver_is_recorded(tmp_path, monkeypatch):
    def crashes(instance, time_limit=60.0, record_trace=False):
        raise RuntimeError("boom")

    monkeypatch.setitem(ALGORITHMS, "crash", crashes)
    row = run_one("crash", 6, 6, 0.1, 2, seed=0, time_limit=5.0)
    assert row["success"] is False and row["error"] == "RuntimeError: boom"


@pytest.mark.parametrize(
    "branching, depth",
    [(2.0, 5), (3.0, 4), (1.5, 10)],
)
def test_effective_branching_factor_recovers_a_uniform_tree(branching, depth):
    generated = sum(branching**i for i in range(1, depth + 1))  # N = all nodes but the root
    assert effective_branching_factor(round(generated), depth) == pytest.approx(branching, abs=0.02)


def test_effective_branching_factor_edge_cases():
    assert effective_branching_factor(10, 0) is None
    assert effective_branching_factor(3, 5) == 1.0
    assert effective_branching_factor(10**9, 60) > 1.0  # no overflow


def test_worker_limit_keeps_the_results(tmp_path):
    limited = Config(**{**TINY.__dict__, "worker_limits": (("independent", 1),)})
    free = run_experiment(TINY, tmp_path / "a.csv", workers=2, algorithms=["independent"], log=quiet)
    capped = run_experiment(limited, tmp_path / "b.csv", workers=2, algorithms=["independent"], log=quiet)
    ignore = {"runtime", "peak_memory"}
    strip = lambda rows: [{k: v for k, v in r.items() if k not in ignore} for r in rows]
    assert strip(free) == strip(capped)


IGNORED = {"runtime", "peak_memory"}


def comparable(rows):
    return [{k: v for k, v in r.items() if k not in IGNORED} for r in rows]


def test_resume_finishes_an_interrupted_run(tmp_path):
    output = tmp_path / "x.csv"
    complete = run_experiment(TINY, tmp_path / "complete.csv", workers=0, log=quiet)
    run_experiment(TINY, output, workers=0, log=quiet)

    # Simulate a crash: keep the header, the first batch and half a line.
    lines = output.read_text(encoding="utf-8").splitlines(keepends=True)
    output.write_text("".join(lines[:3]) + lines[3][:15], encoding="utf-8")

    resumed = run_experiment(TINY, output, workers=0, log=quiet, resume=True)
    assert comparable(resumed) == comparable(complete)
    assert comparable(load_csv_rows(output)) == comparable(load_csv_rows(tmp_path / "complete.csv"))
    metadata = json.loads(output.with_suffix(".json").read_text())
    assert len(metadata["resumed"]) == 1


def test_resume_does_not_rerun_finished_batches(tmp_path, monkeypatch):
    output = tmp_path / "x.csv"
    run_experiment(TINY, output, workers=0, log=quiet)
    calls = []
    monkeypatch.setattr("experiments.run.run_one", lambda *task: calls.append(task))
    run_experiment(TINY, output, workers=0, log=quiet, resume=True)
    assert calls == []


def test_resume_keeps_the_stop_rule(tmp_path, monkeypatch):
    monkeypatch.setitem(ALGORITHMS, "never", never_solves)
    output = tmp_path / "x.csv"
    run_experiment(TINY, output, workers=0, algorithms=["never"], log=quiet)
    rows = run_experiment(TINY, output, workers=0, algorithms=["never"], log=quiet, resume=True)
    assert {r["agents"] for r in rows} == {2}


def test_resume_refuses_other_settings(tmp_path):
    output = tmp_path / "x.csv"
    run_experiment(TINY, output, workers=0, log=quiet)
    other = Config(**{**TINY.__dict__, "time_limit": 1.0})
    with pytest.raises(ValueError):
        run_experiment(other, output, workers=0, log=quiet, resume=True)


def test_resume_without_previous_results_starts_fresh(tmp_path):
    rows = run_experiment(TINY, tmp_path / "x.csv", workers=0, log=quiet, resume=True)
    assert len(rows) == 4 * len(ALGORITHMS)


def load_csv_rows(path):
    from experiments.run import _typed
    return [_typed(r) for r in read_csv(path)]
