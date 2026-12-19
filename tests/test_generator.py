import pytest

from mapf.algorithms.astar import astar
from mapf.generator import generate_instance, largest_region
from mapf.grid import Grid
from mapf.instance import Instance


def test_same_seed_same_instance():
    a = generate_instance(12, 10, 0.25, 5, seed=3)
    b = generate_instance(12, 10, 0.25, 5, seed=3)
    assert a == b


def test_different_seeds_differ():
    a = generate_instance(12, 12, 0.2, 4, seed=1)
    b = generate_instance(12, 12, 0.2, 4, seed=2)
    assert (a.grid, a.starts, a.goals) != (b.grid, b.starts, b.goals)


@pytest.mark.parametrize("density", [0.0, 0.1, 0.3])
def test_exact_obstacle_count(density):
    instance = generate_instance(10, 20, density, 3, seed=0)
    assert len(instance.grid.obstacles) == round(density * 200)


def test_name_describes_the_parameters():
    assert generate_instance(8, 8, 0.1, 2, seed=5).name == "8x8_d0.1_k2_s5"


def test_starts_and_goals_are_distinct_and_reachable():
    for seed in range(50):
        instance = generate_instance(16, 16, 0.3, 8, seed)
        cells = instance.starts + instance.goals
        assert len(set(cells)) == 2 * instance.num_agents
        for start, goal in zip(instance.starts, instance.goals):
            assert astar(instance.grid, start, goal) is not None


def test_generated_instance_survives_a_file_round_trip(tmp_path):
    instance = generate_instance(9, 7, 0.2, 3, seed=8)
    file = tmp_path / "x.txt"
    instance.save(file)
    loaded = Instance.load(file)
    assert (loaded.grid, loaded.starts, loaded.goals) == (instance.grid, instance.starts, instance.goals)


def test_too_many_agents_is_rejected():
    with pytest.raises(ValueError):
        generate_instance(3, 3, 0.0, 5, seed=0)


@pytest.mark.parametrize("density", [-0.1, 1.0])
def test_invalid_density_is_rejected(density):
    with pytest.raises(ValueError):
        generate_instance(5, 5, density, 1, seed=0)


def test_largest_region():
    grid = Grid.from_rows(["..@.", "..@.", "@@@."])
    assert largest_region(grid) == [(0, 0), (0, 1), (1, 0), (1, 1)]
