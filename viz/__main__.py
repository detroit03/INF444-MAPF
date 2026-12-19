"""python -m viz instances/corridor.txt [-a independent] [-t 10] [-s 2]"""

from __future__ import annotations

import argparse

from mapf.algorithms import ALGORITHMS
from mapf.instance import Instance
from viz.panel import Panel
from viz.player import Player


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m viz")
    parser.add_argument("instance", help="path to an instance file")
    parser.add_argument("-a", "--algorithm", choices=sorted(ALGORITHMS), default="independent")
    parser.add_argument("-t", "--time-limit", type=float, default=10.0)
    parser.add_argument("-s", "--speed", type=float, default=2.0, help="time steps per second")
    args = parser.parse_args()
    if args.time_limit <= 0 or args.speed <= 0:
        parser.error("time limit and speed must be positive")

    panel = Panel(ALGORITHMS, args.algorithm, args.time_limit)
    instance = Instance.load(args.instance)
    result, panel.summary = panel.run(instance)

    from viz.app import run  # pygame is imported only when a window opens

    run(Player(instance, result, args.speed), panel)


if __name__ == "__main__":
    main()
