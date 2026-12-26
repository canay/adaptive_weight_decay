"""Read the finished repeat units (repeats/repeat.py) and write the report of protocol Section 16.

  python repeats/compare.py --project <project folder> --cells <folder with the units> --out <new folder> [--stage d4] \
      --freeze <LOCK.json> --lock-sha256 <published digest> --image-digest configs/container.sha256      (a production comparison)
  python repeats/compare.py ... [--partial] [--fixture]                                              (a trial; a test of this program)

1. Archive: every repeated run beside its archived row; the interaction and the predeclared comparisons of the factorial and the search
   experiment from archived and from repeated values; changed selections. A difference of more than 0.5 points in the mean interaction is
   the stop rule: the program writes the file STOP into the run folder (the supervisor then starts no further unit) and ends with exit
   code 3.
2. Calibration: logit scale, confidence, negative log-likelihood, calibration error before and after temperature scaling, agreement with
   correct and with corrupted training labels, the gap that would be expected without memorisation.
3. Corrected scaling. Task adult_n20: archived values, repeat with the old scaling, repeat with the corrected scaling; the archived statistics
   programs are run with the archived rows (control) and with the corrected rows. Electricity stream: the same three versions.

--stage d4 reads only the units of D4 (factorial and search experiment) and makes part 1 for them; run_repeats.py calls it on the complete
D4 before any unit of D5 or D6 starts.

What "meets the archive" means (the tolerances of this program): the archived comparisons of the factorial and the search experiment are
reproduced from the archived runs within 1e-12 (mean, raw p, bootstrap interval); every repeated Electricity run with the old scaling
equals its archived prequential accuracy within 1e-9 (the mandatory control); the archived statistics programs give their archived files
again from the archived rows, every value within a relative 1e-9 (absolute 1e-12); and the mean interaction of D4 lies within 0.5 points
of the archive (stop rule). A missing or unmet control and archived statistics that cannot be reproduced end with exit code 4, after the
report is written.

Version 6: the repeat of Adult with the old scaling is a control per source (first table 195 runs, breadth 60,
strong baselines 45; every run matched one to one): its mean test accuracy lies within 0.5 points of the archived mean of the same runs
(exactly 0.5 meets it), and the largest difference of one run is reported beside it; each archived statistics program also runs with the
old-scaling rows, so that "old scaling minus archive" and "corrected minus old scaling" (same software) are reported apart. The archived
files are compared leaf by leaf (the same keys, the same kinds of value); decisions are compared before any numeric closeness; a failing
archived program or a missing file is written into the report (exit code 4). Every unit names the start record of its run folder, if the
folder has one. The 18 Fashion-MNIST constant runs form a group of their own (another preprocessing; a diagnosis).

Exit codes: 0 report written, every control met; 2 missing or shortened units without --partial, or a unit that fails its check (nothing
written); a missing unit with the old scaling (adult__old, stream__old) is a missing control instead (exit code 4 after the report); 3 stop
rule (STOP written; it comes first); 4 a control is missing or not met, or archived statistics cannot be reproduced. Version 8: 2 also for a
start record that is not that of a production run (with --fixture: of a test), for units of different environments or programs, and for a
unit with a field or an array of another form; 3 also for a STOP that is already in the run folder; an archived table or file that cannot be
read is a fault of the control (4 after the report, 3 with STOP), no longer an end before the report.

Version 8: without --partial the start record beside the folder of the units must be that of a production run of Part C
as repeats/run_repeats.py writes it (role "repeats", the lock record with its published digest, the program checksums, the measured container
digest), and every unit must be made by the program named there; the synthetic units of repeats/test_compare.py carry the role
"test of compare.py", which only --fixture accepts, and a comparison with --fixture is never a verification. A file STOP that is already in
the run folder is an unresolved stop: the report is written, it is not a verification, and the exit code is 3. A unit whose fields or arrays
have another form fails its check (exit code 2); an archived table or file that cannot be read is a fault of the control, the report is
written and every comparison that can be made is made. Archived statistics files are compared as typed trees.

Version 9: a production comparison (without --partial and --fixture, at both stages) needs the lock record
itself (--freeze), its published digest given independently on the command line (--lock-sha256) and the file of pinned container digests
(--image-digest); the lock record must have that digest and be the one of the start record, and it must list unchanged every program of this
folder and of src/ (the check of run_repeats.py); the file of pinned digests must be the one of the start record, and its line of f06_cpu.sif
must equal the container this comparison runs in (F06_IMAGE) and the container of the start record; the programs of this folder and src/run.py,
the environment and the archived inputs must equal those of the start record, and every unit must come from the environment of this
comparison; otherwise exit code 2 and nothing is compared. --fixture checks none of this and is never a verification. results.json names
`corrected_values_replace_archived`, true only with `verified`. Every measurement that an archived statistics program reads must
be given by a repeated Adult run that did not diverge (a unit without it fails its check), each archived row of adult_n20 is replaced
completely (the columns that name the run keep their archived text, every other column is taken from the repeat or left empty, so that no
archived value survives in a corrected row), a diverged run of the strong baselines is refused before their program runs, and both scalings
must hold exactly the archived runs of adult_n20. The archived interaction and every repeat are computed and guarded one by one, so that one repeat that cannot be
computed keeps every other difference and every STOP. Only a newly chosen candidate may lack its archived run; a missing archived
development or evaluation run is a fault, and the complete search experiment must hold all 4,428 archived development runs and all 540
archived evaluation runs (exit code 4 after the report, 3 with STOP). The source of every run fits its unit, the method of a
stream run is known, the search choices are present and agree with the runs, logits are finite; a STOP already in the run folder comes
before every refusal (exit code 3, a short report is written); stage d4 reads no archived table of D5 or D6.

Version 9.1: every interaction is built only from its six online arms, and the interaction, E1, E2 and E4
are computed and guarded one by one, so that a missing auxiliary result (a replayed run, the constant 1, CPR) makes only the comparison that
needs it unavailable (a fault) and never hides a computable STOP. Every run keeps the logits of its source, phase and completion
state (repeat.needed_logits; otherwise the unit fails its check, exit code 2), and the calibration interaction is computed only if every group
holds its expected runs (10 or 3; 1,080 and 324), otherwise reported with the counts. The Electricity control and the Adult control
match the logical keys (stream or task, method, strength, seed) one to one, both scalings, no key twice; the search experiment must hold the
distinct identities (phase, setting, seed) of the metadata of every archived cell, each once. A STOP that is already in the run
folder is kept byte for byte (a new stop is named only in the report).

Version 9.2: the report of every comparison goes outside the run folder, into <run>.comparisons/ beside it
(run_repeats.py: d4_comparison_<nn>; jobs/partcrun6.slurm: comparison_all_<nn>); a comparison whose --out lies inside a run folder that holds
a STOP writes nothing at all and ends with exit code 3, so that the stopped run folder stays unchanged byte for byte.

Version 9.3: within a unit every run has a distinct logical key (per source: factorial set,
size, noise, arm, control, seed; search arm and seed, development also the hyperparameters; the tables their columns), the redundant fields
agree (set, size and noise of the setting with the unit name, arm and seed of the record with the setting, phase with the source), and every
choice of the search holds exactly the seeds 31, 32 and 33 with its hyperparameters; otherwise the unit is malformed (exit code 2). known()
never overwrites a shared key, and the own-choice version removes all three archived-choice runs of a changed arm. Every run
keeps exactly the logits of its inventory (repeat.needed_logits; a run that failed or diverged keeps none, a valtuned run its whole held-out
grid), and the calibration leaves out a failed or diverged run independently of its arrays.

Everything is descriptive. The predeclared results of the archived experiments stay as they are. Accuracy, confidence and calibration error
are printed in percentage points.
"""
import argparse
import csv
import datetime
import hashlib
import importlib.util
import itertools
import json
import math
import os
import platform
import re
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import repeat as RP

OURS, BASE, BINS = ("ctrlA", "ctrlB"), ("adadecay", "awd", "swd", "cwd"), 15
SMALL = "adult_n20"
D4 = ("factorial", "search")                                                  # the units of D4; D5 and D6 start only after the complete D4 met the archive
SEARCH_ARCHIVED = dict(development=18 * 246, archived_choice=18 * 30)        # version 9: archived runs of the complete search experiment (4,428 and 540)
NAMES = {"fixed1": "constant 1", "none": "no decay", "ctrlA": "A", "ctrlB": "B", "ctrlBpp": "B+", "adadecay": "AdaDecay", "awd": "AWD", "swd": "SWD", "cwd": "CWD", "cpr_native": "CPR", "cpr_all": "CPR, all parameters"}
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
mean = lambda v: float(np.mean(list(v)))


# ---------------------------------------------------------------------------------------------- measures
def log_softmax(z):
    z = np.asarray(z, dtype=np.float64)
    z = z - z.max(1, keepdims=True)
    return z - np.log(np.exp(z).sum(1, keepdims=True))


def nll(z, y):
    return float(-log_softmax(z)[np.arange(len(y)), y].mean())


def measures(z, y):
    z = np.asarray(z, dtype=np.float64)
    confidence, ok = np.exp(log_softmax(z)).max(1), z.argmax(1) == y
    b = np.clip(np.ceil(confidence * BINS).astype(int) - 1, 0, BINS - 1)                          # bins are open below and closed above, as in the archived function
    n, c, a = (np.bincount(b, w, BINS) for w in (None, confidence, ok))
    centred = z - z.mean(1, keepdims=True)
    return dict(accuracy=float(ok.mean()), confidence=float(confidence.mean()), over=float(confidence.mean() - ok.mean()), nll=nll(z, y), ece=float(np.abs(a - c).sum() / len(y)),
                scale=float(math.sqrt((centred ** 2).mean())), bins=[n.tolist(), c.tolist(), a.tolist()])


def temperature(z, y):
    """one divisor for all logits; minimises the negative log-likelihood of these labels"""
    z = np.asarray(z, dtype=np.float64)
    r = minimize_scalar(lambda u: nll(z * math.exp(-u), y), bounds=(math.log(.02), math.log(100)), method="bounded", options=dict(xatol=1e-5))
    return math.exp(r.x)


def crosswise(z, y):
    """temperature of each half of the test rows (even and odd positions), used for the other half"""
    even, scaled, used = np.arange(len(y)) % 2 == 0, np.asarray(z, dtype=np.float64).copy(), []
    for fit, use in ((even, ~even), (~even, even)):
        t = temperature(z[fit], y[fit])
        scaled[use] /= t
        used.append(t)
    return scaled, math.sqrt(used[0] * used[1])


def training(z, observed, clean, k, test_accuracy):
    """agreement with the training labels; expected: the gap of a network that treats training rows like test rows and spreads its errors evenly"""
    guess, wrong = z.argmax(1), observed != clean
    share, hit = float(wrong.mean()), guess == observed
    out = dict(observed=float(hit.mean()), wrong_share=share, correct_rows=float(hit[~wrong].mean()), gap=float(hit.mean()) - test_accuracy,
               expected_gap=(1 - share) * test_accuracy + share * (1 - test_accuracy) / (k - 1) - test_accuracy)
    if wrong.any():
        out.update(memorised=float(hit[wrong].mean()), true_label=float((guess == clean)[wrong].mean()))
    return out


# ---------------------------------------------------------------------------------------------- statistics of the archived experiments
def contrast(x, seed, draws=20000):
    """mean, exact sign-flip p value and bootstrap interval as in the archived programs (nine data sets)"""
    x = np.asarray(x, dtype=float)
    signs = np.array(list(itertools.product([-1., 1.], repeat=len(x))))
    boot = x[np.random.default_rng(seed).integers(0, len(x), size=(draws, len(x)))].mean(1)
    return dict(values=x.tolist(), mean=float(x.mean()), p=float(np.mean(np.abs((signs * x).mean(1)) >= abs(x.mean()) - 1e-14)), interval=np.quantile(boot, [.025, .975]).tolist())


def gates(rows, floor=.005, alpha=.05):
    top = 0.
    for rank, i in enumerate(sorted(range(len(rows)), key=lambda i: rows[i]["p"])):
        top = max(top, min(1., (len(rows) - rank) * rows[i]["p"]))
        rows[i].update(p_holm=top, passed=bool(rows[i]["mean"] >= floor and top < alpha))
    return rows


def gamma(value, ours, theirs):
    """per data set: lead of the first group over the second with noise minus the lead without noise; value(arm, set, noise)"""
    lead = lambda d, n: mean(value(a, d, n) for a in ours) - mean(value(a, d, n) for a in theirs)
    return [lead(d, .2) - lead(d, 0.) for d in RP.SETS]


# ---------------------------------------------------------------------------------------------- input
ENVIRONMENT = ("python", "numpy", "torch", "machine", "system")
HASHES = ("parameter_sha256", "initial_parameters_sha256", "minibatches_sha256")
word = lambda v: isinstance(v, str) and v != ""
whole = lambda v: isinstance(v, int) and not isinstance(v, bool)
real = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
# version 8: the fields of the setting of a run that this program reads, per source, with their kind
NEEDS = dict(factorial=("dataset", "size", "noise", "control"), development=("dataset", "noise", "hp"), archived_choice=("dataset", "noise", "hp"), own_choice=("dataset", "noise", "hp"),
             table=("task", "method", "lr", "lam0"), breadth=("task", "method", "lam0"), strong=("task", "method"), fashion=("task", "method"), stream=("stream", "method", "lam0"))
FIELD = dict(dataset=word, size=word, task=word, method=word, stream=word, control=word, noise=real, lr=lambda v: v is None or real(v), lam0=lambda v: v is None or real(v),
             hp=lambda v: isinstance(v, dict))                                # version 9: the hyperparameters of a search run are a dictionary
# version 9: the sources of the runs of each kind of unit (repeat.py), and the methods of the Electricity stream that this program names
SOURCES = dict(factorial=("factorial",), search=("development", "archived_choice", "own_choice"), table=("table",), fashion=("fashion", "breadth"), adult=("table", "breadth", "strong"),
               stream=("stream",))
STREAM_METHODS = ("fixed", "ctrl", "adadecay_default", "adadecay_regime")
# version 9: the measurements that are read from a run that did not diverge, per source: by this program (accuracy, calibration
# error, training accuracy) and by the archived statistics programs (first table, analyze_audit.py: test_acc, test_ece, gap, lam_final; breadth,
# analyze_q1.py: test_acc; strong baselines, analyze_confirmatory.py: test_acc, test_ece, train_acc, gap, all finite). Every archived run that did
# not diverge has them (measured 2026-12-20 on the archive: 0 of 10,000 runs lack one; the 90 valtuned runs of the breadth table have no training
# accuracy, which no program reads)
MEASURED = dict(factorial=("test_acc", "test_ece", "train_acc"), development=("accuracy", "ece", "train_accuracy"), archived_choice=("accuracy", "ece", "train_accuracy"),
                own_choice=("accuracy", "ece", "train_accuracy"), table=("test_acc", "test_ece", "gap", "lam_final"), breadth=("test_acc",), strong=("test_acc", "test_ece", "train_acc", "gap"),
                fashion=("test_acc",), stream=("prequential_acc",))
finite = lambda v: real(v) and math.isfinite(v)
SEEDS_EVALUATION = (31, 32, 33)                                               # version 9.2: the evaluation seeds of every choice of the search
# version 9.2: the logical key of a run within its unit, per source (measured unique in the archive: 2,520 factorial runs and
# 4,968 search runs); two runs with distinct record keys and the same logical key make the unit malformed (exit code 2)
LOGICAL = dict(factorial=lambda r, s: (s["dataset"], s["size"], s["noise"], r["arm"], s["control"], r["seed"]), development=lambda r, s: (r["arm"], json.dumps(s["hp"], sort_keys=True), r["seed"]),
               archived_choice=lambda r, s: (r["arm"], r["seed"]), own_choice=lambda r, s: (r["arm"], r["seed"]), table=lambda r, s: (s["task"], s["method"], s["lr"], r["seed"], s["lam0"]),
               breadth=lambda r, s: (s["task"], s["method"], s["lam0"], r["seed"]), strong=lambda r, s: (s["task"], s["method"], r["seed"]), fashion=lambda r, s: (s["task"], s["method"], r["seed"]),
               stream=lambda r, s: (s["stream"], s["method"], s["lam0"], r["seed"]))


def agrees(unit, r, s):
    """version 9.2: the redundant fields of a run of the factorial or the search experiment agree: the set, the size and the noise
    of its setting are those of its unit (factorial__<set>__<size>__n<noise>, search__<set>__n<noise>), the arm and the seed of the record are
    those of its setting where the setting names them, and the phase of the setting fits the source (development or evaluation)"""
    name = unit.split("__")
    if len(name) != (4 if r["source"] == "factorial" else 3):
        return False
    if s["dataset"] != name[1] or "n%d" % round(100 * s["noise"]) != name[-1] or r["source"] == "factorial" and s["size"] != name[2]:
        return False
    if s.get("arm", r["arm"]) != r["arm"] or s.get("seed", r["seed"]) != r["seed"]:
        return False
    return "phase" not in s or (s["phase"] == "development") == (r["source"] == "development")


def choice_faults(info, rows):
    """version 9: the choices of a complete search unit are present and agree with its runs: one choice <set>__n<noise>__<arm> for
    every arm of the runs with the archived choice (three runs each, with the archived hyperparameters), `changed` true exactly when the own
    choice differs from the archived one, and three runs with the own hyperparameters for every changed choice and for no other"""
    choices, prefix = info.get("choices"), info["unit"][len("search__"):] + "__"
    if not isinstance(choices, dict) or not choices:
        return ["info.json: the complete search unit has no choices"]
    runs = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["source"] != "development":
            runs[r["source"]][r["arm"]].append((r["setting"]["hp"], r["seed"]))
    faults = []
    if set(choices) != {prefix + a for a in runs["archived_choice"]}:
        faults.append("info.json: the choices do not name the arms of the runs with the archived choice: %s" % sorted(set(choices) ^ {prefix + a for a in runs["archived_choice"]})[:4])
    for k, x in sorted(choices.items()):
        arm = k[len(prefix):]
        if not (k.startswith(prefix) and "own" in x and "archived" in x) or x["changed"] != (x["own"] != x["archived"]):
            faults.append("info.json: the choice %s has another form, or `changed` does not say whether the own choice differs" % k)
            continue
        archived, own = runs["archived_choice"].get(arm, []), runs["own_choice"].get(arm, [])
        # version 9.2: exactly the evaluation seeds 31, 32 and 33, each once (three runs with seeds 31, 32, 31 passed before)
        if sorted(seed for _, seed in archived) != list(SEEDS_EVALUATION) or any(hp != x["archived"] for hp, _ in archived):
            faults.append("%s: the runs with the archived choice are not the seeds 31, 32 and 33 with the archived hyperparameters" % k)
        if sorted(seed for _, seed in own) != (list(SEEDS_EVALUATION) if x["changed"] else []) or any(hp != x["own"] for hp, _ in own):
            faults.append("%s: the runs with the own choice are not the seeds 31, 32 and 33 with the own hyperparameters of a changed choice (or none)" % k)
    return faults + ["runs with the own choice of the arm %s have no choice" % a for a in sorted(runs["own_choice"]) if prefix + a not in choices]


def unit_faults(info, rows):
    """version 8: the fields of info.json and of the runs that this program reads exist and have the expected kind; a unit with a
    missing field or a field of another kind fails its check (exit code 2) instead of ending the comparison with a traceback. Version 9: the source of every run fits the kind of its unit, the method of a stream run is one that this program names,
    every value of a run is a finite number, every measurement that is read from a run that did not diverge is there (MEASURED), and a complete
    search unit has its choices, which agree with its runs (choice_faults); only a search unit has choices"""
    faults, env, choices, logical = [], info.get("environment"), info.get("choices", {}), Counter()
    if not (word(info.get("unit")) and whole(info.get("runs")) and word(info.get("program")) and isinstance(env, dict) and all(n in env for n in ENVIRONMENT)):
        faults.append("info.json lacks unit, runs, program or environment (%s), or one of them has another kind" % ", ".join(ENVIRONMENT))
    if not isinstance(choices, dict) or not all(isinstance(x, dict) and isinstance(x.get("changed"), bool) for x in choices.values()):
        faults.append("info.json: the choices have another form")
    kind = info["unit"].split("__")[0] if word(info.get("unit")) else None
    if kind != "search" and isinstance(choices, dict) and choices:
        faults.append("info.json: a unit of the kind %s has choices" % kind)
    for r in rows:
        s, parts = r.get("setting") if isinstance(r, dict) else None, r.get("logits") if isinstance(r, dict) else None
        if not (isinstance(s, dict) and word(r.get("id")) and word(r.get("source")) and r["source"] in NEEDS and word(r.get("key")) and word(r.get("arm")) and whole(r.get("seed"))
                and all(n in s and FIELD[n](s[n]) for n in NEEDS[r["source"]]) and (r.get("result") is None or isinstance(r["result"], dict))
                and isinstance(parts, dict) and all(isinstance(p, dict) and word(p.get("array")) for p in parts.values())):
            faults.append("%s: a field of the run is missing or has another kind" % (r.get("id") if isinstance(r, dict) else "a run that is not a record"))
            continue
        if r["source"] not in SOURCES.get(kind, ()):                          # version 9
            faults.append("%s: a run of the source %s in a unit of the kind %s" % (r["id"], r["source"], kind))
        if r["source"] == "stream" and s["method"] not in STREAM_METHODS:     # version 9: it was a dictionary lookup without a guard
            faults.append("%s: the stream method %r is not one of %s" % (r["id"], s["method"], ", ".join(STREAM_METHODS)))
        v = RP.values(r)
        if v is not None and not all(x is None or finite(x) for x in v.values()):
            faults.append("%s: a value of the run is not a finite number" % r["id"])
        lacking = [n for n in MEASURED[r["source"]] if not finite(r["result"].get(n))] if v is not None else []
        if lacking:                                                           # version 9: no run that did not diverge lacks a value that is read
            faults.append("%s: the run did not diverge but lacks a measurement that is read: %s" % (r["id"], ", ".join(lacking)))
        if r["source"] in ("breadth", "stream") and not real(s["lam0"]) or r["source"] == "stream" and not real((r["result"] or {}).get("prequential_acc")):
            faults.append("%s: the strength or the prequential accuracy is not a number" % r["id"])
        if r["source"] in ("factorial", "development", "archived_choice", "own_choice") and not (isinstance(r.get("hashes"), dict) and all(word(r["hashes"].get(n)) for n in HASHES) and isinstance(r.get("data"), dict)):
            faults.append("%s: the checksums or the data record of the run are missing" % r["id"])
        if r["source"] in ("factorial", "development", "archived_choice", "own_choice") and word(info.get("unit")) and not agrees(info["unit"], r, s):     # version 9.2
            faults.append("%s: the setting does not agree with the run or its unit (set, size, noise, arm, seed or phase)" % r["id"])
        logical[(r["source"],) + LOGICAL[r["source"]](r, s)] += 1
    twice = sorted((k for k, n in logical.items() if n > 1), key=str)        # version 9.2: distinct record keys never hide a repeated run
    faults += ["the logical key %s appears %d times (a run twice, never overwritten)" % (k, logical[k]) for k in twice[:3]]
    if not faults and kind == "search" and info.get("complete") is True:     # version 9: the choices of a complete search unit
        faults += choice_faults(info, rows)
    return faults[:5]


def array_faults(folder, unit, rows):
    """version 8: the arrays that the calibration reads (test and training rows of a run, held-out rows of a development run) have
    a usable form: logits with at least one row and two classes, labels of the same length, and the labels that index the logits whole numbers
    from 0 to the number of classes minus one. A malformed array fails the check of its unit (exit code 2) instead of ending the comparison.
    Version 9: the logits are also finite numbers (an infinite or missing logit fails the check)"""
    if unit in ("adult__old", "stream__old", "stream__safe"):                # the calibration reads no logits of these units
        return []
    need = []
    for r in rows:
        x = r["logits"]
        if "test" in x and "train" in x:
            need += [(r["id"], x["test"], ("observed",), ()), (r["id"], x["train"], (), ("observed", "clean"))]
        if r["source"] == "development" and "held" in x:
            need.append((r["id"], x["held"], ("observed", "clean"), ()))
    faults = []
    if need:
        with np.load(Path(folder) / "arrays.npz") as z:
            for i, part, indexing, plain in need:
                try:
                    v = z[part["array"]]
                    bad = v.ndim != 2 or v.shape[0] < 1 or v.shape[1] < 2
                    if not bad and not (np.issubdtype(v.dtype, np.floating) and bool(np.isfinite(v).all())):     # version 9
                        bad = "logits that are not finite numbers"
                    for n in () if bad else indexing + plain:
                        y = z[part[n]]
                        bad = bad or y.ndim != 1 or len(y) != len(v) or n in indexing and (not np.issubdtype(y.dtype, np.integer) or int(y.min()) < 0 or int(y.max()) >= v.shape[1])
                except (KeyError, TypeError, ValueError, IndexError) as e:
                    bad = "%r" % e
                if bad:
                    faults.append("%s: arrays of another form%s" % (i, ": " + bad if isinstance(bad, str) else ""))
    return faults[:5]


class Units:
    def __init__(self, cells, kinds=None, program=None):
        """kinds: read only the units of these kinds (all if None); program (version 8): the sha256 of repeat.py that the start record
        names, which every unit must name"""
        self.rows, self.info, self.cells, faults = {}, {}, Path(cells), {}
        wanted = {u for u in RP.all_units() if kinds is None or u.split("__")[0] in kinds}
        start = self.cells.resolve().parent / "start.json"                    # version 6: every unit names the start record of its run folder
        self.start = RP.sha(start) if start.is_file() else None
        for p in sorted(self.cells.iterdir()):
            if (p / "done.json").exists() and (kinds is None or p.name in wanted):
                try:
                    self.info[p.name], self.rows[p.name] = RP.read_unit(p)
                    if not isinstance(self.info[p.name].get("complete"), bool) or not isinstance(self.rows[p.name], list):    # version 7
                        raise ValueError("info.json has no field complete of the kind bool, or the runs are not a list")
                except (OSError, ValueError, KeyError, TypeError, AttributeError) as x:     # version 6: an unreadable unit fails its check (exit code 2), never a crash
                    self.info.pop(p.name, None), self.rows.pop(p.name, None)
                    faults[p.name] = ["not readable: %r" % x]
                    continue
                try:                                                          # version 8: a malformed field or array fails the check, never a crash
                    faults[p.name] = (RP.check_unit(p, p.name, limit=not self.info[p.name]["complete"], program=program, start=self.start)
                                      or unit_faults(self.info[p.name], self.rows[p.name]) or array_faults(p, p.name, self.rows[p.name]))
                except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, EOFError, zipfile.BadZipFile) as x:
                    faults[p.name] = ["not checkable: %r" % x]
        self.broken = {u: f[:3] for u, f in faults.items() if f}             # version 6: a unit that fails its check stops with exit code 2 (it was an assertion)
        self.missing = sorted(wanted - set(self.rows))
        self.short = sorted(u for u in self.rows if not self.info[u]["complete"])

    def arrays(self, unit):
        return np.load(self.cells / unit / "arrays.npz")

    def of(self, *kinds):
        return [(u, r) for u, rows in self.rows.items() if u.split("__")[0] in kinds for r in rows]


def table_rows(path, key):
    with open(path, encoding="utf-8", newline="") as f:
        return {key(r): r for r in csv.DictReader(f)}


def number(x):
    return None if x in ("", None) else float(x)


class Unread(dict):
    """version 8: an archived table that cannot be read; it holds no row, and every lookup in it fails as a missing archived row"""

    def __init__(self, why):
        super().__init__()
        self.why = why

    def __missing__(self, key):
        raise KeyError("the archived table cannot be read: %s" % self.why)


def identity(s, arm, seed, development):
    """version 9.1: the identity of a run of the search experiment: phase (development or evaluation), set, noise, arm,
    hyperparameters and seed (s: the setting of a repeated run or the cell of an archived run)"""
    return (development, s["dataset"], round(100 * s["noise"]), arm, json.dumps(s.get("hp"), sort_keys=True), seed)


class MissingRun(KeyError):
    """version 9: an archived run of the search experiment that must exist is missing: every development run and every run with the
    archived choice has its archived run; only a newly chosen candidate (a run with the own choice) may lack one"""


class Archive:
    """archived values of one run: test_acc, test_ece, train_acc; for the two follow-up experiments also the checksums. Version 8:
    a table that cannot be read is named in `unread` and stays empty; the comparison then goes on, and every value that needs it is a fault of
    the control (exit code 4 after the report, 3 with STOP). Version 9: tables=False (the comparison of D4) reads none of the archived
    tables of D5 and D6; the follow-up experiments of D4 read their archived runs one by one"""

    def __init__(self, P, tables=True):
        self.P, self.unread, self.cells = P, [], {}                          # cells: version 9.1, the metadata of the archived search cells read so far
        for name, path, key in (("table", "results/audit_rerun_20260623/raw_runs.csv", lambda r: (r["task"], r["method"], float(r["lr"]), int(r["seed"]), number(r["lam0"]))),
                                ("breadth", "results/q1_suite_20260625/q1_raw.csv", lambda r: (r["name"], r["method"], float(r["lam0"]), int(r["seed"]))),
                                ("strong", RP.STRONG + "/outputs/main/confirmatory_raw.csv", lambda r: (r["dataset"], r["arm"], int(r["seed"]))),
                                ("stream", "results/streaming_drift_20260623/streaming_raw.csv", lambda r: (r["stream"], r["method"], float(r["lam0"]), int(r["seed"]))),
                                ("fashion", RP.FASHION + "/outputs/main/architecture_raw.csv", lambda r: (r["dataset"], r["arm"], int(r["seed"])))):
            if not tables:                                                    # version 9: not read, so never a fault of D4
                setattr(self, name, Unread("not read in the comparison of D4"))
                continue
            try:
                setattr(self, name, table_rows(P / path, key))
            except READABLE + (csv.Error,) as x:
                self.unread.append("%s: %s: %s" % (path, type(x).__name__, str(x)[:200]))
                setattr(self, name, Unread(path))

    def get(self, r):
        s = r["setting"]
        if r["source"] == "factorial":
            p = json.loads((self.P / RP.FACTORIAL / "verified_main/outputs/main/cells" / (r["key"] + ".json")).read_text(encoding="utf-8"))
            return {n: p["row"][n] for n in ("test_acc", "test_ece", "train_acc")}, p
        if r["source"] in ("development", "archived_choice", "own_choice"):
            f = self.P / RP.SEARCH / "outputs/main/cells" / (r["key"] + ".json")
            if not f.exists():                                                # version 9: only a newly chosen candidate lacks its archived run
                if r["source"] == "own_choice":
                    return None, None
                raise MissingRun("the archived %s run %s is missing" % (r["source"], r["key"]))
            p = json.loads(f.read_text(encoding="utf-8"))
            self.cells[f.stem] = p["cell"]
            m = p["metrics"]
            return None if m is None else dict(test_acc=m["accuracy"], test_ece=m["ece"], train_acc=m["train_accuracy"]), p
        return self.table_values(r)

    def search_identities(self):
        """version 9.1: {"development"/"evaluation": set of identities} of every archived run of the search experiment, read from
        the metadata of every archived cell (the cells that get() read are not read again)"""
        out = defaultdict(set)
        for f in sorted((self.P / RP.SEARCH / "outputs/main/cells").glob("*.json")):
            cell = self.cells.get(f.stem) or json.loads(f.read_text(encoding="utf-8"))["cell"]
            out["development" if cell["phase"] == "development" else "evaluation"].add(identity(cell, cell["arm"], cell["seed"], cell["phase"] == "development"))
        return out

    def table_values(self, r):
        s = r["setting"]
        if r["source"] == "table":
            q = self.table[s["task"], s["method"], s["lr"], r["seed"], s["lam0"]]
        elif r["source"] == "breadth":
            q = self.breadth[s["task"], s["method"], float(s["lam0"]), r["seed"]]
        elif r["source"] == "stream":
            return dict(test_acc=float(self.stream[s["stream"], s["method"], float(s["lam0"]), r["seed"]]["prequential_acc"]), test_ece=None, train_acc=None), None
        elif r["source"] == "strong":
            q = self.strong[s["task"], s["method"], r["seed"]]
        else:
            q = self.fashion[s["task"], s["method"], r["seed"]]
        return {n: number(q.get(n)) for n in ("test_acc", "test_ece", "train_acc")}, None


# ---------------------------------------------------------------------------------------------- part 1
def equality(units, archive, faults=None):
    """differences between repeated and archived runs, one line per source; the corrected scaling is left out. Version 8: an
    archived file that is missing or cannot be read is a fault of the control (exit code 4 after the report), counted per source, never a
    crash; the comparisons and the stop rule are still made wherever they can be. Version 9: only a run with the own choice (a newly
    chosen candidate) may lack its archived run; a missing archived development run or run with the archived choice is a fault, counted per
    source, and the complete search experiment (18 complete units) must hold all 4,428 development runs and all 540 runs with the archived choice
    with their archived runs (exit code 4 after the report, 3 with STOP)."""
    groups, faults, unread, missing, held, wrong = defaultdict(list), [] if faults is None else faults, defaultdict(int), defaultdict(int), defaultdict(list), defaultdict(int)
    for u, r in units.of("factorial", "search", "table", "fashion", "adult", "stream"):
        if u in ("adult__safe", "stream__safe"):
            continue
        # version 6: the 18 Fashion-MNIST constant runs use another preprocessing than their archived runs (population instead of
        # sample standard deviation); they form a group of their own, a diagnosis, never a difference of the software environment alone
        group = (r["source"] + ", other preprocessing (diagnosis)" if u.startswith("fashion") and r["source"] == "breadth" else r["source"], u.split("__")[0])
        try:                                                                # version 8: every read of the archived run is guarded,
            old, full = archive.get(r)                                      # also its checksums and values (the fields of the unit were checked)
            if full is None and old is None:                                # a newly chosen candidate has no archived evaluation run
                groups[group].append(None)
                continue
            new = RP.values(r)
            same = None
            if full is not None:
                # selected_indices_sha256 is a checksum over the bytes of the row numbers; their integer width differs between Windows and Linux. The
                # features and both label vectors are compared instead.
                part = lambda d: {n: v for n, v in d.items() if n != "selected_indices_sha256"}
                same = full["minibatches_sha256"] == r["hashes"]["minibatches_sha256"] and part(full["data"]) == part(r["data"])
            entry = dict(state=(old is None) == (new is None), inputs=same, initial=None if full is None else full["initial_parameters_sha256"] == r["hashes"]["initial_parameters_sha256"], parameters=None if full is None else full["parameter_sha256"] == r["hashes"]["parameter_sha256"],
                         **({} if old is None or new is None else {n: None if old[n] is None or new[n] is None else 100 * (new[n] - old[n]) for n in old}))
        except MissingRun:                                                  # version 9
            missing[r["source"]] += 1
            continue
        except READABLE:
            unread[r["source"]] += 1
            continue
        if full is not None and r["source"] in SEARCH_ARCHIVED:             # version 9.1: the identity of the archived run, from its metadata
            c = full["cell"]
            held[r["source"]].append(identity(c, c["arm"], c["seed"], c["phase"] == "development"))
            wrong[r["source"]] += held[r["source"]][-1] != identity(r["setting"], r["arm"], r["seed"], r["source"] == "development")
        groups[group].append(entry)
    out = {}
    for (source, kind), all_rows in sorted(groups.items()):
        rows = [x for x in all_rows if x is not None]
        a = np.array([x["test_acc"] for x in rows if x.get("test_acc") is not None])
        e = np.array([x["test_ece"] for x in rows if x.get("test_ece") is not None])
        out["%s (%s)" % (source, kind)] = dict(runs=len(all_rows), without_archived_run=len(all_rows) - len(rows), same_state=sum(x["state"] for x in rows), identical_inputs=None if not rows or rows[0]["inputs"] is None else sum(x["inputs"] for x in rows),
                                               identical_initial_weights=None if not rows or rows[0]["initial"] is None else sum(x["initial"] for x in rows), identical_final_weights=None if not rows or rows[0]["parameters"] is None else sum(x["parameters"] for x in rows), identical_accuracy=int((np.abs(a) < 1e-9).sum()),
                                               mean_gap=mean(a) if len(a) else None, mean_absolute_gap=mean(np.abs(a)) if len(a) else None, largest_gap=float(np.abs(a).max()) if len(a) else None,
                                               mean_ece_gap=mean(e) if len(e) else None, largest_ece_gap=float(np.abs(e).max()) if len(e) else None)
    faults += ["the archived files of %d runs of the source %s cannot be read" % (n, s) for s, n in sorted(unread.items())]
    faults += ["the archived runs of %d runs of the source %s are missing (only a run with the own choice may lack its archived run)" % (n, s) for s, n in sorted(missing.items())]
    faults += ["%d runs of the source %s do not have the phase, setting or seed of their archived run" % (n, s) for s, n in sorted(wrong.items()) if n]     # version 9.1
    if sum(u.startswith("search") and u not in units.short for u in units.rows) == 18:      # version 9: the complete search experiment
        # version 9.1: distinct identities of archived runs (phase, setting, seed), not successful reads, and exactly those of the
        # metadata of every archived cell, each once
        faults += ["the search experiment holds %d runs of the source %s with their archived run instead of %d" % (len(set(held[s])), s, n) for s, n in SEARCH_ARCHIVED.items() if len(set(held[s])) != n]
        try:
            expected = archive.search_identities()
        except READABLE as x:
            faults.append("the metadata of the archived search cells cannot be read: %s: %s" % (type(x).__name__, str(x)[:200]))
        else:
            for s, phase in (("development", "development"), ("archived_choice", "evaluation")):
                if len(expected[phase]) != SEARCH_ARCHIVED[s]:
                    faults.append("the archived search cells hold %d runs of the phase %s instead of %d" % (len(expected[phase]), phase, SEARCH_ARCHIVED[s]))
                c = coverage(held[s], expected[phase])
                if not c["exact"]:
                    faults.append("the runs of the source %s are not the archived runs of the phase %s one to one%s" % (s, phase, shown_coverage(c, "")))
    return out


def parts(named):
    """version 9.1: every part (the interaction, E1, E2, E4) is computed and guarded on its own: {name: value} of the parts that
    can be computed, and under `unavailable` {name: reason} of the others (a result that the part needs is missing or cannot be read)"""
    out = {}
    for name, make in named:
        try:
            out[name] = make()
        except READABLE as x:
            out.setdefault("unavailable", {})[name] = "%s: %s" % (type(x).__name__, str(x)[:200])
    return out


def factorial_tests(index):
    """index[set, size, noise, arm, control, seed] -> test accuracy; the predeclared comparisons and the mean interaction. Version 9.1: the interaction is built only from the six online arms it needs (rules A and B against the four baselines, every size and
    seed); E1 and E2 are computed on their own, so that a missing replayed result takes only E2 with it. The numbers are those of version 9"""
    sizes, seeds = ("full", "half"), range(10, 15)
    value = lambda arm, d, n, control="online": mean(index[d, z, n, arm, control, s] for z in sizes for s in seeds)
    return parts((("interaction", lambda: contrast(gamma(value, OURS, BASE), 260904)),
                  ("E1", lambda: gates([dict(name="%s minus %s" % (NAMES[a], NAMES[b]), **contrast(gamma(value, (a,), (b,)), 260904)) for a in OURS for b in BASE])),
                  ("E2", lambda: gates([dict(name="%s: online minus replayed path" % NAMES[a], **contrast([mean(value(a, d, n) - value(a, d, n, "replay") for n in (0., .2)) for d in RP.SETS], 260904))
                                        for a in OURS]))))


def search_tests(index):
    """version 9.1: the interaction from the six arms it needs, E4 (which also needs CPR and the constant 1) on its own"""
    value = lambda arm, d, n: mean(index[d, n, arm, s] for s in (31, 32, 33))
    return parts((("interaction", lambda: contrast(gamma(value, OURS, BASE), 2609049)),
                  ("E4", lambda: gates([dict(name="%s minus %s" % (NAMES[a], NAMES[b]), **contrast(gamma(value, (a,), (b,)), 2609049)) for a in OURS for b in BASE + ("cpr_native", "fixed1")]))))


def known(runs, key, read):
    """version 9.1: {key: value} of the runs whose value can be read; a run without it (diverged, missing or unreadable archived
    file) is left out, so that only a part that needs it becomes unavailable (a missing archived run is a fault of equality()). Version 9.2: a key that two runs share is never overwritten: it is left out, so that every part that needs it becomes unavailable (the
    unit check already refuses such a unit with exit code 2; this is the second guard)"""
    out, seen, twice = {}, set(), set()
    for _, r in runs:
        k = key(r)
        twice |= {k} & seen
        seen.add(k)
        try:
            v = read(r)
        except READABLE:
            continue
        if v is not None:
            out[k] = v
    for k in twice:
        out.pop(k, None)
    return out


def reproduced(written, made):
    """do the archived comparisons follow again from the archived runs (mean, raw p and bootstrap interval within 1e-12)?"""
    return len(written) == len(made) and all(abs(x["mean"] - y["mean"]) <= 1e-12 and abs(x["p_raw"] - y["p"]) <= 1e-12 and (x["p_raw"] < .05) == (y["p"] < .05)     # version 7: the bound is met
                                             and np.allclose(x["bootstrap95"], y["interval"], atol=1e-12) for x, y in zip(written, made))


READABLE = (OSError, ValueError, KeyError, TypeError, AttributeError)        # version 7: what a missing or malformed archived file raises


def followups(units, archive, faults=None):
    """faults: list that receives the archived comparisons that cannot be reproduced from the archived runs. Version 7: an
    archived file that is missing or cannot be read, or a repeated run without values, is a fault of the control (exit code 4 after the report),
    never a crash; the stop rule is decided wherever the interaction can be computed. Version 9: the archived interaction and every
    repeated version are computed and guarded one by one; a repeated version that cannot be computed (a run without values) is named among the
    faults and in `not_computed`, and every other version, difference and stop is still computed, so that a computable STOP is never lost (exit
    code 3 before 4). Without the archived interaction no difference can be computed (the experiment is not compared). Version 9.1: within every version the interaction, E1, E2 and E4 are computed and guarded on their own (parts()), from the results that
    can be read (known()); a missing auxiliary result (a replayed run of the factorial experiment, the constant 1 or CPR of the search
    experiment) makes only the comparison that needs it unavailable (a fault), never the interaction and its stop."""
    out, faults = {}, [] if faults is None else faults

    def experiment(name, versions, written_of, pick):
        """versions: (name, function) pairs, the archive first; each function returns the parts of one version"""
        x = out[name] = {}
        for version, make in versions:
            try:
                x[version] = make()
            except READABLE as e:                                             # parts() and known() guard every read; kept as a last guard
                x[version] = dict(unavailable=dict(interaction="%s: %s" % (type(e).__name__, str(e)[:200])))
            for part, why in sorted(x[version].pop("unavailable", {}).items()):
                if part == "interaction" and version == "archive":
                    faults.append("the %s experiment cannot be compared with its archive: the archived interaction cannot be computed: %s" % (name, why))
                    x["error"] = why
                elif part == "interaction":
                    x.setdefault("not_computed", {})[version] = why
                    faults.append("the %s experiment: the interaction of the %s cannot be computed: %s" % (name, version.replace("_", " "), why))
                else:
                    x.setdefault("unavailable", {}).setdefault(version, {})[part] = why
                    faults.append("the %s experiment: %s of the %s cannot be computed: %s" % (name, part, version.replace("_", " "), why))
            if version != "archive" and "interaction" not in x[version]:
                del x[version]
        try:
            written = written_of()
        except READABLE as e:
            x["archive_reproduced"] = False
            faults.append("the archived decision file of the %s experiment cannot be read: %s: %s" % (name, type(e).__name__, str(e)[:200]))
            return
        try:
            made = pick(x["archive"])
        except KeyError:                                                      # an archived comparison that cannot be computed is named above
            x["archive_reproduced"] = False
            return
        x["archive_reproduced"] = reproduced(written, made)
        if not x["archive_reproduced"]:
            faults.append("the archived comparisons of the %s experiment cannot be reproduced from its archived runs" % name)

    runs = units.of("factorial")
    if len(runs) == 2520:
        k = lambda r: (r["setting"]["dataset"], r["setting"]["size"], r["setting"]["noise"], r["arm"], r["setting"]["control"], r["seed"])
        experiment("factorial", (("archive", lambda: factorial_tests(known(runs, k, lambda r: archive.get(r)[0]["test_acc"]))),
                                 ("repeat", lambda: factorial_tests(known(runs, k, lambda r: RP.values(r)["test_acc"])))),
                   lambda: (lambda w: w["E1_primary"] + w["E2_primary"])(json.loads((archive.P / RP.FACTORIAL / "verified_main/analysis/decision.json").read_text(encoding="utf-8"))),
                   lambda check: check["E1"] + check["E2"])
    runs = [(u, r) for u, r in units.of("search") if r["source"] != "development"]
    whole = [u for u in units.rows if u.startswith("search") and u not in units.short]
    if len(whole) == 18:
        k = lambda r: (r["setting"]["dataset"], r["setting"]["noise"], r["arm"], r["seed"])
        value = lambda source: known([x for x in runs if x[1]["source"] == source], k, lambda r: RP.values(r)["test_acc"])

        def own():
            """version 9: the runs with the archived choice where the choice did not change, and the runs with the own choice.
            Version 9.1: a run with the archived choice that a changed choice replaces is left out even if the run with the own choice has no
            value (then the parts that need it are unavailable; an archived-choice value never stands in for an own choice). Version 9.2: all three archived-choice entries of a changed arm (set, noise, arm) are removed before its own results go in, also
            when the own-choice runs do not hold the seeds 31, 32 and 33 (a seed of the archived choice never survived beside them)"""
            replaced = {k(r)[:3] for _, r in runs if r["source"] == "own_choice"}
            merged = {key: v for key, v in value("archived_choice").items() if key[:3] not in replaced}     # tuple keys: never dict(x, **y)
            merged.update(value("own_choice"))
            return search_tests(merged)
        experiment("search", (("archive", lambda: search_tests(known([x for x in runs if x[1]["source"] == "archived_choice"], k, lambda r: archive.get(r)[0]["test_acc"]))),
                              ("repeat_archived_choice", lambda: search_tests(value("archived_choice"))), ("repeat_own_choice", own)),
                   lambda: json.loads((archive.P / RP.SEARCH / "analysis/decision.json").read_text(encoding="utf-8"))["E4_primary"], lambda check: check["E4"])
        choices = {c: x for u in whole for c, x in units.info[u].get("choices", {}).items()}
        out["search"]["selections"] = dict(total=len(choices), changed={c: x for c, x in choices.items() if x.get("changed")})
    for name, x in out.items():
        if "error" in x:
            continue
        for n in [n for n in x if n.startswith("repeat")]:                  # repeat, repeat_archived_choice, repeat_own_choice
            x["difference_" + n] = 100 * (x[n]["interaction"]["mean"] - x["archive"]["interaction"]["mean"])
            x["stop_" + n] = not within(x["difference_" + n])                # version 7: exactly 0.5 points meets the stop rule
    return out


# ---------------------------------------------------------------------------------------------- part 2
def calibration(units):
    """one record per repeated run with logits of the test rows"""
    out = []
    for u in units.rows:
        kind = u.split("__")[0]
        if u in ("adult__old", "stream__old", "stream__safe"):                # the first only serves the comparison of accuracies; the stream keeps no logits
            continue
        with units.arrays(u) as z:
            get = lambda r, part, what: z[r["logits"][part][what]]
            held, lacking = {}, {}
            for r in units.rows[u]:
                if r["source"] == "development":                            # version 8: a development run without held-out logits is
                    k = (r["arm"], json.dumps(r["setting"]["hp"], sort_keys=True))  # recorded with its reason
                    if "held" in r["logits"] and "held" in RP.needed_logits(r):     # version 9.2: only a run that completed
                        held[k] = r
                    else:
                        lacking[k] = "the development run has no held-out logits (%s)" % ("it diverged" if RP.values(r) is None else "none stored")
            for r in units.rows[u]:
                # version 9.2: a run that failed or diverged is left out independently of its arrays (stale logits never count)
                if "test" not in r["logits"] or "train" not in r["logits"] or "train" not in RP.needed_logits(r):
                    continue
                t, y = get(r, "test", "array"), get(r, "test", "observed")
                m = measures(t, y)
                row = dict(unit=u, id=r["id"], kind=kind, source=r["source"], arm=r["arm"], seed=r["seed"], control=r["setting"].get("control"), lam0=r["setting"].get("lam0"), lr=r["setting"].get("lr"), **m)
                row["task"] = r["setting"]["dataset"] + " " + r["setting"]["size"] if kind == "factorial" else r["setting"]["dataset"] if kind == "search" else r["setting"]["task"]
                row["noise"] = r["setting"]["noise"] if kind in ("factorial", "search") else .2 * row["task"].endswith("_n20")
                scaled, row["T_cross"] = crosswise(t, y)
                s = measures(scaled, y)
                row.update(nll_cross=s["nll"], ece_cross=s["ece"], over_cross=s["over"], bins_cross=s["bins"])
                k = (r["arm"], json.dumps(r["setting"].get("hp"), sort_keys=True))
                h = held.get(k) if kind == "search" else None
                if kind == "search" and h is None:                          # version 8
                    row["held_missing"] = lacking.get(k, "no development run with these settings")
                if h is not None:
                    for name, labels in (("held", "observed"), ("held_clean", "clean")):
                        row["T_" + name] = temperature(get(h, "held", "array"), get(h, "held", labels))
                        s = measures(t / row["T_" + name], y)
                        row.update({"nll_" + name: s["nll"], "ece_" + name: s["ece"], "over_" + name: s["over"]})
                w = get(r, "train", "array")
                row.update({"train_" + n: v for n, v in training(w, get(r, "train", "observed"), get(r, "train", "clean"), t.shape[1], m["accuracy"]).items()})
                out.append(row)
    return out


MEASURES = ("accuracy", "confidence", "over", "scale", "nll", "ece", "T_cross", "nll_cross", "ece_cross", "T_held", "nll_held", "ece_held", "T_held_clean", "ece_held_clean",
            "train_observed", "train_correct_rows", "train_memorised", "train_true_label", "train_gap", "train_expected_gap")


def average(rows, names=MEASURES):
    """mean over the runs of a task first, then over the tasks; temperatures as geometric means"""
    by = defaultdict(list)
    for r in rows:
        by[r["task"]].append(r)
    out = {}
    for n in names:
        v = [[x[n] for x in rr if x.get(n) is not None] for rr in by.values()]
        v = [x for x in v if x]
        if v:
            out[n] = math.exp(mean(mean(np.log(x)) for x in v)) if n.startswith("T_") else mean(mean(x) for x in v)
    out["runs"] = len(rows)
    return out


def curve(rows, which="bins"):
    """reliability curve of a group: share of the rows, mean confidence and accuracy per bin"""
    n, c, a = np.sum([r[which] for r in rows], axis=0)
    return [dict(bin=i, share=float(n[i] / n.sum()), confidence=float(c[i] / n[i]), accuracy=float(a[i] / n[i])) for i in range(BINS) if n[i]]


def label(r):
    if r["lam0"] is not None and r["arm"] == "fixed":
        return "constant %g" % r["lam0"]
    return "A" if r["arm"] == "ctrl" else NAMES.get(r["arm"], r["arm"])


def calibration_tables(rows):
    out = {}
    groups = {"factorial": lambda r: r["kind"] == "factorial" and r["control"] == "online", "search": lambda r: r["source"] == "archived_choice", "table": lambda r: r["source"] == "table" and r["kind"] == "table" or r["unit"] == "adult__safe" and r["source"] == "table" and r["lr"] == .003 and (r["arm"] == "fixed" or r["arm"] == "ctrl" and r["lam0"] == 0),
              "fashion": lambda r: r["kind"] == "fashion"}
    for name, test in groups.items():
        chosen = [r for r in rows if test(r)]
        if not chosen:
            continue
        key = (lambda r: (r["task"], label(r))) if name in ("table", "fashion") else (lambda r: ("noise %g" % r["noise"], label(r)))
        parts = defaultdict(list)
        for r in chosen:
            parts[key(r)].append(r)
        out[name] = {"%s / %s" % k: average(v) for k, v in parts.items()}
        if name in ("table", "fashion"):
            out[name + " curves"] = {"%s / %s" % k: dict(before=curve(v), after=curve(v, "bins_cross")) for k, v in parts.items()}
        else:
            index = defaultdict(list)
            for r in chosen:
                index[r["arm"], r["task"].split()[0], r["noise"]].append(r)
            # version 9.1: the expected runs of every group of the interaction are checked before anything is averaged: 10 different
            # runs (two sizes, five seeds) of every online arm, set and noise in the factorial experiment, 3 (the evaluation seeds) in the search
            # experiment, 1,080 and 324 in all; a group with another number is reported, with the counts, and the interaction is not computed
            # (version 9 checked only that every group had at least one run, so a missing run changed the interaction silently)
            groups, each = [(a, d, n) for a in OURS + BASE for d in RP.SETS for n in (0., .2)], 10 if name == "factorial" else 3
            short = [g for g in groups if len(index[g]) != each or len({(x["task"], x["seed"]) for x in index[g]}) != each]
            if short:
                out[name + " interaction, not computed"] = dict(runs=sum(len(index[g]) for g in groups), expected=each * len(groups), groups_short=len(short),
                                                               first_short=["%s / %s / noise %g: %d runs" % (g[0], g[1], g[2], len(index[g])) for g in short[:3]])
            else:
                names = ("accuracy", "over", "scale", "nll", "ece", "nll_cross", "ece_cross") + (("nll_held", "ece_held") if name == "search" else ())
                # version 8: a measure is contrasted only if every run of the arms of the interaction has it (a diverged development
                # training has no held-out logits); otherwise it is reported as missing, with the number of runs and their reasons
                used = [x for a in OURS + BASE for d in RP.SETS for n in (0., .2) for x in index[a, d, n]]
                have = [m for m in names if all(m in x for x in used)]
                out[name + " interaction"] = {m: contrast(gamma(lambda a, d, n: mean(x[m] for x in index[a, d, n]), OURS, BASE), 260904) for m in have}
                lacking = {m: Counter(x.get("held_missing", "not computed") for x in used if m not in x) for m in names if m not in have}
                if lacking or name == "search":
                    out[name + " interaction, measures missing"] = {m: dict(runs=sum(c.values()), reasons=dict(c)) for m, c in lacking.items()}
    return out


# ---------------------------------------------------------------------------------------------- part 3
def statistics(P, source, rows, folder):
    """run one archived statistics program on a table; the archived statistics of the breadth rows were made without Fashion-MNIST"""
    folder.mkdir(parents=True)
    if source == "breadth":
        rows = [r for r in rows if not r["name"].startswith("fashion")]
    names = list(dict.fromkeys(n for r in rows for n in r))
    target = folder / {"table": "raw_runs.csv", "breadth": "q1_raw.csv", "strong": "confirmatory_raw.csv"}[source]
    with open(target, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=names)
        w.writeheader()
        w.writerows(rows)
    if source == "strong":
        spec = importlib.util.spec_from_file_location("archived_analysis", P / RP.STRONG / "src/analyze_confirmatory.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.RAW, module.OUT = target, folder / "analysis"
        stream, sys.stdout = sys.stdout, open(folder / "log.txt", "w", encoding="utf-8")
        try:
            module.main()
        finally:
            sys.stdout.close()
            sys.stdout = stream
        with open(folder / "analysis/primary_comparisons.csv", encoding="utf-8", newline="") as f:
            return {"%s minus %s" % (NAMES[r["controller"]], NAMES[r["comparator"]]): dict(mean=float(r["mean_paired_difference"]), p_holm=float(r["task_level_wilcoxon_p_holm"]), passed=r["passes_superiority_gate"] == "True") for r in csv.DictReader(f)}
    program = P / "code" / ("analyze_audit.py" if source == "table" else "analyze_q1.py")
    subprocess.run([sys.executable, str(program), "--dir", str(folder)], check=True, stdout=subprocess.DEVNULL)
    return json.loads((folder / ("stats_audit.json" if source == "table" else "stats_q1.json")).read_text(encoding="utf-8"))


def coverage(keys, expected):
    """version 9.1: how the logical keys of the runs of a unit match the expected keys one to one: the keys that appear more than
    once, that are missing and that are not expected; `exact` only if all three are empty (distinct record keys never hide a repeated seed)"""
    seen, expected = Counter(keys), set(expected)
    twice, missing, other = [k for k, n in seen.items() if n > 1], expected - set(seen), set(seen) - expected
    return dict(exact=not (twice or missing or other), duplicated=len(twice), missing=len(missing), unexpected=len(other),
                examples=[str(k) for k in (sorted(twice, key=str) + sorted(missing, key=str) + sorted(other, key=str))[:4]])


def shown_coverage(c, lead="; the runs are not the archived runs one to one"):
    return "" if c is None or c["exact"] else "%s: %d keys twice, %d missing, %d not archived (%s)" % (lead, c["duplicated"], c["missing"], c["unexpected"], ", ".join(c["examples"]))


def stream_part(units, archive):
    """prequential accuracy of every arm on the Electricity stream: archived, repeated with old scaling, corrected. Version 9.1:
    both scalings must hold exactly the archived runs (stream, method, strength, seed), each once; the control with the old scaling is not met
    otherwise, and a corrected unit that does not is a fault (control_faults)"""
    have = {u: units.rows[u] for u in ("stream__old", "stream__safe") if u in units.rows and u not in units.short}
    if "stream__safe" not in have:
        return None
    name = lambda s: "constant %g" % s["lam0"] if s["method"] == "fixed" else {"ctrl": "A", "adadecay_default": "AdaDecay, published", "adadecay_regime": "AdaDecay, strength 1"}[s["method"]]
    arms, unread = defaultdict(lambda: defaultdict(list)), 0
    archived = lambda r: float(archive.stream[r["setting"]["stream"], r["setting"]["method"], float(r["setting"]["lam0"]), r["seed"]]["prequential_acc"])
    for u, rows in have.items():
        for r in rows:
            arms[name(r["setting"])][u].append(r["result"]["prequential_acc"])
            if u == "stream__safe":
                try:                                                        # version 8: an archived row that cannot be read
                    arms[name(r["setting"])]["archive"].append(archived(r))
                except READABLE:
                    unread += 1
    if unread:                                                               # version 8: the archived version is then left out, not shown in part
        for x in arms.values():
            x.pop("archive", None)
    table = {a: {v: dict(mean=mean(x), smallest=min(x), largest=max(x)) for v, x in versions.items()} for a, versions in arms.items()}
    out = dict(arms=table, scaling={u: {k: v for k, v in units.info[u].items() if k in ("constant_columns", "share_of_rows_reached", "largest_value", "largest_value_with_old_scaling")} for u in have}, reading={},
               archive_unread=unread)
    key = lambda r: (r["setting"]["stream"], r["setting"]["method"], float(r["setting"]["lam0"]), r["seed"])
    out["coverage"] = {u: coverage([key(r) for r in rows], [k for k in archive.stream if k[0] == "electricity"]) for u, rows in have.items()}     # version 9.1
    # control (mandatory): the repeat with the old scaling must meet the archived value of every run
    control = None
    if "stream__old" in have:
        gap, missing = [], 0
        for r in have["stream__old"]:
            try:                                                            # version 8: a run without a readable archived value fails the control
                gap.append(abs(r["result"]["prequential_acc"] - archived(r)))
            except READABLE:
                missing += 1
        control = dict(runs=len(gap) + missing, equal=sum(x <= 1e-9 for x in gap), largest_difference=max(gap) if gap else None, archive_unread=missing, coverage=out["coverage"]["stream__old"],
                       met=not missing and all(x <= 1e-9 for x in gap) and out["coverage"]["stream__old"]["exact"])     # version 9.1: one to one
    out["control_old_scaling_meets_archive"] = control
    for v in [v for v in ("archive",) + tuple(have) if table and all(v in x for x in table.values())]:
        constants = {a: x[v]["mean"] for a, x in table.items() if a.startswith("constant")}
        middle = float(np.median(list(constants.values())))
        out["reading"][v] = dict(best_constant=max(constants, key=constants.get), best=max(constants.values()), median=middle, no_decay=constants["constant 0"], A=table["A"][v]["mean"],
                                 A_minus_best=table["A"][v]["mean"] - max(constants.values()), A_minus_adadecay={a: table["A"][v]["mean"] - table[a][v]["mean"] for a in table if a.startswith("AdaDecay")})
    return out


def leaves(x, path=()):
    """every leaf of a JSON value with its path; version 7: an empty dictionary or list is a leaf of its own. Version 8: only used to count the values of a file; the path is the tuple of keys, so that two places are never counted as one"""
    if isinstance(x, dict) and x:
        for k, v in x.items():
            yield from leaves(v, path + (k,))
    elif isinstance(x, list) and x:
        for i, v in enumerate(x):
            yield from leaves(v, path + (i,))
    else:
        yield path, x


ADULT_RUNS = dict(table=195, breadth=60, strong=45)                          # runs of each source in the Adult unit (protocol Section 16, D6)
CONTROL_UNITS = ("adult__old", "stream__old")                                # the repeats with the old scaling: mandatory controls of D6


MISSING = object()                                                            # version 8: a place that one side of a comparison lacks


def kind(v):
    return "missing" if v is MISSING else "none" if v is None else "bool" if isinstance(v, bool) else "number" if isinstance(v, (int, float)) else "text" if isinstance(v, str) else type(v).__name__


def same_number(x, y):
    return x == y or x != x and y != y or math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-12)


def place(path):
    """version 8: the name of a place in a JSON value, one part per level joined with "/": a list position as [i]; a key with "~"
    written as "~0", "/" as "~1", a leading "[" as "~2" and the empty key as "~e", so that two different places never get the same name"""
    part = lambda k: "[%d]" % k if isinstance(k, int) else (lambda e: "~e" if e == "" else "~2" + e[1:] if e.startswith("[") else e)(str(k).replace("~", "~0").replace("/", "~1"))
    return "/".join(part(k) for k in path)


def tree(x, y, path=()):
    """version 8: two JSON values compared as typed trees (no flattening): yields (path, x, y) for every place where the kind of
    value differs (also a dictionary against a list, or a place that one side lacks), where one container is empty and the other is not (an
    empty list or dictionary is a value of its own), and where two values or the decisions they carry differ; below a place of another kind the
    places of both sides are named as places of one side only. Keys are compared as they are, never through a joined name"""
    a, b = kind(x), kind(y)
    if a != b:
        yield path, x, y
        for side, z in ((0, x), (1, y)):
            for k, v in (z.items() if isinstance(z, dict) else enumerate(z) if isinstance(z, list) else ()):
                yield from tree(v, MISSING, path + (k,)) if side == 0 else tree(MISSING, v, path + (k,))
    elif a in ("dict", "list"):
        if bool(x) != bool(y):
            yield path, x, y
        if a == "dict":
            for k in sorted(set(x) | set(y), key=lambda k: (type(k).__name__, str(k))):
                yield from tree(x.get(k, MISSING), y.get(k, MISSING), path + (k,))
        else:
            for i in range(max(len(x), len(y))):
                yield from tree(x[i] if i < len(x) else MISSING, y[i] if i < len(y) else MISSING, path + (i,))
    elif verdict(path, x) != verdict(path, y) or (not same_number(x, y) if a == "number" else x != y):
        yield path, x, y


def value_differs(x, y):
    a = kind(x)
    return a != kind(y) or (bool(x) != bool(y) if a in ("dict", "list") else not same_number(x, y) if a == "number" else x != y)


def shown(v):
    """a value as results.json shows it: a place that one side lacks as None, a container by its kind and size"""
    return None if v is MISSING else "%s of %d" % (kind(v), len(v)) if isinstance(v, (dict, list)) else v


def leaf_faults(written, made):
    """version 6: an archived file against the output of its program: the same keys, the same kind of value, and every value equal
    or, for a number, within a relative 1e-9 (absolute 1e-12). Version 7: the decision that a value carries (a p value below .05,
    a pass) is compared first, so that a value within the tolerance on the other side of a threshold is a fault. Version 8: the
    files are compared as typed trees ({"a": [1]} is not {"a": {"0": 1}}; a key with "/" is not a deeper place). Returns the places that
    differ (none: the file is met)."""
    return sorted({place(p) for p, _, _ in tree(written, made)})


P_VALUES = ("p", "p_raw", "p_holm")
CHOICES = ("lam_star", "lam_median", "lam_final_mean", "ctrlB_beats_ctrlA")      # lam_final_mean stays exact, as in version 7 (no tolerance change)


def verdict(path, v):
    """the decision that a value of an archived statistics file carries: p < .05 for a p value, the value itself for a decision field.
    Version 8: path is the tuple of keys; the decision fields are those of the archived files that are compared
    (results/audit_rerun_20260623/stats_audit.json: tests/<test>/p, holm_pooled_confirmatory/<test> and the chosen constants lam_star and
    lam_median; results/q1_suite_20260625/stats_q1.json: tests/<test>/p and the count regime/<regime>/ctrlB_beats_ctrlA; the primary
    comparisons of the strong baselines: p_holm and passed; p_raw as in the decision files of the factorial and the search experiment), and
    every true/false or text value. lam_final_mean is compared exactly, as version 7 did through the part "lam_"."""
    if v is None or v is MISSING or isinstance(v, (dict, list)):              # version 7: an empty container (a value of its own) carries no decision
        return None
    last, first = (path[-1], path[0]) if path else (None, None)
    if last in P_VALUES or isinstance(first, str) and first.startswith("holm"):
        return v < .05 if real(v) else v
    return v if isinstance(v, (bool, str)) or last in CHOICES else None


def differences(before, after):
    """values and decisions that differ between two outputs of one statistics program. Version 6: the decisions are compared on
    every key before any numeric closeness, and a value of one side only is a change. Version 8: compared as typed trees."""
    changed, verdicts = {}, {}
    for p, x, y in tree(before, after):
        if value_differs(x, y):
            changed[place(p)] = [shown(x), shown(y)]
        if verdict(p, x) != verdict(p, y):
            verdicts[place(p)] = [shown(x), shown(y)]
    return dict(sorted(changed.items())), dict(sorted(verdicts.items()))


KEYS = dict(table=("task", "method", "lr", "seed", "lam0"), breadth=("name", "method", "lam0", "seed"), strong=("dataset", "arm", "seed"))   # the columns that name a run


def adult_key(r):
    """the logical key of a run of the task adult_n20 in the archived table of its source (version 9.1: shared by adult_rows and the control)"""
    s = r["setting"]
    return (s["task"], s["method"], r["seed"]) if r["source"] == "strong" else (s["task"], s["method"], s["lr"], r["seed"], s["lam0"]) if r["source"] == "table" else (s["task"], s["method"], float(s["lam0"]), r["seed"])


def adult_rows(rows, source, old):
    """{archived key: corrected row} of one source. Version 9: every archived row of adult_n20 of this source is matched one to one to
    a repeated run (the same set of runs, none twice, none other) and replaced completely: the columns that name the run (KEYS) keep their
    archived text, every other column takes the value of the repeat or stays empty, so that no archived value survives in a corrected row (it
    was dict(archived row, **repeated values), which kept an archived value that the repeat lacked). A run that did not diverge must give every
    measurement that the archived program reads (MEASURED; unit_faults refuses such a unit first); a run of the strong baselines that diverged is
    refused, because their table has no column for divergence and their program needs finite values; a run without a result is refused.
    ValueError names what is missing; it is checked before any statistics program runs."""
    expected, new, lacking = {k for k in old if k[0] == SMALL}, {}, []
    for r in rows:
        if r["source"] != source:
            continue
        q, key = r["result"], adult_key(r)
        if key in new or key not in expected:
            raise ValueError("the run %s of the %s source is not an archived run of %s, or it appears twice" % (r["id"], source, SMALL))
        if not isinstance(q, dict):
            raise ValueError("the run %s of the %s source has no result" % (r["id"], source))
        if RP.values(r) is None:
            if source == "strong":
                raise ValueError("the run %s of the strong baselines diverged; their table has no column for divergence and their program needs finite values" % r["id"])
        elif not all(finite(q.get(n)) for n in MEASURED[source]):
            lacking.append(r["id"])
        new[key] = {n: v if n in KEYS[source] else "" if q.get(n) is None else q[n] for n, v in old[key].items()}
    if lacking:
        raise ValueError("%d runs of the %s source did not diverge but lack a measurement that the archived program reads (%s): %s" % (len(lacking), source, ", ".join(MEASURED[source]), ", ".join(lacking[:5])))
    if set(new) != expected or len(new) != ADULT_RUNS[source]:
        raise ValueError("%d rows of the %s source instead of the %d archived rows of %s" % (len(new), source, ADULT_RUNS[source], SMALL))
    return new


def old_scaling_control(units, archive, have):
    """version 6: per source, every run of the repeat with the old scaling is matched one to one to its
    archived run, and the mean test accuracy lies within 0.5 points of the archived mean (exactly 0.5 meets it). The largest difference of a
    single run is reported beside it. None for every source if the unit is missing."""
    out = {}
    for source, expected in ADULT_RUNS.items():
        if "adult__old" not in have:
            out[source] = None
            continue
        rows = [r for r in have["adult__old"] if r["source"] == source]
        try:                                                                # version 8: an archived row that cannot be read fails the control
            pairs = [((RP.values(r) or {}).get("test_acc"), (archive.get(r)[0] or {}).get("test_acc")) for r in rows]     # version 7: a training that failed has no values
        except READABLE as x:
            out[source] = dict(runs=len(rows), expected=expected, met=False, reason="the archived values of these runs cannot be read: %s: %s" % (type(x).__name__, str(x)[:200]))
            continue
        if len(rows) != expected or any(x is None or y is None for x, y in pairs):
            out[source] = dict(runs=len(rows), expected=expected, met=False, reason="the repeat with the old scaling does not hold every run with an archived accuracy")
            continue
        old = dict(table=archive.table, breadth=archive.breadth, strong=archive.strong)[source]     # version 9.1: matched one to one by the
        c = coverage([adult_key(r) for r in rows], [k for k in old if k[0] == SMALL])              # logical key, not only by the number of runs
        if not c["exact"]:
            out[source] = dict(runs=len(rows), expected=expected, met=False, coverage=c, reason="the repeat with the old scaling does not hold the archived runs one to one" + shown_coverage(c, ""))
            continue
        d = 100 * (math.fsum(x for x, _ in pairs) - math.fsum(y for _, y in pairs)) / len(pairs)
        out[source] = dict(runs=len(rows), expected=expected, repeat_mean=100 * mean(x for x, _ in pairs), archive_mean=100 * mean(y for _, y in pairs), difference_points=d,
                           largest_run_difference=100 * max(abs(x - y) for x, y in pairs), met=within(d))
    return out


def within(d, limit=.5):
    """version 7: a difference in points meets the limit if its size is at most the limit; it is computed in double precision
    and rounded to 1e-9 points before the comparison, so that a difference of exactly 0.5 points that the arithmetic leaves at 0.5000000000000115
    meets it. The scientific limit does not change."""
    return abs(round(d, 9)) <= limit


def written_file(P, source):
    if source != "strong":
        return json.loads((P / {"table": "results/audit_rerun_20260623/stats_audit.json", "breadth": "results/q1_suite_20260625/stats_q1.json"}[source]).read_text(encoding="utf-8"))
    with open(P / RP.STRONG / "analysis/primary_comparisons.csv", encoding="utf-8", newline="") as f:
        return {"%s minus %s" % (NAMES[r["controller"]], NAMES[r["comparator"]]): dict(mean=float(r["mean_paired_difference"]), p_holm=float(r["task_level_wilcoxon_p_holm"]), passed=r["passes_superiority_gate"] == "True") for r in csv.DictReader(f)}


def small_task(units, archive, P):
    """archived, repeated with old scaling, corrected: means per arm, the control of the old scaling, and the archived statistics with the
    archived rows (control), with the old-scaling rows and with the corrected rows. A failing program or a missing file is written into the
    report (version 6), never an exception."""
    have = {u: units.rows[u] for u in ("adult__safe", "adult__old") if u in units.rows and u not in units.short}
    if "adult__safe" not in have:
        return None
    out = dict(scaling={u: {n: v for n, v in units.info[u].items() if n in ("constant_columns", "largest_test_value", "largest_test_value_with_old_scaling")} for u in have}, arms={}, statistics={},
               control_old_scaling_meets_archive=old_scaling_control(units, archive, have))
    name = lambda r: "%s / %s / lr %g / start %s" % (r["source"], r["arm"], r["setting"].get("lr") or .003, r["setting"].get("lam0"))
    out["archive_unread"] = 0
    for u, rows in have.items():
        for r in rows:
            x = out["arms"].setdefault(name(r), {})
            none = dict(test_acc=None, test_ece=None, train_acc=None)           # version 7: a diverged run has no values; it is left out of the means
            x.setdefault(u, []).append(RP.values(r) or none)
            if u == "adult__safe":
                try:                                                        # version 8: an archived row that cannot be read is counted
                    value = archive.get(r)[0] or none                       # and named among the faults (control_faults)
                except READABLE:
                    out["archive_unread"] += 1
                    continue
                x.setdefault("archive", []).append(value)
    out["arms"] = {k: {c: {n: mean(v[n] for v in rows if v[n] is not None) for n in ("test_acc", "test_ece", "train_acc") if any(v[n] is not None for v in rows)} for c, rows in x.items()} for k, x in out["arms"].items()}
    work = Path(tempfile.mkdtemp(prefix="compare_"))
    for source, old in (("table", archive.table), ("breadth", archive.breadth), ("strong", archive.strong)):
        entry = out["statistics"][source] = {}
        try:                                                                  # version 9: the corrected rows are checked before any program
            new = adult_rows(have["adult__safe"], source, old)                # runs; refused rows are a fault of the control (exit code 4 after the report),
        except ValueError as x:                                              # and the control with the archived rows is still made
            new, entry["refused"] = None, str(x)[:300]
        try:
            control = statistics(P, source, list(old.values()), work / (source + "_archive"))
            corrected = None if new is None else statistics(P, source, [new.get(k, v) for k, v in old.items()], work / (source + "_corrected"))     # rows of adult_n20 replaced completely
            written = written_file(P, source)
        except Exception as x:                                               # noqa: BLE001  a failing program is a fault of the control, written into the report
            entry.update(error="%s: %s" % (type(x).__name__, str(x)[:300]), control_equals_written=False, values=0, changed={}, changed_verdicts={})
            continue
        missing = leaf_faults(written, control)
        changed, verdicts = ({}, {}) if corrected is None else differences(control, corrected)
        entry.update(control_equals_written=not missing, values=len(dict(leaves(written))), not_reproduced=missing[:20], changed=changed, changed_verdicts=verdicts)
        if "adult__old" in have:
            try:
                rows_old = adult_rows(have["adult__old"], source, old)
                if new is not None and set(rows_old) != set(new):           # version 9: both scalings hold the same archived runs
                    raise ValueError("the two scalings do not hold the same runs of the %s source" % source)
                older = statistics(P, source, [rows_old.get(k, v) for k, v in old.items()], work / (source + "_old"))
            except Exception as x:                                           # noqa: BLE001
                entry["old_scaling_error"] = "%s: %s" % (type(x).__name__, str(x)[:300])
            else:
                a = differences(control, older)
                entry.update(old_scaling_minus_archive=dict(changed=a[0], changed_verdicts=a[1]))
                if corrected is not None:
                    b = differences(older, corrected)
                    entry.update(corrected_minus_old_scaling=dict(changed=b[0], changed_verdicts=b[1]))
    return out


# ---------------------------------------------------------------------------------------------- output
def grid(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows] + [""]


def show(v, digits=3):
    return "" if v is None else str(v) if isinstance(v, (int, str)) else "%.*f" % (digits, v)


def report(out):
    whole = len(RP.all_units()) if out.get("stage", "all") == "all" else sum(u.split("__")[0] in D4 for u in RP.all_units())
    t = ["# Repeats of archived experiments (protocol Section 16)%s" % ("" if out.get("stage", "all") == "all" else ": D4 before D5 and D6"), "",
         "Units: %d of %d; runs stored as records: %d; trainings: %d (the development trainings inside the archived table program are not stored). %s" % (
        out["units"], whole, out["runs"], out["trainings"], "" if out["complete"] else "**INCOMPLETE: " + ", ".join(out["missing"][:6]) + " ...**"), "", "## 1. Repeated and archived runs", ""]
    names = ("runs", "without_archived_run", "same_state", "identical_inputs", "identical_initial_weights", "identical_final_weights", "identical_accuracy", "mean_gap", "mean_absolute_gap", "largest_gap", "mean_ece_gap", "largest_ece_gap")
    t += grid(["source"] + [n.replace("_", " ") for n in names], [[k] + [show(x[n]) for n in names] for k, x in out["equality"].items()])
    for name, x in out["followups"].items():
        t += ["### %s experiment" % name.capitalize(), ""]
        if "error" in x:                                                     # version 7; version 9.1: the archived interaction
            t += ["NOT COMPARED: the archived interaction cannot be computed (%s)." % x["error"], ""]
            continue
        versions = [n for n in ("archive", "repeat", "repeat_archived_choice", "repeat_own_choice") if n in x]
        t += grid(["version", "mean interaction (points)", "95% interval", "p", "difference", "stop"], [[n.replace("_", " "), show(100 * x[n]["interaction"]["mean"]), "%.2f to %.2f" % tuple(100 * v for v in x[n]["interaction"]["interval"]), show(x[n]["interaction"]["p"], 4), show(x.get("difference_" + n)), "STOP" if x.get("stop_" + n) else ""] for n in versions])
        for family in ("E1", "E2", "E4"):
            have = [n for n in versions if family in x[n]]                    # version 9.1: a version may lack a comparison
            if have:
                rows_of = x[have[0]][family]
                t += grid(["comparison (%s)" % family] + [w for n in have for w in (n.replace("_", " ") + ", points", "Holm p", "passed")], [[r["name"]] + [w for n in have for w in (show(100 * x[n][family][i]["mean"]), show(x[n][family][i]["p_holm"], 4), str(x[n][family][i]["passed"]))] for i, r in enumerate(rows_of)])
        for n, why in sorted(x.get("not_computed", {}).items()):              # version 9: the other versions are still compared
            t += ["NOT COMPUTED: the interaction of the %s (%s)." % (n.replace("_", " "), why), ""]
        for n, lost in sorted(x.get("unavailable", {}).items()):              # version 9.1: the interaction and its stop are still made
            t += ["NOT COMPUTED: %s of the %s (%s)." % (part, n.replace("_", " "), why) for part, why in sorted(lost.items())] + [""]
        if "selections" in x:
            t += ["Changed selections: %d of %d: %s" % (len(x["selections"]["changed"]), x["selections"]["total"], ", ".join(sorted(x["selections"]["changed"]))), ""]
        t += ["The archived comparisons follow again from the archived runs: %s" % x.get("archive_reproduced"), ""]
    # version 7: only a verification (stage all, every unit complete, no --partial, no fault) says that every control was met.
    # Version 8: the stop rule is the first control; a stop of this comparison and an unresolved STOP of an earlier one
    # are named here, and a test with --fixture is never a verification
    named = ["- " + f for f in out["faults"]] + ["- STOP: " + x for x in out.get("stops", [])]
    reasons = [n for n, c in (("trial with --partial", out.get("partial")), ("units missing or shortened", not out["complete"]), ("stage d4 only", out.get("stage", "all") != "all"),
                              ("test of compare.py with synthetic units, --fixture", out.get("fixture"))) if c]
    controls = ["## Controls", ""] + (named if named else ["Every control was met and every archived statistic was reproduced."] if out.get("verified")
                                      else ["No control failed in this comparison, but it is not a verification (%s)." % ", ".join(reasons)]) + [""]
    if out.get("stage", "all") == "all":                                      # version 9: only a verification lets them replace the archived values
        controls += ["The corrected values replace the archived ones: %s." % ("yes (a verification)" if out.get("corrected_values_replace_archived") else "no; they stand beside the archived values, marked as not verified"), ""]
    if out.get("stage", "all") != "all":
        return "\n".join(t + controls)
    t += ["## 2. Calibration", "", "Points: accuracy, confidence, over (confidence minus accuracy), calibration error, agreements and gaps. cross: temperature from the other half of the test rows (diagnosis). held: temperature from the held-out part of the development run.", ""]
    heads = dict(accuracy="accuracy", confidence="confidence", over="over", scale="logit scale", nll="NLL", ece="ECE", T_cross="T cross", nll_cross="NLL cross", ece_cross="ECE cross", T_held="T held", nll_held="NLL held", ece_held="ECE held", T_held_clean="T held, clean labels", ece_held_clean="ECE held, clean labels",
                 train_observed="train", train_correct_rows="train, correct rows", train_memorised="wrong label learned", train_true_label="true label on wrong rows", train_gap="gap", train_expected_gap="gap expected")
    percent = {"accuracy", "confidence", "over"} | {n for n in heads if n.startswith(("ece", "train"))}
    for name, x in out["calibration"].items():
        if name.endswith("curves"):
            continue
        if name.endswith("not computed"):                                    # version 9.1: runs missing from the groups
            t += ["%s: %d of %d expected runs; %d groups do not hold their expected runs (%s)" % (name, x["runs"], x["expected"], x["groups_short"], "; ".join(x["first_short"])), ""]
            continue
        if name.endswith("measures missing"):                                # version 8: count and reasons of the missing estimates
            t += ["%s: %s" % (name, "; ".join("%s: %d runs (%s)" % (m, v["runs"], ", ".join("%s: %d" % kv for kv in v["reasons"].items())) for m, v in x.items()) or "none"), ""]
            continue
        t += ["### %s" % name, ""]
        if name.endswith("interaction"):
            t += grid(["measure", "interaction", "95% interval", "p"], [[m, show(v["mean"] * (100 if m in percent else 1)), "%.3f to %.3f" % tuple(w * (100 if m in percent else 1) for w in v["interval"]), show(v["p"], 4)] for m, v in x.items()])
            continue
        use = [n for n in heads if any(n in v for v in x.values())]
        t += grid(["group", "runs"] + [heads[n] for n in use], [[k, str(v["runs"])] + [show(None if n not in v else v[n] * (100 if n in percent else 1), 2) for n in use] for k, v in x.items()])
    s = out["stream"]
    if s:
        versions = [v for v in ("archive", "stream__old", "stream__safe") if v in s["reading"]]
        called = {"archive": "archive", "stream__old": "repeat, old scaling", "stream__safe": "corrected"}
        c = s["control_old_scaling_meets_archive"]
        t += ["## 3a. Electricity stream", "", "Scaling: %s" % json.dumps(s["scaling"]), "", "Control: %s" % ("MISSING (no repeat with the old scaling)" if c is None else "%d of %d runs with the old scaling equal their archived value%s; largest difference %s points; met: %s" % (
            c["equal"], c["runs"], "; the archived value of %d runs cannot be read" % c["archive_unread"] if c.get("archive_unread") else "", "none" if c["largest_difference"] is None else "%.3g" % (100 * c["largest_difference"]), c["met"])), ""]
        if s.get("archive_unread"):                                          # version 8
            t += ["The archived version is left out: the archived value of %d runs cannot be read." % s["archive_unread"], ""]
        t += ["Prequential accuracy, mean of five seeds, in points.", ""]
        t += grid(["arm"] + [called[v] for v in versions], [[a] + [show(100 * x[v]["mean"], 2) for v in versions] for a, x in s["arms"].items()])
        t += grid(["reading"] + [called[v] for v in versions], [["best constant"] + [s["reading"][v]["best_constant"] for v in versions], ["A minus best constant"] + [show(100 * s["reading"][v]["A_minus_best"], 2) for v in versions]] + [["A minus " + a] + [show(100 * s["reading"][v]["A_minus_adadecay"][a], 2) for v in versions] for a in (s["reading"][versions[0]]["A_minus_adadecay"] if versions else ())])
    s = out["small_task"]
    if s:
        t += ["## 3b. Task adult_n20", "", "Scaling: %s" % json.dumps(s["scaling"]), ""]
        cols = [c for c in ("archive", "adult__old", "adult__safe") if any(c in x for x in s["arms"].values())]
        t += grid(["arm"] + ["%s, %s" % (c.replace("adult__old", "repeat, old scaling").replace("adult__safe", "corrected"), n) for n in ("test_acc", "test_ece") for c in cols], [[k] + [show(None if n not in x.get(c, {}) else 100 * x[c][n], 2) for n in ("test_acc", "test_ece") for c in cols] for k, x in s["arms"].items()])
        for source, x in s["control_old_scaling_meets_archive"].items():
            t += ["Control of the old scaling, %s rows (protocol Section 16): %s" % (source, "MISSING (no repeat with the old scaling)" if x is None else x["reason"] if "reason" in x else
                  "%d of %d runs; mean accuracy %.3f (repeat) and %.3f (archive), difference %.3f points (limit 0.5); largest difference of one run %.3f points; met: %s" % (
                      x["runs"], x["expected"], x["repeat_mean"], x["archive_mean"], x["difference_points"], x["largest_run_difference"], x["met"])), ""]
        verdicts = lambda d: "; ".join("%s: %s to %s" % (k, show(a, 4) if isinstance(a, float) else a, show(b, 4) if isinstance(b, float) else b) for k, (a, b) in d.items()) or "none"
        for source, x in s["statistics"].items():
            if "error" in x:
                t += ["Statistics of the %s rows: the archived program FAILED: %s" % (source, x["error"]), ""]
                continue
            t += ["Statistics of the %s rows: control equals the archived file: %s (%d values%s); %s" % (
                source, x["control_equals_written"], x["values"], "" if x["control_equals_written"] else "; not reproduced: " + ", ".join(x["not_reproduced"][:6]),
                "the corrected rows are REFUSED (version 9): %s" % x["refused"] if "refused" in x else "corrected rows against archived rows: %d values change; verdicts that change: %s" % (len(x["changed"]), verdicts(x["changed_verdicts"]))), ""]
            for part, label in (("old_scaling_minus_archive", "old-scaling rows against archived rows"), ("corrected_minus_old_scaling", "corrected rows against old-scaling rows (same software)")):
                if part in x:
                    t += ["  %s: %d values change; verdicts that change: %s" % (label, len(x[part]["changed"]), verdicts(x[part]["changed_verdicts"])), ""]
    return "\n".join(t + controls)


def control_faults(result):
    """the mandatory controls of D6 (protocol Section 16): the Electricity runs with the old scaling meet the archive, and the archived
    statistics programs give their archived files again"""
    faults = []
    s = result["stream"]
    c = None if s is None else s["control_old_scaling_meets_archive"]
    if c is None:
        faults.append("the control of the Electricity stream is missing: no complete repeat with the old scaling")
    elif not c["met"]:
        faults.append("the control of the Electricity stream is not met: %d of %d runs with the old scaling equal their archived value%s; largest difference %s points%s" % (
            c["equal"], c["runs"], "; the archived value of %d runs cannot be read" % c["archive_unread"] if c.get("archive_unread") else "", "none" if c["largest_difference"] is None else "%.3g" % (100 * c["largest_difference"]),
            shown_coverage(c.get("coverage"))))
    if s is not None and not s["coverage"]["stream__safe"]["exact"]:          # version 9.1
        faults.append("the corrected Electricity runs do not hold exactly the archived runs" + shown_coverage(s["coverage"]["stream__safe"], ""))
    if s is not None and s.get("archive_unread"):                              # version 8
        faults.append("the archived prequential accuracy of %d corrected runs of the Electricity stream cannot be read" % s["archive_unread"])
    st = result["small_task"]
    if st is None:
        faults.append("the controls of the archived statistics programs are missing: no complete unit adult__safe")
        faults.append("the control of Adult with the old scaling is missing: no complete unit adult__safe")
    else:
        if st.get("archive_unread"):                                         # version 8
            faults.append("the archived values of %d runs of Adult (corrected scaling) cannot be read" % st["archive_unread"])
        faults += ["the archived statistics program of the %s rows failed: %s" % (k, x["error"]) for k, x in st["statistics"].items() if "error" in x]
        faults += ["the corrected %s rows are refused before any statistics program runs: %s" % (k, x["refused"]) for k, x in st["statistics"].items() if "refused" in x]   # version 9
        faults += ["the archived statistics program of the %s rows does not give its archived file again" % k for k, x in st["statistics"].items() if "error" not in x and not x["control_equals_written"]]
        faults += ["the archived statistics program of the %s rows failed with the old-scaling rows: %s" % (k, x["old_scaling_error"]) for k, x in st["statistics"].items() if "old_scaling_error" in x]
        for source, x in st["control_old_scaling_meets_archive"].items():         # version 6: one control per source
            if x is None:
                faults.append("the control of Adult with the old scaling is missing for the %s rows: no complete unit adult__old" % source)
            elif not x["met"]:
                faults.append("the control of Adult with the old scaling is not met for the %s rows: %s" % (source, x.get("reason") or "mean accuracy %.3f points from the archive (limit 0.5); largest difference of one run %.3f points" % (
                    x["difference_points"], x["largest_run_difference"])))
    return faults


ROLE, FIXTURE = "repeats", "test of compare.py"                               # version 8: roles of a start record
hexed = lambda v: isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v) is not None


def start_faults(path, fixture=False):
    """version 8: (faults, record) of the start record of a run folder for a comparison without --partial. A production run of
    Part C as repeats/run_repeats.py writes it (first_start): the role "repeats" with limit 0, the lock record named by its sha256 together
    with the published digest (run_repeats.py accepts the lock record only if both are equal), the sha256 of repeat.py and compare.py among the
    program checksums, the sha256 of the file with the pinned container digests, and the measured container digest (environment.image, from
    F06_IMAGE), not empty. The synthetic units of repeats/test_compare.py carry the role "test of compare.py" and the same fields; that role is
    accepted only with --fixture, and --fixture accepts no other role, so a fixture is never compared as a production run and a production run
    never as a fixture."""
    try:
        s = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as x:
        return ["the start record cannot be read: %r" % x], None
    if not isinstance(s, dict):
        return ["the start record is not a JSON object"], None
    faults, code, env, want = [], s.get("code"), s.get("environment"), FIXTURE if fixture else ROLE
    if s.get("role") != want:
        faults.append("the start record has the role %r, not %r%s" % (s.get("role"), want, " (the role of a test of compare.py; only --fixture accepts it, and never as a verification)" if s.get("role") == FIXTURE
                                                                       else " (--fixture accepts only the role of a test of compare.py)" if fixture else " (the role of a production run of Part C, as repeats/run_repeats.py writes it)"))
    if not whole(s.get("limit")) or s["limit"] != 0:
        faults.append("the start record has no limit 0 (a production run has no limit)")
    if not (hexed(s.get("lock")) and hexed(s.get("lock_published")) and s["lock"] == s["lock_published"]):
        faults.append("the start record does not name the lock record with its published digest (lock and lock_published, equal sha256)")
    if not (isinstance(code, dict) and hexed(code.get("repeat.py")) and hexed(code.get("compare.py"))):
        faults.append("the start record does not name the checksums of the programs (code: repeat.py and compare.py)")
    if not hexed(s.get("image_digest_file")):
        faults.append("the start record does not name the sha256 of the file with the pinned container digests (image_digest_file)")
    if not (isinstance(env, dict) and isinstance(env.get("image"), str) and env["image"].strip()):
        faults.append("the start record does not name the measured container digest (environment.image)")
    return faults, s


def environment_here():
    """version 9: the fields of the environment of this process that every unit records, read as repeat.py writes them"""
    return dict(python=platform.python_version(), numpy=np.__version__, torch=str(RP.torch.__version__), machine=platform.machine(), system=platform.system())


def production_faults(a, record, P):
    """version 9: a production comparison (without --partial and --fixture, at both stages) checks the actual inputs, not only the
    form of the start record: the lock record itself (--freeze) has the published digest given independently on the command line
    (--lock-sha256), both are those of the start record, and the lock record lists unchanged every program of this folder and of src/ and the
    file of pinned container digests (verify.frozen, the check of run_repeats.py); that file (--image-digest) is the one of the start record,
    and its line of f06_cpu.sif equals the container this comparison runs in (F06_IMAGE), which is the container of the start record; the
    programs of this folder and src/run.py (the comparing compare.py included), the archived inputs and the environment equal those of the start
    record (run_repeats.first_start). Returns the faults (none: accepted)."""
    if not (a.freeze and a.lock_sha256 and a.image_digest):
        return ["a production comparison needs the lock record (--freeze), its published digest (--lock-sha256) and the file of pinned container digests "
                "(--image-digest); only a trial (--partial) or a test of this program (--fixture) goes without them, and neither is a verification"]
    saved = list(sys.path)
    try:
        import run_repeats as RR                                              # puts src/ first on the path and imports verify.py, data.py and run.py from there
    finally:
        sys.path[:] = saved
    V, faults, lock, image = RR.V, [], Path(a.freeze).resolve(), os.environ.get("F06_IMAGE")
    try:
        digest = sha(lock)
    except OSError as x:
        return ["the lock record cannot be read: %r" % x]
    if digest != a.lock_sha256:
        faults.append("the lock record (--freeze) does not have the published digest given with --lock-sha256")
    if record.get("lock") != digest or record.get("lock_published") != a.lock_sha256:
        faults.append("the lock record and its published digest are not those of the start record")
    faults += ["the lock record: " + x for x in V.frozen(lock, [p for p in HERE.glob("*.py") if p.name in RR.programs()] + [a.image_digest], a.lock_sha256)]
    try:
        pinned, pins = V.pinned_image(a.image_digest, V.CPU_IMAGE), sha(a.image_digest)
    except (OSError, ValueError) as x:
        faults.append("the file of pinned container digests is not valid: %s" % x)
    else:
        if pins != record.get("image_digest_file"):
            faults.append("the file of pinned container digests is not the one of the start record")
        faults += V.image_faults(image, pinned)
        if image != (record.get("environment") or {}).get("image"):
            faults.append("the container of this comparison (F06_IMAGE) is not the container of the start record")
    code, started = dict(RR.programs(), **{"run.py": sha(RR.R.SRC / "run.py")}), record.get("code") if isinstance(record.get("code"), dict) else {}
    if code != started:
        faults.append("the programs differ from those of the start record: %s" % ", ".join(sorted(n for n in set(code) | set(started) if code.get(n) != started.get(n))))
    try:
        if RR.archived(P) != record.get("archived"):
            faults.append("the archived inputs differ from those of the start record")
    except OSError as x:
        faults.append("the archived inputs cannot be read: %r" % x)
    env, then = V.environment(), record.get("environment") if isinstance(record.get("environment"), dict) else {}
    if any(env[n] != then.get(n) for n in V.IDENTITY) or set(then) != set(V.IDENTITY):
        faults.append("the environment of this comparison differs from that of the start record: %s" % ", ".join(n for n in V.IDENTITY if env[n] != then.get(n)))
    return faults


def comparisons_of(run_folder):
    """version 9.2: where the reports of the comparisons of a run folder go: <run>.comparisons beside it (run_repeats.comparisons,
    jobs/partcrun6.slurm)"""
    return run_folder.parent / (run_folder.name + ".comparisons")


def refused(out, stage, why, halted):
    """version 9: a refused comparison ends with exit code 2 and writes nothing. A STOP that is already in the run folder comes first:
    then a short report names the STOP and the refusal, it is not a verification, the earlier STOP is kept, and the exit code is 3"""
    print(why)
    if not halted:
        return 2
    stop = "the run folder holds the file STOP of an earlier comparison; its cause is not resolved"
    result = dict(stage=stage, compared=False, refused=why, faults=[], stops=[stop], verified=False, corrected_values_replace_archived=False)
    out.mkdir(parents=True)
    (out / "results.json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    (out / "results.md").write_text("\n".join(["# Repeats of archived experiments (protocol Section 16)", "", "NOT COMPARED: the comparison was refused (without the STOP the exit code would be 2):", "",
                                               "    " + why.replace("\n", "\n    "), "", "## Controls", "", "- STOP: " + stop, "- the comparison was refused: " + why.split("\n")[0], "",
                                               "This is not a verification; the corrected values do not replace the archived ones.", ""]), encoding="utf-8", newline="\n")
    print("STOP: " + stop)
    return 3


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--project", required=True)
    a.add_argument("--cells", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--partial", action="store_true", help="accept missing or shortened units (tests)")
    a.add_argument("--stage", choices=("all", "d4"), default="all", help="d4: only the units of D4, compared before D5 and D6 start")
    a.add_argument("--fixture", action="store_true", help="version 8: synthetic units of repeats/test_compare.py (start record with the role 'test of compare.py'); never a verification")
    a.add_argument("--freeze", help="version 9: the lock record (LOCK.json); a production comparison (without --partial and --fixture) needs it")
    a.add_argument("--lock-sha256", help="version 9: the published digest of the lock record, given independently of the start record")
    a.add_argument("--image-digest", help="version 9: the file with the pinned container digests (configs/container.sha256)")
    a = a.parse_args()
    P, out = Path(a.project).resolve(), Path(a.out)
    halt = Path(a.cells).resolve().parent / "STOP"
    halted = halt.is_file()                                                  # version 8: a STOP of an earlier comparison, not resolved
    start, record = Path(a.cells).resolve().parent / "start.json", None
    production = not a.partial and not a.fixture                             # version 9: only such a comparison can verify
    refuse = lambda why: refused(out, a.stage, why, halted)                  # version 9: a STOP in the run folder comes before every refusal
    run_folder, place = start.parent, out.resolve()
    if halted and (place == run_folder or run_folder in place.parents):      # version 9.2: a run folder that holds a STOP stays unchanged
        print("the run folder holds the file STOP of an earlier comparison and is kept unchanged byte for byte; nothing is written into it: the "
              "report of a comparison goes outside the run folder (%s), not to %s" % (comparisons_of(run_folder), out))
        print("STOP: the run folder holds the file STOP of an earlier comparison; its cause is not resolved")
        return 3
    if not a.partial:
        if not start.is_file():                                              # version 7: a real comparison needs the start record of its run folder
            return refuse("the run folder of the units has no start record (start.json beside the folder of the units); every unit must name it (only a trial with --partial goes without)")
        bad, record = start_faults(start, a.fixture)                         # version 8: and it must be that of a production run (or, with --fixture, of a test)
        if bad:
            return refuse("the start record of the run folder is not that of a %s:\n  %s" % ("test of compare.py" if a.fixture else "production run of Part C", "\n  ".join(bad)))
        bad = production_faults(a, record, P) if production else []          # version 9: the actual lock, digest, container, programs and inputs
        if bad:
            return refuse("the production comparison is refused: its inputs are not those of the start record:\n  %s" % "\n  ".join(bad[:20]))
    units = Units(a.cells, D4 if a.stage == "d4" else None, program=record["code"]["repeat.py"] if record else None)
    if units.broken:                                                         # version 6: a unit that fails its check stops before anything is written
        return refuse("units that fail their check: %s" % units.broken)
    complete = not units.missing and not units.short
    blocking = [u for u in units.missing if u not in CONTROL_UNITS] + units.short           # version 6: a missing control unit is a missing control (exit code 4 after the report)
    if blocking and not a.partial:
        return refuse("missing units: %s; shortened units: %s" % (units.missing[:8], units.short[:8]))
    versions = {json.dumps({k: v for k, v in x["environment"].items() if k in ENVIRONMENT}, sort_keys=True) for x in units.info.values()}
    if len(versions) != 1 or len({x["program"] for x in units.info.values()}) != 1:   # version 8: exit code 2, no assertion
        return refuse("the units come from different environments or programs (or there is no unit): %d environments, %d programs" % (len(versions), len({x["program"] for x in units.info.values()})))
    if production and json.loads(next(iter(versions))) != environment_here():   # version 9
        return refuse("the units do not come from the environment of this comparison: units %s, here %s" % (next(iter(versions)), json.dumps(environment_here(), sort_keys=True)))
    archive = Archive(P, tables=a.stage == "all")                            # version 8: a table that cannot be read is a fault, the report is written;
    #                                                                          version 9: the comparison of D4 reads no table of D5 or D6
    records, faults = sum(map(len, units.rows.values())), ["the archived tables cannot be read: " + x for x in archive.unread]
    result = dict(stage=a.stage, complete=complete, units=len(units.rows), runs=records, trainings=records + sum(RP.UNRECORDED.get(u, 0) for u in units.rows if u not in units.short), missing=units.missing,
                  shortened=units.short, environment=json.loads(versions.pop()), program=sha(__file__), equality=equality(units, archive, faults), followups=followups(units, archive, faults))
    rows = []
    if a.stage == "all":
        rows = calibration(units)
        result.update(calibration=calibration_tables(rows), stream=stream_part(units, archive), small_task=small_task(units, archive, P))
        faults += control_faults(result)
    result["faults"] = faults
    stops = ["%s, %s: the mean interaction differs from the archive by %.2f points" % (name, n[5:], x[n.replace("stop_", "difference_")]) for name, x in result["followups"].items() for n in x if n.startswith("stop_") and x[n]]
    result["stops"] = stops + (["the run folder holds the file STOP of an earlier comparison; its cause is not resolved"] if halted else [])
    # version 7: a trial is recorded as one; only a full comparison of every unit without --partial and without a fault verifies.
    # Version 8: nor with --fixture or with a STOP in the run folder (also one of an earlier comparison)
    # Version 9: a production comparison has passed production_faults (the actual lock, published digest, container, programs,
    # archived inputs and environment of the start record); only its verification lets the corrected values replace the archived ones
    result.update(partial=a.partial, fixture=a.fixture, production=production, start_record=units.start, start_role=record["role"] if record else None,
                  compare_program_as_started=record["code"]["compare.py"] == sha(__file__) if record else None,
                  verified=a.stage == "all" and complete and production and not faults and not result["stops"])
    result["corrected_values_replace_archived"] = result["verified"] is True
    # version 9.1: a STOP that is already in the run folder is kept byte for byte; a stop of this comparison is then written only
    # into its report (results.json and results.md in --out), never appended to that STOP
    result["stop_file"] = "kept unchanged" if halted else "written" if stops else None
    out.mkdir(parents=True)
    (out / "results.json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    (out / "results.md").write_text(report(result) + "\n", encoding="utf-8", newline="\n")
    if a.stage == "all":
        with open(out / "calibration_runs.csv", "w", encoding="utf-8", newline="") as f:
            names = ["unit", "id", "kind", "source", "task", "noise", "arm", "control", "lam0", "lr", "seed"] + [n for n in MEASURES] + ["train_wrong_share"]
            w = csv.DictWriter(f, fieldnames=names, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
    print("%d units, %d records, %d trainings, %d runs with logits, complete: %s" % (len(units.rows), result["runs"], result["trainings"], len(rows), complete))
    if faults:
        print("\n".join("FAILED: " + x for x in faults))
    if stops and not halted:                                                 # protocol Section 16: the work stops until the cause is known
        halt.write_text("compare.py, %s\n%s\n" % (datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "\n".join(stops)), encoding="utf-8", newline="\n")
    elif stops:                                                              # version 9.1: the earlier STOP stays as it is
        print("the file STOP of an earlier comparison is kept unchanged; this stop is named in %s" % (out / "results.json"))
    if result["stops"]:                                                      # version 8: exit code 3 comes first, also for an earlier STOP
        print("\n".join("STOP: " + x for x in result["stops"]))
        return 3
    return 4 if faults else 0


if __name__ == "__main__":
    sys.exit(main())
