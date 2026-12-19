"""Random instance generator for the experiments.

Obstacles are placed on exactly round(density * cells) cells. Starts and goals
are then drawn from the largest connected region of free cells, so every agent
can reach its goal when planned alone. Starts and goals are 2k distinct cells.

The same arguments always produce the same instance.

    python -m mapf.generator --size 16 16 --density 0.2 --agents 6 --seed 1 -o instances/x.txt
"""

from __future__ import annotations

import argparse
import random
from collections import deque

from mapf.grid import Cell, Grid
from mapf.instance import Instance

MAX_ATTEMPTS = 100


def generate_instance(
    height: int, width: int, density: float, num_agents: int, seed: int
) -> Instance:
    if not 0.0 <= density < 1.0:
        raise ValueError("density must be in [0, 1)")
    if num_agents < 1:
        raise ValueError("at least one agent is required")

    rng = random.Random(seed)
    cells = [(r, c) for r in range(height) for c in range(width)]
    num_obstacles = round(density * len(cells))
    name = f"{height}x{width}_d{density:g}_k{num_agents}_s{seed}"

    for _ in range(MAX_ATTEMPTS):
        grid = Grid(height, width, rng.sample(cells, num_obstacles))
        region = largest_region(grid)
        if len(region) >= 2 * num_agents:
            chosen = rng.sample(region, 2 * num_agents)
            return Instance(grid, tuple(chosen[:num_agents]), tuple(chosen[num_agents:]), name)

    raise ValueError(
        f"no connected region holds {2 * num_agents} free cells "
        f"after {MAX_ATTEMPTS} attempts; lower the density or the number of agents"
    )


def largest_region(grid: Grid) -> list[Cell]:
    """Largest set of free cells connected by 4-neighbour moves."""
    seen: set[Cell] = set()
    best: list[Cell] = []
    for cell in grid.free_cells():
        if cell in seen:
            continue
        seen.add(cell)
        region = [cell]
        queue = deque([cell])
        while queue:
            for nxt in grid.neighbors(queue.popleft()):
                if nxt not in seen:
                    seen.add(nxt)
                    region.append(nxt)
                    queue.append(nxt)
        if len(region) > len(best):
            best = region
    return sorted(best)


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m mapf.generator")
    parser.add_argument("--size", nargs=2, type=int, metavar=("HEIGHT", "WIDTH"), required=True)
    parser.add_argument("--density", type=float, required=True)
    parser.add_argument("--agents", type=int, required=True)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("-o", "--output", required=True)
    args = parser.parse_args()

    instance = generate_instance(*args.size, args.density, args.agents, args.seed)
    instance.save(args.output)
    print(f"{instance.name} -> {args.output}")


if __name__ == "__main__":
    main()
