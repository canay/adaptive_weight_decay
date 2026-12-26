"""Tests of analyze.py on artificial cells.   python test_analyze.py <empty work folder>

21 artificial "new" data sets with three splits go through the real cell program. Only the training is replaced by a formula, so the
files have the real format and pass verify.check_cell. The whole report is then compared with a separate calculation that reads the
stored logits with its own code (pandas, SciPy, floating point)."""
import hashlib
import itertools
import json
import math
import os
import shutil
import sys
import time
from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import analyze as A
import cell as C
import core
import data as D
import judge as J
import plan as PL
import tuning as T
import verify as V

SETS = 21
RAMPS = {"A": {"height": 1.5, "tau": 9}, "B": {"height": 4.0, "tau": 14}, "frozen_constants": {"A": .8, "B": 2.0, "AdaDecay": .8, "AWD": .001, "SWD": .1, "CWD": .4}}
BASE, SIX = ["AdaDecay", "AWD", "SWD", "CWD"], ["A", "B", "AdaDecay", "AWD", "SWD", "CWD"]
CPU, GPU = "c" * 64, "9" * 64                                                 # version 5: the pinned containers of this small run
os.environ["F06_IMAGE"] = CPU                                                 # every cell and the start record name it
bad = 0


def check(ok, text):
    global bad
    bad += not ok
    print(("PASS " if ok else "FAIL ") + text, flush=True)


# ------------------------------------------------------------------------------------------ artificial results
class Fake(C.Cell):
    """the last columns of the input tell the true class; `theta` holds the share of correct rows, a number for the draw, and the scale"""

    def train(self, name):
        spec, r, noisy = name["spec"], name["seed"], self.condition != "clean"
        h = int(hashlib.sha256(V.canonical([self.unit, name])).hexdigest()[:12], 16)
        draw = np.random.default_rng(h)
        rule, lr, s, w = spec["rule"], spec["lr"], spec.get("strength", 0.0), np.arange(30)
        rise = np.minimum(w / (6.0 + r), 1.0) * (1.25 if noisy else 1)
        c = {"A": min(s, 30) * .9 * rise, "B": min(s, 30) * 1.7 * rise, "Bpeak": min(s, 30) * 1.6 * rise, "path": np.array(spec.get("path", 0.0)), "fixed": s, "none": 0, "AdaDecay": .9 * s, "AWD": .06 * s,
             "SWD": 200 * s, "CWD": .4 * s, "CPR": 1 - spec.get("warm", 1.0)}[rule] * np.ones(30)
        if rule in SIX:
            c = c * draw.uniform(.85, 1.15)                                  # so that some first trials miss the target
        internal = c
        if rule in core.CONTROLLERS:                                         # as in core.py: the coefficient of a controller is its strength times its internal value
            internal = c / s if s > 0 else rise
            if rule == "Bpeak":
                internal = np.where(w >= 21 + r, .8 * internal, internal)    # an update after the condition lowers the coefficient
            c = s * internal
        usable = bool((lr * c < 1).all())
        tr = np.full((30, 7), np.nan)
        tr[:, 0], tr[:, 1], tr[:, 3], tr[:, 4], tr[:, 5], tr[:, 6] = internal, c, .5, 5.0, 1.0, 0.0       # every value of the windows that ran is finite, as in core.py
        tr[:, 2] = self.steps * -np.log1p(-lr * np.minimum(c, .999 / lr))
        if rule == "Bpeak":
            tr[20 + r:24 + r, 6] = 1
        stop = name.get("stop", 30)
        tr[stop:] = np.nan
        dose = float(np.nansum(tr[:, 2]))
        eq = T.constant_for(dose, lr, self.steps) if stop == 30 else .5
        loss = spec.get("loss", "ce") == "gce"
        best = (1.5 if loss else 4.0) if noisy else .4
        noisy = {"sym10": .5, "sym40": 2}.get(self.condition, noisy)
        p = .62 + .012 * (self.i % 10) - (.05 if loss else .11) * noisy - (.002 if loss else .004) * (math.log(eq + .01) - math.log(best)) ** 2 + draw.normal(0, .012)
        if self.i == 13 and noisy and rule == "AWD" and eq > 2:
            p = -1.0                                                          # predicts one class only
        finite = not (self.i == 12 and noisy and rule == "SWD" and s == .0005 and r == 1 and name["part"] == "outer")
        theta = torch.tensor([p, draw.random(), draw.uniform(.5, 4)], dtype=torch.float32) * (1.0 if finite else math.nan)
        average = None if stop < 30 or not finite else theta + torch.tensor([.02 if noisy else .005, 0, 0])
        shift = lambda j: .01 - .0005 * abs(j - 20) if j < 29 else 0.0           # after the last window the network is the final one, as in core.py
        seen = [int(self.right_on_validation(lambda X: self.logits(theta + torch.tensor([shift(j), 0, 0]), X))) for j in range(30)] if name["part"] == "inner" and spec == T.spec("none", lr) else []
        return dict(theta=theta, average=average, dose=dose if finite else math.nan, finite=finite, nonpositive=not usable, factor_min=float(1 - lr * c.max()), norm0=3.0, seen=seen, trace=tr, tensor_dose=np.full(6, dose), steps_done=stop * self.steps)

    def logits(self, theta, X):
        p, number, scale = (float(x) for x in theta)
        true, k = X[:, 2:].argmax(1), self.k
        u = torch.frac(X[:, 0].double().abs() * 1000 + number * 977)
        guess = torch.where(u < p, true, (true + 1 + (torch.frac(u * 7919) * (k - 1)).long()) % k)
        if p < 0:
            guess = torch.zeros_like(guess)
        return (torch.nn.functional.one_hot(guess, k) * scale * (1 + u[:, None])).float()


def make(job):
    data, unit, out, start = job
    C.Cell = Fake
    C.run_cell(data, unit, out, RAMPS, None, start)
    return unit


def lock_record(work):
    """a lock record of this small run; it lists the pinned containers"""
    protocol = work / "F06_MC010_PROTOCOL.md"
    protocol.write_text("# test protocol\n", encoding="utf-8", newline="\n")
    (work / "container.sha256").write_text("%s  f06_cpu.sif\n%s  f06_gpu.sif\n" % (CPU, GPU), encoding="ascii", newline="\n")
    listed = sorted(V.SRC.glob("*.py")) + [work / "datasets.json", work / "ramps.json", work / "container.sha256", protocol]
    D.write_json(work / "LOCK.json", dict(change_id="F06-MC-010", protocol_sha256=D.sha(protocol), files={str(p.resolve()): D.sha(p) for p in listed}))


def identity(work):
    """start.json as run.py writes it (fixed time stamp)"""
    env = V.environment()
    D.write_json(work / "run/start.json", dict(role="new", code=dict(V.code_hashes(), **{"run.py": D.sha(V.SRC / "run.py")}), config=D.sha(work / "datasets.json"), ramps=D.sha(work / "ramps.json"),
                                               lock=D.sha(work / "LOCK.json"), lock_published=D.sha(work / "LOCK.json"), data=D.sha(work / "data/MANIFEST.json"), environment={n: env[n] for n in V.IDENTITY},
                                               image_digest_file=D.sha(work / "container.sha256"), exclusions={"d99": ["a test reason"]}, first_started_at="2026-12-17T12:00:00Z"))
    return D.sha(work / "run/start.json")


def build(work):
    rng, entries = np.random.default_rng(8), []
    for i in range(SETS):
        k, n, key = int(rng.integers(2, 6)), int(rng.integers(600, 900)), "d%d" % (44122 + i)           # d44123 is one of the two census sets
        y = np.r_[np.arange(k).repeat(40), rng.choice(k, n - 40 * k, p=rng.dirichlet(np.full(k, 4.0)))]
        entry = dict(index=9 + i, key=key, name=key, openml_id=44122 + i, role="new", rows=n, features=3, classes=k, related_rows=i % 4 == 0, drop=[])
        raw = dict(num=rng.normal(size=(n, 2)), cat=y[:, None].astype(np.int32), y=y.astype(np.int64), classes=[str(c) for c in range(k)], columns=[], nominal=[], names=["a", "b", "c"], md5=None)
        assert not D.prepare(entry, raw, work / "data", 3)["problems"]
        entries.append(entry)
    gone = dict(entries[0], index=99, key="d99", openml_id=99)
    D.excluded(gone, work / "data", "a test reason")
    D.write_json(work / "datasets.json", entries + [gone])
    D.write_json(work / "ramps.json", RAMPS)
    lock_record(work)
    files = {p.relative_to(work / "data").as_posix(): D.sha(p) for p in sorted((work / "data").rglob("*")) if p.is_file()}
    D.write_json(work / "data/MANIFEST.json", dict(role="new", config_sha256=D.sha(work / "datasets.json"), files=files, lock_sha256=D.sha(work / "LOCK.json"), prepared_at="2026-12-17T11:00:00+03:00"))
    infos, faults = V.prepared(work / "data", work / "datasets.json", "new", lock_sha256=D.sha(work / "LOCK.json"))
    assert not faults, faults
    (work / "run").mkdir()
    start = identity(work)
    jobs = [(work / "data", u, work / "run/cells" / u, start) for u, _, _ in V.units(infos)]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(int(os.environ.get("TEST_WORKERS", 4))) as pool:
        done = list(pool.map(make, jobs, chunksize=4))
    print("    %d artificial cells, %.0f s" % (len(done), time.perf_counter() - t0), flush=True)
    return infos


# ------------------------------------------------------------------------------------------ the separate calculation
def scores(z, y, k):
    if z.ndim == 1:
        p1 = 1 / (1 + np.exp(-z.astype(float)))
        pred, conf = (z > 0).astype(int), np.maximum(p1, 1 - p1)
    else:
        e = np.exp(z.astype(float))
        pred, conf = z.argmax(1), e.max(1) / e.sum(1)
    ok = pred == y
    bins = np.digitize(conf, np.arange(1, 15) / 15, right=True)
    ece = sum(abs(ok[bins == b].mean() - conf[bins == b].mean()) * (bins == b).mean() for b in np.unique(bins))
    return dict(acc=100 * ok.mean(), bal=100 * np.mean([ok[y == c].mean() for c in range(k)]), ece=ece, top=np.bincount(pred).max() / len(y), major=np.bincount(y).max() / len(y)), pred


def read_all(work, infos):
    rows, notes, choices, agree = [], [], [], []
    for folder in sorted((work / "run/cells").iterdir()):
        key, s, c, *rest = folder.name.split("_")
        setting, k = rest[0] if rest else "main", len(infos[key]["classes"])
        sel = json.loads((folder / "selection.json").read_text(encoding="utf-8"))
        runs = {r["id"]: r for r in map(json.loads, (folder / "runs.jsonl").read_text(encoding="utf-8").splitlines())}
        dev = {r["id"]: r for r in map(json.loads, (folder / "development.jsonl").read_text(encoding="utf-8").splitlines())}
        with np.load(folder / "arrays.npz") as a:
            y = a["y"]
            last = {x: scores(z, y, k) for x, z in zip(a["ids"], a["logits"])}
            mean = {x: scores(z, y, k) for x, z in zip(a["average_ids"], a["average_logits"])}
        base = dict(key=key, s=int(s[1:]), c=c, setting=setting, steps=sel["steps"], index=infos[key]["index"])
        for role, x in sel["roles"].items():
            arm, rule, r = role.split("|")
            rec, spec = runs[x], runs[x]["spec"]
            lr = spec["lr"] if spec else math.nan
            eq = -math.expm1(-rec["dose"] / (sel["steps"] * 30)) / lr if spec and rec["usable"] else math.nan
            row = dict(base, arm=arm, rule=rule, r=int(r), id=x, dose=rec.get("dose"), eq=eq, replaced=rec["replaced"], usable=rec["usable"], sub=role in sel["substitutes"],
                       marked=rec["marked_predicted"] / rec["marked_n"] if rec["finite"] and rec.get("marked_n") else math.nan,
                       true_train=(rec["train_correct"] - rec["wrong_reproduced"] + rec["wrong_repaired"]) / rec["train_n"] if rec["finite"] else math.nan,
                       correct_train=(rec["train_correct"] - rec["wrong_reproduced"]) / (rec["train_n"] - rec["wrong_n"]) if rec["finite"] and rec["train_n"] > rec["wrong_n"] else math.nan)
            rows.append(dict(row, **last[x][0]))
            if (arm, rule) in PL.AVERAGED and setting == "main" and c in PL.FURTHER:
                rows.append(dict(row, arm=arm + "+", **(mean.get(x) or last[x])[0]))
        for role, t in sel["tuning"].items():
            arm, rule, r = role.split("|")
            notes.append(dict(base, arm=arm, rule=rule, r=int(r), ratio=t["ratio"], trials=t["trials"], state=t["state"]))
        for name, x in sel["choices"].items():
            choices.append(dict(base, name=name, run=x["run"], zero=bool(x["run"]) and (x.get("spec") or {}).get("rule") == "none", ties=x.get("ties", 0), high=x.get("strength_end") == "high", clean=x.get("clean_labels_choose")))
        for arm in ("published", "target3", "rate", "strength"):              # version 8: also the rate-only and the strength-only path
            got =[[last[sel["roles"]["%s|%s|%d" % (arm, u, r)]][1] for u in SIX] for r in range(3)] if arm + "|A|0" in sel["roles"] else []
            if got:
                agree.append(dict(base, arm=arm, agree=np.mean([(v[i] == v[j]).mean() for v in got for i, j in itertools.combinations(range(6), 2)])))
    return pd.DataFrame(rows), pd.DataFrame(notes), pd.DataFrame(choices), pd.DataFrame(agree)


def p_float(v):
    half = lambda x: np.array(list(itertools.product((1, -1), repeat=len(x)))) @ x
    n, a, b = len(v), half(v[:len(v) // 2]), np.sort(half(v[len(v) // 2:]))
    return 2 * (len(b) - np.searchsorted(b, abs(v.sum()) - a - 1e-9)).sum() / 2 ** n if abs(v.sum()) > 1e-9 else 1.0


def p_one(v, upper):
    """one-sided sign-flip p value by counting all patterns in floating point: of "mean > 0" if upper, of "mean < 0" otherwise"""
    half = lambda x: np.array(list(itertools.product((1, -1), repeat=len(x)))) @ x
    a, b = half(v[:len(v) // 2]), np.sort(half(v[len(v) // 2:]))
    t = v.sum() if upper else -v.sum()
    return (len(b) - np.searchsorted(b, t - a - 1e-9)).sum() / 2 ** len(v)


def close(x, v, p=True):
    return abs(x["mean"] - v.mean()) < 1e-9 and x["n"] == len(v) and (not p or abs(x["p"] - p_float(v)) < 1e-12)


def bare(x, v):
    """a descriptive entry (v5): the same mean and interval, and no p value of any kind"""
    return close(x, v, False) and len(x["interval"]) == 2 and not any(k in x for k in J.P_KEYS)


def main():
    work = Path(sys.argv[1])
    infos = V.prepared(work / "data", work / "datasets.json", "new")[0] if "--reuse" in sys.argv else build(work)          # --reuse: keep the cells of an earlier call
    d, notes, choices, agree = read_all(work, infos)
    t0 = time.perf_counter()
    sys.argv = ["analyze.py", "--run", str(work / "run"), "--data", str(work / "data"), "--config", str(work / "datasets.json"), "--ramps", str(work / "ramps.json"), "--role", "new", "--out", str(work / "out"),
                "--freeze", str(work / "LOCK.json"), "--lock-sha256", D.sha(work / "LOCK.json"), "--image-digest", str(work / "container.sha256")]
    A.main()
    print("    analysis: %.0f s" % (time.perf_counter() - t0), flush=True)
    out = json.loads((work / "out/results.json").read_text(encoding="utf-8"))
    keys = out["data_sets"]
    check(keys == ["d%d" % (44122 + i) for i in range(SETS)] and out["excluded"] == {"d99": ["a test reason"]} and not out["absent"], "21 data sets, one recorded exclusion")
    m = d.groupby(["setting", "key", "c", "arm", "rule"])[["acc", "bal", "ece"]].mean()

    def val(arm, rule, c, what="acc", setting="main"):
        if arm == "target":
            return (val("target1", rule, c, what, setting) + val("target3", rule, c, what, setting)) / 2
        return m[what].loc[[(setting, k, c, arm, rule) for k in keys]].to_numpy()

    def side(arm, rules, c, what="acc", setting="main"):
        return np.mean([val(arm, r, c, what, setting) for r in rules], 0)

    def gam(arm, base=None, what="acc", noisy="sym20", setting="main", ours="AB", theirs=BASE):
        f = lambda c: side(arm, ours, c, what, setting) - side(base or arm, theirs, c, what, setting)
        return f(noisy) - f("clean")

    N, K = "sym20", "clean"
    pub, joint, l1, l3, g, same, fr = gam("published"), gam("joint"), gam("target1"), gam("target3"), gam("gce"), gam("constant"), gam("frozen")
    main_d = d[d.setting == "main"]

    def lacking(keep=None, arm="constant", rules=SIX):
        """pairs of a program arm with its published run in the main conditions that are not real matches with both scores from their own
        networks: (number, all pairs, mask of the affected data sets in the order of the kept keys)"""
        kept = [k for k, ok in zip(keys, keep if keep is not None else [True] * len(keys)) if ok]
        m = main_d[main_d.c.isin([K, N]) & main_d.rule.isin(rules) & main_d.key.isin(kept)]
        j = m[m.arm == "published"].set_index(["key", "s", "c", "rule", "r"]).join(m[m.arm == arm].set_index(["key", "s", "c", "rule", "r"]), lsuffix="_p", rsuffix="_c", how="inner")
        out_ = j["sub_c"] | j["replaced_p"] | j["replaced_c"]
        hit = set(j.index.get_level_values("key")[out_.to_numpy()])
        return int(out_.sum()), len(j), np.array([k in hit for k in kept])

    # main result
    def same_judge(x, vectors, limit=.5, lack=None):
        """vectors: published, joint, level 1, level 3 and, in the main conditions, GCE, the constants with the decay of each run and the
        frozen constants. lack: the pairs of the constant arm without a real match (v5: then EQUIV is not tested and is 1 in Holm)"""
        pub, joint, l1, l3, *more = vectors
        k, n_pairs, hit = lack if lack is not None else (0, 0, np.zeros(len(pub), bool))
        t = x["tests"]
        ok = close(t["published"], pub) and close(t["P1"], pub - joint) and close(t["P2_level1"], pub - l1) and close(t["P2_level3"], pub - l3)
        p1, p2 = p_float(pub - joint), max(p_float(pub - l1), p_float(pub - l3)) if (pub - l1).mean() * (pub - l3).mean() > 0 else 1.0
        ok &= abs(t["P2"]["p"] - p2) < 1e-12 and abs(t["P1"]["holm_p"] - min(1, max(2 * min(p1, p2), p1))) < 1e-12 and abs(t["P2"]["holm_p"] - min(1, max(2 * min(p1, p2), p2))) < 1e-12
        start = pub.mean() >= limit and p_float(pub) < .05
        opens = start and (pub - joint).mean() >= limit and t["P1"]["holm_p"] < .05 and min((pub - l1).mean(), (pub - l3).mean()) >= limit and t["P2"]["holm_p"] < .05
        # second family: the estimates always, p values only if it is open; Holm over P3, LEVELS, LOSS and EQUIV
        second = {"LEVELS": (l1 - l3, p_float(l1 - l3)), "P3 level 1, upper": (pub / 2 - l1, None), "P3 level 3, lower": (pub / 2 + l3, None)}
        if more:
            second["LOSS"] = (pub - more[0], p_float(pub - more[0]))
        if len(more) > 1 and limit > 0:
            rest = pub - more[1]
            second["EQUIV"] = (rest, 1.0 if k else max(p_one(rest + limit, True), p_one(rest - limit, False)))
            ok &= bare(t["matched"], more[1]) and abs(t["EQUIV"]["interval_90_sign_flip"][0] - t["EQUIV"]["interval_90_sign_flip"][1]) >= 0    # version 7: S18 without a p value
            if k:
                ok &= close(t["EQUIV without the affected data sets"], rest[~hit], False) and "p" not in t["EQUIV without the affected data sets"] and t["EQUIV"]["pairs"]["without_a_match"] == k
        elif len(more) > 1:                                                   # calibration error: the matched constants are a description only
            ok &= close(t["published minus matched constants"], pub - more[1], False) and not any(q in t[n] for n in ("matched", "published minus matched constants") for q in J.P_KEYS)
        if len(more) > 2:
            ok &= close(t["frozen"], more[2], False) and "p" not in t["frozen"]
        for name, (v, _) in second.items():
            has_p = "p" in t[name] or "tost_p" in t[name] or "p_in_holm" in t[name]
            ok &= close(t[name], v, False) and (not has_p if name.startswith("P3 ") else has_p == opens)       # v6 (J4): the parts of P3 never carry a p value
        if opens:
            parts = [pub / 2 - l1, pub / 2 + l1, pub / 2 - l3, pub / 2 + l3]
            ps = dict(P3=max(map(p_float, parts)) if all(v.mean() > 0 for v in parts) else 1.0, **{n: second[n][1] for n in ("LEVELS", "LOSS", "EQUIV") if n in second})
            top, holm = 0, {}
            for j, n in enumerate(sorted(ps, key=ps.get)):
                top = max(top, min(1, ps[n] * (len(ps) - j)))
                holm[n] = top
            ok &= all(abs(t[n]["holm_p"] - holm[n]) < 1e-12 for n in ps)
            if "EQUIV" in second and k:
                ok &= "tost_p" not in t["EQUIV"] and t["EQUIV"]["p_in_holm"] == 1.0 and x["verdicts"]["EQUIV"] == "not tested: %d of %d pairs without a match" % (k, n_pairs)
            elif "EQUIV" in second:
                ok &= abs(t["EQUIV"]["tost_p"] - second["EQUIV"][1]) < 1e-12 and x["verdicts"]["EQUIV"] == ("within the margin" if holm["EQUIV"] < .05 else "not shown")
        else:
            ok &= all(x["verdicts"].get(n) in (None, "not tested") for n in ("P3", "LEVELS", "LOSS", "EQUIV"))
        return bool(ok and opens == x["second_family_open"] and ("EQUIV" in x["verdicts"]) == ("EQUIV" in second and limit > 0))
    M = out["main"]
    LACK = lacking()
    check(LACK[0] == 3 and LACK[1] == 21 * 3 * 2 * 6 * 3 and list(np.array(keys)[LACK[2]]) == ["d44125"], "v5: 3 of %d pairs of the constant arm are without a real match, all in d44125" % LACK[1])
    check(same_judge(M, (pub, joint, l1, l3, g, same, fr), lack=LACK), "main result: published %.2f, joint %.2f, levels %.2f and %.2f, GCE %.2f, matched constants %.2f, second family open: %s, EQUIV: %s"
          % (pub.mean(), joint.mean(), l1.mean(), l3.mean(), g.mean(), same.mean(), M["second_family_open"], M["verdicts"].get("EQUIV")))
    amount = next(c for c in M["clauses"] if c.startswith("Amount"))
    check(("3 of 2268 pairs without a match" in amount if M["second_family_open"] else "not tested, because" in amount) and "Frozen constants, one per rule, alone: %.2f points" % fr.mean() in amount
          and "pairs without a match: 3" in amount and J.SYMMETRY % ("0.50", "0.50") in amount and not any(w in c.lower() for c in M["clauses"] for w in ("explain", "account for", "accounts for")),
          "v5: the Amount clause names the pairs without a match, the frozen constants and the symmetry assumption")
    print("\n".join("      " + c for c in M["clauses"]))
    S, Q = out["secondary"], out["repetitions"]

    # secondary results
    x = S["S1 pairs of rules"]
    check(len(x) == 24 and all(close(x["%s: %s against %s" % (p, a, b)], gam(p, ours=a, theirs=[b])) for p in ("published", "joint", "target") for a in "AB" for b in BASE)
          and abs(np.mean([x["published: %s against %s" % (a, b)]["mean"] for a in "AB" for b in BASE]) - pub.mean()) < 1e-9, "S1: 24 pairs; the mean of the eight published pairs is the interaction")
    x = S["S2 which side moves"]
    check(len(x) == 18 and close(x["baselines: target minus published, noisy"], side("target", BASE, N) - side("published", BASE, N)) and close(x["interaction if only A and B are tuned (joint)"], gam("joint", "published"))
          and close(x["interaction if only the baselines are tuned (target)"], gam("published", "target")), "S2: 18 tests")
    x = S["S3 baselines at the target"]
    ps, top, holm = sorted((v["p"], v["holm_p"]) for v in x.values()), 0, True
    for j, (p, h) in enumerate(ps):
        top = max(top, min(1, p * (16 - j)))
        holm &= abs(h - top) < 1e-12
    check(len(x) == 16 and holm and close(x["SWD: target minus strength, noisy"], val("target", "SWD", N) - val("strength", "SWD", N)), "S3: 16 tests with Holm")
    x = S["S4 A and B against constants"]
    check(len(x) == 8 and close(x["A minus constant 3, clean"], val("published", "A", K) - val("target3", "fixed", K)), "S4: 8 tests")
    rg = lambda arm, c: np.ptp([val(arm, r, c) for r in ["fixed"] + SIX], 0)
    x = S["S5 spread of the seven rules"]
    check(len(x) == 4 and close(x["level 3 minus published, noisy"], rg("target3", N) - rg("published", N)), "S5: 4 tests")
    x, lead = S["S6 loss: parts of the contrast"], lambda p, c: side(p, "AB", c) - side(p, BASE, c)
    damage = val("none", "none", K) - val("none", "none", N)
    main_d = d[d.setting == "main"]
    marks = lambda arm, rule, c: main_d[(main_d.arm == arm) & (main_d.rule == rule) & (main_d.c == c)].groupby("key").marked.mean()
    dose = lambda arm, rule, c: main_d[(main_d.arm == arm) & (main_d.rule == rule) & (main_d.c == c)].set_index(["key", "s", "r"]).dose
    check(bare(x["cross-entropy minus GCE, noisy"], lead("published", N) - lead("gce", N)) and bare(x["noise loss without decay, cross-entropy"], damage) and bare(x["noise loss without decay, GCE"], val("gce", "none", K) - val("gce", "none", N))
          and bare(x["A and B minus baselines, GCE, clean"], lead("gce", K))
          and abs(x["interaction as a share of that loss, cross-entropy"]["ratio"] - pub.mean() / damage.mean()) < 1e-9
          and abs(x["wrong labels"]["B, GCE"]["excess"] - (marks("gce", "B", N) - marks("gce", "B", K)).mean()) < 1e-9 and abs(x["wrong labels"]["none, cross-entropy"]["reproduced"] - marks("none", "none", N).mean()) < 1e-9
          and abs(x["decay with GCE relative to cross-entropy, median of the runs"]["A, noisy"] - (dose("gce", "A", N) / dose("published", "A", N)).median()) < 1e-9, "S6: parts of the loss contrast, wrong labels, decay ratio")
    check(bare(x["calibration error, GCE minus cross-entropy: A, clean"], val("gce", "A", K, "ece") - val("published", "A", K, "ece")) and bare(x["calibration error, GCE minus cross-entropy: none, noisy"], val("gce", "none", N, "ece") - val("none", "none", N, "ece"))
          and len(x["calibration error"]) == 32 and abs(x["calibration error"]["none, cross-entropy, clean"] - val("none", "none", K, "ece").mean()) < 1e-9 and abs(x["calibration error"]["SWD, GCE, noisy"] - val("gce", "SWD", N, "ece").mean()) < 1e-9, "S6: calibration error with each loss")
    v = val("published", "B", N) - val("ramp", "B", N)
    ci, x = stats.t.interval(.9, SETS - 1, v.mean(), stats.sem(v)), S["S11a simple ramp"]
    four = [y for k, y in x.items() if isinstance(y, dict) and "equivalent" in y]
    ramp_lack = lacking(arm="ramp", rules=["A", "B"])
    check(np.allclose(x["B minus simple ramp, noisy"]["t_interval_90"], ci) and x["B minus simple ramp, noisy"]["equivalent"] == bool(-.5 < ci[0] and ci[1] < .5) and len(four) == 4
          and x["all_equivalent"] == all(y["equivalent"] for y in four), "S11a: four intervals, one claim")
    check(ramp_lack[0] == 0 and x["pairs"] == dict(pairs=ramp_lack[1], real_matches=ramp_lack[1], substitutes=0, replaced_scores=0, without_a_match=0) == dict(x["pairs"], pairs=21 * 3 * 2 * 2 * 3)
          and x["sentence"] == ("Mean accuracy stayed within 0.50 points of this ramp (A and B, clean and noisy training)." if x["all_equivalent"]
                                else "It was not shown that mean accuracy stays within 0.50 points of this ramp in all four comparisons (A and B, clean and noisy training).") and "distinguish" not in x["sentence"],
          "v5: S11a counts the pairs of the ramps (all %d real matches) and says only that mean accuracy stayed within 0.5 points: %s" % (ramp_lack[1], x["claim"]))
    # version 6: with a pair without a match the four rows lose every test and decision field; the reduced description is given,
    # or, if every data set is affected, the reason is
    rows = {"%s minus simple ramp, %s" % (a, w): [Fr(int(q), 100) for q in np.random.default_rng(7 + j).integers(-20, 21, 6)] for j, (a, w) in enumerate(itertools.product("AB", ("clean", "noisy")))}
    part = dict(pairs=72, real_matches=70, substitutes=2, replaced_scores=0, without_a_match=2, affected=[True, False, False, True, False, False])
    one, every = A.s11a(rows, part), A.s11a(rows, dict(part, affected=[True] * 6))
    four = [one[k] for k in rows]
    check(one["claim"] == "not tested" and one["sentence"] == "Not tested: 2 of 72 pairs without a match." and not one["all_equivalent"]
          and all("tost_t_p" not in y and "equivalent" not in y and "t_interval_90" in y for y in four)
          and all(one[k + ", without the affected data sets"]["n"] == 4 and not any(q in one[k + ", without the affected data sets"] for q in J.P_KEYS) for k in rows)
          and every["without the affected data sets"] == dict(data_sets=0, reason="every data set holds a pair without a match")
          and not any("without the affected" in k and k != "without the affected data sets" for k in every),
          "v6: S11a without real matches: the four rows are descriptions without test or decision fields, with the reduced description or its reason")
    md = "\n".join(A.lines(one))
    check("not tested (description)" in md and "within ±" not in md, "v6: the report prints the four S11a rows as descriptions, without 'within ±0.5: True'")
    x = S["S11b other programs"]
    check(len(x) == 16 and all(close(x["A minus %s, noisy" % n], val("published", "A", N) - val(p, "A", N)) for n, p in (("path of another seed", "other"), ("that path reversed", "reversed"), ("constant with the same total decay", "constant"), ("fixed ramp from other data sets", "schedule"))), "S11b: 16 tests")
    x, y, z = S["S12 robust references"], S["S13 peak-norm variant"], S["S14 constants"]
    check(len(x) == 8 and close(x["early stopping minus jointly searched constant, noisy"], val("early", "none", N) - val("joint", "fixed", N)) and close(x["GCE with constant 3, no search minus jointly searched constant, clean"], val("gce3", "fixed", K) - val("joint", "fixed", K))
          and len(y) == 4 and close(y["variant minus B, ece, noisy"], val("published", "Bpeak", N, "ece") - val("published", "B", N, "ece")) and len(z) == 8 and close(z["Twin constant minus constant 1, clean"], val("twin", "fixed", K) - val("target1", "fixed", K)), "S12, S13, S14")
    e = x["early stopping minus jointly searched constant, clean"]["calibration"]                  # v5: the calibration error of both arms in clean and in noisy training
    check(all(set(v["calibration"]) == {"clean", "noisy"} for v in x.values()) and all(abs(e[w]["this"] - val("early", "none", c, "ece").mean()) < 1e-9 and abs(e[w]["other"] - val("joint", "fixed", c, "ece").mean()) < 1e-9
                                                                                    and abs(e[w]["difference"] - (val("early", "none", c, "ece") - val("joint", "fixed", c, "ece")).mean()) < 1e-9 for w, c in (("clean", K), ("noisy", N))),
          "S12: every gain stands with the calibration error of both arms and their difference, in clean and in noisy training")
    x, y = S["S15 CPR"], S["S16 search without zero decay"]
    check(len(x) == 6 and close(x["B minus CPR, joint search, noisy minus clean"], val("joint", "B", N) - val("joint", "CPR", N) - val("joint", "B", K) + val("joint", "CPR", K)) and bare(y["published minus this (P1)"], pub - gam("positive"))
          and bare(y["the same, noisy"], side("positive", SIX, N) - side("joint", SIX, N)) and bare(y["interaction"], gam("positive")), "S15, S16 (S16 without p values)")
    x, met = S["S17 reference without validation"], []
    for name, v, bound in (("averaging helps: averaged minus last weights, noisy", val("gce+", "fixed", N) - val("gce", "fixed", N), 0), ("the loss helps: GCE minus cross-entropy, constant 1, both averaged, noisy", val("gce+", "fixed", N) - val("published+", "fixed", N), 0),
                           ("not worse than the searched and averaged constant, clean", val("gce+", "fixed", K) - val("average+", "fixed", K), -.5), ("not worse than the searched and averaged constant, noisy", val("gce+", "fixed", N) - val("average+", "fixed", N), -.5)):
        t1 = stats.ttest_1samp(v, bound, alternative="greater").pvalue
        met.append(t1 < .05)
        check(close(x[name], v, False) and "p" not in x[name] and abs(x[name]["one_sided_t_p"] - t1) < 1e-9 and x[name]["met"] == bool(met[-1]), "S17 %s: %.2f, one-sided t p %.3g, met %s" % (name, v.mean(), t1, met[-1]))
    check(x["all_four_conditions_met"] == all(met) and bare(x["averaged minus last weights: A, noisy"], val("published+", "A", N) - val("published", "A", N)) and len(x) == 4 + 1 + 6 + 10 + 7
          and all(not any(q in x[k] for q in J.P_KEYS) for k in x if k.startswith(("averaged minus last weights", "calibration error, reference minus"))),
          "S17: all four together; v6 (J4): the ten rows averaged minus last weights and the six calibration rows are descriptive, without p values")
    check(bare(x["calibration error, reference minus searched constant (last weights), clean"], val("gce+", "fixed", K, "ece") - val("joint", "fixed", K, "ece")) and abs(x["calibration error"]["searched and averaged constant, noisy"] - val("average+", "fixed", N, "ece").mean()) < 1e-9, "S17: calibration error")
    e, f = x["not worse than the searched and averaged constant, noisy"]["calibration"], x["reference minus B (last weights), clean"]["calibration"]
    check(all(abs(e[w]["difference"] - (val("gce+", "fixed", c, "ece") - val("average+", "fixed", c, "ece")).mean()) < 1e-9 and abs(f[w]["other"] - val("published", "B", c, "ece").mean()) < 1e-9 for w, c in (("clean", K), ("noisy", N)))
          and all(set(x[k]["calibration"]) == {"clean", "noisy"} for k in x if k.startswith(("reference minus", "averaging helps", "the loss helps", "not worse"))),
          "S17: every gain of the reference stands with both calibration errors, in clean and in noisy training")
    x, established = S["S18 constants with the decay of each rule"], M["verdicts"]["start"] == "established"
    share = x["share of the published interaction"]
    check(bare(x["interaction of these constants"], same) and close(x["published minus this"], pub - same, False) and "p" not in x["published minus this"]
          and (abs(share["ratio"] - same.mean() / pub.mean()) < 1e-9 if established else share["ratio"] is None and "established" in share["reason"]), "S18: constants with the decay of each rule leave %.2f" % same.mean())
    x = out["frozen_constants"]
    check(bare(x["interaction with the frozen constants"], fr) and bare(x["own decay minus frozen constants"], same - fr) and bare(x["published minus frozen constants"], pub - fr) and x["frozen constants"] == RAMPS["frozen_constants"],
          "frozen constants (without p values): interaction %.2f, published minus frozen %.2f" % (fr.mean(), (pub - fr).mean()))
    x, cons = S["S19 split with constants 1 and 3"], lambda c: (val("target1", "fixed", c) + val("target3", "fixed", c)) / 2
    parts = (side("published", "AB", N) - cons(N) - side("published", "AB", K) + cons(K), cons(N) - side("published", BASE, N) - cons(K) + side("published", BASE, K))
    check(bare(x["A and B against the two constants"], parts[0]) and bare(x["the two constants against the baselines"], parts[1]) and np.allclose(parts[0] + parts[1], pub), "S19: the two parts add up to the interaction (without p values)")
    n3 = notes[(notes.setting == "main") & (notes.arm == "target3")]
    err = {(c, a): 100 * (n3[(n3.c == c) & n3.rule.isin(rules)].groupby("key").ratio.mean() - 1).loc[keys].to_numpy() for c in (K, N) for a, rules in ((1, ["A", "B"]), (0, BASE))}
    check(close(S["S20 error of the target decay"]["level 3"], err[N, 1] - err[N, 0] - err[K, 1] + err[K, 0], False) and S["S20 error of the target decay"]["level 3"]["data_sets_left_out"] == [], "S20: signed deviation from the target")
    pair = main_d[(main_d.arm == "published") & (main_d.rule == "SWD") & main_d.c.isin([K, N])].pivot_table(index=["key", "s", "r"], columns="c", values="marked").dropna()
    w = S["S6 loss: parts of the contrast"]["wrong labels"]["SWD, cross-entropy"]
    check(len(pair) == 9 * SETS - 3 and abs(w["excess"] - (pair[N] - pair[K]).groupby("key").mean().mean()) < 1e-9 and abs(w["by_the_network_from_clean_labels"] - pair[K].groupby("key").mean().mean()) < 1e-9 and w["data_sets"] == SETS,
          "S6: learned wrong labels only from pairs in which both runs are finite")

    # repetitions
    vec = lambda what="acc", noisy=N, keep=slice(None): [gam(p, what=what, noisy=noisy)[keep] for p in ("published", "joint", "target1", "target3") + (("gce", "constant", "frozen") if noisy == N else ())]
    check(same_judge(Q["S7a balanced accuracy"], vec("bal"), lack=LACK) and same_judge(Q["S7b calibration error"], vec("ece"), 0), "S7: balanced accuracy and calibration error (v5: the calibration split of EQUIV is described, without a p value)")
    related = np.array([not infos[k]["related_rows"] for k in keys])
    check(same_judge(Q["S9a without data sets with related rows"], vec(keep=related), lack=lacking(related)) and Q["S9a without data sets with related rows"]["tests"]["P1"]["n"] == related.sum() == 15, "S9a: without the sets with related rows")
    census = np.array(keys) != "d44123"
    check(same_judge(Q["S9c without d44123"], vec(keep=census), lack=lacking(census)) and "S9c without d45028" not in Q, "S9c: without one census set")
    check(same_judge(Q["S10a class-dependent noise, 20%"], vec(noisy="cls20")) and same_judge(Q["S10b symmetric noise, 10%"], vec(noisy="sym10")) and same_judge(Q["S10c symmetric noise, 40%"], vec(noisy="sym40")), "S10: other noise")
    ps = {}
    for n, name in (("cls20", "S10a class-dependent noise, 20%"), ("sym10", "S10b symmetric noise, 10%"), ("sym40", "S10c symmetric noise, 40%")):
        w = [gam(p, noisy=n) for p in ("published", "target1", "target3")]
        ps[name] = max(p_float(w[0] - w[1]), p_float(w[0] - w[2])) if (w[0] - w[1]).mean() * (w[0] - w[2]).mean() > 0 else 1.0
    top, right = 0, True
    for j, (name, p) in enumerate(sorted(ps.items(), key=lambda x: x[1])):
        top = max(top, min(1, p * (3 - j)))
        right &= abs(Q[name]["P2_in_the_family_of_three"]["holm_p"] - top) < 1e-12
    check(right, "S10: Holm over the three further kinds of noise")
    x = out["noise_rates"]
    check(len(x) == 17 and bare(x["A and B minus baselines, target3, 40%"], lead("target3", "sym40")) and bare(x["A and B minus baselines, published, 0%"], lead("published", K)) and abs(x["accuracy"]["joint, SWD, 10%"] - val("joint", "SWD", "sym10").mean()) < 1e-9, "lead by noise rate (without p values)")
    x, loo = Q["S9b one data set left out at a time"]["P2 level 3"], [np.delete(pub - l3, j) for j in range(SETS)]
    check(abs(x["largest_mean"] - max(v.mean() for v in loo)) < 1e-9 and abs(x["largest_p"] - max(map(p_float, loo))) < 1e-12, "S9b: one data set left out")
    both = [(np.delete(pub - l1, j), np.delete(pub - l3, j)) for j in range(SETS)]
    p2 = [max(p_float(a), p_float(b)) if a.mean() * b.mean() > 0 else 1.0 for a, b in both]
    x = Q["S9b one data set left out at a time"]["P2 together (smaller of the two means)"]
    check(abs(x["largest_p"] - max(p2)) < 1e-12 and abs(x["smallest_mean"] - min(min(a.mean(), b.mean()) for a, b in both)) < 1e-9, "S9b: P2 of both levels together, largest p %.3g" % max(p2))
    ps = {}
    for n in ("lr001", "wide"):
        w = [gam(p, setting=n) for p in ("published", "target1", "target3")]
        ps[n] = max(p_float(w[0] - w[1]), p_float(w[0] - w[2])) if (w[0] - w[1]).mean() * (w[0] - w[2]).mean() > 0 else 1.0
        check(close(Q["S8 other learning rate and wider network"][n]["P2_level1"], w[0] - w[1]) and close(Q["S8 other learning rate and wider network"][n]["P2_level3"], w[0] - w[2]), "S8: setting " + n)
    check(all(abs(Q["S8 other learning rate and wider network"][n]["holm_p"] - min(1, max(2 * min(ps.values()), ps[n]))) < 1e-12 for n in ps), "S8: Holm over the two settings")
    one = lambda c: sorted(main_d[main_d.arm.isin(["joint", "target1", "target3"]) & main_d.rule.isin(SIX) & main_d.c.isin([K, c]) & (main_d.top == 1) & ~main_d.replaced & ~main_d["sub"]].key.unique())
    rest = ", without data sets with a one-class network (result-dependent sensitivity analysis)"
    x = Q["main tests" + rest]
    check(x["left_out"] == one(N) == ["d44126"] and same_judge(x, vec(keep=np.array(keys) != "d44126"), lack=lacking(np.array(keys) != "d44126")), "a data set with a constant predictor is found and left out")
    ok, found = True, {}
    for c, name in (("cls20", "S10a class-dependent noise, 20%"), ("sym10", "S10b symmetric noise, 10%"), ("sym40", "S10c symmetric noise, 40%")):
        x, found[c] = Q[name + rest], one(c)
        ok &= x["left_out"] == found[c] and (same_judge(x, vec(noisy=c, keep=~np.isin(keys, found[c]))) if found[c] else "tests" not in x)
    check(ok and any(found.values()), "the same for the three further kinds of noise: %s" % found)

    # exact match and descriptions
    ex = (side("exact1", "AB", N) - side("target1", BASE, N)) - (side("exact1", "AB", K) - side("target1", BASE, K))
    x = out["exact_match"]["level 1"]
    check(close(x["interaction"], ex) and close(x["exact minus tuned"], ex - l1) and close(x["P2"], pub - ex) and bare(out["other_paths"]["strength"], gam("strength")) and bare(out["other_paths"]["rate"], gam("rate")),
          "exact match; rate-only and strength-only paths without p values")
    h = n3[n3.c == N].copy()
    h["hit"] = (h.ratio - 1).abs() <= .1
    six, four = h.groupby(["key", "s", "r"]).hit.all().mean(), h[h.rule.isin(BASE)].groupby(["key", "s", "r"]).hit.all().mean()
    x = out["closeness"]["noisy, level 3"]
    check(abs(x["all_six_rules_hit"] - six) < 1e-12 and abs(x["all_four_baselines_hit"] - four) < 1e-12 and abs(x["rules"]["CWD"]["mean_trials"] - h[h.rule == "CWD"].trials.mean()) < 1e-12
          and abs(x["rules"]["CWD"]["largest_deviation"] - (h[h.rule == "CWD"].ratio - 1).abs().max()) < 1e-12, "hit rates: all six rules %.3f, four baselines %.3f" % (six, four))
    tr = main_d[(main_d.arm == "transfer3") & (main_d.rule == "B") & (main_d.c == N)]
    tuned = main_d[(main_d.arm == "target3") & (main_d.rule == "B") & (main_d.c == N) & (main_d.r > 0)]
    goal = {(k, s["split"]): -math.log1p(-.009) * s["steps"] * 30 for k, v in infos.items() for s in v["splits"]}
    off = np.array([abs(v / goal[k, s] - 1) for k, s, v in zip(tr.key, tr.s, tr.dose)])
    x = x["rules"]["B"]["transfer"]
    check(abs(x["hits"] - (off <= .1).mean()) < 1e-12 and abs(x["median_deviation"] - np.median(off)) < 1e-9 and abs(x["accuracy_minus_tuned"] - (tr.groupby("key").acc.mean() - tuned.groupby("key").acc.mean()).mean()) < 1e-9, "transfer of the strength of seed 0: %.2f hits" % x["hits"])
    c1 = choices[(choices.c == N) & (choices.setting == "main")]
    x, y = out["selection"]["noisy"]["joint|AWD"], c1[c1.name == "joint|AWD"]
    wide = c1[c1.name.isin(["joint|" + r for r in SIX])].groupby(["key", "s"])
    check(x["selections"] == 3 * SETS and x["zero_decay"] == y.zero.sum() and x["with_ties"] == (y.ties > 1).sum() and x["strength_at_high_end"] == y.high.sum() and x["clean_labels_choose_other"] == (y.run != y.clean).sum()
          and out["selection"]["noisy, all six rules chose zero decay"] == wide.zero.all().sum() and abs(out["selection"]["noisy, mean number of different runs among the six choices"] - wide.run.nunique().mean()) < 1e-12, "selection report")
    e = main_d[(main_d.arm == "published") & (main_d.rule == "SWD") & (main_d.c == N)]["eq"].dropna()
    x = out["decay"]["noisy, published, SWD"]
    check(x["runs"] == len(e) == 9 * SETS - 3 and abs(x["median"] - e.median()) < 1e-9 and abs(x["largest"] - e.max()) < 1e-9, "decay as equivalent constant, without the replaced runs")
    x, w = out["collapse"]["noisy, target3"]["all"], main_d[(main_d.arm == "target3") & main_d.rule.isin(SIX) & (main_d.c == N)]
    check(abs(x["largest_predicted_share"] - w.top.mean()) < 1e-4 and abs(x["assignments_that_predict_one_class"] - (w.top == 1).mean()) < 1e-4 and abs(x["accuracy_minus_majority_share"] - (w.acc - 100 * w.major).mean()) < 1e-4
          and abs(x["agreement_between_rules"] - agree[(agree.arm == "target3") & (agree.c == N) & (agree.setting == "main")].agree.mean()) < 1e-4, "predicted classes and agreement between the rules")
    # version 9: genuine one-class networks (scored by their own network) apart from the replacement predictions (class shares)
    ok9, seen9 = True, 0
    for p in A.PATHS:
        x9, w9 = out["collapse"]["noisy, " + p]["all"], main_d[(main_d.arm == p) & main_d.rule.isin(SIX) & (main_d.c == N)]
        own9 = w9[~w9.replaced & ~w9["sub"]]                                 # version 9.1: an assignment listed in substitutes is not its own network
        ok9 &= bool(x9["assignments"] == len(w9) and x9["networks_scored_by_their_own_network"] == len(own9) and abs(x9["assignments_scored_by_the_class_shares"] - w9.replaced.mean()) < 1e-4
                    and abs(x9["assignments_scored_by_a_substitute_network"] - (w9["sub"] & ~w9.replaced).mean()) < 1e-4
                    and (x9["networks_that_predict_one_class"] is None if own9.empty else abs(x9["networks_that_predict_one_class"] - (own9.top == 1).mean()) < 1e-4))
        if w9.replaced.any():                                                # positive control: a replacement predicts one class without a network that does
            seen9 += 1
            ok9 &= bool((w9[w9.replaced].top == 1).all()
                        and round(x9["networks_that_predict_one_class"] * len(own9)) == (own9.top == 1).sum() < round(x9["assignments_that_predict_one_class"] * len(w9)))
    check(ok9 and seen9 >= 1, "test_collapse: in %d path(s) with scores replaced by the class shares, the replacements (all predicting one class) are counted "
          "apart from the genuine one-class networks; denominators: assignments and networks scored by their own network" % seen9)
    per = w.groupby(["steps", "index", "s"]).top.mean().sort_index()                 # order without any outcome: length of the training, data set, split
    check(abs(out["collapse"]["noisy, target3"]["shortest third"]["largest_predicted_share"] - per.iloc[:len(per) // 3].mean()) < 1e-4
          and abs(out["collapse"]["noisy, target3"]["longest third"]["largest_predicted_share"] - per.iloc[-(len(per) // 3):].mean()) < 1e-4, "thirds by the length of the training, then data set and split")
    ok8 = True                                                                # version 8: the rate-only and the strength-only path are described as well
    for p, c in (("rate", N), ("rate", K), ("strength", N), ("strength", K)):
        x, w = out["collapse"]["%s, %s" % ({N: "noisy", K: "clean"}[c], p)]["all"], main_d[(main_d.arm == p) & main_d.rule.isin(SIX) & (main_d.c == c)]
        ok8 &= (len(w) == 18 * 3 * SETS and abs(x["largest_predicted_share"] - w.top.mean()) < 1e-4 and abs(x["assignments_that_predict_one_class"] - (w.top == 1).mean()) < 1e-4
                and abs(x["accuracy_minus_majority_share"] - (w.acc - 100 * w.major).mean()) < 1e-4
                and abs(x["agreement_between_rules"] - agree[(agree.arm == p) & (agree.c == c) & (agree.setting == "main")].agree.mean()) < 1e-4)
    shown = {k.rsplit(", ", 1)[0] for k in out["collapse"]}
    check(ok8 and len(shown) == 5 and all("%s, %s" % (c, p) in out["collapse"] for c in shown for p in A.PATHS) and len(out["collapse"]) == 6 * len(shown),
          "v8: the one-class description covers all six paths of Section 4.4 in every condition, the rate-only and the strength-only path included")
    x, w = out["runs"]["noisy"], main_d[(main_d.c == N) & main_d.replaced].drop_duplicates(["key", "s", "id"])
    rows = [json.loads(q) for k in infos if not infos[k]["problems"] for s in range(3) for q in (work / "run/cells" / ("%s_s%d_%s" % (k, s, N)) / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
    count = {n: sum(bool(q.get(n)) for q in rows) for n in ("replaced", "nonpositive")}
    check(x["replaced"] == count["replaced"] == len(w) >= 6 and set(w.key) == {"d44125"} and set(w.r) == {1} and x["substitutes"][PL.ONLINE] == {"constant|SWD": 3} and x["factor_not_positive"] == count["nonpositive"], "replaced runs and substitutes are reported: %s" % x["substitutes"])
    check(x["repeated_once"] == sum(q.get("attempts") == 2 for q in rows) >= 6 and x["replacement_reasons"] == {"the training was not finite": count["replaced"]}
          and x["smallest_decay_factor"]["smallest"] == min(q["factor_min"] for q in rows if q["finite"]) and x["decay_of_each_tensor_relative_to_the_total_median"]["AWD"] == [1.0] * 6
          and abs(x["decay_share_before_window_16"]["median"] - np.median([q["dose_early"] / q["dose"] for q in rows if q["usable"] and q["dose"] > 0])) < 1e-12, "repeats, reasons, smallest factor, early decay and the decay of the tensors")
    # version 9: trained networks, attempts, assigned scores and class-share replacements apart, with denominators, for the main
    # setting and for every robustness setting (counted here from the stored files of the cells)
    ok9, roles9 = True, d[~d.arm.str.endswith("+")]
    for setting, c in itertools.product(("main", "lr001", "wide"), (K, N)):
        name = {K: "clean", N: "noisy"}[c] + ("" if setting == "main" else ", setting " + setting)
        cells9 = [work / "run/cells" / ("%s_s%d_%s%s" % (k, s, c, "" if setting == "main" else "_" + setting)) for k in keys for s in range(3)]
        per9 = [[json.loads(q) for q in (f / "runs.jsonl").read_text(encoding="utf-8").splitlines()] for f in cells9]
        nets9 = [q for cell_ in per9 for q in cell_ if q["id"] != "shares"]
        mine = roles9[(roles9.setting == setting) & (roles9.c == c)]
        e = out["runs"].get(name, {})
        ok9 &= bool(e.get("trained_networks") == len(nets9) and e.get("training_attempts") == sum(q["attempts"] for q in nets9) and e.get("assigned_scores") == len(mine)
                    and e.get("assigned_scores_by_source") == {"own network": int((~mine["sub"] & ~mine.replaced).sum()),        # version 9.1
                                                               "own network, scores replaced by the class shares": int((~mine["sub"] & mine.replaced & (mine.id != "shares")).sum()),
                                                               "substitute network": int((mine["sub"] & ~mine.replaced).sum()),
                                                               "substitute network, scores replaced by the class shares": int((mine["sub"] & mine.replaced & (mine.id != "shares")).sum()),
                                                               "class shares, no network": int((mine.id == "shares").sum())}
                    and e.get("substitute_records") == int(mine["sub"].sum())
                    and e.get("class_share_records") == sum(any(q["id"] == "shares" for q in cell_) for cell_ in per9)
                    and e.get("replaced") == sum(q["replaced"] for q in nets9) and e.get("cells") == len(cells9))
    check(ok9 and "Every count is given for the main setting and for every robustness setting apart." in out["runs"].get("denominators", "") and "noisy, setting wide" in out["runs"],
          "test_counts: trained networks, attempts, assigned scores by source and class-share records, for the main setting and both robustness settings")

    def unit9(replaced_a, shares_roles):
        """a cell with two trained networks (one replaced) and the record of the class shares used by `shares_roles` assignments"""
        runs_ = {"r1": dict(replaced=False, attempts=1, finite=True, usable=False, factor_min=.5, nonpositive=False, dose=None),
                 "r2": dict(replaced=replaced_a, replace_reason="the training was not finite" if replaced_a else None, attempts=2, finite=not replaced_a, usable=False, factor_min=None, nonpositive=True, dose=None),
                 "shares": dict(replaced=True, replace_reason="no network", finite=False, usable=False, nonpositive=True, dose=None)}
        roles_ = {"published|A|0": "r1", "published|A|1": "r2", **{"target%d|A|0" % n: "shares" for n in (1, 3)[:shares_roles]}}
        return dict(runs=runs_, roles=roles_, substitutes={r: PL.NO_RUN for r, x in roles_.items() if x == "shares"})
    split9 = dict(train=100, noise={c: dict(changed_inner=1, inner_rows=50, changed=3) for c in D.CONDITIONS})
    fake = SimpleNamespace(keys=["k"], infos={"k": {"splits": [split9]}}, unit={"k_s0_sym20": unit9(True, 2), "k_s0_sym20_wide": unit9(False, 0)},
                           names=lambda conditions, setting="main": ["k_s0_%s%s" % (c, "" if setting == "main" else "_" + setting) for c in conditions])
    rr = A.run_report(fake)
    n9, w9 = rr.get("noisy", {}), rr.get("noisy, setting wide", {})
    check(n9.get("trained_networks") == 2 and n9.get("training_attempts") == 3 and n9.get("assigned_scores") == 4 and n9.get("class_share_records") == 1 and n9.get("replaced") == 1
          and n9.get("assigned_scores_by_source") == {"own network": 1, "own network, scores replaced by the class shares": 1, "substitute network": 0,
                                                      "substitute network, scores replaced by the class shares": 0, "class shares, no network": 2} and n9.get("substitute_records") == 2
          and n9.get("replacement_reasons") == {"the training was not finite": 1} and w9.get("trained_networks") == 2 and w9.get("replaced") == 0 and w9.get("assigned_scores") == 2
          and set(rr) == {"denominators", "noisy", "noisy, setting wide"},
          "test_shares: the record of the class shares used by two assignments is no trained network and counts two assigned scores "
          "(version 8 counted it once as a replaced run); a robustness setting gets its own counts")

    # version 9.1: a score supplied by a substitute network (an exact replay that was not usable falls back to the closest tuned
    # network; the online run stands in for a constant) is counted apart from the scores of an assignment's own network, and the categories
    # are reconciled against the substitute records
    def unit11(**change):
        runs_ = {"r1": dict(replaced=False, attempts=1, finite=True, usable=False, factor_min=.5, nonpositive=False, dose=None),
                 "r2": dict(replaced=True, replace_reason="the training was not finite", attempts=2, finite=False, usable=False, factor_min=None, nonpositive=True, dose=None),
                 "shares": dict(replaced=True, replace_reason="no network", finite=False, usable=False, nonpositive=True, dose=None)}
        roles_ = {"published|A|0": "r1", "exact1|A|0": "r1", "constant|A|1": "r2", "target1|A|0": "shares"}
        subs_ = {"exact1|A|0": PL.REPLAY, "constant|A|1": PL.ONLINE, "target1|A|0": PL.NO_RUN}
        u = dict(runs=runs_, roles=roles_, substitutes=subs_)
        u.update(change)
        return SimpleNamespace(keys=["k"], infos={"k": {"splits": [split9]}}, unit={"k_s0_sym20": u},
                               names=lambda conditions, setting="main": ["k_s0_%s%s" % (c, "" if setting == "main" else "_" + setting) for c in conditions])
    def report_refused(fake_):
        try:
            A.run_report(fake_)
        except SystemExit as x:
            return str(x)
        return ""
    r11 = A.run_report(unit11()).get("noisy", {})
    refused11 = [report_refused(f) for f in (unit11(substitutes={"exact1|A|0": PL.REPLAY, "constant|A|1": PL.ONLINE, "target1|A|0": PL.NO_RUN, "exact3|A|0": PL.REPLAY}),
                                                              unit11(substitutes={"exact1|A|0": PL.REPLAY, "constant|A|1": PL.ONLINE}))]
    check(r11.get("assigned_scores_by_source") == {"own network": 1, "own network, scores replaced by the class shares": 0, "substitute network": 1,
                                                   "substitute network, scores replaced by the class shares": 1, "class shares, no network": 1}
          and r11.get("substitute_records") == 3 and r11.get("substitutes") == {PL.REPLAY: {"exact1|A": 1}, PL.ONLINE: {"constant|A": 1}, PL.NO_RUN: {"target1|A": 1}}
          and all("do not reconcile with the substitute records" in x for x in refused11),
          "test_substitutes: the exact replay that falls back to a tuned network is a substitute network, not the own network (version 9 "
          "counted 2 own networks here); negative controls: a substitute record without its assignment and a class-share assignment without a "
          "substitute record are refused (%s)" % [x[:60] for x in refused11])
    check(out["peak_norm"]["clean"] == dict(runs=9 * SETS, condition_held=9 * SETS, before_the_last_update=9 * SETS, coefficient_fell=9 * SETS, events=36 * SETS, events_before_an_update=36 * SETS, events_with_a_lower_coefficient=9 * SETS),
          "peak-norm condition: networks and events")
    csv = pd.read_csv(work / "out/data_set_values.csv").set_index(["data_set", "condition", "setting", "arm", "rule"])
    q = main_d[(main_d.key == keys[3]) & (main_d.c == N)]
    check(abs(csv.acc[keys[3], N, "main", "joint", "CWD"] - val("joint", "CWD", N)[3]) < 1e-9 and abs(csv.ece[keys[3], N, "main", "gce+", "fixed"] - val("gce+", "fixed", N, "ece")[3]) < 1e-9
          and abs(csv.train_accuracy_true_labels[keys[3], N, "main", "published", "B"] - q[(q.arm == "published") & (q.rule == "B")].true_train.mean()) < 1e-9 and abs(csv.acc[keys[2], K, "wide", "target1", "A"] - val("target1", "A", K, setting="wide")[2]) < 1e-9
          and abs(csv.train_accuracy_correct_labels[keys[3], N, "main", "published", "B"] - q[(q.arm == "published") & (q.rule == "B")].correct_train.mean()) < 1e-9
          and not csv.index.duplicated().any(), "table of data-set values (%d rows)" % len(csv))
    fig = pd.read_csv(work / "out/s22_noise_rates.csv")
    lead20 = fig[(fig.quantity == "A and B minus baselines") & (fig.path == "joint") & (fig.noise_percent == 20)]
    check(len(fig) == 16 + len(out["noise_rates"]["accuracy"]) and len(lead20) == 1 and abs(lead20["mean"].iloc[0] - lead("joint", N).mean()) < 1e-9, "data of the S22 figure (%d rows)" % len(fig))
    text = (work / "out/results.md").read_text(encoding="utf-8")
    check(all(c in text for c in M["clauses"]) and len(text) > 20000 and "nan" not in text.lower().replace("finance", ""), "report written (%d characters)" % len(text))
    main_part = text[text.index("## Main result"):text.index("## Other searched paths")]
    check("| Quantity | Mean | 95% interval | Raw p | Holm p |" in text and "P2: both levels together" in main_part and "### S18" in main_part and "### S19" in main_part and "### Frozen constants" in main_part and "EQUIV" in main_part
          and "largest deviation" in main_part and "P2 in the family of the three further kinds of noise" in text, "S18, S19, EQUIV and the target hits stand in the main result; p values are labelled raw or Holm")
    # version 8, version 9: the general qualification, typed here from protocol Section 6 (Main family, Second family,
    # Error guarantee, Assumptions) and the sentence proposed for it in version 9, not read from judge.py; it names the two protected families and
    # their joint level of .05 and excludes the start, the raw interaction tests and the secondary claims
    qualification = ("Model of the error guarantee, for every contrast of the main result (protocol Section 6, Assumptions): the differences of the data "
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
    check(main_part.count(qualification) == 1 and text.count(qualification) == 1 and out["qualification"] == qualification,
          "test_qualification: the general qualification stands once, word for word, beside the main result table, with the two families and what it does not cover")
    gce_, same_ = gam("gce"), gam("constant")
    contrasts = {"Gamma_pub": pub, "P1": pub - joint, "P2 level 1": pub - l1, "P2 level 3": pub - l3, "P3 level 1, upper": pub / 2 - l1, "P3 level 1, lower": pub / 2 + l1, "P3 level 3, upper": pub / 2 - l3,
                 "P3 level 3, lower": pub / 2 + l3, "Loss": pub - gce_, "Levels": l1 - l3, "EQUIV": pub - same_}
    pc, ok8 = out["per_set_contrasts"], True
    for k, v in contrasts.items():
        e = pc.get(k, {})
        ok8 &= bool(e.get("n") == SETS and abs(e["smallest"] - v.min()) < 1e-9 and abs(e["largest"] - v.max()) < 1e-9 and abs(e["spread"] - (v.max() - v.min())) < 1e-9
                    and (v > .5 + 1e-9).sum() <= e["above_plus_limit"] <= (v > .5 - 1e-9).sum()
                    and (v < -.5 - 1e-9).sum() <= e["below_minus_limit"] <= (v < -.5 + 1e-9).sum() and np.allclose([e["per_data_set"][q] for q in keys], v, atol=1e-9)
                    and ("| %s | %d | %.4g | %.4g | %.4g | %d | %d |" % (k, SETS, e["smallest"], e["largest"], e["spread"], e["above_plus_limit"], e["below_minus_limit"])) in text)
    # version 9, fix after a cluster job: results.json is written with sorted keys (analyze.main, sort_keys=True), so its order is
    # alphabetical (EQUIV first); the order of the rows is checked where the program prints it, in the per-set table of results.md
    head9 = "## Per-set contrasts of the main tests and their spread"
    part9 = text[text.index(head9):] if head9 in text else ""
    printed9 = [r.split("|")[1].strip() for r in part9.splitlines() if r.startswith("| ") and not r.startswith("| Contrast")][:len(contrasts)]
    check(ok8 and set(pc) == set(contrasts) and printed9 == list(contrasts) and "Per data set, in the order %s:" % ", ".join(keys) in text
          and "No row carries a p value, and none is covered by the error guarantee." in text,
          "v8, test_per_set: Gamma_pub per data set first, then the contrasts of P1, P2, P3, Loss, Levels and EQUIV, each with smallest, largest, spread, above +0.5 and below -0.5")
    # version 9.2: beside the main estimate of P1 the values that the analysis computes already (no new
    # statistic): positive sets, per-set range, Holm p, sign test, and the raw sign-flip p without the sets with a one-class network; beside
    # EQUIV the origin of its margin. Positive: equal to the values elsewhere in the results and printed directly after the table of estimates
    b92, t92, rep92 = M.get("beside", {}), M["tests"]["P1"], Q["main tests" + A.ONE_CLASS]
    p92, w92 = b92.get("P1", {}), b92.get("P1", {}).get("without_one_class", {})
    ok92 = bool(p92.get("positive") == t92["positive"] == int(((pub - joint) > 1e-9).sum()) and p92.get("data_sets") == t92["n"] == SETS
                and p92.get("smallest") == out["per_set_contrasts"]["P1"]["smallest"] and p92.get("largest") == out["per_set_contrasts"]["P1"]["largest"]
                and p92.get("holm_p") == t92["holm_p"] and p92.get("sign_test_p") == t92["sign_test_p"] and w92.get("left_out") == rep92["left_out"]
                and ((w92.get("p"), w92.get("holm_p"), w92.get("data_sets")) == (rep92["tests"]["P1"]["p"], rep92["tests"]["P1"]["holm_p"], rep92["tests"]["P1"]["n"]) if "tests" in rep92
                     else w92.get("reason") in ("no data set has a one-class network", "fewer than two data sets are left") and "p" not in w92)
                and b92.get("EQUIV_margin") == dict(margin=.5, origin=J.MARGIN_ORIGIN.format(limit="0.50 points")))
    line92 = next((r for r in main_part.splitlines() if r.startswith("P1 beside its main estimate")), "")
    ok92 &= ("positive in %d of %d data sets; per-set differences from %.4g to %.4g points; Holm p %s; sign test without zeros, raw p %s; " % (
        p92.get("positive"), p92.get("data_sets"), p92.get("smallest"), p92.get("largest"), A.fmt(p92.get("holm_p")), A.fmt(p92.get("sign_test_p")))) in line92
    ok92 &= (("raw sign-flip p %s, Holm p %s, %d data sets." % (A.fmt(w92.get("p")), A.fmt(w92.get("holm_p")), w92.get("data_sets") or 0)) in line92 if "p" in w92 else "not computed, because" in line92)
    ok92 &= bool(line92) and main_part.index("| P1 |") < main_part.index(line92) < main_part.index("| Threshold of") and text.count("P1 beside its main estimate") == 1
    ok92 &= ("EQUIV margin of 0.50 points, fixed after the pilot (the development runs): " + J.MARGIN_ORIGIN.format(limit="0.50 points")) in main_part
    # negative control: the repetitions (here S7a) print no such lines, and their judge results carry no "beside"
    s7a = text[text.index("## S7a balanced accuracy"):]
    s7a = s7a[:s7a.index("\n## ", 3)] if "\n## " in s7a[3:] else s7a
    ok92 &= "beside" not in Q["S7a balanced accuracy"] and "P1 beside its main estimate" not in s7a and "EQUIV margin of" not in s7a
    check(ok92, "test_beside: beside the main P1 estimate: positive in %s of %s sets, range, Holm p, sign test and the raw sign-flip p without the "
          "one-class sets (%s), all equal to the values computed elsewhere; the origin of the EQUIV margin beside EQUIV; nothing in the repetitions"
          % (p92.get("positive"), p92.get("data_sets"), w92.get("left_out")))
    zero92 = [Fr(0)] * 9
    main92 = J.judge([Fr(3)] * 8 + [Fr(-1)], [Fr(1)] * 9, zero92, zero92)
    per92 = A.per_set(dict(pub=[Fr(3)] * 8 + [Fr(-1)], joint=[Fr(1)] * 9, l1=zero92, l3=zero92, gce=zero92, matched=zero92), list("abcdefghi"))
    none92, few92 = A.beside(main92, per92, dict(left_out=[])), A.beside(main92, per92, dict(left_out=list("abcdefgh")))
    check(none92["P1"]["positive"] == main92["tests"]["P1"]["positive"] == 8 and none92["P1"]["smallest"] == -2.0 and none92["P1"]["largest"] == 2.0
          and none92["P1"]["without_one_class"] == dict(left_out=[], reason="no data set has a one-class network")
          and few92["P1"]["without_one_class"] == dict(left_out=list("abcdefgh"), reason="fewer than two data sets are left")
          and "not computed, because no data set has a one-class network" in A.beside_lines(none92)[0] and "raw sign-flip p" not in A.beside_lines(none92)[0],
          "test_not_computed: negative control: when the sensitivity analysis computes no P1 (no set left out, or fewer than two left), "
          "no p value is printed for it and the reason is named")
    # version 9.2: the key of the exact-match rule follows the sentence of; the old key is gone
    check(all("exact_match_differs" in x and "depends_on_how_the_decay_is_reached" not in x and set(x["exact_match_differs"]) == {"result", "mean", "p", "p_exact", "rule"}
              for x in out["exact_match"].values()) and "depends_on_how_the_decay_is_reached" not in (work / "out/results.json").read_text(encoding="utf-8"),
          "test_key: results.json names the exact-match rule exact_match_differs at both levels and no longer depends_on_how_the_decay_is_reached")
    # the exact-match clause is appended after every other clause of the main result and replaces none
    said92 = [c for c in M["clauses"] if c.startswith("Exact match (secondary)")]
    met92 = any(x["exact_match_differs"]["result"] for x in out["exact_match"].values())
    ok92 = said92 == ([M["clauses"][-1]] if met92 else []) and (not met92 or said92[0] == J.exact_clause({int(n.split()[-1]): x["exact_match_differs"] for n, x in out["exact_match"].items()}))

    def clauses92(diff):
        main_ = J.judge([Fr(3)] * 9, zero92, zero92, zero92)
        before_ = list(main_["clauses"])
        return before_, A.add_exact_clause(main_, {"level 1": {"exact_match_differs": J.exact_depends(diff)}, "level 3": {"exact_match_differs": J.exact_depends(zero92)}})["clauses"]
    before92, after92 = clauses92([Fr(1)] * 9)                                # positive: the condition holds at level 1
    ok92 &= after92[:-1] == before92 and after92[-1] == J.exact_clause({1: J.exact_depends([Fr(1)] * 9), 3: J.exact_depends(zero92)}) and sum(c.startswith("Exact match") for c in after92) == 1
    before92, after92 = clauses92([Fr(1, 10)] * 9)                            # negative: the condition does not hold
    ok92 &= after92 == before92 and not any(c.startswith("Exact match") for c in after92)
    check(ok92, "test_exact_clause_last: the exact-match clause is appended last and replaces no clause (in this analysis: %s); without the "
          "condition the clauses are unchanged" % ("present" if met92 else "condition not met"))
    # version 8: printed counts of the exact-match arm (reporting only), against the stored roles
    ok8 = True
    for n in (1, 3):
        rows_, x = main_d[(main_d.arm == "exact%d" % n) & main_d.c.isin([K, N])], out["exact_match"]["level %d" % n]["exact_match_arm"]
        ok8 &= bool(len(rows_) > 0 and x["assignments"] == len(rows_) and x["actual_replays"] == int((~rows_["sub"]).sum()) and x["substitutes"] == int(rows_["sub"].sum()) == sum(x["substitutes_by_reason"].values())
                    and x["replaced_scores"] == int(rows_.replaced.sum()) and x["substitutes"] == out["exact_match"]["level %d" % n]["assignments_without_exact_match"]
                    and ("Exact-match arm (A and B, clean and noisy training, all seeds): %d assignments, %d actual replays, %d substitutes (" % (x["assignments"], x["actual_replays"], x["substitutes"])) in text
                    and ("%d scores replaced by the class shares." % x["replaced_scores"]) in text)
    check(ok8, "v8: the report prints the actual replays, substitutes (with reasons) and replaced scores of the exact-match arm at both levels")
    zero = A.ratio([Fr(1), Fr(2), Fr(3)], [Fr(1), Fr(-1), Fr(0)])
    some = A.ratio([Fr(1), Fr(2), Fr(3)], [Fr(3), Fr(0), Fr(0)])
    check(zero["ratio"] is None and zero["reason"] and some["ratio"] == 2.0 and some["interval"] is None and some["reason"], "an undefined ratio is null with its reason")
    none, part = A.largest([None, None]), A.largest([1.0, None, 3.0])
    check(none["largest_decay_median"] is None and none["largest_decay_smallest_cell"] is None and none["cells"] == none["cells_without_a_usable_candidate"] == 2 and none["reason"]
          and part["largest_decay_median"] == 2.0 and part["largest_decay_smallest_cell"] == 1.0 and part["cells_without_a_usable_candidate"] == 1 and part["reason"] is None
          and all(v["cells"] == 3 * SETS for v in out["selection"]["noisy, candidates"].values()), "v5: a cell without a usable candidate is counted, never read as a largest decay of zero")
    calibration_head = "noisy training: this arm | the other arm | difference [95% interval] |"
    frozen_part = text[text.index("### Frozen constants"):text.index("## Other searched paths")]
    check(calibration_head in text and "| Threshold of 0.5 | Observed mean reaches it in size |" in main_part and "90% interval from inverting the sign-flip test" in main_part
          and all(row.split("|")[4].strip() == row.split("|")[5].strip() == row.split("|")[6].strip() == "—" for row in frozen_part.splitlines() if row.startswith("| ") and "Quantity" not in row),
          "v5: the report gives both calibration errors in clean and noisy training, the threshold indicators, the inverted sign-flip interval, and no p value for the frozen constants")

    # what must stop the analysis
    run, lock, pinned = work / "run", work / "LOCK.json", work / "container.sha256"

    def load(**more):
        args = dict(thorough=False, freeze=lock, lock_sha256=D.sha(lock), image_digest=pinned)
        args.update(more)
        return A.Results(run, work / "data", work / "datasets.json", work / "ramps.json", "new", **args)

    def stopped(action):
        try:
            action()
        except SystemExit as e:
            return str(e)
        return ""
    f = run / "cells" / (keys[4] + "_s1_sym20")
    shutil.move(f, work / "aside")
    check("need every cell" in stopped(lambda: A.analyse(load())), "a missing cell of the main conditions stops the analysis")
    shutil.move(work / "aside", f)
    raw = (f / "runs.jsonl").read_bytes()
    (f / "runs.jsonl").write_bytes(raw + b"\n")
    check("checksum of runs.jsonl" in stopped(load), "a damaged cell stops the analysis")
    (f / "runs.jsonl").write_bytes(raw)
    g = run / "cells" / (keys[4] + "_s0_sym20_wide")
    shutil.move(g, work / "aside")
    R = load()
    check(A.repetitions(R, A.interactions(R))["S8 other learning rate and wider network"]["wide"] == "not complete" and R.absent == {g.name}, "a missing cell of a further setting only leaves this setting out")
    shutil.move(work / "aside", g)
    (run / "cells/unknown").mkdir()
    check("unknown cell" in stopped(load), "an unknown folder stops the analysis")
    (run / "cells/unknown").rmdir()
    # version 9: a failed scientific check without a valid dated note stops the analysis run alone, as it stops every start of run.py
    (run / "failed_checks").mkdir()
    D.write_json(run / "failed_checks/x_s0_sym20__a01.json", dict(unit="x_s0_sym20", attempt_id="x_s0_sym20__a01", state="check_failed", faults=["a test fault"], exit_code=0,
                                                                   recorded_at="2026-12-19T01:00:00+03:00"))
    said = stopped(load)
    D.write_json(run / "failed_checks/x_s0_sym20__a01.note.json", dict(noted_at="2026-12-19T02:00:00+03:00", unit="x_s0_sym20", faults=["a test fault"], cause="a test record"))
    resolved = stopped(load)
    shutil.rmtree(run / "failed_checks")
    check("failed_checks/x_s0_sym20__a01.json: a failed scientific check is not resolved: no dated note" in said and resolved == "",
          "test_analysis: an unresolved failed check stops the analysis run alone; negative control: with its dated note the analysis goes on")
    # version 9.1: failure evidence that the supervisor has not reconciled into a record stops the analysis run alone: an
    # interrupted record, a worker log with the mark of cell.py, a line of units.jsonl with a failed check, each without its record
    units_before, logs_before = (run / "units.jsonl").read_bytes() if (run / "units.jsonl").exists() else None, (run / "logs").exists()
    (run / "failed_checks").mkdir()
    (run / "logs").mkdir(exist_ok=True)
    said10 = {}
    (run / "failed_checks/x_s0_sym20__a02.json.tmp-77").write_text('{"unit": "x', encoding="utf-8", newline="\n")
    said10["interrupted record"] = stopped(load)
    (run / "failed_checks/x_s0_sym20__a02.json.tmp-77").unlink()
    (run / "logs/x_s0_sym20__a03.log").write_text("Traceback (most recent call last):\n" + V.INVARIANT_MARK + "ValueError: assigned twice: a test\n", encoding="utf-8", newline="\n")
    said10["orphan mark"] = stopped(load)
    (run / "logs/x_s0_sym20__a03.log").unlink()
    (run / "units.jsonl").write_bytes((units_before or b"") + (json.dumps(dict(unit_id="x_s0_sym20", attempt_id="x_s0_sym20__a04", state="check_failed", faults=["f"])) + "\n").encode("utf-8"))
    said10["orphan line"] = stopped(load)
    # negative control: the same line with its record and a dated note, and the log of a memory error, leave no evidence; the analysis goes on
    D.write_json(run / "failed_checks/x_s0_sym20__a04.json", dict(unit="x_s0_sym20", attempt_id="x_s0_sym20__a04", state="check_failed", faults=["f"], exit_code=0, recorded_at="2026-12-19T01:00:00+03:00"))
    D.write_json(run / "failed_checks/x_s0_sym20__a04.note.json", dict(noted_at="2026-12-19T02:00:00+03:00", unit="x_s0_sym20", faults=["f"], cause="a test record"))
    (run / "logs/x_s0_sym20__a05.log").write_text("Traceback (most recent call last):\nMemoryError: a test\n", encoding="utf-8", newline="\n")
    covered = stopped(load)
    shutil.rmtree(run / "failed_checks")
    (run / "logs/x_s0_sym20__a05.log").unlink()
    if not logs_before:
        (run / "logs").rmdir()
    if units_before is None:
        (run / "units.jsonl").unlink()
    else:
        (run / "units.jsonl").write_bytes(units_before)
    check(all("failure evidence not reconciled by the supervisor (%s, x_s0_sym20, " % k in said10[k] for k in ("interrupted record", "orphan mark", "orphan line")) and covered == "",
          "test_analysis: an interrupted record, an orphan failure mark and an orphan failure line stop the analysis run alone; negative "
          "control: the line with its record and note, and a memory error in a log, do not")
    start = (run / "start.json").read_bytes()
    record = json.loads(start)
    D.write_json(run / "start.json", dict(record, first_started_at="2026-12-17T12:00:01Z"))
    check("belongs to another start of the run" in stopped(load), "cells of another start stop the analysis")
    D.write_json(run / "start.json", dict(record, environment=dict(record["environment"], numpy="0.0")))
    check("computed in another environment" in stopped(load), "cells of another environment stop the analysis")
    (run / "start.json").unlink()
    check("no readable start.json" in stopped(load), "a run without start.json stops the analysis")
    (run / "start.json").write_bytes(start)
    check("not the published one" in stopped(lambda: load(lock_sha256="0" * 64)), "a lock record that is not the published one stops the analysis")
    check("need the lock record" in stopped(lambda: load(freeze=None, lock_sha256=None)), "the new data sets without a lock record stop the analysis")
    # version 5: container, named exclusions, lock digest of the prepared data
    check("need the file with the pinned container digests" in stopped(lambda: load(image_digest=None)), "v5: the new data sets without the pinned container digests stop the analysis")
    other = work / "container_other.sha256"
    other.write_text("%s  f06_cpu.sif\n%s  f06_gpu.sif\n" % ("e" * 64, GPU), encoding="ascii", newline="\n")
    check("container is not the pinned one" in stopped(lambda: load(image_digest=other)), "v5: a start record whose container is not the pinned one stops the analysis")
    D.write_json(run / "start.json", dict(record, environment=dict(record["environment"], image=None)))
    check("F06_IMAGE is empty" in stopped(load), "v5: a start record with an empty container stops the analysis")
    D.write_json(run / "start.json", dict(record, exclusions={}))
    check("exclusions named at the first start differ" in stopped(load), "v5: a start record that names other exclusions stops the analysis")
    (run / "start.json").write_bytes(start)
    manifest = (work / "data/MANIFEST.json").read_bytes()
    D.write_json(work / "data/MANIFEST.json", {k: v for k, v in json.loads(manifest).items() if k != "lock_sha256"})
    check("not prepared under the published lock record" in stopped(load), "v5: data that were not prepared under the published lock record stop the analysis")
    (work / "data/MANIFEST.json").write_bytes(manifest)
    R = load()
    mask = np.array([k != "d44125" for k in R.keys])
    o = J.judge(**A.interactions(R, keep=list(mask)), pairs=A.matches(R, keep=list(mask)))
    check(same_judge(o, vec(keep=mask), lack=lacking(mask)) and o["tests"]["EQUIV"]["pairs"]["without_a_match"] == 0 and ("tost_p" in o["tests"]["EQUIV"]) == o["second_family_open"],
          "v5: without the data set that holds the substitutes every pair is a real match and EQUIV is tested (verdict: %s)" % o["verdicts"]["EQUIV"])
    check(load().identity["start_sha256"] == D.sha(run / "start.json"), "the restored run passes again")
    print("failed:", bad)
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
