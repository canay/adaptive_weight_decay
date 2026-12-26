"""F06-MC-010: statistics and the rules that turn interaction values into statements (protocol Sections 6 and 7).

Every function takes plain lists with one value per data set. Nothing here reads a file. Means, differences, thresholds and the p
values of the sign-flip tests are exact rational numbers; intervals and t-based p values are double precision.

Order of the tests
  start          is there an interaction at the published settings?
  main family    P1: smaller after joint search. P2: smaller at both target levels. Holm over the two.
  second family  only if the start is established and P1 and P2 are both "smaller". P3: less than half is left at both levels, in both
                 directions. LEVELS: the two target levels differ. LOSS: smaller with generalized cross-entropy. EQUIV: with every
                 rule replaced by the constant that delivers that rule's own total decay in the same run, the interaction stays within
                 plus or minus the limit of the published one. Holm over the four. EQUIV is tested only if every pair of a constant with
                 its published run is a real match and both of its scores come from their own networks; otherwise it is "not tested:
                 k of n pairs without a match" and enters Holm with p = 1.
A family that is not tested shows estimates and intervals only, no p value. Every clause is printed in every case; no clause replaces
another one. A clause marked "observed, not tested" carries no error guarantee. Descriptive tables print no p value.

Error guarantee of the sign-flip tests (protocol Section 6, version 6): the values of the data sets are independent and symmetric about one
common value, and every claim concerns that value. If the centres differ between the data sets, only the null hypothesis that every centre
lies on its null side is protected, and the mean over the data sets has no finite-sample guarantee. The statements are about the data sets
that were analysed. Version 9: the guarantee covers the main family and the second family together at .05; the start test, the
raw p values of the interactions against zero and the secondary claims (Reversal, Exact match, sign tests, shifted sign tests, intervals,
per-set contrasts, secondary analyses) are outside it (QUALIFICATION).
"""
import math
from fractions import Fraction as Fr

import numpy as np

ALPHA, LIMIT = Fr(1, 20), Fr(1, 2)
BOOT, BOOT_SEED = 20000, 580000
P_KEYS = ("p", "p_exact", "sign_test_p", "holm_p", "tost_p", "sign_test_upper_p", "sign_test_lower_p", "p_in_holm")
SYMMETRY = ("The test assumes that the differences of the data sets are independent and symmetric about one common value, and its claim concerns "
            "that value; if the centres differ between the data sets, the error guarantee holds only against the case that every centre lies at "
            "or beyond the same end of the margin (-%s or +%s), and the mean over the data sets has no finite-sample guarantee.")   # version 6
QUALIFICATION = ("Model of the error guarantee, for every contrast of the main result (protocol Section 6, Assumptions): the differences of the data "
                 "sets are independent and symmetric about one common value of that contrast, and the claim concerns this value. Under this model the "
                 "guarantee covers two families together: the main family (P1 and P2, Holm over two) and the second family (P3, Loss, Levels and EQUIV, "
                 "Holm over four, opened only after the whole main family passed); the chance of rejecting at least one true null hypothesis in the two "
                 "families together is at most .05. It does not cover the start test (a condition with its own p value), the raw p values of the "
                 "interactions themselves against zero (Gamma_pub, Gamma_joint, Gamma_1, Gamma_3 and Gamma_GCE), or the secondary claims (the Reversal "
                 "and Exact-match clauses, the sign tests, the shifted sign tests, the intervals, the per-set contrasts and every secondary analysis). If "
                 "the centres differ between the data sets, only the null hypothesis that every centre lies on its null side is protected, and the mean "
                 "over the data sets has no finite-sample guarantee; the same limit holds for the directional claims of P1, P2, P3, Loss and Levels and "
                 "for EQUIV. The guarantee covers false rejections of true null hypotheses and is no separate guarantee for the sign of a reported "
                 "direction. The statements are about the data sets that were analysed.")
# version 8: printed once beside the main result table; version 9: it names the two protected families and their
# joint level of .05, and it excludes the start, the raw interaction tests and the secondary claims from the guarantee
MARGIN_ORIGIN = ("The margin of {limit} is the same practical limit as in P1 and P2; the development difference of 0.27 accuracy points was known when "
                 "the margin was chosen, and no independent justification of the margin is claimed.")                 # rule (i) of the Amount clause
SHIFTED_CONDITION = ("Each shifted sign test leaves out the data sets that lie exactly at its bound and is therefore a sign test conditional on "
                     "the remaining data sets: it assumes that, at the bound, each of them lies above or below it with probability one half, which "
                     "a median at the bound alone does not ensure when values can equal the bound; it is a description outside the error "
                     "guarantee.")                                          # version 9: Appendix A.8, sign_one(); no statistic changes
FROZEN_LIMIT = ("The frozen-constant arm removes the adaptation to the data set, the label condition and the seed at once, and therefore cannot "
                "isolate the feedback.")                                                                            # rule (iii) of the Amount clause
LOSS_SENTENCES = {                     # version 6: the binding table of protocol Section 7, word for word (one sentence for each coded outcome)
    "smaller": "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was smaller with generalized "
               "cross-entropy than with cross-entropy.",
    "smaller, below the limit": "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was smaller with "
                                "generalized cross-entropy than with cross-entropy, but the observed mean is below the limit of {limit}.",
    "not shown": "At the published settings, the paired comparison did not show that generalized cross-entropy reduces the interaction between the "
                 "weight-decay rules and 20% symmetric label noise. This is no evidence that the interaction stayed the same.",
    "larger, below the limit": "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was larger with "
                               "generalized cross-entropy than with cross-entropy, but the observed mean is below the limit of {limit}.",
    "larger": "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was larger with generalized "
              "cross-entropy than with cross-entropy.",
    "not tested": "At the published settings, the comparison of the two losses was not tested, because the start, P1 and P2 were not all shown.",
}


# ---------------------------------------------------------------------------------------------- exact sign-flip tests
def _scaled(values):
    v = [Fr(x) for x in values]
    m = math.lcm(*(x.denominator for x in v))
    return [int(x * m) for x in v]


def _sums(part):
    s = [0]
    for x in part:
        s = [a + x for a in s] + [a - x for a in s]
    return sorted(s)


def _at_least(d, total):
    """number of the 2**n sign patterns of d whose sum is at least `total` (meet in the middle)"""
    a, b = _sums(d[:len(d) // 2]), _sums(d[len(d) // 2:])
    count, j = 0, len(b)
    for x in a:
        while j and b[j - 1] >= total - x:
            j -= 1
        count += len(b) - j
    return count


def flip_p(values):
    """exact two-sided sign-flip p value of the mean; zero values stay in the sample"""
    d = _scaled(values)
    total = abs(sum(d))
    if total == 0:
        return Fr(1)
    return Fr(2 * _at_least(d, total), 2 ** len(d))


def flip_one(values, upper):
    """exact one-sided sign-flip p value: of "mean > 0" if upper, of "mean < 0" otherwise"""
    d = _scaled(values)
    s = sum(d)
    return Fr(_at_least(d, s if upper else -s), 2 ** len(d))


def tost(values, margin):
    """exact sign-flip test of equivalence: p value of "-margin < mean < margin", the larger of the two one-sided p values"""
    return max(flip_one([x + margin for x in values], True), flip_one([x - margin for x in values], False))


def holm(ps):
    order, out, top = sorted(range(len(ps)), key=lambda i: ps[i]), [None] * len(ps), Fr(0)
    for rank, i in enumerate(order):
        top = max(top, min(Fr(1), ps[i] * (len(ps) - rank)))
        out[i] = top
    return out


def sign_p(values):
    """exact two-sided sign test; zero values are left out"""
    up, down = sum(x > 0 for x in values), sum(x < 0 for x in values)
    n = up + down
    return min(Fr(1), Fr(2 * sum(math.comb(n, k) for k in range(min(up, down) + 1)), 2 ** n)) if n else Fr(1)


def sign_one(values, bound, upper):
    """exact one-sided sign test of the median: p value of "median > bound" if upper, of "median < bound" otherwise; values equal to the bound
    are left out"""
    more, less = sum(x > bound for x in values), sum(x < bound for x in values)
    n, k = more + less, more if upper else less
    return Fr(sum(math.comb(n, j) for j in range(k, n + 1)), 2 ** n) if n else Fr(1)


def _subsets(v):
    """sums and sizes of all subsets of v, the empty one included"""
    s, k = np.zeros(1), np.zeros(1)
    for x in v:
        s, k = np.concatenate([s, s + x]), np.concatenate([k, k + 1])
    return s, k


def _lower_end(v, rank):
    """the rank-th smallest mean of a non-empty subset of v (rank counted from 1), by bisection on the number of subset means at or below a
    value (meet in the middle, double precision)"""
    h = len(v) // 2
    (sa, ka), (sb, kb) = _subsets(v[:h]), _subsets(v[h:])

    def count(m):
        a, b = sa - m * ka, np.sort(sb - m * kb)
        return int(np.searchsorted(b, -a, side="right").sum()) - 1           # pairs with a + b <= 0, without the empty subset
    lo, hi = float(v.min()) - 1.0, float(v.max())
    for _ in range(200):
        mid = (lo + hi) / 2
        if mid <= lo or mid >= hi or hi - lo <= 1e-12 * max(1.0, abs(hi)):
            break
        if count(mid) >= rank:
            hi = mid
        else:
            lo = mid
    return hi


def flip_interval(values, alpha=ALPHA):
    """the interval obtained by inverting the two one-sided sign-flip tests of EQUIV at level alpha: every shift m that neither "mean > m" nor
    "mean < m" rejects. Its ends are the (K+1)-th smallest and the (K+1)-th largest mean of a non-empty subset of the values, with
    K = ceil(alpha * 2^n) - 2; at alpha = .05 it is the 90% interval that matches the two one-sided tests. [None, None] if n is too small for
    any rejection."""
    v = np.array([float(x) for x in values])
    rank = -(-(2 ** len(v)) * alpha.numerator // alpha.denominator) - 1      # K + 1
    if rank < 1:
        return [None, None]
    return [_lower_end(v, rank), -_lower_end(-v, rank)]


# ---------------------------------------------------------------------------------------------- intervals and t tests
_draws = {}


def _resamples(n):
    """the same 20,000 resamples of n data sets for every interval"""
    if n not in _draws:
        _draws[n] = np.random.default_rng(BOOT_SEED).integers(0, n, (BOOT, n))
    return _draws[n]


def interval(values):
    """95% percentile interval, 20,000 resamples of the data sets"""
    v = np.array([float(x) for x in values])
    return [float(x) for x in np.percentile(v[_resamples(len(v))].mean(1), [2.5, 97.5])]


def ratio(top, bottom):
    """ratio of two means over data sets with a paired bootstrap interval; null with the reason if a denominator is zero"""
    a, b = np.array([float(x) for x in top]), np.array([float(x) for x in bottom])
    if mean(bottom) == 0:
        return dict(ratio=None, interval=None, reason="the mean of the denominator is zero")
    i = _resamples(len(a))
    low = b[i].mean(1)
    if (low == 0).any():
        return dict(ratio=float(a.mean() / b.mean()), interval=None, reason="a bootstrap sample has a zero denominator")
    return dict(ratio=float(a.mean() / b.mean()), interval=[float(x) for x in np.percentile(a[i].mean(1) / low, [2.5, 97.5])])


def t_interval(values, share=.90):
    """both limits of the 90% interval; each limit alone is a one-sided 5% test"""
    from scipy.stats import t
    v = np.array([float(x) for x in values])
    half = t.ppf(.5 + share / 2, len(v) - 1) * v.std(ddof=1) / math.sqrt(len(v))
    return [float(v.mean() - half), float(v.mean() + half)]


def t_test(values, bound, upper):
    """one-sided t test: p value of "mean > bound" if upper, of "mean < bound" otherwise"""
    from scipy.stats import t
    v = np.array([float(x) for x in values])
    se = v.std(ddof=1) / math.sqrt(len(v))
    if se == 0:
        return 0.0 if (v.mean() > float(bound) if upper else v.mean() < float(bound)) else 1.0
    z = (v.mean() - float(bound)) / se
    return float(t.sf(z, len(v) - 1) if upper else t.cdf(z, len(v) - 1))


# ---------------------------------------------------------------------------------------------- descriptions
def mean(values):
    values = list(values)
    return sum(values, Fr(0)) / len(values)


def minus(a, b):
    if len(a) != len(b):
        raise ValueError("different numbers of data sets")
    return [x - y for x, y in zip(a, b)]


def average(*vectors):
    return [mean(x) for x in zip(*vectors)]


def describe(values, adjusted=None):
    p = flip_p(values)
    out = dict(n=len(values), mean=float(mean(values)), interval=interval(values), positive=sum(x > 0 for x in values), negative=sum(x < 0 for x in values), sign_test_p=float(sign_p(values)), p=float(p),
               p_exact="%d/%d" % (p.numerator, p.denominator))
    if adjusted is not None:
        out["holm_p"] = float(adjusted)
    return out


def quiet(entry):
    """the same entry without any p value"""
    for k in P_KEYS:
        entry.pop(k, None)
    return entry


EXACT_SENTENCE = ("Exact match (secondary): at level %s, the interaction differed between A and B tuned toward the target decay and their open-loop "
                  "replay scaled exactly to it; only A and B change, and this is no test of P2.")    # version 9: narrowed wording; rule unchanged


def exact_depends(d):
    """version 7: the exact-match arm minus the tuned path, per data set, at one level (protocol Section 7, last rule): the clause
    applies if the size of the mean is at least the limit and the paired sign-flip p, without correction, is below .05"""
    p = flip_p(d)
    return dict(result=bool(abs(mean(d)) >= LIMIT and p < ALPHA), mean=float(mean(d)), p=float(p), p_exact="%d/%d" % (p.numerator, p.denominator),
                rule="exact minus tuned: paired sign-flip test without correction; the sentence is added if |mean| >= 0.5 points and p < .05")


def exact_clause(levels):
    """version 7: {level: exact_depends(...)} -> the clause of its own, or None if no level meets the rule"""
    met = [str(n) for n, x in sorted(levels.items()) if x["result"]]
    return EXACT_SENTENCE % " and ".join(met) if met else None


def family(tests):
    """tests: {label: values}; exact tests with Holm over the family"""
    return {k: describe(v, h) for (k, v), h in zip(tests.items(), holm([flip_p(v) for v in tests.values()]))}


def together(parts):
    """p value of "all parts have the same sign": the largest one, or 1 if the observed signs differ. Returns (p, sign)"""
    signs = {(mean(v) > 0) - (mean(v) < 0) for v in parts}
    return (max(flip_p(v) for v in parts), signs.pop()) if len(signs) == 1 and 0 not in signs else (Fr(1), 0)


# ---------------------------------------------------------------------------------------------- verdicts
def verdict(parts, p, limit):
    """smaller / smaller, below the limit / not shown / larger, below the limit / larger. Positive values mean "smaller".

    With several parts all of them must agree, and the weakest observed mean is compared with the limit."""
    means = [mean(v) for v in parts]
    if p >= ALPHA or not (all(m > 0 for m in means) or all(m < 0 for m in means)):
        return "not shown"
    return ("smaller" if means[0] > 0 else "larger") + ("" if min(abs(m) for m in means) >= limit else ", below the limit")


def p3_parts(pub, levels):
    return {"level %d, %s" % (n, side): [p / 2 + f * x for p, x in zip(pub, v)] for n, v in levels.items() for side, f in (("upper", -1), ("lower", 1))}


def threshold(entry, values, limit):
    """threshold indicators of a tested quantity (protocol Sections 6 and 7): does the observed mean reach the limit in size (exact), and do
    the ends of the 95% interval lie beyond it (the paper says whether the lower end of the 95% interval exceeds the limit)"""
    lo, hi = entry["interval"] if "interval" in entry else (None, None)
    entry["threshold"] = dict(limit=float(limit), mean_size_at_least_limit=bool(abs(mean(values)) >= limit), lower_end_above_limit=None if lo is None else bool(lo > float(limit)),
                              upper_end_below_minus_limit=None if hi is None else bool(hi < -float(limit)))
    return entry


def judge(pub, joint, l1, l3, gce=None, matched=None, limit=LIMIT, unit="points", pairs=None, frozen=None):
    """pub, joint, l1, l3, gce, matched: interaction of every data set at the published settings, after joint search, at the two target
    levels, at the published settings with generalized cross-entropy, and with every rule replaced by the constant of its own total
    decay. EQUIV needs a positive limit; with the limit 0 (calibration error) the matched constants are a description without a p value.

    pairs: the pairs of a constant with its published run (analyze.matches): pairs, real_matches, substitutes, replaced_scores,
    without_a_match, and for every data set whether it holds a pair without a match (affected). EQUIV is tested only if no pair lacks a
    match; otherwise it is "not tested: k of n pairs without a match", enters Holm over four with p = 1, and its estimate is also given
    without the affected data sets. Without `pairs` (the power simulation) EQUIV is tested as in version 4.
    frozen: interaction with one frozen constant per rule; it stands in the Amount clause. Returns tests, verdicts and clauses."""
    levels, num = {1: l1, 3: l3}, lambda x: ("%.2f" if limit else "%.3f") % float(x)
    p_pub = flip_p(pub)
    start = ("established" if mean(pub) >= limit and mean(pub) > 0 and p_pub < ALPHA else "positive, below the limit" if mean(pub) > 0 and p_pub < ALPHA
             else "negative" if p_pub < ALPHA else "not shown")
    d1, d2 = minus(pub, joint), {n: minus(pub, v) for n, v in levels.items()}
    p2, sign2 = together(d2.values())
    h1, h2 = holm([flip_p(d1), p2])
    v = dict(start=start, P1=verdict([d1], h1, limit), P2=verdict(list(d2.values()), h2, limit))
    tests = dict(published=describe(pub), joint=describe(joint), level1=describe(l1), level3=describe(l3), P1=describe(d1, h1), P2_level1=describe(d2[1]), P2_level3=describe(d2[3]),
                 P2=dict(p=float(p2), holm_p=float(h2), smallest_mean=float(min(mean(x) for x in d2.values())), directions_agree=sign2 != 0))
    for name, values in (("published", pub), ("P1", d1), ("P2_level1", d2[1]), ("P2_level3", d2[3])):
        threshold(tests[name], values, limit)
    opens = start == "established" and v["P1"] == v["P2"] == "smaller"
    # second family
    parts, gap = p3_parts(pub, levels), minus(l1, l3)
    p3, sign = together(parts.values())
    names, ps = ["P3", "LEVELS"], [p3 if sign == 1 else Fr(1), flip_p(gap)]
    tests.update({"P3 " + k: quiet(describe(x)) for k, x in parts.items()}, P3=dict(p=float(ps[0])), LEVELS=threshold(describe(gap), gap, limit))     # the four parts: estimates without inference
    if gce is not None:
        loss = minus(pub, gce)
        names.append("LOSS")
        ps.append(flip_p(loss))
        tests.update(gce=describe(gce), LOSS=threshold(describe(loss), loss, limit))
    lacking = 0
    if matched is not None and limit > 0:
        rest = minus(pub, matched)
        lacking = 0 if pairs is None else pairs["without_a_match"]
        names.append("EQUIV")
        ps.append(Fr(1) if lacking else tost(rest, limit))
        e = dict(quiet(describe(rest)), margin=float(limit), interval_90_sign_flip=flip_interval(rest), per_data_set=[float(x) for x in rest],
                 above_margin=sum(x > limit for x in rest), below_minus_margin=sum(x < -limit for x in rest), at_margin=sum(x == limit for x in rest), at_minus_margin=sum(x == -limit for x in rest))
        if lacking:
            e["p_in_holm"] = 1.0
        else:                                                                 # the two shifted sign tests: a descriptive sensitivity of the median, never a condition
            e.update(tost_p=float(ps[-1]), sign_test_upper_p=float(sign_one(rest, -limit, True)), sign_test_lower_p=float(sign_one(rest, limit, False)))
        if pairs is not None:
            e["pairs"] = {k: pairs[k] for k in ("pairs", "real_matches", "substitutes", "replaced_scores", "without_a_match")}
        tests.update(matched=quiet(describe(matched)), EQUIV=e)              # version 7: S18, the interaction of these constants, without a p value
        if lacking and not all(pairs["affected"]):
            tests["EQUIV without the affected data sets"] = quiet(describe([x for x, a in zip(rest, pairs["affected"]) if not a]))
        elif lacking:                                                         # version 6: said, not skipped
            tests["EQUIV without the affected data sets"] = dict(n=0, reason="every data set holds a pair without a match")
    elif matched is not None:                                                 # calibration error: the split of EQUIV is a description, never a test
        tests.update({"matched": quiet(describe(matched)), "published minus matched constants": quiet(describe(minus(pub, matched)))})
    if frozen is not None:
        tests["frozen"] = quiet(describe(frozen))
    adjusted = dict(zip(names, holm(ps)))
    v["P3"] = "not tested" if not opens else "shown" if adjusted["P3"] < ALPHA else "not shown"
    v["LEVELS"] = "not tested" if not opens else verdict([gap], adjusted["LEVELS"], limit).replace("smaller", "differ").replace("larger", "differ")
    if gce is not None:
        v["LOSS"] = "not tested" if not opens else verdict([loss], adjusted["LOSS"], limit)
    if "EQUIV" in names:                                                      # version 6: both reasons are named when both hold
        lack = "%d of %d pairs without a match" % (lacking, pairs["pairs"]) if lacking else None
        v["EQUIV"] = ("not tested: %s; the start, P1 and P2 were not all shown" % lack if not opens and lack else "not tested" if not opens
                      else "not tested: " + lack if lack else "within the margin" if adjusted["EQUIV"] < ALPHA else "not shown")
    if opens:
        for n in names:
            tests[n]["holm_p"] = float(adjusted[n])
    else:
        for n in names + ["P3 " + k for k in parts] + ["gce", "matched"]:
            if n in tests:
                quiet(tests[n])
    back = holm([flip_p(l1), flip_p(l3)])
    v["reversed"] = [n for (n, x), h in zip(levels.items(), back) if h < ALPHA and mean(x) <= -limit and mean(x) < 0]
    # clauses
    low = "the observed mean is below the limit of %s %s" % (num(limit), unit)
    says = {"smaller": "was smaller", "smaller, below the limit": "was smaller, but " + low, "larger": "was larger", "larger, below the limit": "was larger, but " + low,
            "not shown": "was not shown to differ, which is no evidence that it stayed the same"}

    def after(x, where=""):
        """observed only: the sign of what is left, compared directly with the sign of the published interaction, and its size"""
        a, b = mean(x), mean(pub)
        if a == 0 or b == 0 or (a > 0) == (b > 0):
            return ""
        size = "; in absolute size it was larger than the published interaction" if abs(a) > abs(b) else ""
        return " Observed, not tested: %sthe remaining value and the published interaction had opposite signs%s." % (where, size)
    c = ["Start: at the published settings the interaction was %s %s (%s)." % (num(mean(pub)), unit, {"established": "established", "positive, below the limit": "above zero, but " + low, "negative": "negative", "not shown": "not shown"}[start]),
         "P1: after joint search the interaction %s (difference %s, left %s).%s" % (says[v["P1"]], num(mean(d1)), num(mean(joint)), after(joint)),
         "P2: with every rule tuned toward the same target decay the interaction %s at level 1 and level 3 together (differences %s and %s, left %s and %s).%s%s%s"
         % (says[v["P2"]], num(mean(d2[1])), num(mean(d2[3])), num(mean(l1)), num(mean(l3)),
            "" if sign2 or mean(d2[1]) == 0 or mean(d2[3]) == 0 else " The two levels pointed in opposite directions, so a common direction was not shown.", after(l1, "at level 1 "), after(l3, "at level 3 "))]
    if start != "established" and "smaller" in v["P1"] + v["P2"]:
        c.append("There was no established interaction at the published settings, so a smaller value is not called a reduction of it.")
    c.append("P3: " + {"not tested": "not tested, because the start, P1 and P2 were not all shown.", "shown": "at both levels less than half of the published interaction was left, in both directions.",
                       "not shown": "it was not shown that less than half is left at both levels, which is no evidence that half or more of the published "
                                    "interaction is left."}[v["P3"]])            # version 9: the non-rejection warning of Section 7
    if gce is not None:
        c.append("Loss: %s Difference %s, left %s.%s" % (LOSS_SENTENCES[v["LOSS"]].format(limit="%s %s" % (num(limit), unit)), num(mean(loss)), num(mean(gce)), after(gce)))
    c.append("Levels: " + {"not tested": "not tested; ", "differ": "the interaction differed between the two levels; ", "differ, below the limit": "the interaction differed between the two levels, but %s; " % low, "not shown": "a difference between the levels was not shown, which is no evidence that the interaction was the same at both levels; "}[v["LEVELS"]]
             + "level 1 minus level 3: %s." % num(mean(gap)))
    if "EQUIV" in names:
        e, lo90, hi90 = tests["EQUIV"], *tests["EQUIV"]["interval_90_sign_flip"]
        end = lambda x: "unbounded" if x is None else num(x)
        result = {"not tested": "not tested, because the start, P1 and P2 were not all shown",
                  "within the margin": "with every rule replaced by the constant that delivers that rule's own total decay in the same run, the mean interaction over the data sets stayed within %s %s of the published one" % (num(limit), unit),
                  "not shown": "it was not shown that the mean interaction over the data sets stays within %s %s of the published one when every rule is replaced by the constant that delivers its own total decay; "
                               "this is no evidence that it differs from the published one by more than %s %s" % (num(limit), unit, num(limit), unit)}.get(v["EQUIV"], v["EQUIV"])   # version 9
        text = ["Amount: %s." % result,
                "Published minus matched constants, mean over the data sets: %s %s (95%% bootstrap interval %s to %s; 90%% interval from inverting the sign-flip test %s to %s)." % (
                    num(mean(rest)), unit, num(e["interval"][0]), num(e["interval"][1]), end(lo90), end(hi90)),
                "Per data set: %s." % ", ".join(num(x) for x in rest),
                "Data sets above +%s: %d; below -%s: %d; exactly +%s: %d; exactly -%s: %d." % (num(limit), e["above_margin"], num(limit), e["below_minus_margin"], num(limit), e["at_margin"], num(limit), e["at_minus_margin"]),
                MARGIN_ORIGIN.format(limit="%s %s" % (num(limit), unit)),
                "Matched constants alone: %s %s." % (num(mean(matched)), unit)]
        if frozen is not None:
            text.append("Frozen constants, one per rule, alone: %s %s; published minus frozen constants: %s %s." % (num(mean(frozen)), unit, num(mean(minus(pub, frozen))), unit))
            text.append(FROZEN_LIMIT)
        if pairs is not None:
            text.append("Pairs of a constant with its published run: %d; real matches: %d; substitutes: %d; pairs with a score replaced by the class shares: %d; pairs without a match: %d." % tuple(
                e["pairs"][k] for k in ("pairs", "real_matches", "substitutes", "replaced_scores", "without_a_match")))
        if "EQUIV without the affected data sets" in tests:
            w = tests["EQUIV without the affected data sets"]
            text.append("Without the data sets that hold a pair without a match: not computed, because %s." % w["reason"] if "reason" in w else
                        "Without the data sets that hold a pair without a match (description, %d data sets): %s %s (95%% bootstrap interval %s to %s)." % (w["n"], num(w["mean"]), unit, num(w["interval"][0]), num(w["interval"][1])))
        if start == "established":
            r = ratio(matched, pub)
            text.append("Matched constants as a share of the published interaction: %.2f (paired 95%% bootstrap interval %s)." % (r["ratio"], "%.2f to %.2f" % tuple(r["interval"]) if r["interval"] else "not given: " + r["reason"]))
            if mean(pub) < 2 * limit:
                text.append("The margin is more than half of the published interaction.")
        text.append("Holm decision over the four tests of the second family: %s%s." % (v["EQUIV"], " (Holm p %.3g)" % float(adjusted["EQUIV"]) if opens else ""))
        if opens and not lacking:
            text.append("Median sensitivity (descriptive, not a condition): exact p of the shifted sign tests %.3g (median above -%s) and %.3g (median below +%s)." % (
                e["sign_test_upper_p"], num(limit), e["sign_test_lower_p"], num(limit)))
            text.append(SHIFTED_CONDITION)                                   # version 9: the conditional sign assumption
        text.append(SYMMETRY % (num(limit), num(limit)))
        c.append(" ".join(text))
    if v["reversed"]:
        c.append("Reversal (secondary): at level %s the interaction was negative." % " and ".join(map(str, v["reversed"])))
    share = {"joint": joint, "level1": l1, "level3": l3, **({"gce": gce} if gce is not None else {}), **({"matched": matched} if matched is not None else {})}
    return dict(verdicts=v, clauses=c, tests=tests, second_family_open=opens, share_left={k: float(mean(x) / mean(pub)) for k, x in share.items()} if start == "established" else None)


def ramp_claim(eq, pairs=None, margin=LIMIT):
    """S11a: one claim over the four equivalence intervals of A and B against program 4 (clean and noisy). It is made only if every pair of a
    ramp with its published run is a real match with both scores from their own networks. Returns the claim and its fixed sentence; the
    sentence names the four mean differences and nothing wider."""
    lacking = 0 if pairs is None else pairs["without_a_match"]
    if lacking:
        return dict(all_equivalent=False, claim="not tested", sentence="Not tested: %d of %d pairs without a match." % (lacking, pairs["pairs"]))
    ok, m = all(x["equivalent"] for x in eq.values()), "%.2f points" % float(margin)
    return dict(all_equivalent=ok, claim="within the margin" if ok else "not shown",
                sentence="Mean accuracy stayed within %s of this ramp (A and B, clean and noisy training)." % m if ok
                else "It was not shown that mean accuracy stays within %s of this ramp in all four comparisons (A and B, clean and noisy training)." % m)


def only_target(pub, l1, l3):
    """P2 alone, for the settings without a search; the caller adjusts p over its family"""
    d = {1: minus(pub, l1), 3: minus(pub, l3)}
    p, _ = together(d.values())
    return dict(tests=dict(published=describe(pub), level1=describe(l1), level3=describe(l3), P2_level1=describe(d[1]), P2_level3=describe(d[3])), p=p, parts=list(d.values()))


def one_sided(values, bound):
    """is the mean above the bound? one-sided 5% t test, also read from the 90% interval"""
    lo, hi = t_interval(values)
    return dict(quiet(describe(values)), t_interval_90=[lo, hi], bound=float(bound), one_sided_t_p=t_test(values, bound, True), met=lo > bound)


def equivalent(values, margin=LIMIT):
    """is the mean inside plus or minus the margin? two one-sided 5% t tests (TOST), also read from the 90% interval"""
    lo, hi = t_interval(values)
    return dict(quiet(describe(values)), t_interval_90=[lo, hi], margin=float(margin), tost_t_p=max(t_test(values, -margin, True), t_test(values, margin, False)), equivalent=-margin < lo and hi < margin)
