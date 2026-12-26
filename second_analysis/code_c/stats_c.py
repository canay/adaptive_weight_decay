"""F06-MC-010, Part C, second analysis: exact sign-flip test, Holm, bootstrap over the data sets.

Written from the protocol (version 9.3, Appendix A.8) without sight of the first program (compare.py) or of its results.

Every mean and every test is computed with exact fractions. A stored accuracy is a double, and a double is a fraction with a power of two as
denominator, so nothing is rounded before the final conversion to a double.
"""
from fractions import Fraction
from math import factorial, lcm, sqrt

import numpy as np

DRAWS = 20000
SEED = 20261222
LIMIT_POINTS = Fraction(1, 2)                                                 # "passed": mean of at least 0.5 points and Holm p < .05
ALPHA = Fraction(1, 20)


def exact(x):
    """a number as a fraction, without rounding"""
    return x if isinstance(x, Fraction) else Fraction(x)


def mean(xs):
    xs = [exact(x) for x in xs]
    assert xs, "mean of nothing"
    return sum(xs, Fraction(0)) / len(xs)


def sign_flip(values):
    """(number of sign patterns whose |sum| is at least the observed |sum|, number of patterns); integers with a common denominator"""
    values = [exact(v) for v in values]
    scale = lcm(*(v.denominator for v in values))
    numbers = [v.numerator * (scale // v.denominator) for v in values]
    observed, sums = abs(sum(numbers)), [0]
    for a in numbers:
        sums = [s + a for s in sums] + [s - a for s in sums]
    return sum(abs(s) >= observed for s in sums), len(sums)


def sign_flip_float(values, tolerance=1e-12):
    """the same test in double precision with a tolerance for ties; only a check of sign_flip()"""
    values = np.array([float(v) for v in values])
    n = len(values)
    signs = 1 - 2 * ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1)
    sums = np.abs(signs @ values)
    return int((sums >= abs(values.sum()) - tolerance * max(1., np.abs(values).sum())).sum()), 2 ** n


def holm(ps):
    """adjusted p-values in the order of the input: sorted, times m, m - 1, ..., 1, at most 1, never decreasing"""
    ps = [exact(p) for p in ps]
    out, worst = [None] * len(ps), Fraction(0)
    for rank, i in enumerate(sorted(range(len(ps)), key=lambda i: ps[i])):
        worst = max(worst, min(Fraction(1), ps[i] * (len(ps) - rank)))
        out[i] = worst
    return out


def compositions(total, parts):
    """all vectors of `parts` counts with the given total"""
    if parts == 1:
        yield (total,)
        return
    for first in range(total + 1):
        for rest in compositions(total - first, parts - 1):
            yield (first,) + rest


class Bootstrap:
    """percentile interval of the mean over n data sets: one table of 20,000 resamples, and the exact distribution of the resampled mean (all
    count vectors with their multinomial weights), which gives the interval of infinitely many draws and the range that the Monte Carlo error of
    20,000 draws can reach"""

    def __init__(self, n, draws=DRAWS, seed=SEED):
        self.n, self.draws = n, draws
        self.table = np.random.default_rng(seed).integers(0, n, size=(draws, n))
        self.counts = np.array(list(compositions(n, n)), dtype=np.int64)
        weight = np.array([float(Fraction(factorial(n), int(np.prod([factorial(int(c)) for c in row], dtype=object))) / n ** n) for row in self.counts])
        assert abs(weight.sum() - 1) < 1e-12
        self.weight = weight

    def quantile(self, values, ps):
        """smallest resampled mean whose distribution function reaches p"""
        means = self.counts @ values / self.n
        order = np.argsort(means, kind="stable")
        reached = np.cumsum(self.weight[order])
        at = np.minimum(np.searchsorted(reached, np.asarray(ps) - 1e-13), len(means) - 1)
        return means[order][at]

    def interval(self, values):
        values = np.array([float(v) for v in values])
        assert len(values) == self.n
        low, high = np.percentile(values[self.table].mean(axis=1), [2.5, 97.5])
        se = sqrt(.025 * .975 / self.draws)
        q = self.quantile(values, [.025, .975, .025 - 4 * se, .025 + 4 * se, .975 - 4 * se, .975 + 4 * se])
        return dict(low=float(low), high=float(high), exact_low=float(q[0]), exact_high=float(q[1]),
                    low_range_4se=[float(q[2]), float(q[3])], high_range_4se=[float(q[4]), float(q[5])])


def summary(per_set, boot):
    """mean, exact sign-flip p and interval of one value per data set; values as given (points or the scale of the measure)"""
    m, (count, patterns) = mean(per_set), sign_flip(per_set)
    check = sign_flip_float(per_set)
    return dict(mean=float(m), p=float(Fraction(count, patterns)), p_count=count, patterns=patterns, p_count_double_precision=check[0],
                interval=boot.interval(per_set), n_sets=len(per_set)), m, Fraction(count, patterns)


def family(effects, boot, limit=LIMIT_POINTS):
    """effects: name -> one value per data set (points). Every comparison with raw p, Holm p over the family, interval and decision"""
    names = list(effects)
    rows = [summary(effects[n], boot) for n in names]
    adjusted = holm([p for _, _, p in rows])
    out = {}
    for n, (row, m, p), h in zip(names, rows, adjusted):
        out[n] = dict(row, p_holm=float(h), holm_over=len(names))
        if limit is not None:
            out[n]["passed"] = bool(m >= limit and h < ALPHA)
    return out
