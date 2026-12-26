"""F06-MC-010, Part C, second analysis: calibration measures of one run from its stored logits (NumPy and SciPy only).

All computations are in double precision; the stored logits are single precision. Accuracies, shares and calibration errors are on the scale
from 0 to 1. d = logits minus the largest logit of the row, so d <= 0 and nothing overflows.

Temperature T: beta = 1/T minimises mean(log sum exp(beta d) - beta d_y), a convex function of beta. The minimum is found as the root of the
derivative, without limits on T. Two cases have no finite positive minimum and are kept as such:
  T = infinity  the derivative at beta = 0 is not negative (the logits point away from the labels): every class gets 1/K in the limit;
  T = 0         every row of the fit has its label at the largest logit: the largest class gets probability 1 in the limit.
"""
from math import inf, log, sqrt

import numpy as np
from scipy.optimize import brentq

BINS = 15
UPPER = np.arange(1, BINS + 1) / BINS                                         # bin b holds the confidences in ((b - 1)/15, b/15]


def shifted(z, y):
    """(d, d of the label)"""
    z, y = np.asarray(z, dtype=np.float64), np.asarray(y)
    d = z - z.max(axis=1, keepdims=True)
    return d, d[np.arange(len(y)), y]


def top_probability(d, beta=1.):
    """largest softmax probability of every row at 1/T = beta"""
    if beta == 0.:
        return np.full(len(d), 1. / d.shape[1])
    if beta == inf:
        return 1. / (d == 0.).sum(axis=1)
    return 1. / np.exp(beta * d).sum(axis=1)


def row_nll(d, dy, beta=1.):
    """negative log probability of the label of every row at 1/T = beta"""
    if beta == 0.:
        return np.full(len(d), log(d.shape[1]))
    if beta == inf:
        return np.where(dy == 0., np.log((d == 0.).sum(axis=1)), inf)
    return np.log(np.exp(beta * d).sum(axis=1)) - beta * dy


def calibration_error(confidence, correct):
    """sum over the bins of |sum of correct - sum of confidence| / rows"""
    b = np.minimum(np.searchsorted(UPPER, confidence, side="left"), BINS - 1)
    gap = np.bincount(b, weights=correct.astype(np.float64), minlength=BINS) - np.bincount(b, weights=confidence, minlength=BINS)
    return float(np.abs(gap).sum() / len(confidence))


def best_beta(d, dy):
    """1/T with the smallest mean negative log-likelihood; 0.0 or inf if the smallest value is reached only in the limit; None if all logits of
    every row are equal (every T gives the same value)"""
    def slope(beta):
        e = np.exp(beta * d)
        return float(((e * d).sum(axis=1) / e.sum(axis=1) - dy).mean())

    if not d.any():
        return None
    if slope(0.) >= 0.:                                                       # the same arithmetic as at a tiny beta, so that the search below ends
        return 0.
    if not dy.any():
        return inf
    low = high = 1.
    while slope(low) > 0.:
        low /= 4.
    while slope(high) < 0.:
        high *= 4.
    if low == high:                                                           # slope(1) is exactly 0
        return 1.
    return float(np.exp(brentq(lambda u: slope(np.exp(u)), log(low), log(high), xtol=1e-15, rtol=8.9e-16, maxiter=1000)))


def temperature(beta):
    return None if beta is None else inf if beta == 0. else 0. if beta == inf else 1. / beta


def geometric(ts):
    """geometric mean of temperatures; 0 and infinity are kept as limits; None if both occur or a value is missing"""
    ts = list(ts)
    if not ts or any(t is None for t in ts) or (0. in ts and inf in ts):
        return None
    if 0. in ts or inf in ts:
        return 0. if 0. in ts else inf
    return float(np.exp(np.mean(np.log(ts))))


def test_measures(z, y):
    """accuracy, confidence, logit scale, negative log-likelihood, calibration error, and the same after the crosswise temperature: fitted on
    the rows at the positions 0, 2, 4, ... and used on the rows 1, 3, 5, ..., and the other way round"""
    d, dy = shifted(z, y)
    n, k = d.shape
    predicted = np.asarray(z).argmax(axis=1)                                  # a tie goes to the lower class
    correct = predicted == y
    confidence = top_probability(d)
    z64 = np.asarray(z, dtype=np.float64)
    centred = z64 - z64.mean(axis=1, keepdims=True)
    out = dict(n=n, k=k, correct=int(correct.sum()), tied_rows=int(((d == 0.).sum(axis=1) > 1).sum()), acc=int(correct.sum()) / n, conf=float(confidence.mean()),
               logit_scale=float(sqrt((centred ** 2).mean())), nll=float(row_nll(d, dy).mean()), ece=calibration_error(confidence, correct))
    out["conf_minus_acc"] = out["conf"] - out["acc"]
    even = np.arange(n) % 2 == 0
    betas = {name: best_beta(d[part], dy[part]) for name, part in (("even", even), ("odd", ~even))}
    use = {name: 1. if b is None else b for name, b in betas.items()}
    after, loss = np.empty(n), np.empty(n)
    for part, other in ((even, "odd"), (~even, "even")):
        after[part], loss[part] = top_probability(d[part], use[other]), row_nll(d[part], dy[part], use[other])
    out.update(t_even=temperature(betas["even"]), t_odd=temperature(betas["odd"]), ece_cross=calibration_error(after, correct), nll_cross=float(loss.mean()),
               conf_cross=float(after.mean()), ece_cross_mean_of_halves=(calibration_error(after[even], correct[even]) + calibration_error(after[~even], correct[~even])) / 2)
    out["t_cross"] = geometric([out["t_even"], out["t_odd"]])
    beta = best_beta(d, dy)                                                   # one temperature fitted and used on all test rows; shown beside the crosswise one
    out.update(t_all=temperature(beta), ece_all=calibration_error(top_probability(d, 1. if beta is None else beta), correct))
    return out


def with_temperature(z, y, beta):
    """calibration error and negative log-likelihood of the test rows at a temperature that was fitted elsewhere"""
    d, dy = shifted(z, y)
    b = 1. if beta is None else beta
    return calibration_error(top_probability(d, b), np.asarray(z).argmax(axis=1) == y), float(row_nll(d, dy, b).mean())


def training_measures(z, observed, clean, test_accuracy):
    """shares of the training rows that are predicted as the observed or as the true label, and the gap expected without memorisation"""
    predicted, wrong, k = np.asarray(z).argmax(axis=1), observed != clean, z.shape[1]
    w, a, agree = float(wrong.mean()), test_accuracy, predicted == observed
    out = dict(train_n=len(observed), wrong_n=int(wrong.sum()), wrong_share=w, train_agree=int(agree.sum()) / len(observed), train_agree_correct_rows=int(agree[~wrong].sum()) / int((~wrong).sum()),
               train_agree_wrong_rows=int(agree[wrong].sum()) / int(wrong.sum()) if wrong.any() else None,
               train_true_wrong_rows=int((predicted == clean)[wrong].sum()) / int(wrong.sum()) if wrong.any() else None,
               train_true_all_rows=int((predicted == clean).sum()) / len(observed))
    out["gap"] = out["train_agree"] - a
    out["gap_expected"] = (1 - w) * a + w * (1 - a) / (k - 1) - a
    return out
