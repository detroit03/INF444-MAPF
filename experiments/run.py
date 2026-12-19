"""Runs the solvers on generated instances and writes one CSV row per run.

    python -m experiments.run --config pilot
    python -m experiments.run --config full --workers 6

For every solver, grid size and obstacle density, the number of agents grows
along the configured values. As soon as a solver fails on every seed for some
number of agents, larger numbers are skipped for that solver, as stated in the
project plan.

Each run happens in a fresh process, so the measured memory belongs to that
run only. Next to the CSV, a .json file records the settings, the commit and
the machine, so that every result can be reproduced.
"""

from __future__ import annotations

import argparse
import csv
import json
import platform
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from experiments.configs import CONFIGS, Config
from mapf.algorithms import ALGORITHMS
from mapf.generator import generate_instance
from mapf.validate import validate

FIELDS = [
    "algorithm", "height", "width", "density", "agents", "seed",
    "success", "valid", "timed_out", "conflicts",
    "soc", "makespan", "soc_lower_bound",
    "expanded", "generated", "runtime", "peak_memory", "error",
]


def run_one(algorithm: str, height: int, width: int, density: float,
            agents: int, seed: int, time_limit: float) -> dict:
    """Generate one instance, solve it and check the answer. Runs in a worker."""
    row = {"algorithm": algorithm, "height": height, "width": width,
           "density": density, "agents": agents, "seed": seed}
    instance = generate_instance(height, width, density, agents, seed)
    # Sum of the individual shortest paths: a lower bound of the optimal cost.
    row["soc_lower_bound"] = ALGORITHMS["independent"](instance, time_limit=None).soc

    memory_before = _peak_rss()
    try:
        result = ALGORITHMS[algorithm](instance, time_limit=time_limit)
    except Exception as exc:  # a bug in one solver must not stop the experiment
        row.update(success=False, valid=False, timed_out=False, error=f"{type(exc).__name__}: {exc}")
        return row

    report = validate(instance, result.paths) if result.success else None
    row.update(
        success=result.success,
        valid=bool(report and report.valid),
        timed_out=result.timed_out,
        conflicts=len(report.conflicts) if report else None,
        soc=result.soc,
        makespan=result.makespan,
        expanded=result.expanded,
        generated=result.generated,
        runtime=round(result.runtime, 6),
        peak_memory=max(_peak_rss() - memory_before, 0),
        error="; ".join(report.errors) if report and report.errors else None,
    )
    return row


def run_experiment(config: Config, output: Path, workers: int = 1,
                   algorithms: list[str] | None = None, log=print,
                   resume: bool = False) -> list[dict]:
    """Run the whole experiment; workers=0 runs everything in this process.

    With resume=True and an existing output, the batches already written are
    kept and skipped, and the run continues where it stopped.
    """
    algorithms = algorithms or list(config.algorithms) or list(ALGORITHMS)
    unknown = set(algorithms) - set(ALGORITHMS)
    if unknown:
        raise ValueError(f"unknown algorithms: {sorted(unknown)}")

    limits = dict(config.worker_limits)
    output.parent.mkdir(parents=True, exist_ok=True)
    metadata_path = output.with_suffix(".json")
    done: dict[tuple, list[dict]] = {}
    if resume and output.exists():
        _check_same_experiment(config, algorithms, metadata_path)
        done = _completed_batches(output, len(config.seeds))
        _record_resume(metadata_path)
        log(f"resuming: {len(done)} finished batches kept")
    else:
        _write_metadata(config, algorithms, metadata_path)
    rows: list[dict] = [row for batch in done.values() for row in batch]
    started = time.perf_counter()

    with open(output, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)  # on resume, the kept batches without any partial line
        file.flush()
        pool = ProcessPoolExecutor(workers, max_tasks_per_child=1) if workers > 0 else None
        try:
            for algorithm in algorithms:
                for height, width in config.sizes:
                    for density in config.densities:
                        for agents in config.agents:
                            key = (algorithm, height, width, density, agents)
                            if key in done:
                                if not any(r["success"] for r in done[key]):
                                    break
                                continue
                            tasks = [(algorithm, height, width, density, agents, seed, config.time_limit)
                                     for seed in config.seeds]
                            try:
                                for seed in config.seeds:
                                    generate_instance(height, width, density, agents, seed)
                            except ValueError:
                                log(f"{algorithm:12} {height}x{width} d={density:g} k={agents}: "
                                    f"not enough free cells, larger k skipped")
                                break
                            if pool is None:
                                batch = [run_one(*task) for task in tasks]
                            else:
                                step = limits.get(algorithm, len(tasks))
                                batch = []
                                for i in range(0, len(tasks), step):
                                    chunk = tasks[i:i + step]
                                    batch += pool.map(run_one, *zip(*chunk))
                            writer.writerows(batch)
                            file.flush()
                            rows += batch

                            solved = sum(r["valid"] for r in batch)
                            log(f"{algorithm:12} {height}x{width} d={density:g} k={agents:<2} "
                                f"valid {solved}/{len(batch)}  [{time.perf_counter() - started:7.1f} s]")
                            if not any(r["success"] for r in batch):
                                log(f"{'':12} failed on every seed, larger k skipped")
                                break
        finally:
            if pool is not None:
                pool.shutdown()
    return rows


def _completed_batches(output: Path, seeds: int) -> dict[tuple, list[dict]]:
    """Batches of an interrupted run that hold a row for every seed.

    Rows are typed like the ones run_one returns, so that the stop rule and
    the returned list behave as in an uninterrupted run.
    """
    batches: dict[tuple, list[dict]] = {}
    with open(output, newline="", encoding="utf-8") as file:
        for raw in csv.DictReader(file):
            if None in raw or any(raw.get(name) is None for name in FIELDS):
                continue  # a line cut short by the interruption
            row = _typed(raw)
            key = (row["algorithm"], row["height"], row["width"], row["density"], row["agents"])
            batches.setdefault(key, []).append(row)
    return {key: batch for key, batch in batches.items() if len(batch) == seeds}


def _typed(raw: dict) -> dict:
    row: dict = {}
    for name in FIELDS:
        value = raw[name]
        if name in ("success", "valid", "timed_out"):
            row[name] = value == "True"
        elif name in ("density", "runtime"):
            row[name] = float(value) if value else None
        elif name in ("algorithm", "error"):
            row[name] = value or None
        else:
            row[name] = int(value) if value else None
    return row


def _check_same_experiment(config: Config, algorithms: list[str], path: Path) -> None:
    """Refuse to mix results of different settings in one file."""
    try:
        metadata = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ValueError(f"cannot resume: {path} is missing or unreadable") from None
    if metadata["config"] != json.loads(json.dumps(asdict(config))) or metadata["algorithms"] != algorithms:
        raise ValueError("cannot resume: the existing results were produced with other settings")


def _record_resume(path: Path) -> None:
    metadata = json.loads(path.read_text(encoding="utf-8"))
    metadata.setdefault("resumed", []).append(
        {"at": datetime.now().isoformat(timespec="seconds"), "commit": _commit()})
    path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")


def _peak_rss() -> int:
    """Peak resident memory of this process in bytes, 0 where unavailable."""
    try:
        import resource
    except ImportError:  # Windows
        return 0
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak if sys.platform == "darwin" else peak * 1024  # Linux reports KiB


def _commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _write_metadata(config: Config, algorithms: list[str], path: Path) -> None:
    commit = _commit()
    metadata = {
        "config": asdict(config),
        "algorithms": algorithms,
        "commit": commit,
        "started": datetime.now().isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "machine": f"{platform.system()} {platform.machine()}",
    }
    path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m experiments.run")
    parser.add_argument("--config", choices=sorted(CONFIGS), default="pilot")
    parser.add_argument("--algorithms", nargs="+", choices=sorted(ALGORITHMS),
                        help="default: every registered solver")
    parser.add_argument("--workers", type=int, default=4,
                        help="parallel processes, 0 runs everything in this process")
    parser.add_argument("-o", "--output", type=Path,
                        help="default: results/raw/<config>.csv")
    parser.add_argument("--resume", action="store_true",
                        help="keep the finished batches of an interrupted run and continue")
    args = parser.parse_args()

    config = CONFIGS[args.config]
    output = args.output or Path("results/raw") / f"{config.name}.csv"
    rows = run_experiment(config, output, args.workers, args.algorithms, resume=args.resume)
    print(f"{len(rows)} runs written to {output}")


if __name__ == "__main__":
    main()
