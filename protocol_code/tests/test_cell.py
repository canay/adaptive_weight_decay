"""End-to-end tests of one cell on small artificial data.   python test_cell.py <empty work folder>

Checked: every assignment has a scored run; the decisions do not need the test file and do not change with its labels; target runs need
no selection and no clean label; results repeat exactly; verify.check_cell accepts a good cell and rejects every damaged copy."""
import json
import math
import shutil
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cell as C
import data as D
import plan as PL
import tuning as T
import verify as V

WORK = Path(sys.argv[1])
RAMPS = {"A": {"height": 1.5, "tau": 9}, "B": {"height": 4.0, "tau": 14}, "frozen_constants": {"A": .8, "B": 2.0, "AdaDecay": .8, "AWD": .001, "SWD": .1, "CWD": .4}}
rng = np.random.default_rng(3)
FAILED = []


def check(condition, text):
    print(("PASS " if condition else "FAIL ") + text, flush=True)
    if not condition:
        FAILED.append(text)


def artificial(index, key, k, role, splits, n=260):
    x = rng.normal(size=(n, 6))
    cat = rng.integers(0, 3, (n, 2)).astype(np.int32)
    w = rng.normal(size=(6, k))
    y = (x @ w + (cat[:, :1] == 1) * 1.5 * np.arange(k) / k + rng.normal(size=(n, k)) * .4).argmax(1)
    entry = dict(index=index, key=key, name=key, openml_id=None, role=role, rows=n, features=8, classes=k, related_rows=False, drop=[])
    raw = dict(num=x, cat=cat, y=y.astype(np.int64), classes=[str(c) for c in range(k)], columns=[], nominal=[], names=["c%d" % j for j in range(8)], md5=None)
    info = D.prepare(entry, raw, WORK / "data", splits)
    assert not info["problems"], info["problems"]
    return entry


def lines(path):
    return [json.loads(s) for s in Path(path).read_text(encoding="utf-8").splitlines()]


artificial(90, "t90", 2, "development", 1)
artificial(91, "t91", 3, "development", 1)
artificial(92, "t92", 3, "new", 1)
data, unit = WORK / "data", "t91_s0_sym20"
out = WORK / "cells" / unit
t0 = time.perf_counter()
c = C.run_cell(data, unit, out, RAMPS)
print("one cell: %d runs, %.0f s" % (len(c.runs), time.perf_counter() - t0))
sel, runs, arrays = V.load_cell(out)
outer = {x: r for x, r in runs.items() if r["part"] == "outer"}
roles = sel["roles"]

# 1. what was run
check(set(roles) == PL.expected("sym20", "main") and len(roles) == 3 * 85 + 2 * 12 + 3 * len(T.TUNED), "all %d assignments are there (frozen-constant arm included)" % len(roles))
check(all(x in outer for x in roles.values()) and all(outer[x]["seed"] == int(a[-1]) for a, x in roles.items()), "every assignment points to a scored run of its seed")
check(sum(r["part"] == "inner" for r in runs.values()) == 195 + 27 and len(runs) == 222 + len(outer), "222 development runs")
check(V.check_cell(out, unit, data, RAMPS) == [], "the cell passes its check: %s" % V.check_cell(out, unit, data, RAMPS))



class OtherComputer:
    """mathematical functions whose last digit is one step higher or lower, as on a computer with another library"""

    def __getattr__(self, name):
        f = getattr(math, name)
        return (lambda x: math.nextafter(f(x), math.inf if hash(x) % 2 else -math.inf) if f(x) else f(x)) if name in ("log", "exp", "log1p", "expm1") else f


T.math = OtherComputer()
again = PL.Plan(lambda spec, part, r, stop=None: runs.get(V.run_id(dict(dict(spec=spec, part=part, seed=r, hidden=[64, 32]), **({} if stop is None else dict(stop=stop))))) or 1 / 0, sel["steps"], "sym20", "main", RAMPS)
try:
    again.run()
    exact_only = True
except ZeroDivisionError:
    exact_only = False
faults = V.check_cell(out, unit, data, RAMPS)
T.math = math
check(not exact_only and faults == [], "the cell passes its check with mathematical functions of another computer, although the settings differ in the last digits: %s" % faults)

# 2. target decay, replays, averaged weights
goal = {n: T.target_dose(n, .003, sel["steps"]) for n in T.LEVELS}
exact = [x for x in roles if x.startswith("exact") and x not in sel["substitutes"]]
check(exact and all(abs(outer[roles[x]]["dose"] / goal[int(x[5])] - 1) < 1e-6 for x in exact), "exact-match arm within 1e-6 (%d of 12 assignments)" % len(exact))
check(all(abs(outer[roles["target3|fixed|%d" % r]]["dose"] / goal[3] - 1) < 1e-12 for r in PL.SEEDS), "constant 3 has exactly the decay of level 3")
pub = lambda rule, r: outer[roles["published|%s|%d" % (rule, r)]]["dose"]
check(all(abs(outer[roles["%s|%s|%d" % (a, b, r)]]["dose"] - pub(b, r)) <= 2e-6 * max(1e-9, pub(b, r)) for a, rules in (("constant", T.TUNED), ("other", T.CONTROLLERS), ("reversed", T.CONTROLLERS))
          for b in rules for r in PL.SEEDS), "programs 1 to 3 deliver the decay of the online run")
check(outer[roles["schedule|B|1"]]["spec"]["path"] == T.rise(4.0, 14) and outer[roles["schedule|B|1"]]["spec"]["path"][14:] == [4.0] * 16, "program 5 is the frozen ramp")
two = [outer[roles[x]]["trace"][:, 1] for x in ("published|A|1", "published|A|2")]
check(outer[roles["ramp|A|0"]]["spec"]["path"] == T.ramp(np.mean(two, 0))[0], "program 4 uses the two other seeds")
first = outer[roles["target1|AdaDecay|0"]]["spec"]["strength"]
check(all(outer[roles["transfer1|AdaDecay|%d" % r]]["spec"]["strength"] == first for r in (1, 2)), "transfer uses the strength of seed 0")
check(len(arrays["average_ids"]) >= 18 and all("test_average" in outer[x] for x in arrays["average_ids"]), "averaged weights are scored for %d runs" % len(arrays["average_ids"]))
check(all(r["marked_n"] == r["wrong_n"] and r["marked_predicted"] == r["wrong_reproduced"] for r in outer.values()), "in the noisy condition the marked rows are the corrupted rows")
notes = sel["tuning"].values()
print("    hits: %d of %d, mean trials %.2f, states %s, substitutes %s" % (sum(v["hit"] for v in notes), len(notes), np.mean([v["trials"] for v in notes]),
                                                                          {s: sum(v["state"] == s for v in notes) for s in {v["state"] for v in notes}}, sorted(set(sel["substitutes"].values()))))

# 3. test measures against a second formula
p = np.exp(V.full(arrays["logits"][0]) - V.full(arrays["logits"][0]).max(1, keepdims=True))
p /= p.sum(1, keepdims=True)
conf, ok, one = p.max(1), p.argmax(1) == arrays["y"], outer[arrays["ids"][0]]["test"]
ece = sum(abs(ok[m].mean() - conf[m].mean()) * m.mean() for m in [(conf > b / 15) & (conf <= (b + 1) / 15) for b in range(15)] if m.any())
check(abs(ece - one["ece"]) < 1e-12 and abs(-np.log(p[np.arange(len(conf)), arrays["y"]]).mean() - one["nll"]) < 1e-12, "calibration error and log-likelihood")

# 4. what the decisions depend on
C.run_cell(data, unit, WORK / "again" / unit, RAMPS)
same = [D.sha(out / n) == D.sha(WORK / "again" / unit / n) for n in ("selection.json", "runs.jsonl", "development.jsonl")]
b = V.load_cell(WORK / "again" / unit)[2]
check(all(same) and all(np.array_equal(arrays[n], b[n], equal_nan=n == "traces") for n in b), "a second run gives identical results")


def altered(name, part, change):
    """copy of the prepared data in which one file was changed and its checksum corrected"""
    other = WORK / name
    shutil.copytree(data, other)
    f = other / ("t91/split0_%s.npz" % part)
    with np.load(f) as z:
        a = {n: z[n] for n in z.files}
    change(a)
    D.write_npz(f, **a)
    info = V.read_json(other / "t91/info.json")
    info["splits"][0][part + "_sha256"] = D.sha(f)
    D.write_json(other / "t91/info.json", info)
    return other


def permute(a):
    a["y"] = a["y"][rng.permutation(len(a["y"]))]


other = altered("data_test", "test", permute)
C.run_cell(other, unit, WORK / "permuted" / unit, RAMPS)
check(D.sha(out / "selection.json") == D.sha(WORK / "permuted" / unit / "selection.json"), "permuted test labels do not change any decision")
check(D.sha(out / "runs.jsonl") != D.sha(WORK / "permuted" / unit / "runs.jsonl"), "but they change the scores (control)")
(other / "t91/split0_test.npz").unlink()
try:
    C.run_cell(other, unit, WORK / "missing" / unit, RAMPS)
    stopped = False
except FileNotFoundError:
    stopped = True
check(stopped and D.sha(out / "selection.json") == D.sha(WORK / "missing" / unit / "selection.json"), "without the test file the decisions are complete and equal, and scoring stops")
other = altered("data_true", "train", permute)
e = C.run_cell(other, unit, WORK / "true" / unit, RAMPS)
drop = lambda x: {a: {n: v for n, v in note.items() if n != "clean_labels_choose"} for a, note in x["choices"].items()}
s2 = V.read_json(WORK / "true" / unit / "selection.json")
check(all(sel[n] == s2[n] for n in ("roles", "tuning", "substitutes", "notes")) and drop(sel) == drop(s2) and sel["choices"] != s2["choices"], "other true labels change only the diagnostic choice with clean labels")
m = C.Cell(data, unit, RAMPS)
m.plan.published()
m.plan.match(True)
check(all(roles[x] == y for x, y in m.plan.roles.items()) and all(r["part"] == "outer" for r in m.runs.values()) and any(x.startswith("target1|CWD") for x in m.plan.roles), "target, exact and transfer runs are the same without any development run")

# 5. the other conditions and settings
for u, n in (("t91_s0_clean", 222), ("t92_s0_cls20", 195), ("t92_s0_sym40", 195), ("t92_s0_sym20_lr001", 0), ("t92_s0_clean_wide", 0)):
    e = C.run_cell(data, u, WORK / "cells" / u, RAMPS)
    faults = V.check_cell(WORK / "cells" / u, u, data, RAMPS)
    check(not faults and sum(r["part"] == "inner" for r in e.runs.values()) == n, "unit %s: %d runs %s" % (u, len(e.runs), faults))
clean = V.load_cell(WORK / "cells/t91_s0_clean")[1]
r = next(r for r in clean.values() if r["part"] == "outer")
check(r["wrong_n"] == 0 and r["marked_n"] == next(iter(outer.values()))["marked_n"] > 0, "clean condition: the rows that are corrupted in the noisy condition are marked")

# 6. damaged copies must be found
good = WORK / "cells" / unit


def damaged(text, change, want, fix=True):
    f = WORK / "damaged"
    shutil.rmtree(f, ignore_errors=True)
    shutil.copytree(good, f)
    change(f)
    if fix:                                                                  # the checksums are corrected, so only the content can show the damage
        done = V.read_json(f / "done.json")
        done["files"] = {n: D.sha(f / n) for n in done["files"] if (f / n).exists()}
        D.write_json(f / "done.json", done)
    faults = V.check_cell(f, unit, data, RAMPS)
    check(any(w in x for x in faults for w in ([want] if isinstance(want, str) else want)), "%s -> %s" % (text, faults[:1]))


def change_line(name, pick, edit):
    def go(f):
        rows = lines(f / name)
        edit(next(r for r in rows if pick(r)))
        C.write_lines(f / name, rows)
    return go


def change_json(edit):
    def go(f):
        x = V.read_json(f / "selection.json")
        edit(x)
        D.write_json(f / "selection.json", x)
    return go


def change_arrays(edit):
    def go(f):
        with np.load(f / "arrays.npz") as z:
            a = {n: z[n] for n in z.files}
        edit(a)
        D.write_npz(f / "arrays.npz", **a)
    return go


top = max((r for r in runs.values() if r["part"] == "inner" and r["spec"]["rule"] == "fixed" and r["usable"] and r["spec"].get("loss") is None), key=lambda r: r["val_correct"])
check(V.check_cell(good, "t91_s0_clean", data, RAMPS) != [] and V.check_cell(WORK / "cells/t91_s0_clean", unit, data, RAMPS) != [], "a cell under another name is refused")
damaged("a missing file", lambda f: (f / "timing.json").unlink(), "wrong set of files", False)
damaged("an additional file", lambda f: (f / "note.txt").write_text("x"), "wrong set of files", False)
damaged("a changed byte", lambda f: (f / "runs.jsonl").write_bytes((f / "runs.jsonl").read_bytes() + b"\n"), "checksum", False)
damaged("another validation result", change_line("development.jsonl", lambda r: r["id"] == top["id"], lambda r: r.update(val_correct=0)), ("decision differs", "cannot be checked"))
damaged("another setting in a record", change_line("runs.jsonl", lambda r: r["spec"]["rule"] == "AWD", lambda r: r["spec"].update(strength=7.0)), "other settings")
damaged("another number of correct test rows", change_line("runs.jsonl", lambda r: True, lambda r: r["test"].update(correct=r["test"]["correct"] + 1)), "score differs")
damaged("a changed averaged score", change_line("runs.jsonl", lambda r: "test_average" in r, lambda r: r["test_average"].update(ece=.5)), "averaged weights differs")
damaged("a changed assignment", change_json(lambda x: x["roles"].update({"joint|A|0": x["roles"]["joint|A|1"]})), "decision differs: roles")
damaged("a missing assignment", change_json(lambda x: x["roles"].pop("joint|A|0")), "missing or unknown assignments")
damaged("a changed tuning record", change_json(lambda x: x["tuning"]["target1|A|0"].update(trials=99)), "decision differs: tuning")
damaged("a changed logit", change_arrays(lambda a: a["logits"].__setitem__((0, slice(None)), -a["logits"][0])), "score differs")
damaged("a changed trace", change_arrays(lambda a: a["traces"].__setitem__((3, 5, 2), 9.0)), "total decay differs")
damaged("changed test labels", change_arrays(lambda a: a["y"].__setitem__(0, (a["y"][0] + 1) % 3)), "labels or rows differ")


def lose(f):
    rows = lines(f / "runs.jsonl")
    gone = roles["joint|B|2"]
    C.write_lines(f / "runs.jsonl", [r for r in rows if r["id"] != gone])
    change_arrays(lambda a: a.update({n: a[n][a["ids"] != gone] for n in ("logits", "traces", "ids")}))(f)


damaged("a lost run", lose, "cannot be checked")
damaged("a run stored twice", lambda f: C.write_lines(f / "runs.jsonl", lines(f / "runs.jsonl") + lines(f / "runs.jsonl")[:1]), "stored twice")

# 7. a diverging run is repeated once and then replaced by the class shares
m = C.Cell(data, "t90_s0_sym20", RAMPS)
m.plan.role("test", "fixed", 0, m.fit(T.spec("fixed", .003, 5000.0), "outer", 0))
m.plan.role("test", "fixed", 1, None, "test")
m.score()
share = np.bincount(m.outer.y.numpy()) / len(m.outer.y)
rec = m.runs[m.plan.roles["test|fixed|0"]]
check(rec["attempts"] == 2 and rec["replaced"] and abs(rec["test"]["confidence"] - share.max()) < 1e-6 and rec["test"]["top_share"] == 1.0 and m.runs["shares"]["test"] == rec["test"], "a diverging run is repeated once and then replaced")
# 8. test logits that are not finite: class shares with the reason; nothing is trained again and the training record stays
m2 = C.Cell(data, "t90_s0_sym20", RAMPS)
rec = m2.fit(T.spec("fixed", .003, 1.0), "outer", 0)
m2.plan.role("test", "fixed", 0, rec)
theta, average = m2.nets[rec["id"]]
m2.nets[rec["id"]] = theta.clone().fill_(float("inf")), average
m2.score()
check(rec["replaced"] and rec["replace_reason"] == "the test logits are not finite" and rec["finite"] and rec["usable"] and rec["attempts"] == 1 and rec["test"]["top_share"] == 1.0,
      "test logits that are not finite are replaced by the class shares without a new training")


# 9. version 5 (decision 7): finiteness before the selection, and the checks of the stored records that repeat it
def attempt(text, test):
    """an exception counts as a failure, so that every check is reported also on older code"""
    try:
        ok = bool(test())
    except Exception as e:                                                     # noqa: BLE001
        ok, text = False, "%s (%s: %s)" % (text, type(e).__name__, e)
    check(ok, text)


ODD = T.spec("fixed", .003, .3)


class Overflow(C.Cell):
    """the network of one setting gets weights so large that its logits overflow, while the training itself stays finite; with
    nonpositive=True the run is also marked as having a factor that was not positive"""
    nonpositive = False

    def train(self, name):
        out = super().train(name)
        if name["spec"] == ODD:
            out = dict(out, theta=out["theta"] * 1e30, **(dict(nonpositive=True, factor_min=-1.0) if self.nonpositive else {}))
        return out


def usable_stops():
    m = Overflow(data, "t90_s0_sym20", RAMPS)
    try:
        m.fit(ODD, "outer", 0)
    except ArithmeticError as e:
        return "not finite" in str(e)
    return False


attempt("a usable run whose training logits are not finite stops the program before any decision", usable_stops)


def counts_missing():
    m = Overflow(data, "t90_s0_sym20", RAMPS)
    m.nonpositive = True
    a, b = m.fit(ODD, "outer", 0), m.fit(ODD, "inner", PL.DEV)
    return (a["finite"] and not a["usable"] and a["counts_reason"] == b["counts_reason"] == "the logits are not finite" and a["train_n"] == len(m.outer.y)
            and all(a[n] is None for n in ("train_correct", "wrong_reproduced", "wrong_repaired")) and all(b[n] is None for n in ("val_correct", "val_correct_true", "val_correct_average"))
            and b["val_n"] == len(m.yv) and "val_by_window" not in b)


attempt("a finite run with a factor that was not positive and logits that are not finite gets missing counts with the reason", counts_missing)
done_good = V.read_json(good / "done.json")
attempt("a cell whose container is empty or another one does not pass when a pinned container is expected",           # empty on the laptop, the container of the job on the cluster
        lambda: any("the cell: the container is not" in x for x in V.check_cell(good, unit, data, RAMPS, False, dict(start=done_good["start"], environment=done_good["environment"], image="0" * 64))))
first_usable = next(j for j, x in enumerate(arrays["ids"]) if outer[x]["usable"])
damaged("a value of the trace of a usable run that is not finite (weight norm)", change_arrays(lambda a: a["traces"].__setitem__((first_usable, 5, 4), np.nan)), "trace of a usable run is not finite")
damaged("a usable run with a smallest factor below zero", change_line("runs.jsonl", lambda r: r["usable"], lambda r: r.update(factor_min=-1.0)), "does not follow from the smallest factor")
damaged("a count that is not an integer", change_line("runs.jsonl", lambda r: r["finite"] and r["spec"]["rule"] == "AWD", lambda r: r.update(train_correct=float(r["train_correct"]))), "not an integer")
damaged("a count of a usable run that is missing without a reason", change_line("runs.jsonl", lambda r: r["usable"] and r["spec"]["rule"] == "SWD", lambda r: r.update(train_correct=None)), "missing without a reason")
free = {x: r for x, r in runs.items() if r["part"] == "inner" and r["spec"] == T.spec("none", r["spec"]["lr"])}
top = max(n for r in free.values() for n in r["val_by_window"])
calm = next(x for x, r in free.items() if max(r["val_by_window"]) < top and x != sel["choices"]["early|none"]["run"] and r["val_by_window"][-1] > 0)   # its windows decide nothing
damaged("validation counts of the windows that do not end with the validation count of the run",
        change_line("development.jsonl", lambda r: r["id"] == calm, lambda r: r.update(val_by_window=r["val_by_window"][:-1] + [r["val_by_window"][-1] - 1])), "do not end with the validation count")
damaged("an empty list of validation counts of the windows", change_line("development.jsonl", lambda r: r["id"] == calm, lambda r: r.update(val_by_window=[])), "do not end with the validation count")


def caught(action):
    """the ValueError that `action` raises, or None"""
    try:
        action()
    except ValueError as x:
        return x
    return None


def raised_here():
    raise ValueError("assigned twice: a message of plan.py raised in the test")


def test_value_invariants():
    """version 9: the ValueErrors of the explicit invariant checks, called in their real files (an assignment made twice,
    mini-batches or an open-loop program of the wrong length, a negative coefficient path), are invariants (exit code V.INVARIANT in
    cell.main); another ValueError is not, also one of plan.py, one of a subclass, or one with the same message raised elsewhere"""
    import core
    from types import SimpleNamespace
    p = SimpleNamespace(roles={}, substitutes={})
    X, y = np.zeros((4, 3), np.float32), np.zeros(4, np.int64)
    found = [caught(lambda: [PL.Plan.role(p, "published", "A", 0, None) for _ in range(2)]), caught(lambda: core.train(X, y, 2, {"rule": "fixed", "lr": .01}, [0], 0, 1)),
             caught(lambda: core.train(X, y, 2, {"rule": "path", "lr": .01, "path": [0.0]}, [0] * core.WINDOWS, 0, 1)), caught(lambda: T.scale_path([-1.0, 1.0], 1.0, .01, 1))]
    other = [caught(lambda: PL.parse("not_a_unit")), caught(lambda: json.loads("{")), caught(raised_here), ValueError("assigned twice: never raised")]
    return (all(x is not None and C.invariant(x) for x in found) and all(x is not None and not C.invariant(x) for x in other)
            and C.invariant(ArithmeticError("x")) and C.invariant(AssertionError("x")) and not C.invariant(MemoryError("x")))


attempt("test_value_invariants: the explicit ValueError checks of plan.py, core.py and tuning.py are invariants (exit code 65); other ValueErrors are not",
        test_value_invariants)
print("failed:", len(FAILED))
sys.exit(bool(FAILED))
