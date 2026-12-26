"""Unit tests of data.py, tuning.py and plan.py. No network is trained.   python test_design.py [empty work folder]

The work folder takes the small prepared data sets of the test of finite inputs (default: a new temporary folder)."""
import math
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import data as D
import plan as PL
import tuning as T

rng = np.random.default_rng(7)
TESTS = []
WORK = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="test_design_"))


def test(f):
    TESTS.append(f)
    return f


@test
def split_keeps_groups_and_shares():
    for _ in range(200):
        k, n = int(rng.integers(2, 8)), int(rng.integers(200, 1500))
        group = np.unique(rng.integers(0, int(n * rng.uniform(.2, 2)), n), return_inverse=True)[1]
        label = rng.integers(0, k, n)
        share = (Fraction(7, 10), Fraction(4, 5))[int(rng.integers(2))]
        a = D.grouped_split(group, label, k, share, np.random.default_rng(1))
        assert not set(group[a]) & set(group[~a])
        stratum, size = D.group_strata(group, label, k)
        for c in range(k):
            g = np.flatnonzero(stratum == c)
            if len(g):
                inside = sum(size[j] for j in g if a[np.flatnonzero(group == j)[0]])
                total = size[g].sum()
                assert total * share <= inside < total * share + size[g].max(), (inside, total)
        b = D.grouped_split(group, label, k, share, np.random.default_rng(1))
        assert (a == b).all()


@test
def identical_rows_form_groups():
    num = rng.integers(0, 3, (300, 2)).astype(float)
    num[0, 0] = -0.0
    cat = rng.integers(0, 2, (300, 1)).astype(np.int32)
    g = D.row_groups(num, cat)
    for a in range(300):
        for b in range(a):
            same = (num[a] == num[b]).all() and (cat[a] == cat[b]).all()
            assert same == (g[a] == g[b])


@test
def symmetric_noise_is_exact_and_uniform():
    for n in (1000, 1001, 1002, 1003, 1004, 700, 737):
        for k in (2, 3, 10):
            y = rng.integers(0, k, n)
            three = D.symmetric_noise(y, k, np.random.default_rng(n))
            for a, b, share in (("sym10", "sym20", .1), ("sym20", "sym40", .2), ("sym40", "sym40", .4)):
                rows = np.flatnonzero(three[a][0] != y)
                assert len(rows) == three[a][1]["corrupted"] == math.floor(share * n + .5 + 1e-9) and (three[b][0][rows] == three[a][0][rows]).all()
            z, note = three["sym20"]
            old = np.random.default_rng(n)                                   # 20 percent exactly as in the development runs before this change
            rows = old.choice(n, (2 * n + 5) // 10, replace=False)
            w = y.copy()
            w[rows] = (y[rows] + old.integers(1, k, len(rows))) % k
            assert (w == z).all()
            m = int((y != z).sum())
            assert m == note["corrupted"] and abs(Fraction(m) - Fraction(n, 5)) <= Fraction(1, 2) and z.min() >= 0 and z.max() < k
    y = np.zeros(200000, int)
    z = D.symmetric_noise(y, 5, np.random.default_rng(0))["sym20"][0]
    c = np.bincount(z, minlength=5)[1:]
    assert c.sum() == 40000 and abs(c / 10000 - 1).max() < .05


@test
def class_dependent_counts():
    got, one, swapped, bound, target = D.class_counts([200, 800], [0, 1])       # example of the evidence plan: 85.7 and 114.3
    assert got == [86, 114] and not swapped and abs(target[0] - 85.714) < .01 and abs(target[1] - 114.286) < .01
    active = 0
    for _ in range(20000):
        k = int(rng.integers(2, 12))
        count = rng.integers(1, 2000, k)
        order = list(map(int, rng.permutation(k)))
        got, one, swapped, bound, target = D.class_counts(count, order)
        n = int(count.sum())
        active += bound
        assert sum(got) == D.nearest_fifth(n)
        assert all(g <= .45 * c + 1e-9 for g, c in zip(got, count))
        assert bound or all(abs(g - t) < 1 for g, t in zip(got, target))
        h = sum(count[c] for c in one) / n
        assert h >= 1 / 6 - 1e-12 and abs(sum(target) - .2 * n) < 1e-6
        r1 = [target[c] / count[c] for c in range(k) if c in one]
        r2 = [target[c] / count[c] for c in range(k) if c not in one]
        assert abs(r1[0] - .6 / (1 + 2 * h)) < 1e-9 and abs(r1[0] / r2[0] - 3) < 1e-9
    print("    the 45%% limit changed the order in %d of 20,000 tables" % active)


@test
def class_dependent_labels():
    for k in (2, 3, 7, 10):
        y = rng.integers(0, k, 2000)
        z, note = D.class_noise(y, k, np.random.default_rng(k))
        m = np.array(note["transition"])
        assert (m.sum(1) == np.bincount(y, minlength=k)).all() and int((y != z).sum()) == note["corrupted"] == 400
        for c in range(k):
            wrong = [j for j in range(k) if j != c and m[c, j]]
            assert wrong == [note["order"][(note["order"].index(c) + 1) % k]]


@test
def encoder_learns_from_training_rows_only():
    num = rng.normal(size=(400, 4)) * [1, 100, 1e-3, 1]
    num[:300, 3] = 5.0                                                        # constant in training, not in the test part
    num[300, 0] = 1e6
    cat = rng.integers(0, 3, (400, 3)).astype(np.int32)
    cat[:300, 1] = 2
    cat[:300, 2] = rng.integers(0, 2, 300)                                    # category 2 is unseen in training
    e = D.fit_encoder(num[:300], cat[:300])
    a, la = D.encode(e, num[:300], cat[:300])
    b, lb = D.encode(e, num[300:], cat[300:])
    assert a.shape[1] == b.shape[1] == 3 + 3 + 2 and a.dtype == np.float32 and np.isfinite(b).all()
    assert abs(a[:, :3].mean(0)).max() < 1e-5 and abs(a[:, :3].std(0) - 1).max() < 1e-4
    assert b[0, 0] == 10 and lb == 1 and la == 0
    assert (b[cat[300:, 2] == 2][:, 6:] == 0).all() and set(np.unique(b[:, 3:])) == {0, 1}
    num[300:] = 0
    f = D.fit_encoder(num[:300], cat[:300])
    assert (f["mean"] == e["mean"]).all() and (f["sd"] == e["sd"]).all()


@test
def seeds_match_the_protocol():
    s = D.seed
    assert s("init", 36, 2, 9) == 510000 + 3600 + 20 + 9 and s("batch", 0, 0, 0) == 520000 and s("noise", 5, 2) == 530052 and s("noise", 5, 2, cls=True) == 530057
    assert s("outer", 7, 1) == 540071 and s("sample", 12) == 550012 and s("inner", 7, 1) == 560071
    used = set()
    for i in range(37):
        new = [s(a, i, b, r) for a in ("init", "batch") for b in range(3) for r in (0, 1, 2, 9)] + [s("sample", i)]
        new += [s(a, i, b) for a in ("outer", "inner", "noise") for b in range(3)] + [s("noise", i, b, cls=True) for b in range(3)]
        assert len(set(new)) == len(new) and not used & set(new)
        used |= set(new)
    assert min(used) >= 510000 and max(used) < 580000


@test
def candidate_lists():
    for r in T.RULES + ("CPR", "GCE"):
        c = T.candidates(r)
        assert len(c) == 27 and len({k for k, _ in c}) == 27, r
        if r in T.PUBLISHED:
            assert len([k for k, _ in c if T.on_path("rate", r, k)]) == 3, r
        own = [k for k, _ in c if T.on_path("strength", r, k)]
        if r != "GCE":
            some = [(k, s) for k, s in c if T.on_path("positive", r, k)]
            assert len(some) == 24 and all(s["rule"] == r for _, s in some), r
        for lr in T.RATES:                                                    # every candidate of the masked rule is possible: factor above zero
            assert r != "CWD" or max(k[0] for k, _ in c if k[2] == lr) * lr < 1, lr
        assert len(own) == 9 and sum(s.get("rule") == "none" for _, s in c) == 3, r
        if r in T.PUBLISHED:                                                  # zero and the published setting are always candidates
            assert any(k[0] == T.PUBLISHED[r] and k[1] in (0, 4) for k in own) and any(k[0] == 0 for k in own), r
    distinct = {str(sorted(s.items())) for r in T.RULES + ("CPR",) for _, s in T.candidates(r)}
    assert len(distinct) == 195                                               # 216 requested; zero strength and a constraint that never starts are shared
    assert T.spec("AdaDecay", .003, 0, alpha=1) == T.spec("none", .003) == T.spec("CWD", .003, 0)


@test
def selection_rules():
    rows = [((1, 0, .003), True, 50, "a"), ((.3, 0, .009), True, 50, "b"), ((.3, 0, .003), True, 50, "c"), ((0, 0, .001), True, 49, "d"), ((0, 0, .003), False, 99, "e")]
    best, ties = T.choose(rows)
    assert best[3] == "c" and ties == 3
    assert T.choose([((0, 0, 0), False, 5, "x")]) == (None, 0)
    c = T.candidates("CPR")
    assert T.choose([(k, True, 7, s) for k, s in c])[0][3] == T.spec("CPR", .001, warm=1)
    c = T.candidates("AdaDecay")
    assert T.choose([(k, k[0] > 0, 7, s) for k, s in c])[0][3] == T.spec("AdaDecay", .001, .1, alpha=1)


def responses():
    """strength -> total decay: proportional, saturating, with a jump, falling after a peak, with an unusable region"""
    yield "proportional", lambda s: 2.0 * s
    yield "power .5", lambda s: 3 * s ** .5
    yield "power 1.6", lambda s: .4 * s ** 1.6
    yield "saturating", lambda s: 30 * s / (s + 3)
    yield "wavy", lambda s: 2 * s * (1 + .3 * math.sin(5 * math.log(s)))
    yield "jump", lambda s: 2.0 * s if s < 4 else 5.0 * s
    yield "peak", lambda s: 40 * s / (1 + (s / 8) ** 2)
    yield "unusable above 12", lambda s: 2.0 * s if s < 12 else None


@test
def tuning_procedure():
    F = Fraction
    for name, f in responses():
        for target in (1, 5, 12, 22, 80, 1000):
            calls = []

            def run(s):
                calls.append(s)
                return f(s), len(calls)
            known = [[1.0, f(1.0), 0]]
            out = T.tune(run, known, target, 100.0)
            assert out["trials"] == len(calls) == len(known) - 1 <= 8 and len(set(calls)) == len(calls) and all(0 < s <= 100 for s in calls)
            grid = [(f(s), s) for s in np.geomspace(1e-3, 100, 4000)]
            best = min(abs(d / target - 1) for d, _ in grid if d is not None)
            ok = [p for p in known if p[1] is not None]
            near = min((abs(F(p[1]) - target), p[0]) for p in ok)
            assert out["strength"] == near[1] and out["hit"] == (near[0] * 10 <= target) and out["far"] == (near[0] * 4 > target)
            assert (out["state"] == "reached") == (near[0] * 20 <= target)
            if best < .01 and name not in ("jump",):
                assert out["hit"] and out["state"] == "reached", (name, target, out)
            if best > .10:
                assert not out["hit"]
            if name == "proportional" and target == 1000:
                assert out["state"] == "strength limit" and out["strength"] == 100
    runs = []
    known = [[1.0, 2.0, 0]]
    T.tune(lambda s: (runs.append(s), (2 * s, s))[1], known, 2.0 * 3, 100.0)
    assert len(runs) == 1 and abs(runs[0] - 3) < 1e-9                         # proportional: the first trial hits
    T.tune(lambda s: (runs.append(s), (2 * s, s))[1], known, 2.0 * 9, 100.0)
    assert len(runs) == 2 and abs(runs[-1] - 9) < 1e-9                        # the second level starts from what is known
    out = T.tune(None, [[1.0, 0.0, "p"]], 5.0, 100.0, stuck=True)
    assert out["state"] == "stays at zero" and out["trials"] == 0 and out["run"] == "p" and not out["hit"] and out["far"]
    out = T.tune(lambda s: (2.0 * s, "n"), [[1.0, 2.0, "p"]], 7.0, 100.0, first=3.5)
    assert out["trials"] == 1 and out["strength"] == 3.5 and out["state"] == "reached"
    out = T.tune(lambda s: (None, "x%g" % s), [[1.0, None, "p"]], 5.0, 100.0)
    assert out["state"] == "no usable run" and out["run"] is None and out["strength"] is None and out["trials"] == 8 and not out["hit"] and out["far"]


@test
def tuning_boundaries():
    """the limits belong to the region; equal distance goes to the smaller strength"""
    for dose, hit, far, state in ((95, True, False, "reached"), (105, True, False, "reached"), (94, True, False, "x"), (90, True, False, "x"), (110, True, False, "x"), (89, False, False, "x"), (111, False, False, "x"),
                                  (75, False, False, "x"), (125, False, False, "x"), (74, False, True, "x"), (126, False, True, "x")):
        out = T.record([[2.0, float(dose), "a"]], 100.0, [], "x")
        assert (out["hit"], out["far"]) == (hit, far), dose
        assert (T.within(float(dose), 100.0, T.NEAR)) == (state == "reached"), dose
    assert T.record([[3.0, 110.0, "a"], [2.0, 90.0, "b"], [1.0, None, "c"]], 100.0, [], "x")["run"] == "b"
    x, enclosed = T.propose([(1.0, 9.0), (2.0, 8.0), (4.0, 6.0)], 10.0, 100.0)                             # falling decay: outward from the largest strength
    assert not enclosed and math.isclose(x, 20.0)                             # slope at its lower limit, step at its upper limit
    known = [(s, 3.0 * s) for s in (1.0, 2.0)]
    assert all(T.propose(known, t, 100.0)[0] not in (1.0, 2.0) for t in (.5, 4.0, 4.5, 5.5, 60.0))


@test
def scaled_paths():
    for _ in range(300):
        p = np.maximum(0, np.cumsum(rng.uniform(-1, 1.2, 30)))
        p[7] += .5                                                            # at least one window with decay
        lr, steps = float(rng.choice([.001, .003])), int(rng.integers(5, 90))
        for dose in (T.target_dose(1, lr, steps), T.target_dose(3, lr, steps), 25.0):
            q = T.scale_path(p, dose, lr, steps)
            assert abs(T.path_dose(q, lr, steps) / dose - 1) < 1e-6 and max(q) * lr < 1
            i = np.argmax(p)
            assert np.allclose(np.array(q) * p[i], np.array(p) * q[i])
    assert T.scale_path([0.0] * 30, 1.0, .003, 10) is None and T.scale_path([1.0] * 30, 0, .003, 10) == [0.0] * 30
    d = T.target_dose(3, .003, 83)
    assert abs(T.constant_for(d, .003, 83) - 3) < 1e-12 and abs(T.path_dose([3.0] * 30, .003, 83) / d - 1) < 1e-12


@test
def ramp_fit():
    for h, tau in ((12.0, 7), (30.0, 29), (3.0, 1), (0.0, 1)):
        y = [h * min(w / tau, 1) for w in range(30)]
        q, info = T.ramp(y)
        assert np.allclose(q, y, atol=1e-9) and (info["tau"], round(info["height"], 9)) == (tau, h)
    y = np.maximum(0, np.cumsum(rng.uniform(-.5, 1, 30)))
    q, info = T.ramp(y)
    brute = min(((y - h * np.minimum(np.arange(30) / t, 1)) ** 2).sum() for t in range(1, 30) for h in np.linspace(0, 30, 3001))
    assert info["sse"] <= brute + 1e-9


@test
def twin_rule():
    rows = [((1, 0, .003), True, .995, 9.0, .10, "a"), ((3, 0, .003), True, .999, 7.0, .20, "b"), ((5, 0, .003), True, .90, 2.0, .5, "c"), ((9, 0, .003), False, 1.0, .1, .0, "d")]
    assert T.twin(rows)[5] == "b" and T.twin([r for r in rows if r[5] in "cd"])[5] == "c"
    low = [((1, 0, .003), True, .80, 9.0, .40, "a"), ((.3, 0, .003), True, .85, 12.0, .35, "b")]
    assert T.twin(low)[5] == "b" and T.twin([(*r[:1], False, *r[2:]) for r in rows]) is None
    assert T.rise(6.0, 3) == [0.0, 2.0, 4.0] + [6.0] * 27


class Formula:
    """stands for the training: total decay and validation counts are formulas of the settings; `broken(spec, part, seed)` makes runs unusable"""

    def __init__(self, steps=10, broken=lambda *a: False, silent=()):
        self.steps, self.broken, self.silent, self.records, self.calls = steps, broken, silent, {}, 0

    def __call__(self, spec, part, r, stop=None):
        key = str((sorted(spec.items()), part, r, stop))
        if key in self.records:
            return self.records[key]
        self.calls += 1
        rule, lr, s = spec["rule"], spec["lr"], spec.get("strength", 0.0)
        shape = np.minimum(np.arange(30) / (6.0 + r), 1.0)
        c = {"A": min(s, 30) * .9 * shape, "B": min(s, 30) * 1.7 * shape, "Bpeak": min(s, 30) * 1.7 * shape, "path": np.array(spec.get("path", 0.0)), "fixed": np.full(30, s), "none": np.zeros(30),
             "AdaDecay": np.full(30, .9 * s), "AWD": np.full(30, .06 * s), "SWD": np.full(30, 200 * s), "CWD": np.full(30, .4 * s), "CPR": np.full(30, 1 - spec.get("warm", 1.0))}[rule] * np.ones(30)
        if rule in self.silent:
            c = c * 0
        bad = self.broken(spec, part, r)
        dose = self.steps * math.fsum(-np.log1p(-lr * c)) if (lr * c < 1).all() else None
        n = 40 + int(sum(map(ord, key)) % 17)
        rec = dict(id=key, spec=spec, part=part, seed=r, finite=not bad, nonpositive=False, usable=not bad and dose is not None, dose=None if bad else dose, norm=5.0, trace=np.stack([c, c, c], 1))
        if not bad:
            rec.update(train_correct=90, train_n=100, train_loss=.2, val_n=60, val_correct=n, val_correct_true=n, val_correct_average=n, val_by_window=[n - abs(20 - w) for w in range(30)])
        self.records[key] = rec
        return rec


RAMPS = {"A": {"height": 1.5, "tau": 9}, "B": {"height": 4.0, "tau": 14}, "frozen_constants": {"A": .8, "B": 2.0, "AdaDecay": .8, "AWD": .001, "SWD": .1, "CWD": .4}}


def planned(condition="sym20", setting="main", **more):
    f = Formula(**more)
    return PL.Plan(f, f.steps, condition, setting, RAMPS).run(), f


@test
def plan_is_complete_without_failures():
    for condition, setting in (("clean", "main"), ("sym20", "main"), ("cls20", "main"), ("sym10", "main"), ("sym40", "main"), ("sym20", "lr001"), ("clean", "wide")):
        p, f = planned(condition, setting)
        assert set(p.roles) == PL.expected(condition, setting) and not p.substitutes and "shares" not in p.roles.values(), (condition, setting)
        assert all(v["hit"] for v in p.tuning.values()) and len(p.tuning) == 36
        assert all(x in p.seen for x in p.roles.values()) and len(p.seen) == f.calls
    units = [PL.parse(u) for u in ("d3_s0_clean", "d45035_s2_cls20", "adult_s0_sym20_wide")]
    assert units == [("d3", 0, "clean", "main"), ("d45035", 2, "cls20", "main"), ("adult", 0, "sym20", "wide")]
    for wrong in ("d3_s0", "d3_s0_noise", "d3_s0_clean_main", "d3_0_clean", "d3_s0_clean_donor", "d3_s0_clean_wide_x"):
        try:
            PL.parse(wrong)
        except ValueError:
            continue
        raise AssertionError(wrong)


@test
def every_failure_has_a_recorded_substitute():
    reason = lambda p, arm: {v for k, v in p.substitutes.items() if k.startswith(arm + "|")}
    everything = lambda p: set(p.roles) == PL.expected("sym20", "main")
    p, _ = planned(broken=lambda s, part, r: part == "inner" and s["rule"] == "SWD")
    assert everything(p) and p.roles["positive|SWD|0"] == "shares" and reason(p, "positive") == {PL.NO_CANDIDATE} and p.choice["joint|SWD"]["run"]           # zero decay is still a candidate
    p, _ = planned(broken=lambda s, part, r: part == "inner")
    assert everything(p) and all(p.roles[a + "|0"] == "shares" for a in ("joint|A", "rate|fixed", "twin|fixed", "early|none", "average|fixed", "joint|GCE", "positive|CPR"))
    p, _ = planned(broken=lambda s, part, r: part == "outer" and s["rule"] == "AWD")
    assert everything(p) and p.roles["target1|AWD|2"] == "shares" and p.substitutes["transfer3|AWD|1"] == PL.NO_SOURCE and reason(p, "constant") == {PL.ONLINE} and p.roles["constant|AWD|1"] == p.roles["published|AWD|1"]
    assert all(p.tuning["target%d|AWD|%d" % (n, r)]["state"] == "no usable run" for n in T.LEVELS for r in PL.SEEDS)
    p, _ = planned(broken=lambda s, part, r: s["rule"] == "path")
    assert everything(p) and p.roles["exact1|A|0"] == p.roles["target1|A|0"] and reason(p, "exact1") == reason(p, "exact3") == {PL.REPLAY} and "other|A|0" not in p.substitutes
    p, _ = planned(broken=lambda s, part, r: s["rule"] == "A" and r == 1 and s["strength"] == 1 and part == "outer")                # one online run is not usable
    assert everything(p) and p.substitutes["ramp|A|1"] == PL.ONLINE and p.roles["other|A|1"] == p.roles["published|A|1"] and p.notes["other|A|0"] == 2 and "ramp|A|0" not in p.substitutes
    assert p.roles["schedule|A|1"] not in (p.roles["published|A|1"], "shares") and "schedule|A|1" not in p.substitutes
    p, _ = planned(broken=lambda s, part, r: s["rule"] == "A" and r != 1 and s["strength"] == 1 and part == "outer")
    assert everything(p) and p.substitutes["ramp|A|1"] == PL.DONOR and p.roles["reversed|A|1"] == p.roles["published|A|1"]
    p, _ = planned(silent=("A",))                                             # a controller that never leaves zero
    assert everything(p) and {p.tuning["target%d|A|%d" % (n, r)]["state"] for n in T.LEVELS for r in PL.SEEDS} == {"stays at zero"} and reason(p, "exact1") == {PL.ZERO}
    assert all(v["trials"] == 0 for k, v in p.tuning.items() if "|A|" in k)
    # v5 (decision 8): a donor whose path is zero is excluded first, also for a zero target, so the online run stands in with the reason
    assert p.roles["other|A|0"] == p.roles["published|A|0"] and p.substitutes["other|A|0"] == p.substitutes["reversed|A|0"] == PL.ZERO, (p.roles["other|A|0"], p.substitutes.get("other|A|0"))


@test
def zero_donor_and_match_bound():
    """v5 (decision 8): the zero path is excluded before the zero target is answered; a realised match must lie strictly within a relative
    1e-6 of a positive target, and a zero target is met exactly"""
    assert T.scale_path([0.0] * 30, 0.0, .003, 10) is None and T.scale_path([0.0] * 30, 5.0, .003, 10) is None
    assert T.scale_path([0.0] * 29 + [1.0], 0.0, .003, 10) == [0.0] * 30
    p = PL.Plan(None, 10, "sym20", "main", RAMPS)
    p.same_decay(dict(usable=True, dose=1000000.999999), 1e6)                 # relative error just below 1e-6
    p.same_decay(dict(usable=True, dose=0.0), 0.0)
    p.same_decay(dict(usable=False, dose=None), 1e6)                          # a run that is not usable is not a match
    for bad, goal in ((1000001.0, 1e6), (999999.0, 1e6), (1e-300, 0.0)):    # exactly 1e-6 is outside
        try:
            p.same_decay(dict(usable=True, dose=bad), goal)
        except ArithmeticError:
            continue
        raise AssertionError("accepted %r for %r" % (bad, goal))


@test
def finite_inputs():
    """v5 (decision 14): every numeric input is checked with np.isfinite before the sample is drawn; a missing and an infinite value get
    separate reasons; a missing nominal value of a development set (Adult) stays allowed"""
    n, k = 300, 2
    y = np.arange(n) % k
    entry = dict(index=95, key="f95", name="f95", openml_id=None, role="new", rows=n, features=3, classes=k, related_rows=False, drop=[])
    raw = lambda num, cat: dict(num=num, cat=cat, y=y.astype(np.int64), classes=["0", "1"], columns=[], nominal=[], names=["a", "b", "c"], md5=None)
    num, cat = rng.normal(size=(n, 2)), (y[:, None] % 2).astype(np.int32)
    assert D.prepare(entry, raw(num, cat), WORK / "good", 1)["problems"] == []
    inf = num.copy()
    inf[5, 0], inf[7, 1] = np.inf, -np.inf
    p = D.prepare(entry, raw(inf, cat), WORK / "infinite", 1)["problems"]
    assert "2 infinite values" in p and not any("missing" in x for x in p), p
    both = num.copy()
    both[3, 0], both[4, 1] = np.nan, np.inf
    p = D.prepare(entry, raw(both, cat), WORK / "both", 1)["problems"]
    assert "1 missing values" in p and "1 infinite values" in p, p
    nominal = cat.copy()
    nominal[0, 0] = -1
    assert D.prepare(dict(entry, role="development"), raw(num, nominal), WORK / "adult", 1)["problems"] == []
    assert D.prepare(entry, raw(num, nominal), WORK / "new_nominal", 1)["problems"] == ["1 missing values"]


@test
def transfer_and_selection_by_averaged_weights():
    p, _ = planned()
    for n in T.LEVELS:
        for rule in T.TUNED:
            assert all(p.seen[p.roles["transfer%d|%s|%d" % (n, rule, r)]]["spec"]["strength"] == p.tuning["target%d|%s|0" % (n, rule)]["strength"] for r in (1, 2))
    f = Formula()
    inner = {}
    for _, s in T.candidates("fixed"):
        rec = f(s, "inner", 9)
        rec["val_correct_average"] = 30 + (s.get("strength") == 5 and s["lr"] == .009) * 20
        inner[str(s)] = rec
    p = PL.Plan(f, f.steps, "sym20", "main", RAMPS).run()
    assert p.choice["average|fixed"]["key"] == [5, 0, .009] and p.choice["average|fixed"]["spec"] != p.choice["joint|fixed"]["spec"]
    assert p.seen[p.roles["average|fixed|2"]]["spec"] == T.spec("fixed", .009, 5) and p.roles["average|fixed|2"] in p.averaged_runs()


@test
def frozen_list_comparison():
    """version 7: the loaded file of a new data set is compared with its entry of the frozen list (rows, features, classes,
    column names, version, default target, MD5); every difference is named, the same file gives none. An invented entry and file."""
    import hashlib
    names = ["a", "b", "c"]
    entry = dict(rows=4, features=3, classes=2, columns_sha256=hashlib.sha256("\n".join(names).encode()).hexdigest(), version=2, default_target="class", md5="0" * 32)
    raw = dict(y=np.array([0, 1, 0, 1]), names=list(names), classes=["x", "y"], version=2, target="class", md5="0" * 32)
    assert D.same_as_listed(entry, raw) == []
    changed = [dict(raw, y=np.array([0, 1, 0])), dict(raw, names=["a", "b", "d"]), dict(raw, version=3), dict(raw, target="other"), dict(raw, md5="1" * 32), dict(raw, classes=["x", "y", "z"])]
    said = [D.same_as_listed(entry, r) for r in changed]
    assert all(len(s) == 1 for s in said), said
    assert [s[0].split(" ")[0] for s in said] == ["rows,", "other", "version", "default_target", "md5", "rows,"], said
    development = {k: v for k, v in entry.items() if k not in ("columns_sha256", "version", "default_target", "md5")}     # the nine development entries lack the four fields
    assert D.same_as_listed(development, dict(raw, names=["q"] * 3, version=9, target="t", md5="m")) == []


if __name__ == "__main__":
    bad = 0
    for f in TESTS:
        try:
            f()
            print("PASS", f.__name__, flush=True)
        except Exception as e:
            bad += 1
            print("FAIL", f.__name__, type(e).__name__, e, flush=True)
    print("%d tests, %d failed" % (len(TESTS), bad))
    sys.exit(bool(bad))
