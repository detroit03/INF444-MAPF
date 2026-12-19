import heapq
from itertools import product
from pathlib import Path

from mapf.algorithms import ALGORITHMS
from mapf.algorithms.independent import solve as independent
from mapf.algorithms.joint_astar import solve
from mapf.algorithms.prioritized import solve as prioritized
from mapf.generator import generate_instance
from mapf.grid import Grid
from mapf.instance import Instance
from mapf.validate import validate

INSTANCES = Path(__file__).resolve().parent.parent / "instances"


def reference_cost(instance):
    # ground-truth SOC with Dijkstra (goal waits only count if agent moves again)
    k, goals = instance.num_agents, instance.goals
    frontier = [(0, instance.starts, (0,) * k)]
    closed = set()
    while frontier:
        cost, cells, waits = heapq.heappop(frontier)
        if cells == goals:
            return cost
        if (cells, waits) in closed:
            continue
        closed.add((cells, waits))
        for targets in product(*[(c, *instance.grid.neighbors(c)) for c in cells]):
            if len(set(targets)) < k:
                continue
            if any(targets[i] == cells[j] and targets[j] == cells[i]
                   for i in range(k) for j in range(i)):
                continue
            new_cost, new_waits = cost, []
            for here, there, goal, wait in zip(cells, targets, goals, waits):
                if here == there == goal:
                    new_waits.append(wait + 1)
                else:
                    new_cost += wait + 1
                    new_waits.append(0)
            heapq.heappush(frontier, (new_cost, targets, tuple(new_waits)))
    return None


def test_registered():
    assert ALGORITHMS["joint_astar"] is solve


def test_corridor_optimal():
    instance = Instance.load(INSTANCES / "corridor.txt")
    result = solve(instance)
    assert validate(instance, result.paths).valid
    assert result.soc == 15


def test_yields_from_goal():
    grid = Grid.from_rows(["@.@", "..."])
    instance = Instance(grid, ((1, 1), (1, 0)), ((1, 1), (1, 2)))
    assert not prioritized(instance).success
    result = solve(instance)
    assert validate(instance, result.paths).valid
    assert result.soc == 2 + 2


def test_starts_on_goals():
    instance = Instance(Grid(2, 2), ((0, 0), (1, 1)), ((0, 0), (1, 1)))
    result = solve(instance)
    assert result.soc == 0 and result.paths == [[(0, 0)], [(1, 1)]]


def test_impossible_swap():
    instance = Instance(Grid(1, 3), ((0, 0), (0, 2)), ((0, 2), (0, 0)))
    result = solve(instance)
    assert not result.success and result.paths is None and not result.timed_out


def test_cycle_rotation():
    cells = ((0, 0), (0, 1), (1, 1), (1, 0))
    instance = Instance(Grid(2, 2), cells, cells[1:] + cells[:1])
    result = solve(instance)
    assert validate(instance, result.paths).valid and result.soc == 4


def test_optimal_on_random_instances():
    detours = 0
    for seed in range(60):
        instance = generate_instance(3, 3, 0.2, 2 + seed % 2, seed)
        result = solve(instance)
        expected = reference_cost(instance) if result.success else None
        if result.success:
            assert validate(instance, result.paths).valid
            assert result.soc == expected
            if result.soc > independent(instance).soc:
                detours += 1
        else:
            assert not result.timed_out
    assert detours > 5


def test_never_worse_than_prioritized():
    compared = 0
    for seed in range(20):
        instance = generate_instance(6, 6, 0.2, 3, seed)
        result, other = solve(instance), prioritized(instance)
        assert validate(instance, result.paths).valid
        if other.success:
            compared += 1
            assert independent(instance).soc <= result.soc <= other.soc
    assert compared > 10


def test_trace_is_recorded_on_demand():
    instance = Instance.load(INSTANCES / "corridor.txt")
    assert solve(instance).trace == []
    traced = solve(instance, record_trace=True)
    assert len(traced.trace) == traced.expanded
    assert traced.trace[0] == {"event": "expand", "cells": [(1, 0), (1, 6)], "g": 0, "h": 12}


def test_time_limit():
    result = solve(Instance.load(INSTANCES / "corridor.txt"), time_limit=0.0)
    assert result.timed_out and not result.success
