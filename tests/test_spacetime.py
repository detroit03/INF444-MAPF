import random

import pytest

from mapf.algorithms.astar import astar
from mapf.algorithms.spacetime import Constraints, spacetime_astar
from mapf.grid import Grid, bfs_distances, manhattan
from mapf.result import path_cost
from mapf.search import Deadline, SearchStats, SearchTimeout


def random_grid(rng, size, density):
    obstacles = {
        (r, c) for r in range(size) for c in range(size) if rng.random() < density
    }
    return Grid(size, size, obstacles)


def random_constraints(rng, grid, max_time):
    constraints = Constraints()
    free = grid.free_cells()
    for _ in range(rng.randint(0, 25)):
        constraints.add_vertex(rng.choice(free), rng.randint(1, max_time))
    for _ in range(rng.randint(0, 25)):
        source = rng.choice(free)
        for target in grid.neighbors(source):
            constraints.add_edge(source, target, rng.randint(0, max_time - 1))
    return constraints


def reference_cost(grid, start, goal, constraints, max_time):
    # BFS over time steps without heuristic, used as ground truth
    reached = {start}
    for t in range(max_time + 1):
        if goal in reached and all(
            (goal, later) not in constraints.vertices for later in range(t, max_time + 1)
        ):
            return t
        reached = {
            nxt
            for cell in reached
            for nxt in (cell, *grid.neighbors(cell))
            if (nxt, t + 1) not in constraints.vertices
            and (cell, nxt, t) not in constraints.edges
        }
    return None


def assert_respects(grid, path, start, goal, constraints):
    assert path[0] == start and path[-1] == goal
    for t, (here, there) in enumerate(zip(path, path[1:])):
        assert grid.is_free(there) and manhattan(here, there) <= 1
        assert (there, t + 1) not in constraints.vertices
        assert (here, there, t) not in constraints.edges
    for cell, t in constraints.vertices:
        assert not (cell == goal and t >= len(path) - 1)


def test_matches_astar_without_constraints():
    rng = random.Random(444)
    for _ in range(100):
        grid = random_grid(rng, rng.randint(4, 12), rng.uniform(0.0, 0.35))
        start, goal = rng.sample(grid.free_cells(), 2)
        expected = astar(grid, start, goal)
        path = spacetime_astar(grid, start, goal)
        assert (path is None) == (expected is None)
        if path is not None:
            assert len(path) == len(expected)


def test_vertex_constraint_wait():
    grid = Grid.from_rows(["...."])
    constraints = Constraints()
    constraints.add_vertex((0, 1), 1)
    path = spacetime_astar(grid, (0, 0), (0, 3), constraints)
    assert path == [(0, 0), (0, 0), (0, 1), (0, 2), (0, 3)]


def test_edge_constraint_direction():
    grid = Grid.from_rows(["..."])
    constraints = Constraints()
    constraints.add_edge((0, 1), (0, 2), 1)
    path = spacetime_astar(grid, (0, 0), (0, 2), constraints)
    assert len(path) - 1 == 3
    opposite = Constraints()
    opposite.add_edge((0, 2), (0, 1), 1)
    assert len(spacetime_astar(grid, (0, 0), (0, 2), opposite)) - 1 == 2


def test_goal_blocked_later():
    grid = Grid.from_rows(["..."])
    constraints = Constraints()
    constraints.add_vertex((0, 2), 5)
    path = spacetime_astar(grid, (0, 0), (0, 2), constraints)
    assert len(path) - 1 == 6 and path[5] != (0, 2)
    assert path_cost(path) == 6


def test_leave_goal_and_return():
    grid = Grid.from_rows([".."])
    constraints = Constraints()
    constraints.add_vertex((0, 0), 2)
    assert spacetime_astar(grid, (0, 0), (0, 0), constraints) == [(0, 0), (0, 0), (0, 1), (0, 0)]


def test_unreachable():
    grid = Grid.from_rows([".@.", ".@."])
    assert spacetime_astar(grid, (0, 0), (0, 2)) is None

    single = Grid.from_rows(["."])
    constraints = Constraints()
    constraints.add_vertex((0, 0), 3)
    assert spacetime_astar(single, (0, 0), (0, 0), constraints) is None

    at_start = Constraints()
    at_start.add_vertex((0, 0), 0)
    assert spacetime_astar(Grid(2, 2), (0, 0), (1, 1), at_start) is None


def test_optimal_under_random_constraints():
    rng = random.Random(12)
    solved = failed = 0
    for _ in range(300):
        grid = random_grid(rng, rng.randint(2, 6), rng.uniform(0.0, 0.35))
        free = grid.free_cells()
        if len(free) < 2:
            continue
        start, goal = rng.sample(free, 2)
        constraints = random_constraints(rng, grid, max_time=8)
        expected = reference_cost(grid, start, goal, constraints, 8 + len(free))
        path = spacetime_astar(grid, start, goal, constraints)
        if expected is None:
            failed += 1
            assert path is None
        else:
            solved += 1
            assert_respects(grid, path, start, goal, constraints)
            assert len(path) - 1 == path_cost(path) == expected
    assert solved > 50 and failed > 10


def test_counters_and_trace():
    grid = Grid.from_rows(["....", "...."])
    stats = SearchStats(record_trace=True)
    spacetime_astar(grid, (0, 0), (1, 3), stats=stats, agent=2)
    assert stats.generated >= stats.expanded >= 5
    assert len(stats.trace) == stats.expanded
    assert stats.trace[0] == {"event": "expand", "agent": 2, "cell": (0, 0), "g": 0, "h": 4}


def test_deadline():
    with pytest.raises(SearchTimeout):
        spacetime_astar(Grid(50, 50), (0, 0), (49, 49), deadline=Deadline(0.0))


def test_blocked_from():
    grid = Grid.from_rows(["...", ".@."])
    constraints = Constraints()
    constraints.block_from((0, 1), 2)
    assert len(spacetime_astar(grid, (0, 0), (0, 2), constraints)) - 1 == 2  # passes at t=1
    constraints.block_from((0, 1), 1)
    assert spacetime_astar(grid, (0, 0), (0, 2), constraints) is None
    assert spacetime_astar(grid, (0, 0), (0, 1), constraints) is None


def test_exact_distances_same_cost_fewer_nodes():
    rng = random.Random(7)
    saved = 0
    for _ in range(40):
        grid = random_grid(rng, 10, 0.25)
        start, goal = rng.sample(grid.free_cells(), 2)
        distances = bfs_distances(grid, goal)
        constraints = random_constraints(rng, grid, 12)
        plain, exact = SearchStats(), SearchStats()
        expected = spacetime_astar(grid, start, goal, constraints, plain)
        path = spacetime_astar(grid, start, goal, constraints, exact, distances=distances)
        assert (path is None) == (expected is None)
        if path is not None:
            assert path_cost(path) == path_cost(expected)
            saved += plain.expanded - exact.expanded
    assert saved > 0


def test_exact_distances_go_straight_to_the_goal():
    grid = Grid.from_rows([".....", ".@@@.", ".@...", ".@.@.", "...@."])
    stats = SearchStats()
    path = spacetime_astar(grid, (2, 2), (0, 0), stats=stats, distances=bfs_distances(grid, (0, 0)))
    assert stats.expanded == len(path) == 9
