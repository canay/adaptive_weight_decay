"""F06-MC-010, Part B, second analysis: measures of one network from its stored arrays, and total decay under the changing learning rate.

Definitions: protocol Sections 4.3, 5, 10 (rows test.ece and test.nll) and 15; DEFINITIONS.md. Double precision throughout; the arrays come from
scores.npz (test logits in single precision, predicted classes of the training images). Nothing here knows a result of the first program."""
import math

import numpy as np

EDGES = np.arange(1, 16) / 15                    # bin b (1 to 15) holds the confidences in ((b - 1)/15, b/15]
NO_CLASS = 255                                   # stored in place of a class if a logit on the training images was not finite


# ------------------------------------------------------------------------------------------------ one network
def test_measures(z, y):
    """z: test logits (images x classes); y: true classes. Every logit must be finite."""
    z, y = np.asarray(z, dtype=np.float64), np.asarray(y)
    n, k = z.shape
    predicted = z.argmax(1)                      # tie: the lower class
    right = predicted == y
    top = z.max(1)
    total = np.exp(z - top[:, None]).sum(1)
    confidence = 1 / total                       # probability of the largest logit
    log_p = z[np.arange(n), y] - top - np.log(total)
    b = np.searchsorted(EDGES, confidence, side="left")
    gap = np.bincount(b, weights=right - confidence, minlength=15)      # images of the bin times (accuracy - mean confidence)
    centred = z - z.mean(1, keepdims=True)
    hits, of_class = np.bincount(y[right], minlength=k), np.bincount(y, minlength=k)
    return dict(n=n, correct=int(right.sum()), accuracy=float(right.mean()), class_correct=hits.tolist(), class_n=of_class.tolist(),
                balanced_accuracy=float((hits[of_class > 0] / of_class[of_class > 0]).mean()), ece=float(np.abs(gap).sum() / n), filled_bins=len(set(b.tolist())),
                nll=float(-log_p.mean()), confidence=float(confidence.mean()), logit_scale=math.sqrt(float((centred ** 2).mean())),
                top_share=float(np.bincount(predicted, minlength=k).max() / n))


def train_measures(predicted, observed, truth):
    """predicted: class of every training image (without augmentation) by the scored network; observed: labels used in training; truth: clean labels.
    learned: images with a wrong label for which exactly this wrong label is predicted; restored: the true class is predicted instead"""
    if (predicted == NO_CLASS).any():
        return dict(train_finite=False)
    wrong = observed != truth
    n, m = len(truth), int(wrong.sum())
    learned, restored = int((predicted[wrong] == observed[wrong]).sum()), int((predicted[wrong] == truth[wrong]).sum())
    kept, all_true = int((predicted[~wrong] == truth[~wrong]).sum()), int((predicted == truth).sum())
    return dict(train_finite=True, wrong_labels=m, learned_wrong=learned, restored_wrong=restored, correct_labels=n - m, correct_labels_right=kept, train_truth_right=all_true,
                learned_share=learned / m if m else None, restored_share=restored / m if m else None, correct_labels_share=kept / (n - m) if n > m else None,
                train_truth_share=all_true / n, train_observed_share=(learned + kept) / n)


# ------------------------------------------------------------------------------------------------ total decay
def rates(lr, steps, epochs):
    """learning rate of every step, one row per epoch: lr (1 + cos(pi t / T)) / 2 for t = 0 to T - 1, T = epochs x steps"""
    total = steps * epochs
    return (lr * (1 + np.cos(math.pi * np.arange(total) / total)) / 2).reshape(epochs, steps)


def decay(x):
    """-log|1 - x| of every product x = learning rate x coefficient; infinite at x = 1"""
    x = np.asarray(x, dtype=np.float64)
    with np.errstate(divide="ignore"):
        return np.where(x < 1, -np.log1p(-np.minimum(x, 1)), -np.log(np.maximum(x - 1, 0)))


def total_decay(eta, coefficients):
    """total decay of one coefficient per epoch (a number: the same in every epoch)"""
    c = np.broadcast_to(np.asarray(coefficients, dtype=np.float64), (len(eta),))
    return math.fsum(decay(eta * c[:, None]).ravel())


def factor_for(products, wanted):
    """the number k with sum of -log(1 - k x) = wanted over all products x >= 0, below k = 1 / max x (bisection to the last digit). With x = the
    learning rates k is the equivalent constant of a total decay; with x = learning rate x coefficient it is the factor of the exact-match arm"""
    x = np.asarray(products, dtype=np.float64).ravel()
    x = x[x > 0]
    if wanted == 0:
        return 0.0
    low, high = 0.0, min(wanted / math.fsum(x), 1 / float(x.max()))      # -log(1 - v) >= v: the root lies at or below the first number
    with np.errstate(divide="ignore", invalid="ignore"):
        while True:
            middle = (low + high) / 2
            if middle in (low, high):
                return low
            if float(-np.log1p(-middle * x).sum()) < wanted:
                low = middle
            else:                                 # also infinite or undefined: at or beyond the pole
                high = middle


# ------------------------------------------------------------------------------------------------ rules A and B
def internal_path(rule, norm0, norms, losses, rate_sums, windows):
    """internal coefficient of rule A or B in every epoch that ran, from the recorded norms, losses and sums of the learning rates (Appendix A.3;
    Section 15: rule A divides the norm growth by the sum of the learning rates of the epoch)"""
    path, value, growth, before, loss_before = [], 0.0, 0.0, norm0, None
    for w, (norm, loss, rate_sum) in enumerate(zip(norms, losses, rate_sums)):
        path.append(value)
        if norm is None or loss is None:
            break
        growth = .5 * growth + .5 * (norm - before) / (before + 1e-12)
        progress = 0.0 if loss_before is None else (loss_before - loss) / (loss_before + 1e-8)
        if 1 <= w <= windows - 2:
            value = min(30.0, max(0.0, value + min(1.0, max(-1.0, growth / rate_sum if rule == "A" else 10 * progress))))
        before, loss_before = norm, loss
    return path
