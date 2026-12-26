"""Repeat archived runs with the archived programs and keep their logits (F06-MC-010 protocol, Section 16: D4, D5, D6).

  python repeats/repeat.py --project <project folder> --unit <unit> --out <new folder> --progress <file>
  python repeats/repeat.py --project <project folder> --list

Units
  factorial__<set>__<size>__n<noise>   one block of the factorial experiment: 40 online runs, then 30 runs with donor paths (36 units)
  search__<set>__n<noise>              one block of the search experiment: 246 development runs, own selection, 30 evaluation runs with the
                                       archived choice, three more for every choice that changed (18 units)
  table__<task>                        40 runs of the first table (five tasks; the sixth, adult_n20, is inside adult__safe and adult__old)
  fashion__<task>                      33 runs of the Fashion-MNIST table (two tasks)
  adult__safe, adult__old              300 runs of the task adult_n20 and the 35 development runs inside them, with corrected and with old scaling
  stream__safe, stream__old            40 runs on the Electricity stream, with corrected and with old scaling

Corrected scaling: a column that is constant in the rows from which the scale is learned (training rows, or the first window of the stream)
is set to zero everywhere. Old scaling divided its differences by 1e-8. Test rows that contain such a value are marked (`reached`).
The factorial experiment of the paper (MC007) already has a safe scaling. Its earlier execution was held back because of the old scaling and
is not repeated.

The archived programs are imported from their own folders and are not changed. They write only into a temporary folder. Their evaluation
function is wrapped: it returns the same values as before, and the logits are kept. Nothing is written into the project folder.

Files of a unit: runs.jsonl (one line per run: settings, the values that the archived program returned, names of the arrays), arrays.npz
(logits, observed and clean labels, row numbers, marks), info.json (programs, data, versions), done.json (SHA-256 of the three files).
"""
import argparse
import hashlib
import itertools
import json
import os
import platform
import shutil
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import numpy as np
import torch

FACTORIAL = "experiments/2026-09-04_equal_update_budget_factorial"
SEARCH = "experiments/2026-09-04_method_specific_search"
STRONG = "experiments/2026-08-26_locked_confirmatory_matrix"
FASHION = "experiments/2026-08-26_fashion_mnist_layer"
FIDELITY = "experiments/2026-08-26_strong_baseline_fidelity"
SETS = ("adult", "bank", "digits", "phoneme", "spambase", "qsar", "waveform", "mfeat", "satimage")
TABLE = ("adult_full", "bank_full", "digits_full", "bank_n20", "digits_n20")
GRID = (0., .01, .1, 1., 3., 10., 30.)
FAR = 1e3                                                                     # no correctly scaled value of these data comes near this size
UNRECORDED = {"adult__safe": 35, "adult__old": 35}                            # development trainings inside the archived table program, not stored as records
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def all_units():
    """name -> (number of runs without the changed choices, rough cost in optimizer steps)"""
    steps = dict(adult=83, bank=83, digits=10, phoneme=30, spambase=26, qsar=6, waveform=28, mfeat=11, satimage=36)
    out = {"factorial__%s__%s__n%d" % (d, s, n): (70, 70 * 30 * steps[d]) for d in SETS for s in ("full", "half") for n in (0, 20)}
    out.update({"search__%s__n%d" % (d, n): (276, 276 * 30 * steps[d]) for d in SETS for n in (0, 20)})
    out.update({"table__" + t: (40, 40 * dict(adult_full=1400, bank_full=1400, digits_full=150, bank_n20=640, digits_n20=160)[t]) for t in TABLE})
    out.update({"fashion__fashion_full": (33, 33 * 12600), "fashion__fashion_n20": (33, 33 * 9600)})
    out.update({"adult__safe": (300, 335 * 640), "adult__old": (300, 335 * 640), "stream__safe": (40, 40 * 1104), "stream__old": (40, 40 * 1104)})
    return out


def patient_replace(source, target, *, src_dir_fd=None, dst_dir_fd=None, _replace=os.replace):
    """The archived programs replace small files thousands of times. On Windows a virus scanner can hold a new file for a moment; then the
    call is repeated for at most ten seconds. Nothing else about the archived programs changes."""
    for wait in [.02] * 5 + [.1] * 9 + [.5] * 18 + [None]:
        try:
            return _replace(source, target, src_dir_fd=src_dir_fd, dst_dir_fd=dst_dir_fd)
        except PermissionError:
            if wait is None:
                raise
            time.sleep(wait)


def values(r):
    """test accuracy, calibration error and training accuracy that the archived program returned; None for a diverged run"""
    q = r["result"]
    if q is None or q.get("diverged"):
        return None
    return dict(test_acc=q.get("test_acc", q.get("accuracy", q.get("prequential_acc"))), test_ece=q.get("test_ece", q.get("ece")), train_acc=q.get("train_acc", q.get("train_accuracy")))


def read_unit(folder):
    folder = Path(folder)
    return json.loads((folder / "info.json").read_text(encoding="utf-8")), [json.loads(x) for x in (folder / "runs.jsonl").read_text(encoding="utf-8").splitlines()]


def needed_logits(r):
    """version 9.1: the parts of the logits that a run must keep, by source, phase and completion state, as the functions of this
    program write them: none for a run without values (it diverged, or a search run that did not complete) and none on the Electricity stream
    (no logits are kept there); the held-out rows for a development run of the search experiment; the test rows for the valtuned arm of the
    breadth experiment (it keeps held-out logits of its grid instead of training logits); the test and the training rows for every other run.
    Version 9.2: this is the complete permitted inventory, not a lower bound: a run keeps exactly these parts (check_unit refuses
    a missing and an additional part), so a run that failed or diverged keeps no logits at all; the valtuned arm keeps the test rows and the
    held-out rows of every strength of its grid (held_0, held_0.01, ..., held_30, as adult() writes them)"""
    if values(r) is None or r["source"] == "stream":
        return ()
    if r["source"] in ("development", "archived_choice", "own_choice") and r.get("status", "COMPLETE") != "COMPLETE":
        return ()                                                             # search() keeps logits only of a run with the status COMPLETE
    if r["source"] == "development":
        return ("held",)
    if r["source"] == "breadth" and r["arm"] == "valtuned":
        return ("test",) + tuple("held_%g" % g for g in GRID)
    return ("test", "train")


UNCHECKABLE = (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, EOFError, zipfile.BadZipFile)     # version 9.1


def check_unit(folder, unit, limit=0, thorough=True, program=None, start=None):
    """faults of a finished unit; thorough: the accuracies are also computed from the stored logits; start (version 6): the
    sha256 of the start record of the run folder, which the unit must name. Version 9: a run whose test or training logits are stored must have
    the accuracy that the archived program returned, and a complete search unit must have its choices (the number of
    runs was counted without them). Version 9.1: every run keeps the logits that it must keep (needed_logits: an empty logits
    dictionary of a complete evaluation that did not diverge is a fault), and a unit whose fields or arrays have another form gives the fault
    "not checkable: ..." instead of an exception (the supervisor calls this without a guard of its own)"""
    folder = Path(folder)
    try:
        done = json.loads((folder / "done.json").read_text(encoding="utf-8"))
        faults = ["changed or missing: " + n for n in ("runs.jsonl", "arrays.npz", "info.json") if sha(folder / n) != done[n]]
        info, rows = read_unit(folder)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:     # version 8: also a done.json of another form ([])
        return ["not readable: %r" % e]
    if faults:
        return faults
    try:
        return unit_checks(folder, unit, limit, thorough, program, start, info, rows)
    except UNCHECKABLE as e:
        return ["not checkable: %r" % e]


def unit_checks(folder, unit, limit, thorough, program, start, info, rows):
    """the checks of check_unit() after the files were read; an exception means a field or an array of another form"""
    faults = []
    wanted = all_units()[unit][0] + 3 * sum(x["changed"] for x in info.get("choices", {}).values())
    if info["unit"] != unit or info["complete"] != (not limit) or info["runs"] != len(rows) or not limit and len(rows) != wanted:
        faults.append("unit, completeness or number of runs (%d, expected %d)" % (len(rows), wanted))
    if unit.startswith("search__") and not limit and not (isinstance(info.get("choices"), dict) and info["choices"]):     # version 9
        faults.append("a complete search unit without its choices")
    if program and info["program"] != program:
        faults.append("made by another version of the program")
    if start and info.get("start_sha256") != start:
        faults.append("made under another start record of the run folder")
    if len({(r["source"], r["key"]) for r in rows}) != len(rows):
        faults.append("a run appears twice")
    lacking = [r["id"] for r in rows if not set(needed_logits(r)) <= set(r["logits"])]
    if lacking:                                                               # version 9.1
        faults.append("%d runs that did not diverge lack the logits that they must keep: %s" % (len(lacking), ", ".join(lacking[:5])))
    extra = [r["id"] for r in rows if set(r["logits"]) - set(needed_logits(r))]
    if extra:                                                                 # version 9.2: the inventory is exact; stale logits of a failed
        faults.append("%d runs keep logits that they may not keep (a run that failed or diverged keeps none): %s" % (len(extra), ", ".join(extra[:5])))   # or diverged run
    if thorough:
        with np.load(folder / "arrays.npz") as z:
            names = set(z.files)
            for r in rows:
                used = [x for part in r["logits"].values() for x in part.values()]
                if not set(used) <= names:
                    faults.append("%s: missing arrays" % r["id"])
                    continue
                v = values(r)
                if v is None or not r["logits"]:
                    continue
                for part, name in (("test", "test_acc"), ("train", "train_acc")):
                    x = r["logits"].get(part)
                    if x and v[name] is None:                                 # version 9: stored logits without the accuracy that the archived
                        faults.append("%s: %s is missing although its logits are stored" % (r["id"], name))     # program returned (it was skipped)
                    elif x and abs(float((z[x["array"]].argmax(1) == z[x["observed"]]).mean()) - v[name]) > 1e-6:
                        faults.append("%s: %s differs from the stored logits" % (r["id"], name))
    return faults


class Keep:
    """takes the place of the archived evaluation function: same result, and the logits of the last calls stay available"""

    def __init__(self, module, last):
        self.original, self.last, self.calls = module.evaluate, last, []
        module.evaluate = self

    def __call__(self, model, X, y, n_bins=15):
        result = self.original(model, X, y, n_bins)
        with torch.no_grad():
            self.calls.append((model(X).numpy().astype(np.float32), y.numpy().copy()))
        del self.calls[:-self.last]
        return result

    def take(self):
        calls, self.calls = self.calls, []
        return calls


class Pack:
    """collects the rows and arrays of a unit and writes the progress file"""

    def __init__(self, unit, progress, limit):
        self.unit, self.progress, self.limit = unit, progress, limit
        self.rows, self.arrays, self.phase, self.began, self.told = [], {}, "start", time.time(), 0.

    def label(self, name, values):
        values = np.asarray(values)
        if name in self.arrays:
            assert np.array_equal(self.arrays[name], values), "labels or row numbers changed: " + name
        self.arrays[name] = values
        return name

    def add(self, logits, **row):
        """logits: part -> (array, names of the label arrays)"""
        k = "r%04d" % len(self.rows)
        row.update(id=k, logits={})
        for part, (z, labels) in logits.items():
            self.arrays["%s_%s" % (k, part)] = z
            row["logits"][part] = dict(array="%s_%s" % (k, part), **labels)
        self.rows.append(row)
        self.tell()

    def tell(self, phase=None, force=False):
        if phase and phase != self.phase:
            self.phase, self.began, force = phase, time.time(), True
        if self.progress and (force or time.time() - self.told > 5):
            self.told = time.time()
            t = Path(str(self.progress) + ".tmp%d" % os.getpid())
            t.write_text(json.dumps(dict(pid=os.getpid(), unit=self.unit, phase=self.phase, phase_started_at=self.began, runs_done=len(self.rows), cpu_seconds=time.process_time())), encoding="utf-8")
            try:
                os.replace(t, self.progress)
            except OSError:                                                   # the supervisor is reading it
                t.unlink(missing_ok=True)

    def cut(self, plan):
        return plan[:self.limit] if self.limit else plan


def columns(trace, names):
    """trace of the archived program as one list per quantity"""
    return {new: [w[old] for w in trace] for new, old in names.items() if trace and old in trace[0]}


def factorial(project, unit, pack, work):
    _, d, size, noise = unit.split("__")
    root = project / FACTORIAL
    sys.path.insert(0, str(root / "src"))
    import runner as R
    cfg, frozen, env = R.load(root / "config.json"), R.verify_bundle(), R.envelope()
    keep = Keep(R.C, 3)
    online, controls = R.cells(cfg)
    mine = [c for c in online + controls if c["dataset"] == d and c["size"] == size and round(c["noise"] * 100) == int(noise[1:])]
    assert len(mine) == 70
    for s in cfg["seeds"]:
        (x, _, xt, _, _), _, _ = R.data_for(dict(mine[0], seed=s))
        assert max(float(x.abs().max()), float(xt.abs().max())) < FAR, "a value that a safe scaling cannot give"
    pack.tell("online and donor runs")
    for c in pack.cut(mine):
        key, _ = R.run_cell(c, str(work), frozen, cfg, env)
        test, train, clean = keep.take()
        p = R.load(work / "cells" / (key + ".json"))
        assert np.array_equal(train[0], clean[0], equal_nan=True)
        rows = np.random.RandomState(110000 + c["seed"]).permutation(p["data"]["n_full"])[:p["data"]["n_train"]]
        assert hashlib.sha256(rows.tobytes()).hexdigest() == p["data"]["selected_indices_sha256"]
        s = "s%d" % c["seed"]
        names = dict(observed=pack.label("y_train_" + s, train[1]), clean=pack.label("y_clean_" + s, clean[1]), rows=pack.label("rows_train_" + s, rows))
        # version 9.2: a training that diverged keeps no logits (they were packed whatever the result; no archived run diverged)
        logits = {} if values(dict(result=p["row"])) is None else dict(test=(test[0], dict(observed=pack.label("y_test", test[1]))), train=(train[0], names))
        pack.add(logits, source="factorial", key=key, setting=c, seed=c["seed"], arm=c["arm"], result=p["row"], data=p["data"],
                 shrinkage=p["negative_log_total_shrinkage"], hashes={n: p[n] for n in ("parameter_sha256", "initial_parameters_sha256", "minibatches_sha256")},
                 trace=columns(p["trace"], dict(coefficient="lambda_applied", loss="train_loss", norm="weight_norm", effective="effective_decay_mean")))
    return dict(root=FACTORIAL, freeze_sha256=frozen), [root / "freeze.json"]


def search(project, unit, pack, work):
    _, d, noise = unit.split("__")
    root = project / SEARCH
    sys.path.insert(0, str(root / "src"))
    import core as K
    import data as B
    import engine as E
    import selection as L
    cfg, frozen, env = K.load(root / "config.json"), K.verify_freeze(), K.env()
    keep = Keep(K.C, 3)
    part = dict(cfg, datasets=[d], noise=[int(noise[1:]) / 100])
    split = K.load(root / "inputs" / (d + "_partition.json"))
    with np.load(root / "inputs" / (d + "_train.npz")) as z:
        true = z["y"].astype(np.int64)
    inner, held = (np.asarray(split[n], dtype=np.int64) for n in ("development_train_indices", "validation_indices"))

    def one(c, folder, digest, source):
        key, _ = E.run_cell(c, str(folder), frozen, cfg, env, digest)
        calls, p = keep.take(), K.load(folder / "cells" / (key + ".json"))
        logits = {}
        if p["status"] == "COMPLETE":
            other, train, clean = calls
            assert np.array_equal(train[0], clean[0])
            if c["phase"] == "development":
                logits = dict(held=(other[0], dict(observed=pack.label("y_held", other[1]), clean=pack.label("y_held_clean", true[held]), rows=pack.label("rows_held", held))))
                assert np.array_equal(clean[1], true[inner])
            else:
                logits = dict(test=(other[0], dict(observed=pack.label("y_test", other[1]))), train=(train[0], dict(observed=pack.label("y_train", train[1]), clean=pack.label("y_clean", clean[1]))))
        pack.add(logits, source=source, key=key, setting=c, seed=c["seed"], arm=c["arm"], result=p["metrics"], status=p["status"], divergence=p["divergence"], data=p["data"],
                 hashes={n: p[n] for n in ("parameter_sha256", "initial_parameters_sha256", "minibatches_sha256")},
                 trace=dict(columns(p["trace"], dict(coefficient="lambda_internal", loss="train_loss", norm="weight_norm")), shrinkage=[w["decay"]["negative_log_abs_factor_mean"] for w in p["trace"]]))

    own, archived, plan = work / "own", work / "archived", K.development(part)
    assert len(plan) == 246
    pack.tell("development runs")
    for c in pack.cut(plan):
        one(c, own, None, "development")
    old = K.load(root / "outputs/main/SELECTION.json")
    archived.mkdir(parents=True)
    shutil.copyfile(root / "outputs/main/SELECTION.json", archived / "SELECTION.json")
    choices = {}
    if not pack.limit:
        digest, new = L.lock_selection(own, part, frozen, env)
        for k, x in new["selected"].items():
            choices[k] = dict(own=x["hp"], archived=old["selected"][k]["hp"], own_accuracy=x["validation_accuracy"], archived_accuracy=old["selected"][k]["validation_accuracy"], changed=x["hp"] != old["selected"][k]["hp"])
    pack.tell("evaluation, archived choices")
    for c in pack.cut(L.evaluation(part, old)):
        one(c, archived, K.sha(archived / "SELECTION.json"), "archived_choice")
    if not pack.limit:
        pack.tell("evaluation, changed choices")
        for c in L.evaluation(part, new):
            if choices["%s__n%d__%s" % (d, round(c["noise"] * 100), c["arm"])]["changed"]:
                one(c, own, digest, "own_choice")
    return dict(root=SEARCH, freeze_sha256=frozen, choices=choices), [root / "freeze.json", root / "outputs/main/SELECTION.json"]


def old_programs(project):
    """the programs of the first table, the breadth experiment and the strong baselines share one data module"""
    sys.path[:0] = [str(project / "code"), str(project / STRONG / "src")]
    import run_confirmatory as RC                                             # sets the data folder to replication_package/data
    import run_experiments_audit as A
    assert A.C is RC.Q.C and Path(A.C.DATA_DIR) == project / "replication_package/data"
    data = project / "replication_package/data"
    files = [project / "code" / n for n in ("common6.py", "run_experiments_audit.py", "q1_suite.py")] + [project / STRONG / "src/run_confirmatory.py", project / FIDELITY / "src/strong_baseline_fidelity.py"]
    return A, RC, files + [data / n for n in ("adult.npz", "bank_marketing.npz", "digits.npz")]


def task_labels(A, task, pack):
    """clean labels: the task is loaded a second time without noise; the rows are the same, because the noise has its own random stream"""
    D = A.C.load_task(task)
    A.C.TASKS["clean copy"] = dict(A.C.TASKS[task], noise=0.)
    clean = A.C.load_task("clean copy")
    del A.C.TASKS["clean copy"], A.C._CACHE["clean copy"]
    e = D["tr_eval_idx"]
    assert torch.equal(e, clean["tr_eval_idx"]) and torch.equal(D["yte"], clean["yte"])
    return dict(observed=pack.label("y_train", D["ytr"][e].numpy()), clean=pack.label("y_clean", clean["ytr"][e].numpy()), rows=pack.label("rows_train", e.numpy())), dict(observed=pack.label("y_test", D["yte"].numpy()))


def first_table(A, task, plan, pack, work, train_names, test_names, keep):
    for method, lr, seed, lam0 in pack.cut(plan):
        key = A.run_one_cell((task, method, lr, seed, lam0, str(work)))
        calls, p = keep.take(), json.loads((work / (key + ".json")).read_text(encoding="utf-8"))
        logits = {} if p["row"]["diverged"] else dict(train=(calls[-2][0], train_names), test=(calls[-1][0], test_names))
        assert p["row"]["diverged"] or np.array_equal(calls[-2][1], pack.arrays["y_train"]) and np.array_equal(calls[-1][1], pack.arrays["y_test"])
        pack.add(logits, source="table", key=key, setting=dict(task=task, method=method, lr=lr, lam0=lam0), seed=seed, arm=method, result=p["row"], trace=columns(p["hist"], dict(coefficient="lam", norm="wnorm", train="train_acc", test="test_acc")))


def table(project, unit, pack, work):
    task = unit.split("__")[1]
    A, _, files = old_programs(project)
    train_names, test_names = task_labels(A, task, pack)
    keep = Keep(A.C, 2)
    pack.tell("first table")
    first_table(A, task, [("fixed", A.CENTRAL_LR, s, g) for s in range(5) for g in GRID] + [("ctrl", A.CENTRAL_LR, s, 0.) for s in range(5)], pack, work, train_names, test_names, keep)
    return dict(task=task, scaling="old"), files


def adult(project, unit, pack, work):
    scaling, task = unit.split("__")[1], "adult_n20"
    A, RC, files = old_programs(project)
    Q = RC.Q
    cache = project / STRONG / "outputs/main/dataset_cache"
    D, stored = A.C.load_task(task), RC.load_frozen_dataset(cache, task)
    assert all(torch.equal(D[n], stored[i]) for n, i in (("Xtr", 0), ("ytr", 1), ("Xte", 2), ("yte", 3), ("tr_eval_idx", 5))), "the stored copy of the task differs"
    constant = (D["Xtr"].amax(0) == D["Xtr"].amin(0)).nonzero().ravel().tolist()
    largest = float(D["Xte"].abs().max())
    if scaling == "safe":
        D = dict(D, Xtr=D["Xtr"].clone(), Xte=D["Xte"].clone())
        D["Xtr"][:, constant] = 0.
        D["Xte"][:, constant] = 0.
        A.C._CACHE[task] = D
    frozen = Q.load_dataset(task)
    assert torch.equal(frozen[0], D["Xtr"]) and torch.equal(frozen[2], D["Xte"])
    train_names, test_names = task_labels(A, task, pack)
    test_names["reached"] = pack.label("reached", (D["Xte"].abs() > FAR).any(1).numpy())
    keep = Keep(A.C, 8)
    pack.tell("first table")
    plan = [c[1:] for c in A.plan_cells([0, 1, 2, 3, 4], False) if c[0] == task]
    assert len(plan) == 195
    first_table(A, task, plan, pack, work, train_names, test_names, keep)
    pack.tell("breadth experiment")
    for (method, lam0), seed in pack.cut(list(itertools.product(Q.arms_for(task), range(5)))):
        name = Q.run_cell((task, method, lam0, seed, str(work)))
        calls, p = keep.take(), json.loads((work / name).read_text(encoding="utf-8"))
        logits = {}
        if method == "valtuned" and not p["row"]["diverged"]:                 # version 9.2: a diverged training keeps no logits
            held = np.random.RandomState(777 + seed).permutation(len(D["Xtr"]))[:int(.2 * len(D["Xtr"]))]
            for g, (z, y) in zip(GRID, calls[:7]):
                assert np.array_equal(y, D["ytr"][torch.tensor(held)].numpy())
                logits["held_%g" % g] = (z, dict(observed=pack.label("y_held_s%d" % seed, y), rows=pack.label("rows_held_s%d" % seed, held)))
            logits["test"] = (calls[7][0], test_names)
        elif not p["row"]["diverged"]:
            logits = dict(train=(calls[-2][0], train_names), test=(calls[-1][0], test_names))
        pack.add(logits, source="breadth", key=name[:-5], setting=dict(task=task, method=method, lam0=lam0), seed=seed, arm=method, result=p["row"], trace=columns(p["hist"], dict(coefficient="lam")))
    pack.tell("strong baselines")
    for arm, seed in pack.cut(list(itertools.product(RC.ARMS, range(5)))):
        r = RC.execute_arm(task, seed, arm, frozen)
        calls = keep.take()
        logits = {} if r["diverged"] else dict(train=(calls[-2][0], train_names), test=(calls[-1][0], test_names))
        pack.add(logits, source="strong", key=RC.cell_key(task, arm, seed), setting=dict(task=task, method=arm), seed=seed, arm=arm, result={n: v for n, v in r.items() if n != "hist"},
                 trace=columns(r["hist"], dict(coefficient="lam", norm="weight_norm", loss="train_loss_batch_mean", effective="effective_decay_mean")))
    info = dict(task=task, scaling=scaling, constant_columns=constant, largest_test_value_with_old_scaling=largest, largest_test_value=float(D["Xte"].abs().max()))
    return info, files + [cache / (task + ".npz")]


def fashion(project, unit, pack, work):
    task = unit.split("__")[1]
    sys.path[:0] = [str(project / "code"), str(project / FASHION / "src")]
    import run_fashion as F
    cache = project / FASHION / "outputs/main/dataset_cache"
    data = F.load_frozen(cache, task)
    y, e = data[1].numpy(), data[5]
    clean = y.copy()
    if task.endswith("n20"):                                                  # the archived noise step, read backwards
        r = np.random.RandomState(123)
        flip = r.rand(len(y)) < .2
        clean[flip] = (y[flip] - r.randint(1, 10, flip.sum())) % 10
    names = dict(observed=pack.label("y_train", y[e.numpy()]), clean=pack.label("y_clean", clean[e.numpy()]), rows=pack.label("rows_train", e.numpy()))
    test = dict(observed=pack.label("y_test", data[3].numpy()))
    keep = Keep(F.Q.C, 2)
    pack.tell("table of eight arms, then constants")
    plan = [(a, s, None) for a in F.ARMS for s in range(3)] + [("fixed", s, g) for g in (.01, .1, 10.) for s in range(3)]
    for arm, seed, g in pack.cut(plan):
        r = F.execute(task, seed, arm, data, 0) if g is None else F.Q.train_arm(task, seed, "fixed", g, _data=data)
        calls = keep.take()
        logits = {} if r["diverged"] else dict(train=(calls[-2][0], names), test=(calls[-1][0], test))
        pack.add(logits, source="fashion" if g is None else "breadth", key="%s__%s__s%d" % (task, arm if g is None else "fixed_%g" % g, seed), setting=dict(task=task, method=arm, lam0=g), seed=seed, arm=arm,
                 result={n: v for n, v in r.items() if n != "hist"}, trace=columns(r["hist"], dict(coefficient="lam", norm="weight_norm", loss="train_loss_batch_mean", effective="effective_decay_mean")))
    files = [project / "code" / n for n in ("common6.py", "q1_suite.py")] + [project / FASHION / "src/run_fashion.py", project / FIDELITY / "src/strong_baseline_fidelity.py", cache / (task + ".npz")]
    return dict(task=task, note="the 18 archived runs with the constants .01, .1 and 10 scaled the images with the sample standard deviation; here all runs use the stored copy (population standard deviation)"), files


def stream(project, unit, pack, work):
    scaling, name = unit.split("__")[1], "electricity"
    sys.path.insert(0, str(project / "code"))
    import run_streaming_drift as S
    x, y, k, n = S.make_stream(name, 0)                                       # a real stream; the seed changes only the network and the batches
    first = x[:S.WINDOW]
    constant = (first.amax(0) == first.amin(0)).nonzero().ravel().tolist()
    share = float((x.abs() > FAR).any(1).float().mean())
    old_largest = float(x.abs().max())
    if scaling == "safe":
        x[:, constant] = 0.
    S.make_stream = lambda *_: (x, y, k, n)
    pack.tell("stream")
    for method, lam0, seed in pack.cut([(m, g, s) for s in range(5) for m, g in [("fixed", g) for g in S.GRID] + [("ctrl", 0.)] + [(b, 0.) for b in S.BASELINES]]):
        file = S.run_one_cell((name, method, lam0, seed, str(work)))
        p = json.loads((work / file).read_text(encoding="utf-8"))
        pack.add({}, source="stream", key=file[:-5], setting=dict(stream=name, method=method, lam0=lam0), seed=seed, arm=method, result=p["row"], trace=columns(p["per_window"], dict(coefficient="lam", norm="wnorm", accuracy="acc")))
    info = dict(stream=name, scaling=scaling, constant_columns=constant, share_of_rows_reached=share, largest_value_with_old_scaling=old_largest, largest_value=float(x.abs().max()), data_sha256=hashlib.sha256(x.numpy().tobytes() + y.numpy().tobytes()).hexdigest())
    return info, [project / "code/common6.py", project / "code/run_streaming_drift.py"]


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--project", required=True)
    a.add_argument("--unit")
    a.add_argument("--out")
    a.add_argument("--progress")
    a.add_argument("--list", action="store_true")
    a.add_argument("--limit", type=int, default=0, help="only the first n runs of every part, for tests; such a unit is marked as incomplete")
    a.add_argument("--start-digest", help="sha256 of the start record of the run folder (given by run_repeats.py); stored in info.json")
    a = a.parse_args()
    units = all_units()
    if a.list:
        for u, (n, cost) in units.items():
            print("%-34s %4d runs %10d steps" % (u, n, cost))
        print("%d units, %d runs stored as records, %d trainings" % (len(units), sum(n for n, _ in units.values()), sum(n for n, _ in units.values()) + sum(UNRECORDED.values())))
        return 0
    assert a.unit in units, "unknown unit"
    torch.set_num_threads(1)
    os.replace = patient_replace
    project, out = Path(a.project).resolve(), Path(a.out)
    out.mkdir(parents=True)
    work = Path(tempfile.mkdtemp(prefix="repeat_"))
    pack, began = Pack(a.unit, a.progress, a.limit), time.time()
    try:
        info, files = {"factorial": factorial, "search": search, "table": table, "adult": adult, "fashion": fashion, "stream": stream}[a.unit.split("__")[0]](project, a.unit, pack, work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    pack.tell("writing", True)
    with open(out / "runs.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in pack.rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    np.savez_compressed(out / "arrays.npz", **pack.arrays)
    info.update(unit=a.unit, complete=not a.limit, runs=len(pack.rows), trainings=len(pack.rows) + (0 if a.limit else UNRECORDED.get(a.unit, 0)), seconds=round(time.time() - began, 1), program=sha(__file__),
                start_sha256=a.start_digest,
                files={p.relative_to(project).as_posix(): sha(p) for p in files},
                environment=dict(python=platform.python_version(), numpy=np.__version__, torch=torch.__version__, machine=platform.machine(), system=platform.system(), processor=platform.processor()))
    (out / "info.json").write_text(json.dumps(info, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    (out / "done.json").write_text(json.dumps({n: sha(out / n) for n in ("runs.jsonl", "arrays.npz", "info.json")}, indent=1) + "\n", encoding="utf-8", newline="\n")
    pack.tell("done", True)
    print("%s: %d runs, %.0f s" % (a.unit, len(pack.rows), time.time() - began))
    return 0


if __name__ == "__main__":
    sys.exit(main())
