from mapf.result import Result, path_cost, position_at


def test_path_cost_ignores_trailing_waits():
    assert path_cost([(0, 0)]) == 0
    assert path_cost([(0, 0), (0, 1), (0, 2)]) == 2
    assert path_cost([(0, 0), (0, 1), (0, 1), (0, 1)]) == 1


def test_waits_before_the_end_are_counted():
    assert path_cost([(0, 0), (0, 0), (0, 1)]) == 2


def test_leaving_the_goal_is_counted():
    # The agent is on its final cell at t=1, leaves it and comes back at t=3.
    assert path_cost([(0, 0), (0, 1), (0, 2), (0, 1)]) == 3


def test_position_after_the_end():
    path = [(0, 0), (0, 1)]
    assert position_at(path, 0) == (0, 0)
    assert position_at(path, 5) == (0, 1)


def test_soc_and_makespan():
    result = Result("test", [[(0, 0), (0, 1), (0, 2)], [(1, 0), (1, 1)]], True)
    assert result.soc == 3
    assert result.makespan == 2


def test_no_paths():
    result = Result("test", None, False)
    assert result.soc is None and result.makespan is None
