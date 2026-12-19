"""Measures computed from the raw experiment results."""

from __future__ import annotations


def effective_branching_factor(generated: int, depth: int, tolerance: float = 1e-6) -> float | None:
    """Effective branching factor b* of a search.

    b* is the branching factor of a uniform tree of depth d that contains
    N + 1 nodes, N being the number of generated nodes:
        N + 1 = 1 + b* + (b*)^2 + ... + (b*)^d
    Returns None when the depth is 0, since b* is then undefined.
    """
    if depth <= 0:
        return None
    target = generated + 1
    if target <= depth + 1:  # not more nodes than a single chain
        return 1.0

    def tree_size(b: float) -> float:
        # Stops as soon as the target is passed, so large b cannot overflow.
        total, term = 0.0, 1.0
        for _ in range(depth + 1):
            total += term
            if total >= target:
                break
            term *= b
        return total

    low, high = 1.0, float(max(generated, 2))
    while high - low > tolerance:
        mid = (low + high) / 2
        if tree_size(mid) < target:
            low = mid
        else:
            high = mid
    return (low + high) / 2
