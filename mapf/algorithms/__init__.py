"""Registry of the available solvers.

Every solver has the same signature:
    solve(instance, time_limit=60.0, record_trace=False) -> Result
New algorithms are added to ALGORITHMS so that the interface and the
experiments can use them without further changes.
"""

from mapf.algorithms import cbs, independent, joint_astar, lns, prioritized

ALGORITHMS = {
    independent.NAME: independent.solve,
    prioritized.NAME: prioritized.solve,
    joint_astar.NAME: joint_astar.solve,
    cbs.NAME: cbs.solve,
    prioritized.RESTARTS: prioritized.solve_restarts,
    lns.NAME: lns.solve,
    cbs.GREEDY: cbs.solve_greedy,
    cbs.BFS: cbs.solve_bfs,
}
