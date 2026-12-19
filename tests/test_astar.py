import random
from collections import deque

import pytest

from mapf.algorithms.astar import astar
from mapf.grid import Grid, manhattan
from mapf.search import Deadline, SearchStats, SearchTimeout


def bfs_distance(grid, start, goal):
    dist = {start: 0}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if cell == goal:
            return dist[cell]
        for nxt in grid.neighbors(cell):
            if nxt not in dist:
                dist[nxt] = dist[cell] + 1
                queue.append(nxt)
    return None


def random_grid(rng, size, density):
    obstacles = {
        (r, c) for r in range(size) for c in range(size) if rng.random() < density
    }
    return Grid(size, size, obstacles)


def assert_valid_path(grid, path, start, goal):
    assert path[0] == start and path[-1] == goal
    for a, b in zip(path, path[1:]):
        assert grid.is_free(b)
        assert manhattan(a, b) == 1


def test_path_around_a_wall():
    grid = Grid.from_rows(["....", ".@@.", "...."])
    path = astar(grid, (2, 0), (2, 3))
    assert_valid_path(grid, path, (2, 0), (2, 3))
    assert len(path) - 1 == 3


def test_start_equals_goal():
    grid = Grid.from_rows(["..."])
    assert astar(grid, (0, 1), (0, 1)) == [(0, 1)]


def test_unreachable_goal_returns_none():
    grid = Grid.from_rows([".@.", ".@.", ".@."])
    assert astar(grid, (0, 0), (0, 2)) is None


def test_matches_bfs_on_random_grids():
    rng = random.Random(444)
    for _ in range(200):
        grid = random_grid(rng, rng.randint(4, 16), rng.uniform(0.0, 0.35))
        free = grid.free_cells()
        if len(free) < 2:
            continue
        start, goal = rng.sample(free, 2)
        expected = bfs_distance(grid, start, goal)
        path = astar(grid, start, goal)
        if expected is None:
            assert path is None
        else:
            assert_valid_path(grid, path, start, goal)
            assert len(path) - 1 == expected


def test_manhattan_is_admissible_on_random_grids():
    rng = random.Random(7)
    for _ in range(200):
        grid = random_grid(rng, 12, 0.3)
        free = grid.free_cells()
        start, goal = rng.sample(free, 2)
        true_distance = bfs_distance(grid, start, goal)
        if true_distance is not None:
            assert manhattan(start, goal) <= true_distance


def test_counters_and_trace():
    grid = Grid.from_rows(["....", "...."])
    stats = SearchStats(record_trace=True)
    astar(grid, (0, 0), (1, 3), stats, agent=0)
    assert stats.expanded >= 5  # at least the cells of a shortest path
    assert stats.generated >= stats.expanded
    assert len(stats.trace) == stats.expanded
    assert stats.trace[0] == {"event": "expand", "agent": 0, "cell": (0, 0), "g": 0, "h": 4}


def test_deadline_stops_the_search():
    grid = Grid(50, 50)
    with pytest.raises(SearchTimeout):
        astar(grid, (0, 0), (49, 49), deadline=Deadline(0.0))
