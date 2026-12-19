import pytest

from mapf.grid import Grid, bfs_distances, manhattan


def test_rows_round_trip():
    rows = ["..@", "@..", "..."]
    grid = Grid.from_rows(rows)
    assert grid.height == 3 and grid.width == 3
    assert grid.obstacles == {(0, 2), (1, 0)}
    assert grid.to_rows() == rows


def test_neighbors_skip_obstacles_and_borders():
    grid = Grid.from_rows([".@.", "...", "..."])
    assert set(grid.neighbors((0, 0))) == {(1, 0)}
    assert set(grid.neighbors((1, 1))) == {(1, 0), (1, 2), (2, 1)}


def test_free_cells():
    grid = Grid.from_rows([".@", ".."])
    assert grid.free_cells() == [(0, 0), (1, 0), (1, 1)]


@pytest.mark.parametrize("rows", [[], ["..", "."], [".x"]])
def test_invalid_maps_are_rejected(rows):
    with pytest.raises(ValueError):
        Grid.from_rows(rows)


def test_manhattan():
    assert manhattan((0, 0), (3, 4)) == 7
    assert manhattan((2, 2), (2, 2)) == 0


def test_bfs_distances_go_around_obstacles():
    grid = Grid.from_rows(["..@.", ".@..", "...."])
    distances = bfs_distances(grid, (0, 3))
    assert distances[(0, 3)] == 0 and distances[(0, 0)] == 7
    assert all(d >= manhattan(cell, (0, 3)) for cell, d in distances.items())


def test_bfs_distances_leave_out_unreachable_cells():
    assert bfs_distances(Grid.from_rows([".@."]), (0, 0)) == {(0, 0): 0}
