"""Small statistics the evaluation reports share."""

from __future__ import annotations

import math
import random
from collections import Counter
from typing import Hashable, Mapping, NamedTuple, Optional, Sequence


def percentile(values: Sequence[float], fraction: float) -> Optional[float]:
    """Nearest-rank, so a small sample reports a value it contains."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(math.ceil(fraction * len(ordered)), 1) - 1]


Z = 1.96


def wilson(successes: int, total: int, z: float = Z) -> tuple[Optional[float], Optional[float]]:
    if not total:
        return (None, None)
    p = successes / total
    denom = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denom
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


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


# -- Student's t (IR-1457) ---------------------------------------------------------


def _beta_fraction(a: float, b: float, x: float) -> float:
    """Continued fraction of the incomplete beta function, by Lentz's method."""
    tiny = 1e-300
    c, d = 1.0, 1 - (a + b) * x / (a + 1)
    d = 1 / (d if abs(d) > tiny else tiny)
    value = d
    for m in range(1, 1000):
        for step in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)),
                     -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1 + step * d
            d = 1 / (d if abs(d) > tiny else tiny)
            c = 1 + step / c
            c = c if abs(c) > tiny else tiny
            value *= c * d
        if abs(c * d - 1) < 1e-14:
            break
    return value


def _incomplete_beta(a: float, b: float, x: float) -> float:
    if x <= 0 or x >= 1:
        return float(x >= 1)
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                     + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return front * _beta_fraction(a, b, x) / a
    return 1 - front * _beta_fraction(b, a, 1 - x) / b


def t_cdf(t: float, df: float) -> float:
    tail = _incomplete_beta(df / 2, 0.5, df / (df + t * t)) / 2
    return tail if t < 0 else 1 - tail


def t_quantile(p: float, df: float) -> float:
    low, high = -1.0, 1.0
    while t_cdf(low, df) > p:
        low *= 2
    while t_cdf(high, df) < p:
        high *= 2
    for _ in range(200):
        mid = (low + high) / 2
        low, high = (mid, high) if t_cdf(mid, df) < p else (low, mid)
    return (low + high) / 2


def _mean_sd(values: Sequence[float]) -> tuple[float, float]:
    mean = math.fsum(values) / len(values)
    return mean, math.sqrt(math.fsum((v - mean) ** 2 for v in values) / (len(values) - 1))


def paired_t_interval(diffs: Sequence[float], *,
                      level: float = 0.95) -> tuple[Optional[float], Optional[float]]:
    """Student's t interval of the mean paired difference; undefined below two pairs."""
    if len(diffs) < 2:
        return None, None
    mean, sd = _mean_sd(diffs)
    half = t_quantile(1 - (1 - level) / 2, len(diffs) - 1) * sd / math.sqrt(len(diffs))
    return mean - half, mean + half


# -- several tests at once ------------------------------------------------------------


def holm(p_values: Mapping[str, float]) -> dict[str, float]:
    """Holm's adjusted p for each named test: compare it with 0.05 directly."""
    adjusted, worst = {}, 0.0
    ordered = sorted(p_values, key=lambda name: p_values[name])
    for rank, name in enumerate(ordered):
        worst = max(worst, min(1.0, (len(ordered) - rank) * p_values[name]))
        adjusted[name] = worst
    return {name: adjusted[name] for name in p_values}


def benjamini_yekutieli(p_values: Sequence[float], q: float = 0.05) -> list[bool]:
    """Which tests are rejected at false discovery rate ``q``, whatever their dependence."""
    m = len(p_values)
    harmonic = sum(1 / i for i in range(1, m + 1))
    order = sorted(range(m), key=lambda i: p_values[i])
    last = max((rank for rank, i in enumerate(order, 1)
                if p_values[i] <= rank * q / (m * harmonic)), default=0)
    rejected = set(order[:last])
    return [i in rejected for i in range(m)]


# -- agreement ----------------------------------------------------------------------


def krippendorff_alpha(units: Sequence[Sequence[Hashable]], *,
                       order: Sequence[Hashable] = ()) -> Optional[float]:
    """Krippendorff's alpha over ``units``, each the values its raters gave.

    Raters may skip units; a unit with fewer than two values pairs nothing. Values are
    labels, unless ``order`` lists them from lowest to highest.
    """
    pairable = [list(unit) for unit in units if len(unit) > 1]
    totals = Counter(value for unit in pairable for value in unit)
    n = sum(totals.values())
    levels = list(order) or list(totals)

    def distance(a, b) -> float:
        if a == b:
            return 0.0
        if not order:
            return 1.0
        low, high = sorted((levels.index(a), levels.index(b)))
        between = sum(totals[v] for v in levels[low:high + 1])
        return (between - (totals[a] + totals[b]) / 2) ** 2

    expected = sum(totals[a] * totals[b] * distance(a, b) for a in totals for b in totals)
    if not expected:
        return None
    observed = 0.0
    for unit in pairable:
        counts = Counter(unit)
        observed += sum(counts[a] * counts[b] * distance(a, b)
                        for a in counts for b in counts) / (len(unit) - 1)
    return 1 - (n - 1) * observed / expected


# -- may a model stand in for a rater? ---------------------------------------------------


def _signed_rank_below(values: Sequence[float]) -> float:
    """Exact one-sided Wilcoxon signed-rank p that ``values`` sit below zero."""
    moved = sorted((v for v in values if v), key=abs)
    doubled, i = [], 0
    while i < len(moved):
        j = i
        while j < len(moved) and math.isclose(abs(moved[j]), abs(moved[i]), abs_tol=1e-12):
            j += 1
        doubled += [i + 1 + j] * (j - i)  # twice the average rank, so ties stay whole
        i = j
    positive = sum(rank for rank, v in zip(doubled, moved) if v > 0)
    ways = Counter({0: 1})
    for rank in doubled:
        step = Counter(ways)
        for total, count in ways.items():
            step[total + rank] += count
        ways = step
    return sum(count for total, count in ways.items() if total <= positive) / 2 ** len(moved)


class AltTest(NamedTuple):
    passed: Optional[bool]
    winning_rate: Optional[float]
    raters: dict


def alternative_annotator_test(judge: Mapping[str, Hashable],
                               raters: Mapping[str, Mapping[str, Hashable]], *,
                               epsilon: float = 0.15, q: float = 0.05) -> AltTest:
    """Calderon, Reichart and Dror's alt-test (arXiv 2501.10970), for labels.

    Each rater is left out in turn, and the judge must agree with the others at least as
    often as that rater does, less ``epsilon``. It passes by beating half the raters.
    """
    rows, p_values = {}, []
    for name, own in raters.items():
        diffs, judge_wins, rater_wins = [], 0, 0
        for item, label in own.items():
            others = [r[item] for other, r in raters.items() if other != name and item in r]
            if not others or item not in judge:
                continue
            judged, rated = others.count(judge[item]), others.count(label)
            judge_wins += judged >= rated
            rater_wins += rated >= judged
            diffs.append((rated >= judged) - (judged >= rated))
        if len(diffs) < 2:
            continue
        shifted = [d - epsilon for d in diffs]
        mean, sd = _mean_sd(shifted)
        if len(diffs) < 30:
            p = _signed_rank_below(shifted)
        elif sd:
            p = t_cdf(mean / (sd / math.sqrt(len(diffs))), len(diffs) - 1)
        else:
            p = 0.0 if mean < 0 else 1.0
        rows[name] = {"items": len(diffs), "judge": judge_wins / len(diffs),
                      "rater": rater_wins / len(diffs), "p": p}
        p_values.append(p)
    if len(rows) < 3:
        return AltTest(None, None, rows)
    for row, beaten in zip(rows.values(), benjamini_yekutieli(p_values, q)):
        row["beaten"] = beaten
    rate = sum(row["beaten"] for row in rows.values()) / len(rows)
    return AltTest(rate >= 0.5, rate, rows)
