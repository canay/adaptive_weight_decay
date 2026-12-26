"""Tests of judge.py with known answers.   python test_judge.py

1. exact tests against full enumeration and against a second exact algorithm; 2. Holm, sign test and intervals against SciPy and the
definitions; 3. all verdicts against a second implementation in floating point, every branch is reached; 4. border values and clauses;
5. error rates of the two families by simulation."""
import itertools
import sys
from collections import Counter
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import judge as J

rng = np.random.default_rng(99)
bad = 0


def check(ok, text):
    global bad
    bad += not ok
    print(("PASS " if ok else "FAIL ") + text, flush=True)


# ------------------------------------------------------------------------------------------ 1. exact sign-flip test
ok = True
for _ in range(300):
    n = int(rng.integers(1, 12))
    v = [Fr(int(a), int(b)) for a, b in zip(rng.integers(-6, 7, n), rng.integers(1, 5, n))]
    s = abs(sum(v))
    ok &= J.flip_p(v) == Fr(sum(abs(sum(e * x for e, x in zip(signs, v))) >= s for signs in itertools.product((1, -1), repeat=n)), 2 ** n)
check(ok, "sign-flip p against full enumeration, 300 samples with ties")
ok = True
for _ in range(40):
    v = [int(x) for x in rng.integers(-40, 61, 28)]
    counts = {0: 1}
    for x in v:
        new = {}
        for a, c in counts.items():
            new[a + x] = new.get(a + x, 0) + c
            new[a - x] = new.get(a - x, 0) + c
        counts = new
    s = abs(sum(v))
    ok &= J.flip_p([Fr(x, 7) for x in v]) == Fr(sum(c for a, c in counts.items() if abs(a) >= s), 2 ** 28)
check(ok, "sign-flip p with 28 data sets against a second exact algorithm, 40 samples")
check(J.flip_p([Fr(1)] * 28) == Fr(2, 2 ** 28) and J.flip_p([0] * 5) == 1 and J.flip_p([1, -1]) == 1, "smallest p with 28 data sets is 2^-27")

# ------------------------------------------------------------------------------------------ 2. Holm, sign test, intervals
ok = True
for _ in range(500):
    p = [Fr(int(x), 64) for x in rng.integers(1, 65, int(rng.integers(1, 9)))]
    h, m = J.holm(p), len(p)
    for i in range(m):
        ok &= h[i] == max(min(Fr(1), p[j] * sum(p[k] >= p[j] for k in range(m))) for j in range(m) if p[j] <= p[i])
check(ok, "Holm against its definition, 500 families with ties")
check(all(abs(float(J.sign_p([1] * a + [-1] * b + [0] * 3)) - stats.binomtest(a, a + b).pvalue) < 1e-12 for a in range(9) for b in range(9) if a + b), "sign test against SciPy")
v = [Fr(int(x), 10) for x in rng.integers(-20, 60, 28)]
f = np.array([float(x) for x in v])
check(np.allclose(J.t_interval(v), stats.t.interval(.9, 27, f.mean(), stats.sem(f))), "90% t interval against SciPy")
b = stats.bootstrap((f,), np.mean, n_resamples=20000, method="percentile", random_state=5).confidence_interval
check(max(abs(b.low - J.interval(v)[0]), abs(b.high - J.interval(v)[1])) < .06, "bootstrap interval against SciPy within .06")
one = J.one_sided(v, Fr(1, 2))
t = stats.ttest_1samp(f, .5, alternative="greater")
check(one["met"] == (t.pvalue < .05) and all(J.one_sided([x - s for x in v], 0)["met"] == (stats.ttest_1samp(f - float(s), 0, alternative="greater").pvalue < .05) for s in (Fr(1), Fr(3, 2), Fr(17, 10), Fr(2))), "a limit of the 90% interval is a one-sided 5% test")

# ------------------------------------------------------------------------------------------ 3. verdicts, second implementation
N = 10
SIGNS = np.array(list(itertools.product((1, -1), repeat=N)))
REAL_INTERVAL, J.interval = J.interval, lambda values: [0.0, 0.0]            # not needed below; saves time


def p_of(x):
    return 1.0 if abs(x.sum()) < 1e-9 else float((np.abs(SIGNS @ x) >= abs(x.sum()) - 1e-9).mean())


def word(means, p, limit):
    if p >= .05 or not (min(means) > 1e-12 or max(means) < -1e-12):
        return "not shown"
    return ("smaller" if means[0] > 0 else "larger") + ("" if min(map(abs, means)) >= limit - 1e-12 else ", below the limit")


def adjusted(ps):
    out = {}
    for i, p in enumerate(ps):
        out[i] = min(1.0, max(q * sum(x >= q for x in ps) for q in ps if q <= p))
    return [out[i] for i in range(len(ps))]


def second(pub, joint, l1, l3, gce, limit=.5):
    """written from the protocol text, without looking at judge.py"""
    m, p = pub.mean(), p_of(pub)
    start = "not shown" if p >= .05 else "negative" if m < 0 else "established" if m >= limit - 1e-12 else "positive, below the limit"
    a, b, c = pub - joint, pub - l1, pub - l3
    agree = b.mean() * c.mean() > 1e-15
    h = adjusted([p_of(a), max(p_of(b), p_of(c)) if agree else 1.0])
    v = dict(start=start, P1=word([a.mean()], h[0], limit), P2=word([b.mean(), c.mean()], h[1], limit))
    parts = [pub / 2 - l1, pub / 2 + l1, pub / 2 - l3, pub / 2 + l3]
    fam = [max(map(p_of, parts)) if min(x.mean() for x in parts) > 1e-12 else 1.0, p_of(pub - gce), p_of(l1 - l3)]
    h = adjusted(fam)
    if start == "established" and v["P1"] == "smaller" and v["P2"] == "smaller":
        v.update(P3="shown" if h[0] < .05 else "not shown", LOSS=word([(pub - gce).mean()], h[1], limit))
        w = word([(l1 - l3).mean()], h[2], limit)
        v["LEVELS"] = w if w == "not shown" else "differ, below the limit" if "limit" in w else "differ"
    else:
        v.update(P3="not tested", LOSS="not tested", LEVELS="not tested")
    r = adjusted([p_of(l1), p_of(l3)])
    v["reversed"] = [n for n, x, q in ((1, l1, r[0]), (3, l3, r[1])) if q < .05 and x.mean() <= -limit + 1e-12]
    return v


fr = lambda x: [Fr(int(a), 100) for a in x]
seen, wrong = {k: Counter() for k in ("start", "P1", "P2", "P3", "LOSS", "LEVELS", "reversed")}, []
for _ in range(6000):
    centre = rng.choice([-1.5, -.4, 0, .4, .5, 1.5, 3], 5)
    if rng.random() < .6:                                                    # more weight on states that open the second family
        centre = np.array([3, rng.choice([0, .5]), *rng.choice([-1.5, 0, .4, .9, 1.4], 2), rng.choice([0, 1.5, 2.7, 3.5])])
    x = np.rint(100 * rng.normal(centre[:, None], rng.choice([.1, .4, 1.2]), (5, N))).astype(int)
    if rng.random() < .3:
        x[:, :3] = 0                                                         # zeros and ties
    ours, theirs = J.judge(*(fr(v) for v in x)), second(*(x / 100))
    if ours["verdicts"] != theirs:
        wrong.append((ours["verdicts"], theirs))
    for k in seen:
        seen[k][str(ours["verdicts"][k])] += 1
    if len(ours["clauses"]) < 6 or [c.split(":")[0] for c in ours["clauses"] if ":" in c][:3] != ["Start", "P1", "P2"] or not {"P3", "Loss", "Levels"} <= {c.split(":")[0] for c in ours["clauses"]}:
        wrong.append("clauses")
check(not wrong, "6,000 random states against the second implementation %s" % wrong[:1])
for k, n in seen.items():
    print("    %-9s %s" % (k, dict(sorted(n.items()))))
check(all(len(seen[k]) == n for k, n in dict(start=4, P1=5, P2=5, P3=3, LOSS=6, LEVELS=4, reversed=4).items()), "every verdict was reached")

# ------------------------------------------------------------------------------------------ 4. border values, wording
flat = lambda m: [Fr(m)] * 28
o = J.judge(flat(1), flat(".5"), flat(".5"), flat(".5"), flat(".5"))["verdicts"]
check((o["start"], o["P1"], o["P2"], o["P3"], o["LOSS"], o["LEVELS"]) == ("established", "smaller", "smaller", "not shown", "smaller", "not shown"), "a mean of exactly .5 reaches the limit; exactly half left is not less than half")
o = J.judge(flat(".5"), flat(".0001"), flat(0), flat(0), flat(0))
check((o["verdicts"]["start"], o["verdicts"]["P1"], o["second_family_open"]) == ("established", "smaller, below the limit", False) and "limit of 0.50 points" in o["clauses"][1], "a mean just below .5 is named")
o = J.judge(flat(".4"), flat("-.2"), flat("-.2"), flat("-.2"))
check(o["verdicts"]["P1"] == o["verdicts"]["P2"] == "smaller" and any("not called a reduction" in c for c in o["clauses"]) and not o["second_family_open"] and o["share_left"] is None and not any(c.startswith("Loss") for c in o["clauses"]), "no reduction without an established start")
o = J.judge(flat(3), flat(0), flat(-1), flat("-2.5"), flat(0))
check(o["verdicts"]["reversed"] == [1, 3] and o["verdicts"]["P3"] == "not shown" and "P3 level 3, lower" in o["tests"] and not any("half was left" in c for c in o["clauses"]), "reversal; the parts of P3 stay estimates")
o = J.judge(flat(3), flat(0), flat(0), flat(0), flat(0), matched=flat("2.9"))
check(o["verdicts"]["EQUIV"] == "within the margin" and o["tests"]["EQUIV"]["holm_p"] < .05 and "p" not in o["tests"]["EQUIV"] and any(c.startswith("Amount: with every rule") for c in o["clauses"]), "a remainder of .1 everywhere is within the margin")
o = J.judge(flat(3), flat(0), flat(0), flat(0), flat(0), matched=flat("2.4"))
check(o["verdicts"]["EQUIV"] == "not shown" and o["tests"]["EQUIV"]["tost_p"] == 1.0, "a remainder of .6 everywhere is not within the margin")
o = J.judge(flat(".4"), flat(0), flat(0), flat(0), flat(0), matched=flat(0))
check(o["verdicts"]["EQUIV"] == "not tested" and all(k not in o["tests"][n] for n in ("P3", "LEVELS", "LOSS", "EQUIV", "gce", "matched") for k in J.P_KEYS), "a family that is not tested shows no p value")
o6 = J.judge(flat(3), flat(0), flat("0.2"), flat("-0.1"), flat(1), matched=flat("2.9"))
check(o6["second_family_open"] and all(k not in o6["tests"]["P3 " + n] for n in ("level 1, upper", "level 1, lower", "level 3, upper", "level 3, lower") for k in J.P_KEYS)
      and "holm_p" in o6["tests"]["P3"], "v6 (J4): with an open second family the four parts of P3 are estimates without any p value; only the joint P3 test has one")
import itertools
count = lambda d, up: Fr(sum(1 for s in itertools.product((1, -1), repeat=len(d)) if (sum(a * b for a, b in zip(s, d)) >= sum(d)) == up or sum(a * b for a, b in zip(s, d)) == sum(d)), 2 ** len(d))
for v in ([Fr(x, 10) for x in (1, -2, 3, 4, -1, 2, 0, 5)], [Fr(x, 7) for x in (3, 3, -1, 2, 5, -4, 1)], [Fr(1, 4)] * 9):
    check(J.tost(v, Fr(1, 2)) == max(count([x + Fr(1, 2) for x in v], True), count([x - Fr(1, 2) for x in v], False)), "exact equivalence test equals counting all sign patterns")
o = J.judge(flat(3), flat(-4), flat(-1), flat(-2), flat(0))
check(any(c.startswith("P1") and "opposite signs" in c and "larger than the published" in c for c in o["clauses"]), "a sign change after joint search is named as observed, not tested")
o = J.judge(flat(-1), flat(-2), flat(-2), flat("-0.5"), flat("-1.5"))       # v5: the sign of the remainder is compared with the sign of the published interaction
check(not any("opposite signs" in c or "sign changed" in c for c in o["clauses"]), "a negative published interaction with a negative remainder is no change of sign")
o = J.judge(flat(-1), flat(2), flat(0), flat(0), flat("0.5"))
check(any(c.startswith("P1") and "opposite signs" in c and "larger than the published" in c for c in o["clauses"]) and any(c.startswith("Loss") and "opposite signs" in c for c in o["clauses"]),
      "a positive remainder of a negative published interaction is a change of sign, for P1 and for the loss")
o = J.judge(flat(3), flat(0), flat(1), flat(4), flat(0))["verdicts"]
check(o["P2"] == "not shown" and o["P3"] == "not tested", "opposite directions at the two levels are not a P2 result")
o = J.judge(flat(".01"), flat(0), flat(0), flat(0), flat(0), limit=Fr(0), unit="(error from 0 to 1)")
check(o["verdicts"]["start"] == "established" and o["verdicts"]["P2"] == "smaller", "calibration error has no limit")
one = J.only_target(flat(2), flat(0), flat(1))
check(one["p"] == Fr(1, 2 ** 27) and J.verdict(one["parts"], one["p"], J.LIMIT) == "smaller", "P2 alone")


# ------------------------------------------------------------------------------------------ 4b. version 5: EQUIV with real matches, the Amount clause, fixed sentences
def attempt(text, test):
    """one check of version 5; an exception counts as a failure, so that every check is reported also on older code"""
    try:
        ok = bool(test())
    except Exception as e:                                                     # noqa: BLE001
        ok, text = False, "%s (%s: %s)" % (text, type(e).__name__, e)
    check(ok, text)


J.interval = REAL_INTERVAL
flat = lambda m: [Fr(m)] * 28
ALL_REAL = dict(pairs=3024, real_matches=3024, substitutes=0, replaced_scores=0, without_a_match=0, affected=[False] * 28)
LACKING = dict(ALL_REAL, real_matches=3021, substitutes=3, replaced_scores=3, without_a_match=3, affected=[True] + [False] * 27)
FORBIDDEN = ("explain", "account for", "accounts for")


def sign_tests():
    for _ in range(300):
        v = [Fr(int(a), 4) for a in rng.integers(-8, 9, int(rng.integers(1, 30)))]
        b = Fr(int(rng.integers(-4, 5)), 4)
        more, less = sum(x > b for x in v), sum(x < b for x in v)
        for upper, k in ((True, more), (False, less)):
            want = stats.binomtest(k, more + less, alternative="greater").pvalue if more + less else 1.0
            if abs(float(J.sign_one(v, b, upper)) - want) > 1e-12:
                return False
    return J.sign_one([Fr(1, 5)] * 27 + [Fr(16, 5)], Fr(1, 2), False) == Fr(29, 2 ** 28)


attempt("one-sided sign test of the median against SciPy (300 samples, ties at the bound left out); 27 sets at 0.2 and one at 3.2: p = 29/2^28", sign_tests)


def brute(v):
    """the interval of the inverted sign-flip tests by listing every subset mean"""
    means = sorted(Fr(sum(c), len(c)) for r in range(1, len(v) + 1) for c in itertools.combinations(v, r))
    k = -(-(2 ** len(v)) // 20) - 2
    return (None, None) if k < 0 else (means[k], means[-k - 1])


def inverted_interval():
    for _ in range(40):
        v = [Fr(int(a), 7) for a in rng.integers(-20, 21, int(rng.integers(5, 12)))]
        lo, hi = J.flip_interval(v)
        blo, bhi = brute(v)
        if abs(lo - float(blo)) > 1e-9 or abs(hi - float(bhi)) > 1e-9:
            return False
    agree = 0
    for _ in range(200):                                                      # the interval matches the two one-sided tests of EQUIV
        v = [Fr(int(a), 100) for a in rng.integers(-60, 90, 12)]
        lo, hi = J.flip_interval(v)
        if min(abs(lo + .5), abs(hi - .5)) < 1e-6:
            continue
        agree += (J.tost(v, Fr(1, 2)) < J.ALPHA) == (lo > -.5 and hi < .5)
        if (J.tost(v, Fr(1, 2)) < J.ALPHA) != (lo > -.5 and hi < .5):
            return False
    return agree > 150 and J.flip_interval([Fr(1)] * 4) == [None, None]


attempt("90% interval from inverting the sign-flip test: subset means of 40 samples listed by hand; it lies inside the margin exactly when EQUIV passes", inverted_interval)


def pair_rule():
    o = J.judge(flat(3), flat(0), flat(0), flat(0), flat(0), matched=flat("2.9"), pairs=ALL_REAL, frozen=flat(2))
    e = o["tests"]["EQUIV"]
    ok = o["verdicts"]["EQUIV"] == "within the margin" and "tost_p" in e and e["pairs"]["without_a_match"] == 0 and "EQUIV without the affected data sets" not in o["tests"]
    o2 = J.judge(flat(3), flat(0), flat(0), flat(0), flat(0), matched=flat("2.9"), pairs=LACKING, frozen=flat(2))
    e = o2["tests"]["EQUIV"]
    pub, l1, l3, gce = flat(3), flat(0), flat(0), flat(0)
    p3, s = J.together(J.p3_parts(pub, {1: l1, 3: l3}).values())
    want = J.holm([p3 if s == 1 else Fr(1), J.flip_p(J.minus(l1, l3)), J.flip_p(J.minus(pub, gce)), Fr(1)])
    amount = [c for c in o2["clauses"] if c.startswith("Amount")]
    return (ok and o2["verdicts"]["EQUIV"] == "not tested: 3 of 3024 pairs without a match" and e["p_in_holm"] == 1.0 and "tost_p" not in e and "sign_test_upper_p" not in e
            and [o2["tests"][n]["holm_p"] for n in ("P3", "LEVELS", "LOSS", "EQUIV")] == [float(x) for x in want] and o2["tests"]["EQUIV without the affected data sets"]["n"] == 27
            and "p" not in o2["tests"]["EQUIV without the affected data sets"] and len(amount) == 1 and "not tested: 3 of 3024 pairs without a match" in amount[0]
            and "real matches: 3021; substitutes: 3; pairs with a score replaced by the class shares: 3; pairs without a match: 3" in amount[0] and "Without the data sets that hold a pair without a match" in amount[0])


attempt("EQUIV is tested only with real matches: 3 of 3024 pairs without a match give 'not tested', p = 1 in Holm over four, the counts and the estimate without the affected set", pair_rule)


def both_reasons():
    """version 6: a closed family and pairs without a match are both named; if every data set is affected, the reduced estimate
    is not skipped without a word"""
    closed = J.judge(flat(".4"), flat(0), flat(0), flat(0), flat(0), matched=flat(".3"), pairs=LACKING, frozen=flat(".2"))
    every = J.judge(flat(3), flat(0), flat(0), flat(0), flat(0), matched=flat("2.9"), pairs=dict(LACKING, affected=[True] * 28), frozen=flat(2))
    a = [c for c in closed["clauses"] if c.startswith("Amount")][0]
    b = [c for c in every["clauses"] if c.startswith("Amount")][0]
    return (closed["verdicts"]["EQUIV"] == "not tested: 3 of 3024 pairs without a match; the start, P1 and P2 were not all shown" and "3 of 3024 pairs without a match" in a
            and "the start, P1 and P2 were not all shown" in a and every["tests"]["EQUIV without the affected data sets"] == dict(n=0, reason="every data set holds a pair without a match")
            and "Without the data sets that hold a pair without a match: not computed, because every data set holds a pair without a match." in b)


attempt("v6: EQUIV names both reasons when the family is closed and pairs lack a match, and says why no reduced estimate exists when every set is affected", both_reasons)


def amount_clause():
    rest = [Fr(6, 10), Fr(1, 2), Fr(-1, 2), Fr(-7, 10)] + [Fr(1, 10)] * 24
    cases = {"established, below 1": (flat(".8"), [Fr(8, 10) - x for x in rest]), "established, 3": (flat(3), [3 - x for x in rest]), "not established": (flat(".4"), [Fr(4, 10) - x for x in rest])}
    ok, seen = True, {}
    for name, (pub, matched) in cases.items():
        o = J.judge(pub, flat(0), flat(0), flat(0), flat(0), matched=matched, pairs=ALL_REAL, frozen=flat(".6"))
        c = [x for x in o["clauses"] if x.startswith("Amount")][0]
        seen[name] = c
        e = o["tests"]["EQUIV"]
        ok &= (e["above_margin"], e["below_minus_margin"], e["at_margin"], e["at_minus_margin"]) == (1, 1, 1, 1) and len(e["per_data_set"]) == 28 and e["interval_90_sign_flip"][0] is not None
        ok &= "mean over the data sets" in c and "Per data set: 0.60, 0.50, -0.50, -0.70, 0.10" in c and "above +0.50: 1; below -0.50: 1; exactly +0.50: 1; exactly -0.50: 1" in c
        ok &= "Frozen constants, one per rule, alone: 0.60 points" in c and "90% interval from inverting the sign-flip test" in c and (J.SYMMETRY % ("0.50", "0.50")) in c
        ok &= "Holm decision over the four tests of the second family" in c and not any(w in x.lower() for x in o["clauses"] for w in FORBIDDEN)
        ok &= ("Matched constants as a share of the published interaction" in c) == name.startswith("established")
        ok &= ("The margin is more than half of the published interaction." in c) == (name == "established, below 1")
        ok &= ("Median sensitivity" in c) == o["second_family_open"]
        # version 6 (J3 of): the claim names the mean over the data sets; rules (i) and (iii) are printed (sentences typed from Section 7)
        ok &= ("The margin of 0.50 points is the same practical limit as in P1 and P2; the development difference of 0.27 accuracy points was known when the margin "
               "was chosen, and no independent justification of the margin is claimed.") in c
        ok &= "The frozen-constant arm removes the adaptation to the data set, the label condition and the seed at once, and therefore cannot isolate the feedback." in c
        ok &= name == "not established" or "the mean interaction over the data sets stays within 0.50 points" in c or "the mean interaction over the data sets stayed within 0.50 points" in c
    return ok and "not tested, because the start, P1 and P2 were not all shown" in seen["not established"]


attempt("Amount clause: mean over the data sets, values of every set, counts beyond the margin with ties apart, frozen constants, the share and the half-margin sentence only when allowed, the symmetry assumption always, no causal words", amount_clause)


# version 6 (one source for the sentences): the binding table of protocol Section 7, typed here from the protocol and not read from judge.py
SECTION7_LOSS = {
    "smaller": "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was smaller with generalized cross-entropy than with cross-entropy.",
    "smaller, below the limit": "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was smaller with generalized cross-entropy than with cross-entropy, but the observed mean is below the limit of 0.50 points.",
    "not shown": "At the published settings, the paired comparison did not show that generalized cross-entropy reduces the interaction between the weight-decay rules and 20% symmetric label noise. This is no evidence that the interaction stayed the same.",
    "larger, below the limit": "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was larger with generalized cross-entropy than with cross-entropy, but the observed mean is below the limit of 0.50 points.",
    "larger": "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was larger with generalized cross-entropy than with cross-entropy.",
    "not tested": "At the published settings, the comparison of the two losses was not tested, because the start, P1 and P2 were not all shown.",
}


def loss_sentences():
    cases = {"smaller": (flat(3), flat(1)), "smaller, below the limit": (flat(3), flat("2.8")), "not shown": (flat(3), flat(3)), "larger": (flat(3), flat(4)),
             "larger, below the limit": (flat(3), flat("3.2")), "not tested": (flat(".4"), flat(0))}
    for want, (pub, gce) in cases.items():
        o = J.judge(pub, flat(0), flat(0), flat(0), gce)
        c = [x for x in o["clauses"] if x.startswith("Loss")]
        if o["verdicts"]["LOSS"] != want or len(c) != 1 or not c[0].startswith("Loss: " + SECTION7_LOSS[want] + " Difference "):
            return False
    return set(J.LOSS_SENTENCES) == set(cases) == set(SECTION7_LOSS)


attempt("v6: the loss test prints, for each of its six coded outcomes, exactly the sentence of the table of Section 7 (typed in this test, not read from judge.py)", loss_sentences)


def p1_p2_five_outcomes():
    """version 6: P1 and P2 have five results; 'larger, below the limit' is reached and has its own words"""
    seen = {}
    for pub, joint in ((flat(3), flat(1)), (flat(3), flat("2.8")), (flat(3), flat(3)), (flat(3), flat("3.2")), (flat(3), flat(4))):
        o = J.judge(pub, joint, flat(0), flat(0))
        seen[o["verdicts"]["P1"]] = [x for x in o["clauses"] if x.startswith("P1")][0]
    return (set(seen) == {"smaller", "smaller, below the limit", "not shown", "larger, below the limit", "larger"}
            and "was larger, but the observed mean is below the limit of 0.50 points" in seen["larger, below the limit"])


attempt("v6: P1 reaches all five results, among them 'larger, below the limit' with its own words", p1_p2_five_outcomes)
NUM = r"-?\d+\.\d\d"
LOW = r"the observed mean is below the limit of 0\.50 points"
SAYS = r"(was smaller|was smaller, but %s|was larger|was larger, but %s|was not shown to differ, which is no evidence that it stayed the same)" % (LOW, LOW)
SIGN = r"( Observed, not tested: %sthe remaining value and the published interaction had opposite signs(; in absolute size it was larger than the published interaction)?\.)?"
PATTERNS = {
    "Start": r"Start: at the published settings the interaction was %s points \((established|above zero, but %s|negative|not shown)\)\." % (NUM, LOW),
    "P1": r"P1: after joint search the interaction %s \(difference %s, left %s\)\.%s" % (SAYS, NUM, NUM, SIGN % ""),
    "P2": r"P2: with every rule tuned toward the same target decay the interaction %s at level 1 and level 3 together \(differences %s and %s, left %s and %s\)\.( The two levels pointed in opposite directions, so a common direction was not shown\.)?%s%s"
          % (SAYS, NUM, NUM, NUM, NUM, SIGN % "at level 1 ", SIGN % "at level 3 "),
    "There": r"There was no established interaction at the published settings, so a smaller value is not called a reduction of it\.",
    "P3": r"P3: (not tested, because the start, P1 and P2 were not all shown\.|at both levels less than half of the published interaction was left, in both directions\.|it was not shown that less than half is left at both levels, which is no evidence that half or more of the published interaction is left\.)",
    "Loss": r"Loss: (%s) Difference %s, left %s\.%s",
    "Levels": r"Levels: (not tested; |the interaction differed between the two levels; |the interaction differed between the two levels, but %s; |a difference between the levels was not shown, which is no evidence that the interaction was the same at both levels; )level 1 minus level 3: %s\." % (LOW, NUM),
    "Reversal": r"Reversal \(secondary\): at level (1|3|1 and 3) the interaction was negative\.",
}


def section7_sentences():
    import re
    J.interval = lambda values: [0.0, 0.0]
    loss = "|".join(re.escape(s) for s in SECTION7_LOSS.values())
    pattern = {k: re.compile((v % (loss, NUM, NUM, SIGN % "")) if k == "Loss" else v) for k, v in PATTERNS.items()}
    reached, bad = Counter(), []
    key_of = lambda c: next((k for k in pattern if c.startswith(k)), None)
    try:
        for _ in range(3000):
            centre = rng.choice([-1.5, -.4, 0, .4, .5, 1.5, 3], 5)
            if rng.random() < .6:
                centre = np.array([3, rng.choice([0, .5]), *rng.choice([-1.5, 0, .4, .9, 1.4], 2), rng.choice([0, 1.5, 2.7, 3.5, 4])])
            x = np.rint(100 * rng.normal(centre[:, None], rng.choice([.1, .4, 1.2]), (5, N))).astype(int)
            o = J.judge(*(fr(v) for v in x))
            for c in o["clauses"]:
                k = key_of(c)
                if k is None or not pattern[k].fullmatch(c):
                    bad.append(c)
                reached[k] += 1
            reached["LOSS=" + o["verdicts"]["LOSS"]] += 1
    finally:
        J.interval = REAL_INTERVAL
    print("    clauses reached: %s%s" % (dict(sorted((str(k), n) for k, n in reached.items())), "; not a fixed sentence: %s" % bad[:2] if bad else ""))
    return not bad and set(pattern) <= set(reached) and all(reached["LOSS=" + k] for k in J.LOSS_SENTENCES)


attempt("every clause of 3,000 random states is one of the fixed sentences of Section 7, and every clause and every loss outcome is reached", section7_sentences)


def thresholds():
    o = J.judge(flat(".6"), flat(".1"), flat(".1"), flat(".8"), flat(".6"))
    t = o["tests"]
    return (t["published"]["threshold"] == dict(limit=.5, mean_size_at_least_limit=True, lower_end_above_limit=True, upper_end_below_minus_limit=False)
            and t["P1"]["threshold"]["mean_size_at_least_limit"] and not t["P1"]["threshold"]["lower_end_above_limit"]                      # exactly 0.5: reaches the limit, the end is not above it
            and t["LEVELS"]["threshold"] == dict(limit=.5, mean_size_at_least_limit=True, lower_end_above_limit=False, upper_end_below_minus_limit=True)
            and not t["LOSS"]["threshold"]["mean_size_at_least_limit"] and all("threshold" in t[n] for n in ("published", "P1", "P2_level1", "P2_level3", "LOSS", "LEVELS")))


attempt("threshold indicators: the observed mean reaches the limit in size, the ends of the 95% interval lie beyond it (an end exactly at the limit does not)", thresholds)


def calibration_split():
    o = J.judge(flat(".01"), flat(0), flat(0), flat(0), flat(0), matched=flat(".004"), limit=Fr(0), unit="(error from 0 to 1)", frozen=flat(".002"))
    t = o["tests"]
    return ("EQUIV" not in t and "EQUIV" not in o["verdicts"] and abs(t["published minus matched constants"]["mean"] - .006) < 1e-12 and abs(t["matched"]["mean"] - .004) < 1e-12
            and not any(k in t[n] for n in ("matched", "published minus matched constants", "frozen") for k in J.P_KEYS) and t["published minus matched constants"]["interval"])


attempt("calibration error (limit 0): the matched constants and published minus matched constants are described with intervals and no p value", calibration_split)


def ramp():
    four = {k: dict(equivalent=True) for k in "abcd"}
    a, b = J.ramp_claim(four, ALL_REAL), J.ramp_claim(dict(four, d=dict(equivalent=False)), ALL_REAL)
    c = J.ramp_claim(four, LACKING)
    return (a["all_equivalent"] and a["sentence"] == "Mean accuracy stayed within 0.50 points of this ramp (A and B, clean and noisy training)." and not b["all_equivalent"]
            and b["claim"] == "not shown" and "distinguish" not in a["sentence"] + b["sentence"] and c["claim"] == "not tested" and c["sentence"] == "Not tested: 3 of 3024 pairs without a match." and not c["all_equivalent"])


attempt("S11a: the sentence names only the four mean differences; a pair without a match leaves the claim not tested", ramp)
attempt("an undefined share is null with its reason (ratio in judge.py)", lambda: J.ratio([Fr(1), Fr(2), Fr(3)], [Fr(1), Fr(-1), Fr(0)])["ratio"] is None and J.ratio(flat(2), flat(1))["ratio"] == 2.0)


def gce_raw_p():
    """version 8: the raw p of Gamma_GCE (no claim) is printed while the second family is open and removed when
    it is closed; the protocol text will say "Gamma_GCE while the second family is open"; positive control: the open family keeps it"""
    closed = J.judge(flat(".4"), flat(0), flat(0), flat(0), flat(".2"))
    opened = J.judge(flat(3), flat(0), flat(0), flat(0), flat(1))
    return (not closed["second_family_open"] and "mean" in closed["tests"]["gce"] and not any(k in closed["tests"]["gce"] for k in J.P_KEYS)
            and opened["second_family_open"] and opened["tests"]["gce"]["p"] == float(Fr(1, 2 ** 27)) and opened["tests"]["gce"]["p_exact"] == "1/%d" % 2 ** 27
            and "holm_p" not in opened["tests"]["gce"])


attempt("v8: the raw p of Gamma_GCE stands while the second family is open and is removed when it is closed", gce_raw_p)
CONDITION = "There was no established interaction at the published settings, so a smaller value is not called a reduction of it."     # typed from Section 7


def condition_clause():
    """version 8: the Condition clause is added when the start is not established and P1 or P2 is "smaller" or "smaller, but
    below the limit" (both cases stated here); it is not added for an established start or when neither is smaller"""
    has = lambda o: CONDITION in o["clauses"]
    a = J.judge(flat(".4"), flat("-.2"), flat("-.2"), flat("-.2"))          # P1 and P2 "smaller" (differences .6)
    b = J.judge(flat(".4"), flat(".1"), flat(".1"), flat(".1"))             # P1 and P2 "smaller, below the limit" (differences .3)
    e = J.judge(flat(".4"), flat(".1"), flat(".4"), flat(".4"))             # P1 alone "smaller, below the limit", P2 not shown
    c = J.judge(flat(".4"), flat(".4"), flat(".4"), flat(".4"))             # neither is smaller
    d = J.judge(flat(3), flat(0), flat(0), flat(0))                         # an established start
    return (a["verdicts"]["start"] == b["verdicts"]["start"] == "positive, below the limit" and a["verdicts"]["P1"] == a["verdicts"]["P2"] == "smaller" and has(a)
            and b["verdicts"]["P1"] == b["verdicts"]["P2"] == "smaller, below the limit" and has(b) and e["verdicts"]["P1"] == "smaller, below the limit" and e["verdicts"]["P2"] == "not shown" and has(e)
            and c["verdicts"]["P1"] == c["verdicts"]["P2"] == "not shown" and not has(c) and d["verdicts"]["start"] == "established" and not has(d))


attempt("v8: the Condition clause fires for 'smaller' and for 'smaller, but below the limit' without an established start, and not otherwise", condition_clause)

# ------------------------------------------------------------------------------------------ 5. error rates
def rate(centre, wrong, n=12, repeats=4000):
    hits = 0
    for _ in range(repeats):
        x = np.rint(100 * (rng.normal(0, 1, (1, n)) * [[1], [1], [1], [1], [1]] * .5 + np.array(centre)[:, None] + rng.normal(0, 1, (5, n)))).astype(int)
        hits += wrong(J.judge(*(fr(v) for v in x))["verdicts"])
    return hits / repeats


REAL_DESCRIBE = J.describe                                                   # version 9: restored before the clause tests of version 9 below
J.describe = lambda values, adjusted=None: {}                                # saves time; the verdicts do not use it
any_of = lambda names, idle=("not shown", "not tested"): lambda v: any(v[k] not in idle for k in names)
limit = .05 + 3 * (.05 * .95 / 4000) ** .5
for text, centre, names in (("P1 and P2 both false", (2, 2, 2, 2, 2), ("P1", "P2")), ("P1 true, P2 true at level 1 only", (3, 0, 0, 3, 0), ("P2",)), ("P2 true, P1 false", (3, 3, 0, 0, 0), ("P1",)),
                            ("second family: half left, loss and levels without effect", (4, 0, 2, 2, 4), ("P3", "LOSS", "LEVELS"))):
    r = rate(centre, any_of(names))
    check(r <= limit, "error rate, %s: %.3f" % (text, r))
power = rate((4, 0, .5, 0, 1), lambda v: v["P1"] == v["P2"] == "smaller" and v["LOSS"] == "smaller")
check(power > .5, "control: real effects are found (%.2f)" % power)
# version 7: the exact-match clause of protocol Section 7, with invented differences (exact-match arm minus tuned path)
big, small, mixed = [1.0] * 9, [.3] * 9, [1.0, -1.0] * 4 + [1.0]
at_limit = [.5] * 9                                                          # exactly 0.5 meets the size condition
d1, d2, d3, d4 = (J.exact_depends(v) for v in (big, small, mixed, at_limit))
check(d1["result"] and not d2["result"] and not d3["result"] and d4["result"] and d1["p_exact"] == "1/256" and d3["p"] > .05,
      "exact match: the rule needs |mean| >= 0.5 and an uncorrected p below .05")
# version 9: the sentence typed from the protocol, not read from judge.py
EXACT9 = ("Exact match (secondary): at level %s, the interaction differed between A and B tuned toward the target decay and their open-loop replay "
          "scaled exactly to it; only A and B change, and this is no test of P2.")
check(J.exact_clause({1: d1, 3: d2}) == EXACT9 % "1"
      and J.exact_clause({1: d1, 3: d4}) == EXACT9 % "1 and 3"
      and J.exact_clause({1: d2, 3: d3}) is None, "exact match: the clause names the levels that meet the rule, and there is none otherwise")
# version 8: the p condition alone, and the negative direction; the clause itself is unchanged
wide = [5.0] + [-1.0, 1.0] * 4                                               # mean 5/9 >= 0.5, but p = 163/256
negative = [-1.0] * 9                                                        # mean -1.0 and p = 1/256
d5, d6 = J.exact_depends(wide), J.exact_depends(negative)
check(not d5["result"] and d5["mean"] >= .5 and d5["p_exact"] == "163/256" and d5["p"] >= .05 and J.exact_clause({1: d5, 3: d2}) is None,
      "v8: exact match: a mean of at least 0.5 with p >= .05 adds no clause (mean %.3f, p %s)" % (d5["mean"], d5["p_exact"]))
check(d6["result"] and d6["mean"] == -1.0 and d6["p_exact"] == "1/256"
      and J.exact_clause({1: d2, 3: d6}) == EXACT9 % "3",
      "v8: exact match: a mean of -1.0 with p < .05 adds the clause; the rule uses the size of the mean, and the sentence names no direction")


def test_exact_sentence():
    """version 9: the narrowed sentence, typed here from the decision (not read from judge.py); the rule (|mean| >= 0.5 and
    uncorrected p < .05), its secondary place and the levels it names stay"""
    old = "the result depends on how the target decay is reached"
    said = [J.exact_clause(x) for x in ({1: d1, 3: d2}, {1: d1, 3: d4}, {1: d2, 3: d6})]
    ok = said == [EXACT9 % "1", EXACT9 % "1 and 3", EXACT9 % "3"] and not any(old in x for x in said)            # positive control
    ok &= J.exact_clause({1: d2, 3: d3}) is None and J.exact_clause({1: d5, 3: d2}) is None                  # negative control: the rule is unchanged
    ok &= J.EXACT_SENTENCE.startswith("Exact match (secondary): ") and "no test of P2" in J.EXACT_SENTENCE
    return ok


def test_qualification():
    """version 9: the generated qualification names the two protected families and their joint level of .05, and excludes the
    start, the raw interaction tests and the secondary claims; the phrases are typed from protocol Section 6 (Main family, Second family,
    Error guarantee, Assumptions)"""
    q = J.QUALIFICATION
    must = ("the main family (P1 and P2, Holm over two)", "the second family (P3, Loss, Levels and EQUIV, Holm over four, opened only after the whole main family passed)",
            "in the two families together is at most .05", "It does not cover the start test", "the raw p values of the interactions themselves against zero",
            "the secondary claims (the Reversal and Exact-match clauses", "only the null hypothesis that every centre lies on its null side is protected",
            "no separate guarantee for the sign of a reported direction")
    old = ("If the centres differ between the data sets, only the null hypothesis that every centre lies on its null side is protected, and the mean over the data sets "
           "has no finite-sample guarantee; the same limit holds for the directional claims of P1, P2, P3, Loss and Levels and for EQUIV.")
    return all(m in q for m in must) and old in q and not q.startswith(old) and q.count("at most .05") == 1


SHIFTED9 = ("Each shifted sign test leaves out the data sets that lie exactly at its bound and is therefore a sign test conditional on the remaining "
            "data sets: it assumes that, at the bound, each of them lies above or below it with probability one half, which a median at the bound "
            "alone does not ensure when values can equal the bound; it is a description outside the error guarantee.")   # version 9


def test_warnings():
    """version 9: the non-rejection warning of Section 7 in the Levels, Amount and P3 clauses when they are "not shown", and the
    conditional sign assumption beside the shifted sign tests; no statistic changes (the verdicts and p values are those of v8c)"""
    pub, joint, zero = [3] * 9, [0] * 9, [0] * 9
    spread = [2, -2] * 4 + [0]
    o = J.judge(pub, joint, zero, zero, gce=pub, matched=[p - r for p, r in zip(pub, spread)])          # levels equal, EQUIV not shown
    c = {x.split(":")[0]: x for x in o["clauses"]}
    ok = o["second_family_open"] and o["verdicts"]["LEVELS"] == "not shown" and o["verdicts"]["EQUIV"] == "not shown"
    ok &= "a difference between the levels was not shown, which is no evidence that the interaction was the same at both levels; " in c["Levels"]
    ok &= "this is no evidence that it differs from the published one by more than 0.50 points." in c["Amount"]
    ok &= J.SHIFTED_CONDITION in c["Amount"] and J.SHIFTED_CONDITION == SHIFTED9                                 # the sentence typed here, not read from judge.py
    ok &= o["tests"]["EQUIV"]["sign_test_upper_p"] == float(J.sign_one(spread, -J.LIMIT, True))                 # the statistic itself is unchanged
    n = J.judge(pub, joint, [1] * 9, zero, gce=pub, matched=list(pub))                                          # negative control: levels differ, EQUIV holds
    m = {x.split(":")[0]: x for x in n["clauses"]}
    ok &= n["verdicts"]["LEVELS"] == "differ" and n["verdicts"]["EQUIV"] == "within the margin" and "no evidence" not in m["Levels"] and "no evidence that it differs" not in m["Amount"]
    shut = J.judge([0] * 9, joint, zero, zero, gce=pub, matched=list(pub))                                       # family closed: no median sensitivity, no condition
    s = [x for x in shut["clauses"] if x.startswith("Amount")][0]
    ok &= not shut["second_family_open"] and "Median sensitivity" not in s and J.SHIFTED_CONDITION not in s and "not shown" not in shut["verdicts"]["P3"]
    p3 = J.judge(pub, joint, [2] * 9, [2] * 9, gce=pub, matched=list(pub))                                       # P3 not shown: half or more is left
    ok &= p3["verdicts"]["P3"] == "not shown" and "which is no evidence that half or more of the published interaction is left." in [x for x in p3["clauses"] if x.startswith("P3")][0]
    return ok


J.describe = REAL_DESCRIBE                                                   # version 9: the clauses below need the real estimates
J.interval = lambda values: [0.0, 0.0]                                       # intervals are not tested here; saves time
attempt("v9: the narrowed exact-match sentence; the rule, its secondary place and the counts stay", test_exact_sentence)
attempt("v9: the qualification names the two families, their joint .05 level and what it does not cover", test_qualification)
attempt("v9: non-rejection warnings in Levels, Amount and P3, and the conditional assumption of the shifted sign tests", test_warnings)
print("failed:", bad)
sys.exit(bool(bad))
