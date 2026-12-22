"""Small statistics the evaluation reports share."""

from __future__ import annotations

import math
import random
from typing import Optional, Sequence


def percentile(values: Sequence[float], fraction: float) -> Optional[float]:
    """Nearest-rank, so a small sample reports a value it contains."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(math.ceil(fraction * len(ordered)), 1) - 1]


ITERATIONS = 10_000
SEED = 1432


def paired_permutation(diffs: Sequence[float], *, iterations: int = ITERATIONS,
                       seed: int = SEED) -> Optional[float]:
    """Two-sided p for a mean paired difference of zero, by flipping each pair's sign.

    Exact when the nonzero pairs allow no more than ``iterations`` assignments,
    sampled with a fixed seed otherwise. Ties never change the sum, so they are left out.
    """
    if not diffs:
        return None
    moved = [d for d in diffs if d]
    observed = abs(sum(moved)) - 1e-12
    if 2 ** len(moved) <= iterations:
        hits = sum(abs(sum(d if mask >> i & 1 else -d for i, d in enumerate(moved))) >= observed
                   for mask in range(2 ** len(moved)))
        return hits / 2 ** len(moved)
    rng = random.Random(seed)
    hits = sum(abs(sum(d if rng.random() < 0.5 else -d for d in moved)) >= observed
               for _ in range(iterations))
    return (hits + 1) / (iterations + 1)


def bootstrap_ci(diffs: Sequence[float], *, iterations: int = ITERATIONS, seed: int = SEED,
                 level: float = 0.95) -> tuple[Optional[float], Optional[float]]:
    """Percentile bootstrap interval of the mean paired difference."""
    if not diffs:
        return None, None
    rng, n = random.Random(seed), len(diffs)
    means = sorted(sum(rng.choices(diffs, k=n)) / n for _ in range(iterations))
    tail = (1 - level) / 2
    return percentile(means, tail), percentile(means, 1 - tail)
