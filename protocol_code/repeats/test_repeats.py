"""Tests of repeats/repeat.py and repeats/compare.py.

  python repeats/test_repeats.py <project folder> <folder with finished test units> <empty work folder>

The folder with test units was made by repeat.py (short units are allowed). Archived files are read only.
"""
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as CO
import repeat as RP

P, CELLS, WORK = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), Path(sys.argv[3])
WORK.mkdir(parents=True, exist_ok=True)
count = {"PASS": 0, "FAIL": 0}


def check(name, ok, note=""):
    ok = bool(ok)
    count["PASS" if ok else "FAIL"] += 1
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, "  (%s)" % note if note else ""), flush=True)


# ---- 1. list of units
u = RP.all_units()
total = lambda k: sum(n for x, (n, _) in u.items() if x.startswith(k))
check("unit list: 2,520 + 4,968 + 200 + 66 + 300 + 300 + 80 runs in 65 units", len(u) == 65 and (total("factorial"), total("search"), total("table"), total("fashion"), total("adult__safe"), total("stream")) == (2520, 4968, 200, 66, 300, 80))

# ---- 2. measures against the archived evaluation function
sys.path.insert(0, str(P / "code"))
import common6 as C

rng = np.random.default_rng(1)
gap = 0.
for k, scale in ((2, .5), (3, 4.), (10, 30.)):
    z = rng.normal(size=(1001, k)).astype(np.float32) * scale
    y = rng.integers(0, k, 1001)
    a, b = C.evaluate(torch.nn.Identity(), torch.tensor(z), torch.tensor(y)), CO.measures(z, y)
    gap = max(gap, abs(a["acc"] - b["accuracy"]), abs(a["loss"] - b["nll"]) / max(1, a["loss"]), abs(a["ece"] - b["ece"]))
check("accuracy, likelihood and calibration error equal the archived function", gap < 1e-5, "largest difference %.1e" % gap)

# ---- 3. temperature
n = 200000
z = rng.normal(size=(n, 4)) * 3
p = np.exp(CO.log_softmax(z / 2.5))
y = (p.cumsum(1) > rng.random((n, 1))).argmax(1)
t = CO.temperature(z, y)
check("the temperature that made the labels is found again", abs(t - 2.5) < .03, "%.3f" % t)
around = [CO.nll(z / (t * f), y) for f in (.97, 1.03)]
check("the likelihood is worse on both sides", min(around) > CO.nll(z / t, y))
half = np.arange(n) % 2 == 0
scaled, _ = CO.crosswise(z[:2000], y[:2000])
h = half[:2000]
ratio = [np.median(z[:2000][m] / scaled[m]) for m in (h, ~h)]
check("every half of the test rows uses the temperature of the other half", math.isclose(ratio[0], CO.temperature(z[:2000][~h], y[:2000][~h]), rel_tol=1e-6) and math.isclose(ratio[1], CO.temperature(z[:2000][h], y[:2000][h]), rel_tol=1e-6))

# ---- 4. agreement with training labels, by hand: ten rows, two corrupted, one of them learned
obs, cl = np.array([0, 0, 0, 0, 1, 1, 1, 1, 1, 0]), np.array([0, 0, 0, 0, 1, 1, 1, 1, 0, 1])
guess = np.array([0, 0, 0, 1, 1, 1, 1, 1, 1, 1])
t = CO.training(np.eye(2)[guess], obs, cl, 2, .8)
check("training agreement", np.allclose([t["observed"], t["correct_rows"], t["memorised"], t["true_label"], t["wrong_share"], t["gap"]], [.8, 7 / 8, .5, .5, .2, 0.]))
check("expected gap without memorisation", math.isclose(t["expected_gap"], .8 * .8 + .2 * .2 - .8))

# ---- 5. archived statistics from archived rows
A = CO.Archive(P)
cells = P / RP.FACTORIAL / "verified_main/outputs/main/cells"
index = {}
for f in cells.glob("*.json"):
    q = json.loads(f.read_text(encoding="utf-8"))
    c = q["cell"] if "cell" in q else None
    if c is None:
        d, size, noise, arm, control, s = f.stem.split("__")
        c = dict(dataset=d, size=size, noise=int(noise[1:]) / 100, arm=arm, control=control, seed=int(s[1:]))
    index[c["dataset"], c["size"], c["noise"], c["arm"], c["control"], c["seed"]] = q["row"]["test_acc"]
got = CO.factorial_tests(index)
written = json.loads((P / RP.FACTORIAL / "verified_main/analysis/decision.json").read_text(encoding="utf-8"))
same = lambda a, b: abs(a["mean"] - b["mean"]) < 1e-12 and abs(a["p_raw"] - b["p"]) < 1e-12 and abs(a["p_holm"] - b["p_holm"]) < 1e-12 and a["positive_effect_gate"] == b["passed"] and np.allclose(a["bootstrap95"], b["interval"], atol=1e-12)
check("factorial experiment: ten archived comparisons reproduced from 2,520 archived runs", len(index) == 2520 and all(same(a, b) for a, b in zip(written["E1_primary"] + written["E2_primary"], got["E1"] + got["E2"])), "mean interaction %.2f points" % (100 * got["interaction"]["mean"]))
index = {}
for f in (P / RP.SEARCH / "outputs/main/cells").glob("*__evaluation__*.json"):
    d, noise, _, arm, _, s = f.stem.split("__")
    index[d, int(noise[1:]) / 100, arm, int(s[1:])] = json.loads(f.read_text(encoding="utf-8"))["metrics"]["accuracy"]
got = CO.search_tests(index)
written = json.loads((P / RP.SEARCH / "analysis/decision.json").read_text(encoding="utf-8"))["E4_primary"]
check("search experiment: twelve archived comparisons reproduced from 540 archived runs", len(index) == 540 and all(same(a, b) for a, b in zip(written, got["E4"])), "mean interaction %.2f points" % (100 * got["interaction"]["mean"]))
for source, rows, file in (("table", A.table, "results/audit_rerun_20260623/stats_audit.json"), ("breadth", A.breadth, "results/q1_suite_20260625/stats_q1.json")):
    m, w = CO.statistics(P, source, list(rows.values()), WORK / source), json.loads((P / file).read_text(encoding="utf-8"))
    b, a = dict(CO.leaves(m)), dict(CO.leaves(w))
    bad = [k for k in a if not (a[k] == b.get(k) or isinstance(a[k], float) and math.isclose(a[k], b[k], rel_tol=1e-9, abs_tol=1e-12))]
    check("statistics program of the %s rows gives its archived file again" % source, len(a) == len(b) and not bad, "%d values%s" % (len(a), "; differs: %s" % bad[:3] if bad else ""))
    # version 8: the typed comparison of compare.py, with the decision fields of this file, meets the archived file (accepted case)
    check("v8: the typed comparison finds the archived file of the %s rows again, places and decisions" % source, CO.leaf_faults(w, m) == [], str(CO.leaf_faults(w, m)[:3]))
got = CO.statistics(P, "strong", list(A.strong.values()), WORK / "strong")
check("statistics program of the strong baselines: no comparison passes, as archived", len(got) == 12 and not any(x["passed"] for x in got.values()))

# ---- 6. stored logits of the test units
units = CO.Units(CELLS)
# version 8: the fields and arrays of real units pass the new checks of compare.py (the accepted case of the refusals in part 9)
check("v8: the repeated units pass the checks of their fields and arrays in compare.py", units.rows and not units.broken, str(units.broken)[:300])
worst, rows, clean_gap = 0., 0, []
for name, rr in units.rows.items():
    with units.arrays(name) as z:
        for r in rr:
            q = RP.values(r)
            for part, key in (("test", "test_acc"), ("train", "train_acc")):
                if part in r["logits"] and q.get(key) is not None:
                    x = r["logits"][part]
                    worst, rows = max(worst, abs(float((z[x["array"]].argmax(1) == z[x["observed"]]).mean()) - q[key])), rows + 1
            if "train" in r["logits"]:
                x = r["logits"]["train"]
                clean_gap.append((name, float((z[x["observed"]] != z[x["clean"]]).mean())))
check("accuracies from the stored logits equal the values that the archived programs returned", rows > 100 and worst < 1e-6, "%d values, largest difference %.1e" % (rows, worst))
shares = {}
for name, s in clean_gap:
    shares.setdefault(name, set()).add(round(s, 4))
check("corrupted labels: none in the clean units, about 20%% in the noisy units", all(v == {0.} if "full" in k and "n20" not in k else all(.13 < x < .25 for x in v) for k, v in shares.items()), str(shares))
check("test rows reached by the unsafe scaling are marked", int(units.arrays("adult__old")["reached"].sum()) == 31 and int(units.arrays("adult__safe")["reached"].sum()) == 0)
e = CO.equality(units, A)
check("every compared run had the archived data, labels and mini-batches", all(x["identical_inputs"] in (None, x["runs"] - x["without_archived_run"]) for x in e.values()) and any(x["identical_inputs"] for x in e.values()))
check("repeated accuracies are close to the archive", all(x["largest_gap"] is None or x["largest_gap"] < 2 for x in e.values()), ", ".join("%s %.2f" % (k, x["largest_gap"]) for k, x in e.items() if x["largest_gap"] is not None))

# ---- 7. corrected scaling changes only the constant columns
AU, RC, _ = RP.old_programs(P)
D = AU.C.load_task("adult_n20")
constant = units.info["adult__safe"]["constant_columns"]
x = D["Xte"].clone()
x[:, constant] = 0.
rest = [j for j in range(x.shape[1]) if j not in constant]
check("corrected scaling: six columns, all other values unchanged, largest value below 100", len(constant) == 6 and torch.equal(x[:, rest], D["Xte"][:, rest]) and float(x.abs().max()) < 100)

# ---- 8. clean labels of the small Fashion-MNIST task against the original label file
raw = P / "data_cache/FashionMNIST/raw/train-labels-idx1-ubyte"
if raw.exists():
    labels = np.frombuffer(raw.read_bytes(), dtype=np.uint8, offset=8).astype(np.int64)
    subset = np.random.RandomState(0).choice(60000, 3000, replace=False)
    with np.load(P / RP.FASHION / "outputs/main/dataset_cache/fashion_n20.npz") as z:
        y = z["ytr"]
    r = np.random.RandomState(123)
    flip = r.rand(len(y)) < .2
    back = y.copy()
    back[flip] = (y[flip] - r.randint(1, 10, flip.sum())) % 10
    check("the noise of Fashion-MNIST is undone correctly", np.array_equal(back, labels[subset]), "%d of %d labels were wrong" % ((back != y).sum(), len(y)))

# ---- 9. a changed file is found
copy = WORK / "changed"
shutil.copytree(CELLS, copy, ignore=shutil.ignore_patterns("*.json.tmp*"))
f = next(p for p in copy.iterdir() if p.is_dir()) / "runs.jsonl"
f.write_bytes(f.read_bytes().replace(b"0.9", b"0.8", 1))
broken = CO.Units(copy).broken                                              # version 6: named in .broken (the comparison then ends with exit code 2)
found = any("changed or missing" in x for faults in broken.values() for x in faults)
check("a changed result file is refused", found)


# version 8: a done.json that holds [] and a malformed array (logits with one dimension) of a real unit fail the check of that unit
# (named in .broken; the comparison then ends with exit code 2), never a traceback
def odd(tag, change):
    d = WORK / tag
    shutil.copytree(CELLS, d, ignore=shutil.ignore_patterns("*.json.tmp*"))
    change(d / target)
    return CO.Units(d).broken.get(target)


def flat(folder):
    a = next(r for r in units.rows[target] if "test" in r["logits"] and "train" in r["logits"])["logits"]["test"]["array"]
    with np.load(folder / "arrays.npz") as z:
        x = {n: z[n] for n in z.files}
    x[a] = x[a][:, 0]
    np.savez_compressed(folder / "arrays.npz", **x)
    (folder / "done.json").write_text(json.dumps({n: RP.sha(folder / n) for n in ("runs.jsonl", "arrays.npz", "info.json")}), encoding="utf-8", newline="\n")


target = next(u for u, rr in units.rows.items() if u not in ("adult__old", "stream__old", "stream__safe") and any("test" in r["logits"] and "train" in r["logits"] for r in rr))
try:
    seen = odd("odd_done", lambda f: (f / "done.json").write_text("[]", encoding="utf-8", newline="\n")), odd("odd_arrays", flat)
except Exception as e:                                                         # noqa: BLE001  a traceback is the failure that this check finds
    seen = ("%s: %s" % (type(e).__name__, e), None)
check("v8: a done.json holding [] and logits with one dimension fail the check of their unit, never a traceback", isinstance(seen[0], list) and any("not readable" in x for x in seen[0]) and seen[1], str(seen)[:300])


# version 9: a run of a real unit whose test logits are stored but whose test accuracy is missing fails the check of its unit in
# repeat.py (it was skipped: the accuracy was compared with the logits only if it was there) and in compare.py; the unchanged units pass
# (the check "v8: the repeated units pass" above is the accepted case)
def no_accuracy(folder):
    rows = [json.loads(x) for x in (folder / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
    r = next(r for r in rows if "test" in r["logits"] and RP.values(r) is not None)
    for n in ("test_acc", "accuracy"):
        r["result"].pop(n, None)
    (folder / "runs.jsonl").write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in rows), encoding="utf-8", newline="\n")
    (folder / "done.json").write_text(json.dumps({n: RP.sha(folder / n) for n in ("runs.jsonl", "arrays.npz", "info.json")}), encoding="utf-8", newline="\n")


try:
    faults = odd("v9_no_accuracy", no_accuracy)
    direct = RP.check_unit(WORK / "v9_no_accuracy" / target, target, limit=not units.info[target]["complete"], thorough=True)
except Exception as e:                                                         # noqa: BLE001
    faults, direct = "%s: %s" % (type(e).__name__, e), None
check("v9: stored test logits without the test accuracy fail the check of the unit (repeat.py and compare.py), never skipped",
      isinstance(faults, list) and isinstance(direct, list) and any("test_acc is missing although its logits are stored" in x for x in direct) and any("missing" in x for x in faults), str((faults, direct))[:300])


# version 9.1: check_unit() of the supervisor on real units: choices of another form and an arrays file that is not an
# archive give the fault "not checkable" (version 9b: AttributeError and a crash of the supervisor), a run that completed without its logits
# fails the check; the unchanged units pass (the check "v8: the repeated units pass" above is the accepted case)
def direct_check(tag, change):
    d = WORK / tag
    shutil.copytree(CELLS, d, ignore=shutil.ignore_patterns("*.json.tmp*"))
    change(d / target)
    (d / target / "done.json").write_text(json.dumps({n: RP.sha(d / target / n) for n in ("runs.jsonl", "arrays.npz", "info.json")}), encoding="utf-8", newline="\n")
    return RP.check_unit(d / target, target, limit=not units.info[target]["complete"], thorough=True)


def choices_list(folder):
    x = json.loads((folder / "info.json").read_text(encoding="utf-8"))
    x["choices"] = []
    (folder / "info.json").write_text(json.dumps(x, sort_keys=True), encoding="utf-8", newline="\n")


def no_logits(folder):
    rows = [json.loads(x) for x in (folder / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
    next(r for r in rows if RP.needed_logits(r))["logits"] = {}
    (folder / "runs.jsonl").write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in rows), encoding="utf-8", newline="\n")


seen = {}
for tag, change in (("v91_choices_list", choices_list), ("v91_garbage_arrays", lambda f: (f / "arrays.npz").write_bytes(b"not an archive of arrays\n")), ("v91_no_logits", no_logits)):
    try:
        seen[tag] = direct_check(tag, change)
    except Exception as e:                                                     # noqa: BLE001  an exception is the failure that this check finds
        seen[tag] = "%s: %s" % (type(e).__name__, e)
check("v9.1: fields and arrays of another form give 'not checkable' in check_unit, never an exception; a run without its logits fails",
      all(isinstance(v, list) for v in seen.values()) and any("not checkable" in x for x in seen["v91_choices_list"]) and any("not checkable" in x for x in seen["v91_garbage_arrays"])
      and any("lack the logits that they must keep" in x for x in seen["v91_no_logits"]), str(seen)[:400])
# version 9.1: every real repeated run of the search experiment has the phase, setting and seed of its archived run (the identity
# that compare.py now checks), and the real logits that each run must keep are there (accepted cases of the refusals in test_compare.py)
found = []
CO.equality(units, A, found)
check("v9.1 and v9.3: real repeated runs have the identity of their archived runs and keep exactly the logits of their inventory",
      not [x for x in found if "phase, setting or seed" in x or "are missing" in x] and all(set(RP.needed_logits(r)) == set(r["logits"]) for rr in units.rows.values() for r in rr)
      and any(RP.needed_logits(r) == ("held",) for r in units.rows.get("search__digits__n20", [])), str(found)[:300])


# version 9.3: a real run that is marked as diverged but keeps its logits fails the check of its unit (version 9.2 accepted it);
# the unchanged units pass (the check above, exact inventory)
def stale(folder):
    rows = [json.loads(x) for x in (folder / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
    x = next(r for r in rows if RP.needed_logits(r) == ("test", "train"))
    x["result"] = dict(x["result"], diverged=True)
    (folder / "runs.jsonl").write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows), encoding="utf-8", newline="\n")


try:
    stale_faults = direct_check("v93_stale_logits", stale)
except Exception as e:                                                         # noqa: BLE001
    stale_faults = "%s: %s" % (type(e).__name__, e)
check("v9.3: a real diverged run that keeps its logits fails the check of its unit, never a traceback",
      isinstance(stale_faults, list) and any("may not keep" in x for x in stale_faults), str(stale_faults)[:300])
print("%d passed, %d failed" % (count["PASS"], count["FAIL"]))
sys.exit(count["FAIL"] > 0)
