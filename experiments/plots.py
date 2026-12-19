"""Figures and summary table for the report, built from an experiment CSV.

    python -m experiments.plots results/raw/full.csv

Writes into results/figures/<config>/ one PDF (for the report) and one PNG
(for the slides) per figure, plus summary.csv. Labels are in French, the
language of the report. Each algorithm keeps the same colour and marker in
every figure.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (the backend must be chosen first)
from matplotlib.ticker import FuncFormatter, LogLocator, MaxNLocator, NullFormatter  # noqa: E402

from experiments.analysis import (  # noqa: E402
    JOINT, OPTIMAL_REFERENCE, load_metadata, load_rows, summarize, write_summary,
)

LABELS = {
    "independent": "A* indépendant",
    "joint_astar": "A* joint",
    "prioritized": "Planification par priorités",
    "cbs": "CBS",
    "lns": "LNS",
    "prioritized_restarts": "Priorités avec redémarrages",
    "greedy_cbs": "CBS glouton",
    "cbs_bfs": "CBS, heuristique exacte",
}
ORDER = ["independent", "joint_astar", "prioritized", "cbs",
         "lns", "prioritized_restarts", "greedy_cbs", "cbs_bfs"]
COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "*"]
SIZE_SHADES = ["#93c2f5", "#257de0", "#0d3e7a"]  # one hue, light to dark, for grid sizes

TEXT = "#191919"
TEXT_MUTED = "#666666"
GRID = "#e6e6e6"

plt.rcParams.update({
    "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"],
    "font.size": 8,
    "axes.titlesize": 8.5,
    "axes.labelsize": 8,
    "axes.edgecolor": "#b3b3b3",
    "axes.labelcolor": TEXT,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "xtick.color": TEXT_MUTED,
    "ytick.color": TEXT_MUTED,
    "legend.frameon": False,
    "savefig.dpi": 200,
})


def style(algorithm: str, algorithms: list[str]) -> dict:
    """Colour, marker and label of an algorithm, fixed by its place in ORDER."""
    extra = [a for a in algorithms if a not in ORDER]
    index = ORDER.index(algorithm) if algorithm in ORDER else len(ORDER) + extra.index(algorithm)
    return {"color": COLORS[index % len(COLORS)], "marker": MARKERS[index % len(MARKERS)],
            "label": LABELS.get(algorithm, algorithm)}


def line_panels(summary, algorithms, sizes, metric, ylabel, *, log=False, percent=False,
                only=None, density=None):
    """One panel per grid size, one line per algorithm, x = number of agents."""
    algorithms = sorted((a for a in algorithms if only is None or a in only),
                        key=lambda a: ORDER.index(a) if a in ORDER else len(ORDER))
    fig, axes = plt.subplots(1, len(sizes), figsize=(6.8, 2.3), sharey=True, squeeze=False)
    drawn = False
    for ax, (height, width) in zip(axes[0], sizes):
        for rank, algorithm in enumerate(algorithms):
            points = _series(summary, algorithm, height, width, metric, density)
            if not points:
                continue
            xs, ys = zip(*points)
            # Earlier series are drawn first and slightly thicker, so that two
            # methods with equal values (e.g. two optimal ones) both stay visible.
            extra = (len(algorithms) - 1 - rank) / max(len(algorithms) - 1, 1)
            ax.plot(xs, ys, linewidth=1.5 + 0.8 * extra, markersize=4.5 + 2.5 * extra,
                    markeredgecolor="white", markeredgewidth=0.6, **style(algorithm, algorithms))
            drawn = True
        ax.set_title(f"Grille {height} × {width}", color=TEXT)
        ax.set_xlabel("Nombre d’agents")
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        if log:
            ax.set_yscale("log")
        if percent:
            ax.set_ylim(-5, 105)
    axes[0][0].set_ylabel(ylabel)
    if log and drawn:
        _log_ticks(axes[0][0])
    if not drawn:
        plt.close(fig)
        return None
    _legend(fig, axes[0][0])
    return fig


def _log_ticks(ax):
    """Readable labels on a log axis: 1-2-5 steps over a short range, powers of ten otherwise."""
    low, high = ax.get_ylim()
    decades = math.log10(high / low) if low > 0 else 0
    if decades <= 2.5:
        ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
    else:
        ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1.0,)))
        ax.yaxis.set_major_formatter(FuncFormatter(_power_of_ten))
    ax.yaxis.set_minor_formatter(NullFormatter())


def _power_of_ten(value, _):
    """1, 10 and 100 as plain numbers, larger and smaller ones as 10 to a power."""
    exponent = round(math.log10(value)) if value > 0 else 0
    if 0 <= exponent <= 2:
        return f"{10 ** exponent:d}"
    return f"$10^{{{exponent}}}$"


def conflicts_figure(summary, sizes):
    """Mean number of conflicts left by independent A*, one line per grid size."""
    fig, ax = plt.subplots(figsize=(3.4, 2.3))
    drawn = False
    for (height, width), color in zip(sizes, SIZE_SHADES):
        points = _series(summary, "independent", height, width, "mean_conflicts", None)
        if points:
            xs, ys = zip(*points)
            ax.plot(xs, ys, color=color, marker="o", linewidth=1.5, markersize=4.5,
                    markeredgecolor="white", markeredgewidth=0.6, label=f"{height} × {width}")
            drawn = True
    if not drawn:
        plt.close(fig)
        return None
    ax.set_xlabel("Nombre d’agents")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_ylabel("Conflits par instance")
    ax.set_title("A* indépendant : conflits restants", color=TEXT)
    ax.legend(title="Grille", fontsize=7, title_fontsize=7)
    return fig


def _series(summary, algorithm, height, width, metric, density):
    """(agents, value) points, averaged over densities unless one is given."""
    by_agents: dict[int, list[float]] = {}
    for line in summary:
        if (line["algorithm"], line["height"], line["width"]) != (algorithm, height, width):
            continue
        if density is not None and line["density"] != density:
            continue
        value = line[metric]
        if value is None:
            continue
        if metric == "success_rate":
            value *= 100
        by_agents.setdefault(line["agents"], []).append(value)
    return sorted((k, sum(v) / len(v)) for k, v in by_agents.items())


def _legend(fig, ax):
    """Shared legend above the panels; a single series is named in a title instead."""
    handles, labels = ax.get_legend_handles_labels()
    for other in fig.axes[1:]:
        for handle, label in zip(*other.get_legend_handles_labels()):
            if label not in labels:
                handles.append(handle)
                labels.append(label)
    if len(labels) == 1:
        fig.suptitle(labels[0], fontsize=8.5, color=TEXT)
        fig.tight_layout(rect=(0, 0, 1, 0.97))
    else:
        rows = math.ceil(len(labels) / 4)  # more than four names do not fit on one line
        fig.legend(handles, labels, loc="upper center", ncol=math.ceil(len(labels) / rows),
                   fontsize=7.5, bbox_to_anchor=(0.5, 1.0))
        fig.tight_layout(rect=(0, 0, 1, 0.9 - 0.07 * (rows - 1)))


def make_figures(csv_path: Path, output_dir: Path) -> list[Path]:
    rows = load_rows(csv_path)
    metadata = load_metadata(csv_path)
    summary = summarize(rows, metadata)
    output_dir.mkdir(parents=True, exist_ok=True)
    write_summary(summary, output_dir / "summary.csv")

    algorithms = metadata["algorithms"]
    sizes = [tuple(s) for s in metadata["config"]["sizes"]]
    figures = {
        "success_rate": line_panels(summary, algorithms, sizes, "success_rate",
                                     "Solutions valides (%)", percent=True),
        "runtime": line_panels(summary, algorithms, sizes, "median_runtime_ms",
                                    "Temps médian (ms)", log=True),
        "expanded_nodes": line_panels(summary, algorithms, sizes, "median_expanded",
                                         "Nœuds développés (médiane)", log=True),
        "cost_gap": line_panels(summary, algorithms, sizes, "mean_gap_pct",
                                  "Écart de coût (%)",
                                  only=[a for a in algorithms if a != "independent"]),
        "branching_factor": line_panels(summary, algorithms, sizes, "b_star",
                                           "Facteur de branchement effectif", only=[JOINT]),
        "independent_conflicts": conflicts_figure(summary, sizes),
    }
    for density in metadata["config"]["densities"]:
        figures[f"success_rate_d{round(density * 100)}"] = line_panels(
            summary, algorithms, sizes, "success_rate", "Solutions valides (%)",
            percent=True, density=density)

    written = []
    for name, fig in figures.items():
        if fig is None:
            continue
        for suffix in (".pdf", ".png"):
            path = output_dir / f"{name}{suffix}"
            fig.savefig(path, bbox_inches="tight")
            written.append(path)
        plt.close(fig)
    return written


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m experiments.plots")
    parser.add_argument("csv", type=Path, help="experiment CSV written by experiments.run")
    parser.add_argument("-o", "--output", type=Path,
                        help="default: results/figures/<config>/")
    args = parser.parse_args()

    config_name = load_metadata(args.csv)["config"]["name"]
    output_dir = args.output or Path("results/figures") / config_name
    written = make_figures(args.csv, output_dir)
    print(f"summary.csv and {len(written)} figure files written to {output_dir}")
    if OPTIMAL_REFERENCE not in load_metadata(args.csv)["algorithms"]:
        print("note: no CBS results, cost gaps are measured against the lower bound")


if __name__ == "__main__":
    main()
