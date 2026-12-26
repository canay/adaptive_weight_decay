"""F06-MC-010, Part C, second analysis: self-test with invented data (no value of the experiment is used).

Run by: python analyze_c.py --selftest. The reference values are computed by slow plain-Python code written apart from calib_c.py, or by hand.
"""
import itertools
import json
import math
import tempfile
from fractions import Fraction
from pathlib import Path

import numpy as np

import analyze_c as A
import calib_c as C
import read_c as R
import stats_c as S

close = lambda a, b, tol=1e-11: abs(a - b) <= tol * max(1., abs(a), abs(b))


def reference(z, y, t=1.):
    """confidence, calibration error, negative log-likelihood and logit scale with loops and exact sums"""
    conf, ok, nll, squares = [], [], [], []
    for row, label in zip(z.tolist(), y.tolist()):
        scaled = [v / t for v in row]
        top = max(scaled)
        total = math.fsum(math.exp(v - top) for v in scaled)
        conf.append(1 / total)
        ok.append(row.index(max(row)) == label)
        nll.append(math.log(total) - (scaled[label] - top))
        middle = math.fsum(row) / len(row)
        squares += [(v - middle) ** 2 for v in row]
    e = 0.
    for b in range(15):
        inside = [i for i, c in enumerate(conf) if b / 15 < c <= (b + 1) / 15]
        e += abs(math.fsum(float(ok[i]) - conf[i] for i in inside))
    n = len(conf)
    return dict(conf=math.fsum(conf) / n, ece=e / n, nll=math.fsum(nll) / n, logit_scale=math.sqrt(math.fsum(squares) / len(squares)), acc=sum(ok) / n, confidences=conf, ok=ok)


def reference_temperature(z, y):
    """golden section on log T, only as exact as a search on the values can be (about 1e-7)"""
    f = lambda u: reference(z, y, math.exp(u))["nll"]
    low, high, g = -6., 6., (math.sqrt(5) - 1) / 2
    for _ in range(80):
        a, b = high - g * (high - low), low + g * (high - low)
        low, high = (low, b) if f(a) < f(b) else (a, high)
    return math.exp((low + high) / 2)


def statistics(rng):
    assert S.sign_flip([1] * 9) == (2, 512) and S.sign_flip([1, 2, -3]) == (8, 8) and S.sign_flip([3, 1, 1]) == (2, 8) and S.sign_flip([0., 0.]) == (4, 4)
    assert S.sign_flip([Fraction(1, 10), Fraction(2, 10), Fraction(-3, 10), Fraction(4, 10)]) == S.sign_flip([1, 2, -3, 4])
    for _ in range(20):
        v = [Fraction(int(x), 7) for x in rng.integers(-6, 7, 6)]
        wanted = sum(abs(sum(s * x for s, x in zip(signs, v))) >= abs(sum(v)) for signs in itertools.product((1, -1), repeat=6))
        assert S.sign_flip(v) == (wanted, 64) and S.sign_flip_float(v) == (wanted, 64)
    assert S.holm([Fraction(1, 100), Fraction(4, 100), Fraction(3, 100)]) == [Fraction(3, 100), Fraction(6, 100), Fraction(6, 100)] and S.holm([.5, .9]) == [1, 1]
    assert len(list(S.compositions(3, 2))) == 4
    two = S.Bootstrap(2).interval([0., 1.])
    assert (two["low"], two["high"], two["exact_low"], two["exact_high"]) == (0., 1., 0., 1.)
    boot, v = S.Bootstrap(9), rng.normal(size=9)
    x = boot.interval(v)
    other = np.percentile(rng.choice(v, size=(200000, 9)).mean(axis=1), [2.5, 97.5])
    assert x["low_range_4se"][0] <= x["low"] <= x["low_range_4se"][1] and x["high_range_4se"][0] <= x["high"] <= x["high_range_4se"][1]
    assert abs(other[0] - x["exact_low"]) < .02 and abs(other[1] - x["exact_high"]) < .02
    f = S.family({"a": [Fraction(1, 2)] * 9, "b": [.4999] * 9, "c": [2., -2., 1., -1., 0., 0., 3., -3., 0.]}, boot)
    assert f["a"]["passed"] and not f["b"]["passed"] and f["b"]["p_holm"] == 3 * 2 / 512 and f["c"]["p"] == 1. and f["a"]["holm_over"] == 3


def measures(rng):
    assert C.calibration_error(np.array([.2, 1., 1 / 15, .2 + 1e-12]), np.array([True, True, False, False])) == (abs(1 - .2) + 0. + 1 / 15 + .2 + 1e-12) / 4
    for k in (2, 3, 10):
        z = (rng.normal(size=(157, k)) * 3).astype(np.float32)
        y = np.where(rng.random(157) < .7, z.argmax(axis=1), rng.integers(0, k, 157))
        m, ref = C.test_measures(z, y), reference(z.astype(np.float64), y)
        assert all(close(m[n], ref[n]) for n in ("acc", "conf", "ece", "nll", "logit_scale")) and close(m["conf_minus_acc"], ref["conf"] - ref["acc"])
        z64, even = z.astype(np.float64), np.arange(157) % 2 == 0
        assert abs(reference_temperature(z64[even], y[even]) / m["t_even"] - 1) < 1e-5 and abs(reference_temperature(z64[~even], y[~even]) / m["t_odd"] - 1) < 1e-5
        assert close(m["t_cross"], math.sqrt(m["t_even"] * m["t_odd"]))
        a, b = reference(z64[even], y[even], m["t_odd"]), reference(z64[~even], y[~even], m["t_even"])
        conf, ok = a["confidences"] + b["confidences"], a["ok"] + b["ok"]
        joined = sum(abs(math.fsum(float(o) - c for c, o in zip(conf, ok) if i / 15 < c <= (i + 1) / 15)) for i in range(15)) / 157
        assert close(m["ece_cross"], joined) and close(m["nll_cross"], (a["nll"] * even.sum() + b["nll"] * (~even).sum()) / 157) and close(m["ece_cross_mean_of_halves"], (a["ece"] + b["ece"]) / 2)
    z = np.tile(np.array([[3., 0.]]), (10, 1))                                # margin 3 and 8 of 10 correct: the best T is 3 / log(8 / 2)
    y = np.array([0] * 8 + [1] * 2)
    assert close(C.temperature(C.best_beta(*C.shifted(z, y))), 3 / math.log(4))
    assert C.best_beta(*C.shifted(z, np.zeros(10, dtype=int))) == math.inf and C.best_beta(*C.shifted(z, np.array([0] * 4 + [1] * 6))) == 0. and C.best_beta(*C.shifted(np.ones((4, 2)), y[:4])) is None
    e, l = C.with_temperature(z, y, 0.)
    assert close(e, .3) and close(l, math.log(2))
    e, l = C.with_temperature(z, y, math.inf)
    assert close(e, .2) and l == math.inf
    big = z * 1e7
    assert close(C.temperature(C.best_beta(*C.shifted(big, y))), 3e7 / math.log(4), 1e-10)
    true = (rng.normal(size=(40000, 4)) * 2).astype(np.float64)              # labels drawn from softmax(z / 2.5): the fitted T is near 2.5
    p = np.exp(true / 2.5)
    y = (rng.random(40000)[:, None] > np.cumsum(p / p.sum(axis=1, keepdims=True), axis=1)).sum(axis=1).clip(0, 3)
    assert abs(C.temperature(C.best_beta(*C.shifted(true, y))) - 2.5) < .1
    assert C.geometric([1., 4.]) == 2. and C.geometric([0., 4.]) == 0. and C.geometric([math.inf, 4.]) == math.inf and C.geometric([0., math.inf]) is None
    observed, clean = np.array([0, 1, 2, 3, 0, 1, 2, 3, 0, 0]), np.array([0, 1, 2, 3, 0, 1, 2, 2, 1, 2])
    guess = np.eye(4)[[0, 1, 2, 3, 0, 1, 0, 3, 1, 3]]
    t = C.training_measures(guess, observed, clean, .8)
    assert (t["wrong_n"], t["train_agree"], t["train_agree_correct_rows"], t["train_agree_wrong_rows"], t["train_true_wrong_rows"]) == (3, .7, 6 / 7, 1 / 3, 1 / 3)
    assert close(t["gap"], -.1) and close(t["gap_expected"], .7 * .8 + .3 * .2 / 3 - .8)
    assert C.training_measures(guess, clean, clean, .8)["train_agree_wrong_rows"] is None and close(C.training_measures(guess, clean, clean, .8)["gap_expected"], 0.)


def invented_unit(folder, rng, spoil=None):
    """a small search unit: two development runs and three evaluation runs of one arm"""
    folder = Path(folder) / "search__adult__n20"
    folder.mkdir()
    n, h = 60, 40
    arrays = dict(y_test=rng.integers(0, 3, n), y_train=rng.integers(0, 3, n), y_held=rng.integers(0, 3, h), rows_held=np.arange(h))
    arrays["y_clean"], arrays["y_held_clean"] = np.where(rng.random(n) < .8, arrays["y_train"], (arrays["y_train"] + 1) % 3), np.where(rng.random(h) < .8, arrays["y_held"], (arrays["y_held"] + 1) % 3)
    rows, make = [], lambda y: (rng.normal(size=(len(y), 3)) + 1.2 * np.eye(3)[y]).astype(np.float32)
    share = lambda z, y: float(np.float32((z.argmax(axis=1) == y).mean()))
    for i in range(5):
        k, dev = "r%04d" % i, i < 2
        setting = dict(dataset="adult", noise=.2, arm="ctrlA", phase="development" if dev else "evaluation", hp=dict(index=i if dev else 1, lr=.003, scale=float(i if dev else 1)), seed=30 if dev else 29 + i)
        if dev:
            arrays[k + "_held"] = z = make(arrays["y_held"])
            result, logits = dict(accuracy=share(z, arrays["y_held"]), ece=.1, nll=1., train_accuracy=.9), dict(held=dict(array=k + "_held", observed="y_held", clean="y_held_clean", rows="rows_held"))
        else:
            arrays[k + "_test"], arrays[k + "_train"] = make(arrays["y_test"]), make(arrays["y_train"])
            result = dict(accuracy=share(arrays[k + "_test"], arrays["y_test"]), ece=.1, nll=1., train_accuracy=share(arrays[k + "_train"], arrays["y_train"]))
            logits = dict(test=dict(array=k + "_test", observed="y_test"), train=dict(array=k + "_train", observed="y_train", clean="y_clean"))
        rows.append(dict(id=k, key="k%d" % i, source="development" if dev else "archived_choice", arm="ctrlA", seed=setting["seed"], setting=setting, status="COMPLETE", result=result, logits=logits,
                         hashes=dict(parameter_sha256="a", initial_parameters_sha256="b", minibatches_sha256="c")))
    if spoil == "accuracy":
        rows[3]["result"]["accuracy"] += .02
    if spoil == "twice":
        rows[3]["key"] = rows[2]["key"]
    if spoil == "parts":
        del rows[3]["logits"]["train"]
    (folder / "runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    np.savez_compressed(folder / "arrays.npz", **arrays)
    (folder / "info.json").write_text(json.dumps(dict(unit=folder.name, complete=True, runs=5)), encoding="utf-8")
    (folder / "done.json").write_text(json.dumps({n: R.digest((folder / n).read_bytes()) for n in ("runs.jsonl", "arrays.npz", "info.json")}), encoding="utf-8")
    if spoil == "file":
        (folder / "runs.jsonl").write_text("", encoding="utf-8")
    return folder, arrays


def units(rng):
    with tempfile.TemporaryDirectory() as d:
        folder, arrays = invented_unit(d, rng)
        u = R.measure_unit(folder)
        assert len(u["runs"]) == 5 and u["single_precision_equal"] == 5
        x = u["runs"][3]
        held, y = arrays["r0001_held"].astype(np.float64), arrays["y_held"]
        assert abs(reference_temperature(held, y) / x["t_held_observed"] - 1) < 1e-5 and abs(reference_temperature(held, arrays["y_held_clean"]) / x["t_held_clean"] - 1) < 1e-5
        ref = reference(arrays["r0003_test"].astype(np.float64), arrays["y_test"], x["t_held_clean"])
        assert close(x["ece_held_clean"], ref["ece"]) and close(x["nll_held_clean"], ref["nll"]) and (x["set"], x["noise"], x["hp_index"], x["seed"]) == ("adult", 20, 1, 32)
    for spoil in ("accuracy", "twice", "parts", "file"):
        with tempfile.TemporaryDirectory() as d:
            folder, _ = invented_unit(d, rng, spoil)
            try:
                R.measure_unit(folder)
            except AssertionError:
                continue
            raise SystemExit("the fault %r was not found" % spoil)


def planted(rng):
    """runs with a known interaction: rule A gains 2 points and rule B 1 point under noise; every data set has its own level and every seed its own shift"""
    boot, runs = S.Bootstrap(9), []
    for (i, d), n, a, s in itertools.product(enumerate(R.SETS), (0, 20), R.SEARCHED, range(3)):
        gain = {"ctrlA": 20, "ctrlB": 10}.get(a, 0) if n == 20 else 5 if a == "awd" else 0
        k = 500 + 20 * i - n + gain + 7 * s
        runs.append(dict(set=d, noise=n, arm=a, seed=s, correct=k, n=1000, stored_acc=float(np.float32(k / 1000)), usable=True))
    x = A.interaction(A.table_of(runs, A.counted, 3), boot, A.TWELVE)
    assert close(x["eight_pairs"]["mean"], 1.5 + .5 / 4) and x["eight_pairs"]["p"] == 2 / 512 and x["passed"] == 12
    assert close(x["single_pairs"]["ctrlA - awd"]["mean"], 2.5) and close(x["single_pairs"]["ctrlB - fixed1"]["mean"], 1.) and x["single_pairs"]["ctrlB - fixed1"]["p_holm"] == 12 * 2 / 512
    y = A.interaction(A.table_of(runs, A.stored, 3), boot, A.TWELVE)
    assert close(y["eight_pairs"]["mean"], x["eight_pairs"]["mean"], 1e-5)
    try:
        A.table_of(runs[1:], A.counted, 3)
    except AssertionError:
        pass
    else:
        raise SystemExit("a missing run was not found")
    mark = lambda r, **k: dict(r, usable=True, start_hash="a", batch_hash="b", final_hash="c", key="k", **k)
    first = [mark(runs[0]), mark(runs[1]), mark(runs[2])]
    second = [mark(runs[0]), mark(dict(runs[1], correct=runs[1]["correct"] + 3, stored_acc=float(np.float32((runs[1]["correct"] + 3) / 1000)))), mark(runs[2])]
    g = A.agreement(list(zip(first, second)))
    assert (g["runs"], g["equal"], g["equal_by_counts"]) == (3, 2, 2) and close(g["largest_points_by_counts"], .3) and close(g["mean_absolute_points_by_counts"], .1) and close(g["largest_points"], .3, 1e-5)
    rows = [dict(task=t, acc=v, t_cross=c) for t, v, c in (("a", .5, 1.), ("a", .7, 4.), ("b", .9, 8.))]
    q = A.group(rows, lambda r: r["task"])
    assert close(q["acc"], .75) and close(q["t_cross"], 4.) and q["tasks"] == 2
    q = A.group(rows + [dict(task="b", acc=.9, t_cross=math.inf)], lambda r: r["task"])
    assert q["t_cross"] == math.inf and close(q["t_cross_without_limits"], 4.) and q["temperatures_at_a_limit"]["t_cross"] == dict(zero=0, infinite=1)


def scaling():
    """the control of the Electricity stream and of Adult with invented values"""
    arms = [("fixed", g) for g in (0., .01, .1, 1., 10.)] + [("ctrl", 0.), ("adadecay_default", 0.), ("adadecay_regime", 0.)]
    rows = lambda shift: [dict(key="%s %g %d" % (m, g, s), source="stream", arm=m, lam0=g, seed=s, usable=True, stored_acc=.7 + .01 * i + .001 * s + shift * (i == 0 and s == 0)) for i, (m, g) in enumerate(arms) for s in range(5)]
    archive = {("stream", r["key"]): r for r in rows(0.)}
    x = A.stream_scaling(rows(.005), rows(0.), archive)
    assert x["old_equal_to_archive_within_1e_9"] == 39 and close(x["largest_difference_points"], .5) and x["rule_A"]["safe"]["best_constant"] == ["fixed lam0=10"]
    assert close(x["rule_A"]["archive"]["minus_best_constant_points"], 1.) and close(x["rule_A"]["old"]["minus_adadecay_regime_points"], -2.) and close(x["mean_accuracy"]["fixed lam0=0"]["old"], .703)
    old = [dict(key="adult_n20__%s%d" % (s, i), source=s, arm="ctrl", lam0=0., lr=.003, seed=i % 5, usable=True, stored_acc=.7, stored_ece=.1, correct=7, n=10, ece=.1) for s, n in (("table", 195), ("breadth", 60), ("strong", 45)) for i in range(n)]
    archive = {(r["source"], r["key"]): dict(stored_acc=.7 if i else .69, stored_ece=.1, seed=r["seed"]) for i, r in enumerate(old)}
    x = A.adult_scaling(old, [dict(r, stored_acc=.75) for r in old], archive)
    assert close(x["table"]["old_minus_archive_points"], 1 / 195) and close(x["table"]["largest_run_difference_points"], 1.) and x["table"]["runs_equal"] == 194 and x["strong"]["runs_equal"] == 45
    assert close(x["breadth"]["safe_minus_old_points"], 5.) and close(x["table"]["arms"]["ctrl lr=0.003 lam0=0"]["safe"]["acc"], .75)


def main():
    rng = np.random.default_rng(7)
    for name, test in (("statistics", lambda: statistics(rng)), ("measures", lambda: measures(rng)), ("units", lambda: units(rng)), ("planted interaction, agreement, groups", lambda: planted(rng)), ("corrected scaling", scaling)):
        test()
        print("self-test passed: " + name, flush=True)
    return 0
