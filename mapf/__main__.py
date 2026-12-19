"""Solve an instance file from the command line.

    python -m mapf instances/corridor.txt
    python -m mapf instances/corridor.txt --algorithm independent --paths
"""

from __future__ import annotations

import argparse

from mapf.algorithms import ALGORITHMS
from mapf.instance import Instance
from mapf.validate import validate


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m mapf")
    parser.add_argument("instance", help="path to an instance file")
    parser.add_argument("-a", "--algorithm", choices=sorted(ALGORITHMS), default="independent")
    parser.add_argument("-t", "--time-limit", type=float, default=60.0)
    parser.add_argument("--paths", action="store_true", help="print the path of each agent")
    args = parser.parse_args()

    instance = Instance.load(args.instance)
    result = ALGORITHMS[args.algorithm](instance, time_limit=args.time_limit)

    print(f"instance    {instance.name}: {instance.grid.height}x{instance.grid.width}, "
          f"{instance.num_agents} agents")
    print(f"algorithm   {result.algorithm}")
    print(f"success     {result.success}" + ("  (time limit reached)" if result.timed_out else ""))
    if result.success:
        report = validate(instance, result.paths)
        print(f"valid       {report.valid}")
        print(f"conflicts   {len(report.conflicts)}")
        for error in report.errors:
            print(f"error       {error}")
    print(f"soc         {result.soc}")
    print(f"makespan    {result.makespan}")
    print(f"expanded    {result.expanded}")
    print(f"generated   {result.generated}")
    print(f"runtime     {result.runtime * 1000:.2f} ms")
    if args.paths and result.paths:
        for agent, path in enumerate(result.paths):
            print(f"agent {agent}: " + " ".join(f"{r},{c}" for r, c in path))


if __name__ == "__main__":
    main()
