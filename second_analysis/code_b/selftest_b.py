"""F06-MC-010, Part B, second analysis: self-test with invented numbers whose results are known by hand. analyze_b.py runs it before every analysis;
one fault here means TOOL FAULT. run() returns the list of faults; CHECKS[0] counts the checks."""
import math

import numpy as np

import measures_b as M
import plan_b as P

CHECKS = [0]


def run():
    faults, CHECKS[0] = [], 0

    def want(true, text):
        CHECKS[0] += 1
        if not true:
            faults.append("self-test: " + text)
    near = lambda a, b, rel=1e-12: a is not None and math.isclose(a, b, rel_tol=rel, abs_tol=1e-14)

    # ---- measures of one network: three images with the probabilities below, classes 0, 2, 2 (the logits are shifted, which changes nothing)
    z = np.log(np.array([[.7, .2, .1], [.1, .65, .25], [.2, .25, .55]])) + np.array([[3.0], [-2.0], [0.0]])
    m = M.test_measures(z, np.array([0, 2, 2]))
    want(m["correct"] == 2 and m["class_correct"] == [1, 0, 1] and m["class_n"] == [1, 0, 2] and near(m["balanced_accuracy"], .75), "correct images")
    want(near(m["ece"], (.3 + .65 + .45) / 3) and m["filled_bins"] == 3 and near(m["confidence"], 1.9 / 3), "calibration error of three bins")
    want(near(m["nll"], -(math.log(.7) + math.log(.25) + math.log(.55)) / 3) and near(m["top_share"], 1 / 3), "negative log-likelihood")
    four = M.test_measures(np.log(np.array([[.8, .2]] * 4)), np.array([0, 0, 0, 1]))
    want(near(four["ece"], .05) and near(four["accuracy"], .75) and four["filled_bins"] == 1, "calibration error of one bin: |.75 - .8|")
    want(near(M.test_measures(np.array([[1.0, -1.0, 0.0]] * 2) * 5 + 7, np.array([0, 1]))["logit_scale"], 5 * math.sqrt(2 / 3)), "logit scale")
    flat = M.test_measures(np.zeros((3, 3)), np.array([0, 1, 1]))
    want(flat["correct"] == 1 and near(flat["ece"], 0) and int(np.searchsorted(M.EDGES, 1 / 3)) == 4 and int(np.searchsorted(M.EDGES, 1.0)) == 14, "equal logits: the lower class; an edge belongs to the lower bin")
    want(near(M.test_measures(np.array([[900.0, 0.0], [0.0, 900.0]]), np.array([0, 0]))["nll"], 450), "large logits")
    t = M.train_measures(np.array([0, 1, 1, 2, 2, 0], dtype=np.uint8), np.array([0, 1, 1, 2, 0, 1]), np.array([0, 1, 0, 1, 2, 2]))       # wrong labels: images 2 to 5
    want((t["wrong_labels"], t["learned_wrong"], t["restored_wrong"], t["correct_labels_right"], t["train_truth_right"]) == (4, 2, 1, 2, 3) and t["learned_share"] == .5, "learned wrong labels")
    want(M.train_measures(np.array([255, 255]), np.array([0, 1]), np.array([0, 1])) == dict(train_finite=False), "predictions that are not finite")
    want(M.train_measures(np.array([0, 1]), np.array([0, 1]), np.array([0, 1]))["learned_share"] is None, "no wrong label")

    # ---- learning rates and total decay
    eta = M.rates(.001, 391, 100)
    want(eta.shape == (100, 391) and eta[0, 0] == .001 and near(eta[50, 0], .0005) and 0 < eta[-1, -1] < 1e-11, "learning rates: first, middle, last step")
    want(near(float(eta.sum()), 19.5505) and near(float((eta ** 2).sum()), 1e-6 * (1.5 * 39100 + 2) / 4), "sum of the learning rates of the main run 19.5505")
    want([float(v) for v in M.decay([0.0, 1.0, 2.0])] == [0.0, math.inf, 0.0] and near(float(M.decay(.5)), math.log(2)) and near(float(M.decay(1.5)), math.log(2)) and near(float(M.decay(3.0)), -math.log(2)), "-log|1 - x|")
    c = 3.0
    series = c * 19.5505 + c ** 2 / 2 * float((eta ** 2).sum()) + c ** 3 / 3 * float((eta ** 3).sum()) + c ** 4 / 4 * float((eta ** 4).sum()) + c ** 5 / 5 * float((eta ** 5).sum())
    want(near(M.total_decay(eta, c), series, 1e-11), "total decay of the constant 3 by its series")
    want(all(near(M.factor_for(eta, M.total_decay(eta, x)), x, 1e-10) for x in (.01, 1.0, 3.0, 60.0, 900.0)) and M.factor_for(eta, 0) == 0, "equivalent constant of the total decay of a constant")
    path = np.arange(100) / 10.0
    k = M.factor_for(eta * path[:, None], 7.0)
    want(near(M.total_decay(eta, k * path), 7.0, 1e-10), "factor of the exact-match arm")

    # ---- internal coefficient of the rules A and B, six epochs
    want(M.internal_path("B", 1.0, [1.0] * 6, [2.0, 1.5, 1.2, 1.2, 1.32, .1], [1.0] * 6, 6)[:3] == [0.0, 0.0, 1.0], "rule B: held in two epochs, then at most 1")
    b = M.internal_path("B", 1.0, [1.0] * 6, [2.0, 1.98, 1.2, 1.2, 1.32, .1], [1.0] * 6, 6)
    want(near(b[2], .1, 1e-6) and near(b[3], 1.1, 1e-6) and near(b[4], 1.1, 1e-6) and near(b[5], .1, 1e-6), "rule B: ten times the progress of the loss, down after a rise")
    a = M.internal_path("A", 1.0, [1.1, 1.21, 1.21, 1.0, 1.0], [1.0] * 5, [.1] * 5, 5)                       # growth .05, .075, .0375, ...
    want(near(a[2], .75, 1e-6) and near(a[3], 1.0 + .125, 1e-6) and near(a[4], a[3] - .5 * (.21 / 1.21 - .0375) / .1, 1e-6), "rule A: averaged norm growth over the sum of the learning rates")
    want(M.internal_path("B", 1.0, [1.0, None], [2.0, None], [1.0, 1.0], 6) == [0.0, 0.0], "a run that ended early")

    # ---- searches
    want(P.best({.01: 5, .03: 7, .1: 7, .3: None}) == .03 and P.best({0: 7, .01: 7}) == 0 and P.best({.01: None}) is None and P.first_best([3, 9, 4, 9]) == 2, "most correct held-out images, ties, not usable")

    # ---- tuning: invented rules whose total decay is a known function of the strength; expected strengths by hand
    def play(rule, decay, target, first=None, start=1.0):
        ask = lambda s: ((s, decay(s), "%.6g" % s), None)
        out, notes = P.tune(rule, ask(start)[0], target, ask, first)
        return [x["strength"] for x in out["trials"]], out
    cases = (
        ("published run within 5%", play("A", lambda s: 20.0 * s, 21.0), [], "reached", 1.0, True),
        ("proportional", play("A", lambda s: s, 7.0), [7.0], "reached", 7.0, True),
        ("slope one half", play("A", lambda s: s ** .5, 4.0), [4.0, 16.0], "reached", 16.0, True),
        ("at most five times with two runs below", play("A", lambda s: s ** .2, 4.0), [4.0, 20.0, 100.0], "trial limit", 100.0, False),
        ("largest strength of AdaDecay", play("AdaDecay", lambda s: s ** .2, 4.0), [4.0, 20.0, 30.0], "trial limit", 30.0, False),
        ("strength limit", play("SWD", lambda s: .5 * s, 4.0, start=.5), [1.0], "strength limit", 1.0, False),
        ("at most twenty times down", play("CWD", lambda s: 100.0 * s, 1.0), [.05, .01], "reached", .01, True),
        ("published run not usable", play("AWD", lambda s: None if s > .1 else 10.5 * s, 1.0), [.2, .04, .04 * math.sqrt(5)], "trial limit", .04 * math.sqrt(5), True),
        ("enclosed", play("A", lambda s: .5 if s == 1 else 3.0 if near(s, 2) else 1.0, 1.0), [2.0, 2 ** (math.log(2) / math.log(6))], "reached", 2 ** (math.log(2) / math.log(6)), True),
        ("enclosed, not nearer than a tenth", play("A", lambda s: .5 if s == 1 else 1000.0 if near(s, 2) else .7 if s < 1.1 else 1.0, 1.0), [2.0, 2 ** .1, 2 ** .1 * (2 / 2 ** .1) ** .1], "reached", 2 ** .19, True),
        ("no decay", play("B", lambda s: 0.0, 1.0), [], "stays at zero", 1.0, False),
        ("strength of seed 0 first", play("A", lambda s: 2 * s, 8.0, 3.0), [3.0, 4.0], "reached", 4.0, True),
        ("strength of seed 0 is known", play("A", lambda s: 2 * s, 8.0, 1.0), [4.0], "reached", 4.0, True),
        ("no usable run", play("A", lambda s: None, 1.0), [.2, .04, .008], "trial limit", None, False),
        ("nearest run, tie: the smaller strength", play("A", lambda s: 3.0 if s == 1 else 5.0 if near(s, 4 / 3) else 99.0, 4.0), [4 / 3, None, None], "trial limit", 1.0, False),
        ("a hit at exactly ten percent", play("A", lambda s: 11.0 if s == 1 else 99.0, 10.0), [10 / 11, None, None], "trial limit", 1.0, True),
    )
    for name, (strengths, out), expected, state, result, hit in cases:
        same = len(strengths) == len(expected) and all(e is None or near(s, e, 1e-9) for s, e in zip(strengths, expected))
        want(same and out["state"] == state and (out["strength"] is None if result is None else near(out["strength"], result, 1e-9)) and out["hit"] == hit, "tuning, %s: %s, %s, %s, %s" % (name, strengths, out["state"], out["strength"], out["hit"]))
    want(near(P.slope((1.0, 8.0), [(1.0, 8.0), (2.0, 9.0), (5.0, 1.0)]), .2) and P.slope((1.0, 8.0), [(1.0, 8.0), (2.0, None)]) == 1.0 and P.slope((1.0, 8.0), [(1.0, 8.0), (.5, 0.0)]) is None, "slope: limits, nearest run, no slope")
    want(P.propose([(1.0, .5), (4.0, 2.0), (3.0, .5)], 1.0, 100, [])[0] < 4 and near(P.propose([(1.0, .5), (4.0, 2.0), (3.0, .5)], 1.0, 100, [])[0], 3 * (4 / 3) ** .5, 1e-9), "enclosed: the pair with the smallest ratio")
    want(near(P.propose([(1.0, .5), (4.0, 2.0)], 1.0, 100, [1, 1])[0], 2.0, 1e-9) and P.propose([(1.0, .5), (1.0 + 1e-10, 2.0)], 1.0, 100, [])[1] == "interval closed", "middle after two trials on one side; interval closed")
    return faults
