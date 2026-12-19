"""Turns the raw experiment CSV into per-configuration statistics.

Rules used throughout the report:
- success rate: share of runs that returned a valid, conflict-free solution.
  When a solver was skipped for larger numbers of agents after failing on
  every seed, those runs count as failures;
- runtime and expanded nodes: medians over the runs that returned paths;
- cost gap: (SOC - reference) / reference for valid solutions, where the
  reference is the optimal SOC found by CBS on the same instance, or the sum
  of individual shortest paths when CBS did not solve it;
- effective branching factor: computed for joint A* only, the one solver
  whose search tree has the depth of the solution (its makespan).
"""

from __future__ import annotations

import csv
import json
import statistics
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from experiments.metrics import effective_branching_factor
from mapf.generator import generate_instance

OPTIMAL_REFERENCE = "cbs"
JOINT = "joint_astar"

INT_FIELDS = ("height", "width", "agents", "seed", "conflicts", "soc", "makespan",
              "soc_lower_bound", "expanded", "generated", "peak_memory")
FLOAT_FIELDS = ("density", "runtime")
BOOL_FIELDS = ("success", "valid", "timed_out")

Key = tuple[str, int, int, float, int]  # algorithm, height, width, density, agents


def load_rows(path: Path) -> list[dict]:
    rows = []
    with open(path, newline="", encoding="utf-8") as file:
        for raw in csv.DictReader(file):
            row: dict = dict(raw)
            for name in INT_FIELDS:
                row[name] = int(raw[name]) if raw[name] else None
            for name in FLOAT_FIELDS:
                row[name] = float(raw[name]) if raw[name] else None
            for name in BOOL_FIELDS:
                row[name] = raw[name] == "True"
            row["error"] = raw["error"] or None
            rows.append(row)
    return rows


def load_metadata(csv_path: Path) -> dict:
    return json.loads(csv_path.with_suffix(".json").read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def feasible(height: int, width: int, density: float, agents: int, seeds: tuple[int, ...]) -> bool:
    """True when the generator can build the instance for every seed."""
    try:
        for seed in seeds:
            generate_instance(height, width, density, agents, seed)
    except ValueError:
        return False
    return True


def summarize(rows: list[dict], metadata: dict) -> list[dict]:
    """One line per algorithm, grid size, density and number of agents."""
    config = metadata["config"]
    seeds = tuple(config["seeds"])
    groups: dict[Key, list[dict]] = defaultdict(list)
    for row in rows:
        groups[_key(row)].append(row)
    references, optimal = _reference_costs(rows)

    summary = []
    for algorithm in metadata["algorithms"]:
        for height, width in config["sizes"]:
            for density in config["densities"]:
                for agents in config["agents"]:
                    if not feasible(height, width, density, agents, seeds):
                        break
                    runs = groups.get((algorithm, height, width, density, agents), [])
                    summary.append(_summarize_group(
                        (algorithm, height, width, density, agents), runs, len(seeds),
                        references, optimal))
    return summary


def _summarize_group(key: Key, runs: list[dict], expected: int,
                     references: dict[tuple, int], optimal: set[tuple]) -> dict:
    algorithm, height, width, density, agents = key
    answered = [r for r in runs if r["success"]]
    valid = [r for r in runs if r["valid"]]
    gaps = []
    for r in valid:
        reference = references.get(_instance(r))
        if reference:
            gaps.append(100.0 * (r["soc"] - reference) / reference)

    b_star = None
    if algorithm == JOINT:
        factors = [effective_branching_factor(r["generated"], r["makespan"]) for r in valid]
        factors = [f for f in factors if f is not None]
        b_star = statistics.mean(factors) if factors else None

    return {
        "algorithm": algorithm, "height": height, "width": width,
        "density": density, "agents": agents,
        "runs": len(runs),
        "skipped": len(runs) == 0,
        "success_rate": len(valid) / expected,
        "median_runtime_ms": _median([1000 * r["runtime"] for r in answered]),
        "median_expanded": _median([r["expanded"] for r in answered]),
        "mean_conflicts": _mean([r["conflicts"] for r in answered if r["conflicts"] is not None]),
        "mean_gap_pct": _mean(gaps),
        # Share of the cost gaps measured against the true optimum rather than the bound.
        "optimal_reference_share": _mean([1.0 if _instance(r) in optimal else 0.0 for r in valid]),
        "b_star": b_star,
    }


def _reference_costs(rows: list[dict]) -> tuple[dict[tuple, int], set[tuple]]:
    """Reference SOC per instance, and the instances where it is the CBS optimum."""
    references = {_instance(row): row["soc_lower_bound"] for row in rows}
    optimal = set()
    for row in rows:
        if row["algorithm"] == OPTIMAL_REFERENCE and row["valid"]:
            references[_instance(row)] = row["soc"]
            optimal.add(_instance(row))
    return references, optimal


def _instance(row: dict) -> tuple:
    return (row["height"], row["width"], row["density"], row["agents"], row["seed"])


def _key(row: dict) -> Key:
    return (row["algorithm"], row["height"], row["width"], row["density"], row["agents"])


def _median(values: list) -> float | None:
    return statistics.median(values) if values else None


def _mean(values: list) -> float | None:
    return statistics.mean(values) if values else None


SUMMARY_FIELDS = [
    "algorithm", "height", "width", "density", "agents", "runs", "skipped",
    "success_rate", "median_runtime_ms", "median_expanded", "mean_conflicts",
    "mean_gap_pct", "optimal_reference_share", "b_star",
]


def write_summary(summary: list[dict], path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=SUMMARY_FIELDS)
        writer.writeheader()
        for line in summary:
            writer.writerow({k: _format(v) for k, v in line.items()})


def _format(value):
    if isinstance(value, float):
        return f"{value:.4g}"
    return "" if value is None else value
