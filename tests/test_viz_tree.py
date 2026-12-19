from mapf.algorithms.cbs import solve as cbs
from mapf.generator import generate_instance
from viz.tree import MAX_RADIUS, branch, place, slots


def node(i, parent=None):
    event = {"event": "cbs_node", "id": i, "cost": 10 + i, "conflicts": 1}
    if parent is not None:
        event.update(parent=parent, agent=i % 2, cell=(1, 3), time=3)
    return event


# 0 has the children 1 and 2, 1 has 3 and 4, 4 has 5; 2 was logged before 1
NODES = [node(0), node(2, 0), node(1, 0), node(4, 1), node(3, 1), node(5, 4)]


def test_children_sit_under_their_parent():
    assert slots(NODES) == {0: (1.25, 0), 1: (0.5, 1), 2: (2.0, 1), 3: (0.0, 2), 4: (1.0, 2), 5: (1.0, 3)}
    assert slots(NODES[:3]) == {0: (0.5, 0), 1: (0.0, 1), 2: (1.0, 1)}  # the tree so far
    assert slots(NODES[:1]) == {0: (0.0, 0)} and slots([]) == {}


def test_branch_goes_up_to_the_root():
    assert branch(NODES) == {5, 4, 1, 0}
    assert branch(NODES[:2]) == {2, 0}
    assert branch([]) == set()


def test_small_tree_is_centred_and_not_stretched():
    placed = place(NODES, 400, 300)
    assert (placed.depth, placed.radius) == (3, MAX_RADIUS)
    xs = [x for x, _ in placed.points.values()]
    assert min(xs) + max(xs) == 400
    assert placed.points[0][1] < placed.points[1][1] == placed.points[2][1] < placed.points[5][1]
    assert place([], 400, 300).points == {}


def test_big_tree_stays_inside_the_box():
    instance = generate_instance(8, 8, 0.2, 8, 2)
    nodes = [e for e in cbs(instance, record_trace=True).trace if e["event"] == "cbs_node"]
    assert len(nodes) > 100
    placed = place(nodes, 400, 300)
    r = placed.radius
    assert 0 < r < 5 and placed.dx >= 2 * r
    assert all(r <= x <= 400 - r and r <= y <= 300 - r for x, y in placed.points.values())
