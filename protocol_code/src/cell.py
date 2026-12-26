"""F06-MC-010: one cell = one data set, one outer split, one label condition (protocol Sections 3 to 5).

Order of work: all training runs and all decisions (plan.py) -> selection.json is written and closed -> only then the test file is
opened and every evaluation run is scored.

Units: <key>_s<split>_<condition>            everything of Section 4
       <key>_s<split>_<condition>_lr001      robustness setting (Section 4.11)
       <key>_s<split>_<condition>_wide       robustness setting (Section 4.11)
"""
import argparse
import json
import os
import platform
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

import core
import data as D
import tuning as T
import verify as V
from plan import SETTINGS, Plan, parse
from verify import metrics, number, run_id


def stored(z):
    """what is saved of the logits: the row itself, or for two classes the difference of the two logits"""
    return (z[:, 1] - z[:, 0]).numpy() if z.shape[1] == 2 else z.numpy()


class Part:
    """the rows on which a network is trained, with the encoder learned from them"""

    def __init__(self, a, fit, observed):
        self.encoder = D.fit_encoder(a["num"][fit], a["cat"][fit])
        x, self.limited = D.encode(self.encoder, a["num"][fit], a["cat"][fit])
        self.X, self.y, self.true = torch.from_numpy(x), torch.from_numpy(observed[fit]), torch.from_numpy(a["y"][fit])
        self.wrong = self.y != self.true
        noisy = torch.from_numpy(a["y_sym20"][fit])                          # in both main conditions: how often is the wrong label of the noisy condition predicted?
        self.marked = noisy != self.true
        self.mark = noisy[self.marked]


class Cell:
    def __init__(self, folder, unit, ramps=None, progress=None):
        self.unit, self.folder, self.progress = unit, Path(folder), progress or (lambda *a: None)
        self.key, self.s, self.condition, self.setting = parse(unit)
        self.lr, self.hidden = SETTINGS[self.setting]
        self.info = json.loads((self.folder / self.key / "info.json").read_text(encoding="utf-8"))
        if self.info["problems"]:
            raise ValueError("this data set failed the loading check")
        self.meta = self.info["splits"][self.s]
        self.i, self.k = self.info["index"], len(self.info["classes"])
        a = self.read("train")
        observed, inner = a["y_" + self.condition], a["inner_" + self.condition]
        self.outer = Part(a, np.ones(len(inner), bool), observed)
        self.steps = -(-len(inner) // core.BATCH)
        if self.setting == "main":
            self.inner = Part(a, inner, observed)
            x, _ = D.encode(self.inner.encoder, a["num"][~inner], a["cat"][~inner])
            self.Xv, self.yv, self.yv_true = torch.from_numpy(x), torch.from_numpy(observed[~inner]), torch.from_numpy(a["y"][~inner])
        self.runs, self.nets, self.index, self.window_logits_finite = {}, {}, {}, True
        self.plan = Plan(self.fit, self.steps, self.condition, self.setting, ramps, self.progress)

    def read(self, part):
        path = self.folder / self.key / ("split%d_%s.npz" % (self.s, part))
        if D.sha(path) != self.meta[part + "_sha256"]:
            raise ValueError("checksum of %s differs from info.json" % path.name)
        with np.load(path) as z:
            return {n: z[n] for n in z.files}

    # ------------------------------------------------------------------------------------------ training
    def batches(self, part, r):
        if (part, r) not in self.index:
            self.index[part, r] = core.batches(len(getattr(self, part).y), self.steps * T.WINDOWS, D.seed("batch", self.i, self.s, r))
        return self.index[part, r]

    def train(self, name):
        """one training run; the same settings always give the same network"""
        p, spec, stop = getattr(self, name["part"]), name["spec"], name.get("stop")
        by_window = name["part"] == "inner" and spec == T.spec("none", spec["lr"])
        return core.train(p.X, p.y, self.k, spec, self.batches(name["part"], name["seed"]), D.seed("init", self.i, self.s, name["seed"]), self.steps, hidden=self.hidden,
                          monitor=self.right_on_validation if by_window else None, stop_window=stop)

    def fit(self, spec, part, r, stop=None):
        """the record of a run; inside a cell a run with the same settings is not repeated.

        Before any decision reads it, every logit that is used (training, validation after every window and at the end, averaged weights) and
        every value of the trace of the windows that ran (controller inputs and outputs; the padding stays missing) is checked: a usable run
        with a value that is not finite stops the program (protocol Section 4.12); a finite run that is not usable gets missing counts with
        the reason."""
        name = dict(spec=spec, part=part, seed=r, hidden=list(self.hidden))
        if stop is not None:
            name["stop"] = stop
        rid = run_id(name)
        if rid in self.runs:
            return self.runs[rid]
        p, outer = getattr(self, part), part == "outer"
        for attempt in (1, 2):                                               # an evaluation run that is not finite is repeated once, unchanged
            self.window_logits_finite = True
            out = self.train(name)
            if out["finite"] or not outer:
                break
        tr = out["trace"]
        early = min(V.EARLY, stop or T.WINDOWS)                              # a run that ended early has no decay after its last window
        rec = dict(id=rid, **name, inputs=p.X.shape[1], attempts=attempt, finite=bool(out["finite"]), nonpositive=bool(out["nonpositive"]), factor_min=number(out["factor_min"]), dose=number(out["dose"]),
                   dose_early=number(float(tr[:early, 2].sum())) if out["finite"] else None, dose_layers=[number(x) for x in out["tensor_dose"]], norm0=number(out["norm0"]),
                   norm=number(out["theta"].double().norm()), last_loss=number(tr[(stop or T.WINDOWS) - 1, 3]), steps=out["steps_done"], releases=int(np.nansum(tr[:, 6])))
        rec["usable"] = rec["finite"] and not rec["nonpositive"] and rec["dose"] is not None
        if rec["finite"]:
            z = self.logits(out["theta"], p.X)
            used = [z] if outer else [z, self.logits(out["theta"], self.Xv), self.logits(out["average"], self.Xv)]
            finite = self.window_logits_finite and all(bool(torch.isfinite(u).all()) for u in used)
            if rec["usable"] and not (finite and np.isfinite(tr[:stop or T.WINDOWS]).all()):
                raise ArithmeticError("run %s is usable, but a logit or a value of its trace is not finite (protocol Section 4.12)" % rid)
            rec.update(train_n=len(p.y), wrong_n=int(p.wrong.sum()))
            if finite:
                pred = z.argmax(1)
                rec.update(train_correct=int((pred == p.y).sum()), train_loss=number(F.cross_entropy(z.double(), p.y)), wrong_reproduced=int((pred == p.y)[p.wrong].sum()),
                           wrong_repaired=int((pred == p.true)[p.wrong].sum()))
            else:
                rec.update(train_correct=None, train_loss=None, wrong_reproduced=None, wrong_repaired=None, counts_reason="the logits are not finite")
            if outer and self.plan.further:
                rec.update(marked_n=len(p.mark), marked_predicted=int((pred[p.marked] == p.mark).sum()) if finite else None)
            if not outer:
                rec["val_n"] = len(self.yv)
                if finite:
                    pred = used[1].argmax(1)
                    rec.update(val_correct=int((pred == self.yv).sum()), val_correct_true=int((pred == self.yv_true).sum()), val_correct_average=int((used[2].argmax(1) == self.yv).sum()))
                    if out["seen"]:
                        rec["val_by_window"] = out["seen"]
                else:
                    rec.update(val_correct=None, val_correct_true=None, val_correct_average=None)
        if outer:
            rec["trace"] = tr
            self.nets[rid] = out["theta"], out["average"]
        self.runs[rid] = rec
        self.progress(None, len(self.runs))
        return rec

    def logits(self, theta, X):
        return core.logits(X.shape[1], self.k, self.hidden, theta, X)

    def right_on_validation(self, net):
        """correct validation rows after a window; validation logits that are not finite are noted for the check of the run"""
        with torch.no_grad():
            z = net(self.Xv)
            if not bool(torch.isfinite(z).all()):
                self.window_logits_finite = False
            return int((z.argmax(1) == self.yv).sum())

    # ------------------------------------------------------------------------------------------ whole cell
    def decisions(self):
        """everything that was decided without the test file"""
        ids = lambda part: [x for x, rec in self.runs.items() if rec["part"] == part]
        return dict(unit=self.unit, steps=self.steps, inputs=self.outer.X.shape[1], classes=self.k, training_rows=len(self.outer.y), evaluation_runs=ids("outer"), development_runs=ids("inner"),
                    averaged_runs=self.plan.averaged_runs(), **self.plan.decisions())

    def score(self):
        """opens the test file. Nothing is trained here and no training record changes: a network without finite test logits is
        scored as the class shares of the training part, with the reason (protocol Section 4.12)"""
        t = self.read("test")
        x, _ = D.encode(self.outer.encoder, t["num"], t["cat"])
        X, y = torch.from_numpy(x), t["y"]
        shares = V.class_shares(self.outer.y.numpy(), self.k, len(y))
        ids, saved, traces = [], [], []
        for rid in self.nets:
            rec, z, reason = self.runs[rid], shares, "the training was not finite"
            if rec["finite"]:
                z, reason = stored(self.logits(self.nets[rid][0], X)), None
                if not np.isfinite(z).all():
                    z, reason = shares, "the test logits are not finite"
            rec.update(replaced=reason is not None, replace_reason=reason, test=metrics(z, y, self.k))
            ids.append(rid)
            saved.append(z)
            traces.append(rec.pop("trace"))
        if "shares" in self.plan.roles.values():
            self.runs["shares"] = dict(id="shares", part="outer", spec=None, seed=None, finite=False, usable=False, replaced=True, replace_reason="no network", test=metrics(shares, y, self.k))
            ids.append("shares")
            saved.append(shares)
            traces.append(np.full((T.WINDOWS, len(core.TRACE)), np.nan))
        mean_ids, mean_saved = self.plan.averaged_runs(), []
        for rid in mean_ids:
            rec, average = self.runs[rid], self.nets[rid][1]
            z, reason = shares, "the run itself was replaced" if rec["replaced"] else "no averaged weights" if average is None else None
            if reason is None:
                z = stored(self.logits(average, X))
                if not np.isfinite(z).all():
                    z, reason = shares, "the test logits are not finite"
            rec.update(average_replace_reason=reason, test_average=metrics(z, y, self.k))
            mean_saved.append(z)
        return dict(ids=np.array(ids), logits=np.array(saved, np.float32), traces=np.array(traces, np.float64), y=y, row=t["row"],
                    average_ids=np.array(mean_ids, dtype="U16"), average_logits=np.array(mean_saved, np.float32).reshape(len(mean_ids), *shares.shape))


def write_lines(path, rows):
    tmp = Path(str(path) + ".tmp-%d" % os.getpid())
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        for x in rows:
            f.write(json.dumps(x, sort_keys=True, allow_nan=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def run_cell(folder, unit, out, ramps=None, progress=None, start=None):
    """train, close the decisions, score, and write all files of a cell into `out`; start: checksum of start.json of the run"""
    core.setup()
    clock = [time.time()]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    c = Cell(folder, unit, ramps, progress)
    c.plan.run()
    clock.append(time.time())
    D.write_json(out / "selection.json", c.decisions())
    closed = D.sha(out / "selection.json")
    c.progress("scoring")
    arrays = c.score()
    if D.sha(out / "selection.json") != closed:
        raise AssertionError("the decisions changed after the test file was opened")
    D.write_npz(out / "arrays.npz", **arrays)
    write_lines(out / "runs.jsonl", [r for r in c.runs.values() if r["part"] == "outer"])
    write_lines(out / "development.jsonl", [r for r in c.runs.values() if r["part"] == "inner"])
    clock.append(time.time())
    D.write_json(out / "timing.json", dict(started=clock[0], trained=clock[1], finished=clock[2], cpu_seconds=time.process_time(), pid=os.getpid(), host=platform.node(), **V.environment()))
    D.write_json(out / "done.json", dict(unit=unit, files={n: D.sha(out / n) for n in V.FILES}, runs=len(c.runs), evaluation_runs=len(c.nets), data={p: c.meta[p + "_sha256"] for p in ("train", "test")},
                                         code=V.code_hashes(), start=start, environment=V.environment()))
    return c


class Progress:
    """a small file that the supervisor reads; it is not a result"""

    def __init__(self, path):
        self.path, self.phase, self.began, self.done, self.last = Path(path), "loading", time.time(), 0, 0.0

    def __call__(self, phase=None, done=None):
        now = time.time()
        if phase is not None:
            self.phase, self.began = phase, now
        self.done = self.done if done is None else done
        if phase is None and now - self.last < 5:
            return
        self.last = now
        try:
            D.write_json(self.path, dict(pid=os.getpid(), phase=self.phase, phase_started_at=self.began, runs_done=self.done, cpu_seconds=time.process_time(), written_at=now))
        except OSError:
            pass                                                              # the reader had the file open


# version 9: the explicit checks of a scientific invariant that raise ValueError, as (file, function, start of the message):
# an assignment made twice (plan.py Plan.role), a list of mini-batches or an open-loop program whose length does not match the training
# (core.py train), a negative coefficient path that would be scaled to a total decay (tuning.py scale_path). The files are not changed.
VALUE_INVARIANTS = (("plan.py", "role", "assigned twice: "),
                    ("core.py", "train", "number of mini-batches does not match the number of steps"),
                    ("core.py", "train", "an open-loop program needs one coefficient per window"),
                    ("tuning.py", "scale_path", "a coefficient path cannot be negative"))


def invariant(x):
    """version 9: is the exception `x` the failed check of a scientific invariant? An ArithmeticError or AssertionError always
    (version 8); a ValueError only if its innermost frame is one of VALUE_INVARIANTS (file and function) and its message begins as that
    check writes it. Any other ValueError (a data file that fails its checksum, an unknown unit or setting, an error of a library) is not."""
    if isinstance(x, (ArithmeticError, AssertionError)):
        return True
    if type(x) is not ValueError or x.__traceback__ is None:
        return False
    import traceback
    last = traceback.extract_tb(x.__traceback__)[-1]
    return any(Path(last.filename).name == f and last.name == fn and str(x).startswith(m) for f, fn, m in VALUE_INVARIANTS)


def main():
    a = argparse.ArgumentParser(description="run one cell of F06-MC-010")
    a.add_argument("--data", required=True)
    a.add_argument("--unit", required=True)
    a.add_argument("--out", required=True, help="new folder for this attempt")
    a.add_argument("--ramps", help="JSON file with the two numbers of program 5 for each controller")
    a.add_argument("--progress")
    a.add_argument("--start", help="checksum of start.json of the run; stored in done.json")
    a = a.parse_args()
    try:
        run_cell(a.data, a.unit, a.out, json.loads(Path(a.ramps).read_text(encoding="utf-8")) if a.ramps else None, Progress(a.progress) if a.progress else None, a.start)
    except (ArithmeticError, AssertionError, ValueError) as x:
        # version 8: a failed check of a scientific invariant (a usable run with a value that is not finite, line 119; a
        # replay that misses its total decay, plan.py same_decay and tuning.py scale_path; decisions changed after the test file was opened,
        # run_cell) is not a system error. The worker ends with its own exit code V.INVARIANT, so that the supervisor neither repeats the unit
        # nor starts a further one. Every other error (a file error, memory, a killed process) keeps exit code 1 or the signal and is repeated.
        # Version 9: the explicit invariant checks that raise ValueError (VALUE_INVARIANTS) are classified the same way; every
        # other ValueError is raised again unchanged (exit code 1, the retry path of version 8)
        if not invariant(x):
            raise
        import traceback
        traceback.print_exc()
        sys.stderr.flush()
        print("%s%s: %s" % (V.INVARIANT_MARK, type(x).__name__, x), flush=True)
        return V.INVARIANT


if __name__ == "__main__":
    sys.exit(main())
