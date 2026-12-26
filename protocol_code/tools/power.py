"""How often would the main tests pass on 28 data sets, if the new sets behaved like the nine development sets?

  python power.py <folder with judge.py> <data_set_values.csv of the development run> <output json> [repetitions] [variant] [case]

Version 6: variant v6 (default): the values are rounded once to a multiple of 1e-6 points
(the first rounding) and the fast counts use a common scale of 2,000,000, so that the half of a value (the parts of P3) stays exact; a
value that is not a multiple of 1/2,000,000 stops the program. variant v5: the earlier scale of 1,000,000 with truncation (the second
rounding), kept only to measure its effect. variant exact: without the additional rounding to micro-points of the values that are derived
from the CSV; judge.py computes every p value with its own exact functions (slow). Version 8: "exact" does not mean "without
any rounding": it starts from the decimal values of data_set_values.csv (written with 12 significant digits) and turns the binary double
of every interaction into a fraction (Fraction(float(y))), so only the rounding to multiples of 1e-6 points is avoided. The same 2,000
samples are drawn in every variant (the random checks use their own stream), and every sample's results are stored, so that the effects of
the two roundings can be counted apart. case: compute only this case (for parallel jobs).
Version 8, for an independent reproduction: the sampling generator (numpy default_rng(SEED)) first serves the 200 checks of
the fast counts below (for each check one integer for the length, 5 to 12, then that many integers from -3,000,000 to 3,999,999); only
then are the 2,000 samples of each case drawn from it, in the order of the cases, 28 row numbers per sample. The checks of variant v6 use
default_rng(SEED + 1) and draw nothing from the sampling generator.

The interaction values of the nine development sets are computed from the table of data-set means. Then 28 sets are drawn from the nine with
replacement, always all six values of a set together (published, joint, both levels, GCE, constants with the decay of each run), and the
frozen function judge.judge is applied. Four cases:
  observed          the values as they are
  half reduction    the interaction at the published settings stays, every reduction (published minus path) is half as large
  half, quarter     all values are half, or a quarter, as large
The second family is counted in two orders: Holm over P3, LEVELS, LOSS and EQUIV, as judge.py does; and EQUIV first at .05, the other three
only after it passed, with Holm over three (the alternative order of protocol Section 6).
The nine sets were used to design the tests, so the first case is optimistic. For speed, judge.flip_p and judge.flip_one are replaced by
equal counts with numpy (checked here on 200 random samples each) and the bootstrap intervals are not computed.
"""
import json
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, sys.argv[1])
import judge as J

N, SEED = 28, 590000
PATHS = ("published", "joint", "target1", "target3", "gce", "constant")


def sums(part):
    s = np.zeros(1, dtype=np.int64)
    for x in part:
        s = np.concatenate([s + x, s - x])
    return s


def at_least(d, total):
    """number of sign patterns of the integers d whose sum is at least total"""
    a, b = sums(d[:len(d) // 2]), np.sort(sums(d[len(d) // 2:]))
    return int((len(b) - np.searchsorted(b, total - a, side="left")).sum())


VARIANT = sys.argv[5] if len(sys.argv) > 5 else "v6"
assert VARIANT in ("v6", "v5", "exact"), "variant must be v6, v5 or exact"
SCALE = 1000000 if VARIANT == "v5" else 2000000


def scaled(values):
    """integers with a common denominator: exact for v6 (a value that is not a multiple of 1/2,000,000 stops), truncated for v5"""
    if VARIANT == "v5":
        return np.array([int(Fr(x) * SCALE) for x in values], dtype=np.int64)
    exact = [Fr(x) * SCALE for x in values]
    if any(x.denominator != 1 for x in exact):
        raise ValueError("a value is not a multiple of 1/%d" % SCALE)
    return np.array([int(x) for x in exact], dtype=np.int64)


def fast(values):
    """judge.flip_p for numbers with six decimals"""
    d = scaled(values)
    total = abs(int(d.sum()))
    return Fr(1) if total == 0 else Fr(2 * at_least(d, total), 2 ** len(d))


def fast_one(values, upper):
    """judge.flip_one for numbers with six decimals"""
    d = scaled(values)
    s = int(d.sum())
    return Fr(at_least(d, s if upper else -s), 2 ** len(d))


def interactions(file):
    t = pd.read_csv(file)
    t = t[(t.setting == "main") & t.condition.isin(["clean", "sym20"]) & t.arm.isin(PATHS)]
    w = t.pivot_table(index=["arm", "condition", "data_set"], columns="rule", values="acc")
    lead = w[["A", "B"]].mean(axis=1) - w[["AdaDecay", "AWD", "SWD", "CWD"]].mean(axis=1)
    g = lead.unstack("condition")
    return (g["sym20"] - g["clean"]).unstack("arm")[list(PATHS)]


g = interactions(sys.argv[2])
assert g.shape == (9, 6) and g.notna().all().all()
rng = np.random.default_rng(SEED)
for _ in range(200):                                                          # this loop draws from the sampling stream, as in version 5
    # version 8: these 200 preliminary draws come before every sample; a reproduction must make them too (see the docstring)
    v = [Fr(int(x), 1000000) for x in rng.integers(-3000000, 4000000, int(rng.integers(5, 13)))]
    assert fast(v) == J.flip_p(v) and fast_one(v, True) == J.flip_one(v, True) and fast_one(v, False) == J.flip_one(v, False)
if VARIANT == "v6":                                                           # half micro-points, from a stream of their own (the samples stay the same)
    check = np.random.default_rng(SEED + 1)
    for _ in range(200):
        v = [Fr(int(x), 2000000) for x in check.integers(-6000000, 8000000, int(check.integers(5, 13)))]
        assert fast(v) == J.flip_p(v) and fast_one(v, True) == J.flip_one(v, True) and fast_one(v, False) == J.flip_one(v, False)
    v = [Fr(int(x), 2000000) for x in (9041667, -2583333, 1, 3, -5)]           # the case of an odd number of half micro-points
    assert fast(v) == J.flip_p(v)
if VARIANT != "exact":
    J.flip_p, J.flip_one = fast, fast_one
J.interval = lambda values: [0., 0.]
pub = g["published"].to_numpy()[:, None]
cases = {"observed": g.to_numpy(), "half reduction": np.hstack([pub, pub - (pub - g.to_numpy()[:, 1:]) / 2]), "half everything": g.to_numpy() / 2, "quarter of everything": g.to_numpy() / 4}
times = int(sys.argv[4]) if len(sys.argv) > 4 else 2000
only = sys.argv[6] if len(sys.argv) > 6 else None
out = dict(sets=N, repetitions=times, seed=SEED, variant=VARIANT, development_means={k: round(float(v), 4) for k, v in g.mean().items()}, share={}, samples={})
for name, x in cases.items():
    count = dict.fromkeys(("start", "P1", "P2", "both", "P3", "LOSS", "LEVELS", "EQUIV", "EQUIV first", "P3 after EQUIV", "LOSS after EQUIV", "LEVELS after EQUIV"), 0)
    flags = {k: [] for k in count}
    for _ in range(times):
        rows = x[rng.integers(0, len(x), N)]                                 # drawn in every case, so that the samples of a case do not depend on --case
        if only is not None and name != only:
            continue
        if VARIANT == "exact":
            vals = [[Fr(float(y)) for y in rows[:, i]] for i in range(len(PATHS))]
        else:
            vals = [[Fr(round(float(y) * 1000000), 1000000) for y in rows[:, i]] for i in range(len(PATHS))]
        before = dict(count)
        r = J.judge(*vals)
        v, t = r["verdicts"], r["tests"]
        if r["second_family_open"] and t["EQUIV"]["tost_p"] < .05:      # the other order: EQUIV first at .05, then Holm over the other three
            h = J.holm([Fr(t["P3"]["p"]), Fr(t["LEVELS"]["p"]), Fr(t["LOSS"]["p"])])
            count["EQUIV first"] += 1
            count["P3 after EQUIV"] += h[0] < J.ALPHA
            count["LEVELS after EQUIV"] += J.verdict([J.minus(vals[2], vals[3])], h[1], J.LIMIT) in ("smaller", "larger")
            count["LOSS after EQUIV"] += J.verdict([J.minus(vals[0], vals[4])], h[2], J.LIMIT) == "smaller"
        count["start"] += v["start"] == "established"
        count["P1"] += v["P1"] == "smaller"
        count["P2"] += v["P2"] == "smaller"
        count["both"] += v["start"] == "established" and v["P1"] == v["P2"] == "smaller"
        count["P3"] += v["P3"] == "shown"
        count["LOSS"] += v["LOSS"] == "smaller"
        count["LEVELS"] += v["LEVELS"] == "differ"
        count["EQUIV"] += v["EQUIV"] == "within the margin"
        for k in count:                                                      # the result of every sample, to count the effect of a rounding apart
            flags[k].append(str(count[k] - before[k]))
    if only is not None and name != only:
        continue
    out["share"][name] = {k: round(n / times, 3) for k, n in count.items()}
    out.setdefault("count", {})[name] = dict(count)                          # version 7: the tables round once, from these counts
    out["samples"][name] = {k: "".join(f) for k, f in flags.items()}
    print("%-22s %s" % (name, out["share"][name]), flush=True)
Path(sys.argv[3]).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
