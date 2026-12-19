"""Large neighbourhood search (LNS): local search over complete solutions.

Starts from a prioritized-planning solution. Each round removes the paths of a
few agents and plans them again around the others; the new solution is kept
when its sum of costs is not higher (hill climbing with sideways moves).
Anytime: it stops when the cost reaches the lower bound, after ROUNDS rounds
or at the time limit, and returns the best solution found. Neither complete
(it needs a first solution) nor optimal.
"""

from __future__ import annotations

import random
import time

from mapf.algorithms.astar import astar
from mapf.algorithms.prioritized import orders, plan_in_order
from mapf.instance import Instance
from mapf.result import Path, Result, path_cost
from mapf.search import Deadline, SearchStats, SearchTimeout

NAME = "lns"
ROUNDS = 100
NEIGHBOURHOOD = 4  # agents replanned in a round
SEED = 0


def solve(instance: Instance, time_limit: float | None = 60.0, record_trace: bool = False) -> Result:
    stats = SearchStats(record_trace=record_trace)
    deadline = Deadline(time_limit)
    start_time = time.perf_counter()
    rng = random.Random(SEED)
    paths = None
    timed_out = False

    try:
        paths = _first_solution(instance, rng, stats, deadline)
        if paths is not None:
            _improve(instance, paths, rng, stats, deadline)
    except SearchTimeout:
        timed_out = paths is None  # anytime: a solution found before the limit is still returned

    return Result(
        algorithm=NAME,
        paths=paths,
        success=paths is not None,
        expanded=stats.expanded,
        generated=stats.generated,
        runtime=time.perf_counter() - start_time,
        timed_out=timed_out,
        trace=stats.trace,
    )


def _first_solution(instance: Instance, rng: random.Random, stats: SearchStats,
                    deadline: Deadline) -> list[Path] | None:
    for order in orders(instance.num_agents, rng):
        paths = plan_in_order(instance, order, stats, deadline)
        if paths is not None:
            return paths
    return None


def _improve(instance: Instance, paths: list[Path], rng: random.Random, stats: SearchStats,
             deadline: Deadline) -> None:
    """Hill climbing on `paths`, changed in place so that a timeout keeps the progress."""
    agents = range(instance.num_agents)
    # length of each agent's shortest path alone: their sum is a lower bound of the cost
    shortest = [len(astar(instance.grid, instance.starts[agent], instance.goals[agent],
                          stats, deadline, agent)) - 1 for agent in agents]
    costs = [path_cost(path) for path in paths]
    stats.log("lns_round", round=0, cost=sum(costs))

    for round_ in range(1, ROUNDS + 1):
        delays = [costs[agent] - shortest[agent] for agent in agents]
        if not any(delays):
            return  # every agent is on a shortest path: optimal
        chosen = _neighbourhood(delays, rng)
        fixed = {agent: paths[agent] for agent in agents if agent not in chosen}
        candidate = plan_in_order(instance, chosen, stats, deadline, fixed)
        if candidate is None:
            continue
        new_costs = [path_cost(path) for path in candidate]
        if sum(new_costs) <= sum(costs):
            paths[:] = candidate
            costs = new_costs
        stats.log("lns_round", round=round_, agents=chosen, cost=sum(costs))


def _neighbourhood(delays: list[int], rng: random.Random) -> list[int]:
    """A delayed agent, drawn in proportion to its delay, and random other agents."""
    agents = list(range(len(delays)))
    seed = rng.choices(agents, weights=delays)[0]
    others = [agent for agent in agents if agent != seed]
    chosen = [seed] + rng.sample(others, min(NEIGHBOURHOOD - 1, len(others)))
    rng.shuffle(chosen)
    return chosen
