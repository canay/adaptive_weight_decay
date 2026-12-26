"""Read only. Which archived experiments scaled a column that is constant in the training rows by 1e-8, and which test rows does it reach?

  python repeats/scaling_scan.py <project folder> <output json>

factorial: the archived function runner.data_for of the execution that the paper reports (MC007), for every data set, size and seed (noise does
not change the features). held_back: the same for the earlier execution that was held back because of this scaling.
18 task variants: the stored copies of the experiment with strong baselines (the breadth experiment used the same split and scaling).
first table: common6.load_task for its six tasks. search: the archived loader (safe rule). recipe experiment: its own loader if it has one.
Positive controls: adult_n20 must show six constant columns and 31 test rows; the execution that was held back must show six data versions
(168 of its 2,520 runs, the number in the paper).
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

P, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
FACTORIAL = dict(factorial=P / "experiments/2026-09-04_equal_update_budget_factorial", held_back=P / "experiments/2026-09-04_equal_update_budget_factorial_held_back")
SEARCH = P / "experiments/2026-09-04_method_specific_search"
STRONG = P / "experiments/2026-08-26_locked_confirmatory_matrix"


def look(x, xt):
    x, xt = np.asarray(x, dtype=np.float64), np.asarray(xt, dtype=np.float64)
    constant = np.flatnonzero(x.max(0) == x.min(0))
    far = np.abs(xt) > 1e3
    return dict(train=len(x), test=len(xt), constant_columns=constant.tolist(), test_rows_reached=int(far.any(1).sum()), columns_reached=np.flatnonzero(far.any(0)).tolist(),
                largest_test_value=float(np.abs(xt).max()), largest_train_value=float(np.abs(x).max()), outside_constant_columns=bool(far[:, np.setdiff1d(np.arange(x.shape[1]), constant)].any()))


def part(name):
    out = {}
    if name in FACTORIAL:
        sys.path.insert(0, str(FACTORIAL[name] / "src"))
        import runner as R
        for d in ("adult", "bank", "digits", "phoneme", "spambase", "qsar", "waveform", "mfeat", "satimage"):
            for size in ("full", "half"):
                for s in range(10, 15):
                    (x, _, xt, _, _), _, meta = R.data_for(dict(dataset=d, size=size, noise=0., seed=s))
                    out["%s %s s%d" % (d, size, s)] = dict(look(x.numpy(), xt.numpy()), recorded=meta["zero_variance_features"])
    if name == "strong":
        for f in sorted((STRONG / "outputs/main/dataset_cache").glob("*.npz")):
            with np.load(f) as z:
                out[f.stem] = look(z["Xtr"], z["Xte"])
    if name == "table":
        sys.path.insert(0, str(P / "code"))
        import run_experiments_audit as A
        A.C.DATA_DIR, A.C.DIGITS_NPZ = str(P / "replication_package/data"), str(P / "replication_package/data/digits.npz")
        for t in A.MAIN_TASKS:
            D = A.C.load_task(t)
            out[t] = look(D["Xtr"].numpy(), D["Xte"].numpy())
    if name == "search":
        sys.path.insert(0, str(SEARCH / "src"))
        import data as B
        for d in ("adult", "bank", "digits", "phoneme", "spambase", "qsar", "waveform", "mfeat", "satimage"):
            with np.load(SEARCH / "inputs" / (d + "_train.npz")) as z, np.load(SEARCH / "inputs" / (d + "_test.npz")) as w:
                keys = [k for k in z.files if z[k].ndim == 2], [k for k in w.files if w[k].ndim == 2]
                x, xt, _ = B.standardize(z[keys[0][0]].astype(np.float64), w[keys[1][0]].astype(np.float64))
            out[d] = look(x, xt)
    return out


if len(sys.argv) > 3:
    print(json.dumps(part(sys.argv[3])))
    sys.exit(0)
result = {}
for name in ("factorial", "held_back", "strong", "table", "search"):                       # one process per archive, because their modules have the same names
    r = subprocess.run([sys.executable, __file__, str(P), str(OUT), name], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr[-2000:]
    result[name] = json.loads(r.stdout.strip().splitlines()[-1])
control = result["strong"]["adult_n20"]
assert len(control["constant_columns"]) == 6 and control["test_rows_reached"] == 31, control
assert sum(bool(x["test_rows_reached"]) for x in result["held_back"].values()) == 6
OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
for name, x in result.items():
    hit = {k: v for k, v in x.items() if v["test_rows_reached"]}
    print("%s: %d data versions, %d with constant training columns, %d with test rows reached" % (name, len(x), sum(bool(v["constant_columns"]) for v in x.values()), len(hit)))
    for k, v in hit.items():
        print("   %-22s constant %2d  reached columns %-24s test rows %3d of %5d (%.2f%%)  largest %.1e%s" % (k, len(v["constant_columns"]), v["columns_reached"], v["test_rows_reached"], v["test"], 100 * v["test_rows_reached"] / v["test"], v["largest_test_value"], "  ALSO OUTSIDE" if v["outside_constant_columns"] else ""))
