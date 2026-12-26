"""Check 3 before the lock: the new training core with the archived data, seeds and settings against the archived factorial results (MC007,
the execution with the safe scaling that the paper reports).

  python check_archive.py <project root> <output json> [seeds]

Exact: features, labels and mini-batches (SHA-256 values stored in the archive). The initial weights are the same numbers apart from the
rounding of the last bit (check_init_rounding.py). Compared: test accuracy, test loss, the lambda path of A and B, and the interaction.
Small differences are expected, because the archive was made on another machine with PyTorch 2.8.0 on Linux."""
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import core

PRJ, OUT = Path(sys.argv[1]), Path(sys.argv[2])
SEEDS = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "10").split(",")]
E = PRJ / "experiments/2026-09-04_equal_update_budget_factorial/verified_main"
ARMS = {"fixed1": "fixed", "ctrlA": "A", "ctrlB": "B", "adadecay": "AdaDecay", "awd": "AWD", "swd": "SWD", "cwd": "CWD"}
h = lambda b: hashlib.sha256(b).hexdigest()
core.setup()
rows, t0 = [], time.time()
for d in ("qsar", "digits", "mfeat", "spambase", "waveform", "phoneme", "satimage", "adult", "bank"):
    with np.load(E / "inputs" / (d + "_full.npz")) as z:
        X, y, Xt, yt, k = z["Xtr"].astype(np.float64), z["ytr"].astype(np.int64), z["Xte"].astype(np.float64), z["yte"].astype(np.int64), int(z["n_class"])
    n, steps = len(y), math.ceil(len(y) / 128)
    for seed in SEEDS:
        order = np.random.RandomState(110000 + seed).permutation(n)
        for noise in (0.0, .2):
            rs = np.random.RandomState(120000 + seed)
            flip, inc = rs.rand(n) < noise, rs.randint(1, k, n)
            yn = y.copy()
            yn[flip] = (y[flip] + inc[flip]) % k
            x, yo = X[order], yn[order].copy()
            mu, sd = x.mean(0), np.where(np.ptp(x, axis=0) == 0, 1., x.std(0) + 1e-8)
            x, xt = ((x - mu) / sd).astype(np.float32), ((Xt - mu) / sd).astype(np.float32)
            J = core.batches(n, steps * 30, 60000 + seed)
            for old, rule in ARMS.items():
                rec = json.loads((E / "outputs/main/cells" / ("%s__full__n%d__%s__online__s%d.json" % (d, round(noise * 100), old, seed))).read_text(encoding="utf-8"))
                assert (h(x.tobytes()), h(yo.tobytes()), h(J.numpy().tobytes())) == (
                    rec["data"]["features_sha256"], rec["data"]["noisy_labels_sha256"], rec["minibatches_sha256"]), (d, seed, noise, old)
                r = core.train(torch.from_numpy(x), torch.from_numpy(yo), k, dict(rule=rule, lr=.003, strength=core.PUBLISHED[rule]), J, 40000 + seed, steps)
                z = core.logits(x.shape[1], k, (64, 32), r["theta"], torch.from_numpy(xt))
                right = int((z.argmax(1).numpy() == yt).sum())
                row = dict(data_set=d, seed=seed, noise=noise, rule=rule, correct=right, n=len(yt), archive_correct=round(rec["row"]["test_acc"] * len(yt)),
                           loss=float(F.cross_entropy(z, torch.from_numpy(yt))), archive_loss=rec["row"]["test_loss"], same_bits=h(r["theta"].numpy().tobytes()) == rec["parameter_sha256"])
                if rule in "AB":
                    row["path_gap"] = float(np.abs(r["trace"][:, 1] - [w["lambda_applied"] for w in rec["trace"]]).max())
                rows.append(row)
    print("%-9s %4.0f s" % (d, time.time() - t0), flush=True)


def gamma(what):
    v = {}
    for r in rows:
        v.setdefault((r["data_set"], r["noise"], r["rule"]), []).append(100 * r[what] / r["n"])
    m = {q: np.mean(x) for q, x in v.items()}
    lead = lambda d, p: np.mean([m[d, p, a] for a in "AB"]) - np.mean([m[d, p, b] for b in ("AdaDecay", "AWD", "SWD", "CWD")])
    return [lead(d, .2) - lead(d, 0.0) for d in dict.fromkeys(r["data_set"] for r in rows)]


gap = np.array([100 * (r["correct"] - r["archive_correct"]) / r["n"] for r in rows])
out = dict(runs=len(rows), seeds=SEEDS, features_labels_minibatches_identical=True, identical_accuracy=int((gap == 0).sum()), identical_parameters=sum(r["same_bits"] for r in rows), mean_gap_points=float(gap.mean()), mean_absolute_gap_points=float(np.abs(gap).mean()),
           largest_gap_points=float(np.abs(gap).max()), standard_error_of_mean_gap=float(gap.std(ddof=1) / math.sqrt(len(gap))), median_relative_loss_gap=float(np.median([abs(r["loss"] / r["archive_loss"] - 1) for r in rows])),
           largest_path_gap=max(r.get("path_gap", 0) for r in rows), interaction_new=float(np.mean(gamma("correct"))), interaction_archive=float(np.mean(gamma("archive_correct"))),
           gap_by_rule={a: round(float(np.mean([g for g, r in zip(gap, rows) if r["rule"] == a])), 3) for a in ARMS.values()}, rows=rows)
OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
print({k: v for k, v in out.items() if k != "rows"})
