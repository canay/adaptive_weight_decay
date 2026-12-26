"""Test of repeats/compare.py on complete units that are built from archived rows (no training).

  python repeats/test_compare.py <project folder> <empty work folder>

First set: every repeated run equals its archived run. Expected: no difference anywhere, no STOP, no changed selection, controls equal.
Second set: known changes are put in. Expected: exactly these changes are reported.
"""
import argparse
import contextlib
import csv
import io
import json
import math
import os
import re
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_repeats as RR                                                      # version 9: puts src/ on the path (verify.py, data.py, run.py)
import compare as CO
import repeat as RP

V = RR.V
P, WORK = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
WORK.mkdir(parents=True, exist_ok=True)
WORK = WORK.resolve()
count = {"PASS": 0, "FAIL": 0}
# version 7: every set of units below lies in a folder of WORK, whose start record the units name, as in a real run folder.
# Version 8: the start record has the fields of a production start record (repeats/run_repeats.py) but the role of a test;
# compare.py accepts it only with --fixture, and such a comparison is never a verification
FIXTURE_START = dict(role="test of compare.py", limit=0, code={"repeat.py": RP.sha(RP.__file__), "compare.py": RP.sha(CO.__file__)}, lock="ab" * 32, lock_published="ab" * 32,
                     image_digest_file="cd" * 32, environment=dict(image="sha256 of the container of the test"))
PRODUCTION_START = dict(FIXTURE_START, role="repeats", first_started_at="2026-12-19T00:00:00+03:00")
(WORK / "start.json").write_text(json.dumps(FIXTURE_START, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
START = RP.sha(WORK / "start.json")


def check(name, ok, note=""):
    ok = bool(ok)
    count["PASS" if ok else "FAIL"] += 1
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, "  (%s)" % note if note else ""), flush=True)


def cells(root, pattern="*.json"):
    for f in sorted(root.glob(pattern)):
        yield f.stem, json.loads(f.read_text(encoding="utf-8"))


def csv_rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


num = lambda v: None if v == "" else float(v)


def read_archive():
    """unit -> list of run records with the values of the archive"""
    units = {u: [] for u in RP.all_units()}
    for key, p in cells(P / RP.FACTORIAL / "verified_main/outputs/main/cells"):
        c = p["cell"]
        units["factorial__%s__%s__n%d" % (c["dataset"], c["size"], round(100 * c["noise"]))].append(dict(source="factorial", key=key, setting=c, seed=c["seed"], arm=c["arm"], result=p["row"], data=p["data"], hashes={n: p[n] for n in ("parameter_sha256", "initial_parameters_sha256", "minibatches_sha256")}, n=p["data"]["n_test"]))
    for key, p in cells(P / RP.SEARCH / "outputs/main/cells"):
        c = p["cell"]
        units["search__%s__n%d" % (c["dataset"], round(100 * c["noise"]))].append(dict(source="development" if c["phase"] == "development" else "archived_choice", key=key, setting=c, seed=c["seed"], arm=c["arm"], result=p["metrics"], data=p["data"],
                                                                                        hashes={n: p[n] for n in ("parameter_sha256", "initial_parameters_sha256", "minibatches_sha256")}, n=p["data"]["n_evaluation"]))
    main_table = lambda r: float(r["lr"]) == .003 and (r["method"] == "fixed" or r["method"] == "ctrl" and num(r["lam0"]) == 0)
    for r in csv_rows(P / "results/audit_rerun_20260623/raw_runs.csv"):
        small = r["task"] == "adult_n20"
        if r["task"] in RP.TABLE and not main_table(r) or not small and r["task"] not in RP.TABLE:
            continue
        row = dict(source="table", key="%(task)s__%(method)s__%(lr)s__%(lam0)s__%(seed)s" % r, setting=dict(task=r["task"], method=r["method"], lr=float(r["lr"]), lam0=num(r["lam0"])), seed=int(r["seed"]), arm=r["method"], result=typed(r), n=40)
        for u in ("adult__safe", "adult__old") if small else ("table__" + r["task"],):
            units[u].append(dict(row))
    for r in csv_rows(P / "results/q1_suite_20260625/q1_raw.csv"):
        if r["name"] == "adult_n20" or r["name"].startswith("fashion") and r["method"] == "fixed" and float(r["lam0"]) in (.01, .1, 10.):
            row = dict(source="breadth", key="%(name)s__%(method)s__%(lam0)s__%(seed)s" % r, setting=dict(task=r["name"], method=r["method"], lam0=float(r["lam0"])), seed=int(r["seed"]), arm=r["method"], result=typed(r), n=40)
            for u in ("adult__safe", "adult__old") if r["name"] == "adult_n20" else ("fashion__" + r["name"],):
                units[u].append(dict(row))
    for r in csv_rows(P / RP.STRONG / "outputs/main/confirmatory_raw.csv"):
        if r["dataset"] == "adult_n20":
            for u in ("adult__safe", "adult__old"):
                units[u].append(dict(source="strong", key="%(dataset)s__%(arm)s__%(seed)s" % r, setting=dict(task=r["dataset"], method=r["arm"]), seed=int(r["seed"]), arm=r["arm"], result={k: v for k, v in typed(r).items() if k not in ("dataset", "arm", "seed")}, n=40))
    for r in csv_rows(P / RP.FASHION / "outputs/main/architecture_raw.csv"):
        units["fashion__" + r["dataset"]].append(dict(source="fashion", key="%(dataset)s__%(arm)s__%(seed)s" % r, setting=dict(task=r["dataset"], method=r["arm"], lam0=None), seed=int(r["seed"]), arm=r["arm"], result=typed(r), n=40))
    for r in csv_rows(P / "results/streaming_drift_20260623/streaming_raw.csv"):
        if r["stream"] == "electricity":
            for u in ("stream__old", "stream__safe"):
                units[u].append(dict(source="stream", key="%(method)s__%(lam0)s__%(seed)s" % r, setting=dict(stream=r["stream"], method=r["method"], lam0=float(r["lam0"])), seed=int(r["seed"]), arm=r["method"], result=dict(prequential_acc=float(r["prequential_acc"]))))
    return units


def typed(r):
    """numbers as numbers, as the programs return them"""
    out = {}
    for k, v in r.items():
        try:
            out[k] = None if v == "" else {"True": True, "False": False}[v] if v in ("True", "False") else int(v) if re.fullmatch(r"-?\d+", v) else float(v)
        except ValueError:
            out[k] = v
    return out


def made_logits(accuracy, n, rng, k=2):
    """logits of n rows with exactly this accuracy (rounded to a whole number of rows); the labels are all zero"""
    good = round(accuracy * n)
    z = np.zeros((n, k), dtype=np.float32)
    z[:, 0] = np.where(np.arange(n) < good, 1., -1.) * rng.uniform(.5, 3., n)
    return z[rng.permutation(n)]


def build(folder, units, change=lambda u, rows, info, arrays: None):
    """write the units; logits have the accuracy of the record (a small number of rows where the archive has many)"""
    rng, program = np.random.default_rng(5), RP.sha(RP.__file__)
    grid_rng = np.random.default_rng(6)                                       # version 9.2: own numbers for the held-out grid of valtuned (rng stays as before)
    for u, records in units.items():
        rows, arrays, info = [], {}, dict(unit=u, complete=True, program=program, environment=dict(python="3", numpy="2", torch="2", machine="m", system="s"), start_sha256=START)
        for i, r in enumerate(records):
            r = json.loads(json.dumps(r))
            n, r["id"], r["logits"] = r.pop("n", 0), "r%04d" % i, {}
            v = RP.values(r)
            if n and v is not None:
                parts = dict(test=n, train=40)
                if r["source"] == "development":
                    parts = {}
                    arrays["%s_held" % r["id"]], arrays["y_held"] = made_logits(.8, 40, rng), np.zeros(40, dtype=np.int64)
                    r["logits"]["held"] = dict(array="%s_held" % r["id"], observed="y_held", clean="y_held")
                elif r["arm"] == "valtuned":
                    parts = dict(test=n)
                    for g in RP.GRID:                                         # version 9.2: the exact inventory of valtuned, as adult() keeps
                        arrays["%s_held_%g" % (r["id"], g)], arrays["y_held_grid"] = made_logits(.8, 40, grid_rng), np.zeros(40, dtype=np.int64)     # it
                        r["logits"]["held_%g" % g] = dict(array="%s_held_%g" % (r["id"], g), observed="y_held_grid")
                for part, m in parts.items():
                    share = v["test_acc" if part == "test" else "train_acc"]
                    arrays["%s_%s" % (r["id"], part)] = made_logits(.5 if share is None else share, m, rng)
                    arrays["y_%s_%d" % (part, m)] = np.zeros(m, dtype=np.int64)
                    r["logits"][part] = dict(array="%s_%s" % (r["id"], part), observed="y_%s_%d" % (part, m), clean="y_%s_%d" % (part, m))
            rows.append(r)
        if u.startswith("search"):
            old = json.loads((P / RP.SEARCH / "outputs/main/SELECTION.json").read_text(encoding="utf-8"))["selected"]
            info["choices"] = {k: dict(own=x["hp"], archived=x["hp"], own_accuracy=x["validation_accuracy"], archived_accuracy=x["validation_accuracy"], changed=False) for k, x in old.items() if k.startswith(u[8:] + "__")}
        if u.startswith("adult"):
            info.update(constant_columns=[1, 2], largest_test_value=5., largest_test_value_with_old_scaling=1e8)
        if u.startswith("stream"):
            info.update(constant_columns=[4, 5, 6], share_of_rows_reached=.6, largest_value=5., largest_value_with_old_scaling=1e8)
        change(u, rows, info, arrays)
        info["runs"] = len(rows)
        d = folder / u
        d.mkdir(parents=True)
        (d / "runs.jsonl").write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows), encoding="utf-8", newline="\n")
        np.savez(d / "arrays.npz", **arrays)
        (d / "info.json").write_text(json.dumps(info, sort_keys=True), encoding="utf-8", newline="\n")
        (d / "done.json").write_text(json.dumps({n: RP.sha(d / n) for n in ("runs.jsonl", "arrays.npz", "info.json")}), encoding="utf-8", newline="\n")


def run(cells_folder, out, *more, fixture=True):
    """version 8: the synthetic units are compared with --fixture, except in a trial with --partial or when fixture is False"""
    more = more + (("--fixture",) if fixture and "--partial" not in more else ())
    sys.argv = ["compare.py", "--project", str(P), "--cells", str(cells_folder), "--out", str(out), *more]
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        code = CO.main()
    return code, text.getvalue(), json.loads((out / "results.json").read_text(encoding="utf-8")) if (out / "results.json").exists() else None


def attempt(name, test):
    """an exception (also the exit of an unknown option) counts as a failure, so that every check of version 5 is reported also on older code"""
    try:
        ok, note = test()
    except BaseException as e:                                                 # noqa: BLE001
        ok, note = False, "%s: %s" % (type(e).__name__, e)
    check(name, ok, str(note)[:300])


# The made logits of the table, breadth, strong, Fashion-MNIST and search runs have 40 rows, so their accuracies are rounded. The check of a
# unit compares accuracies with stored logits; it has its own test (test_repeats.py, test_run_repeats.py) and is made shallow here.
deep = RP.check_unit
RP.check_unit = lambda *a, **k: deep(*a, **dict(k, thorough=False))

units = read_archive()
n = {u: len(r) for u, r in units.items()}
check("the archive holds every run of the plan", all(n[u] == RP.all_units()[u][0] for u in n), str({u: (n[u], RP.all_units()[u][0]) for u in n if n[u] != RP.all_units()[u][0]}))

# ---- first set: no change
build(WORK / "same", units)
code, text, R = run(WORK / "same", WORK / "out_same")
SAME = (code, R)                                                              # version 8: the accepted case of several refusals below
check("complete set: exit code 0, complete, no STOP", code == 0 and R["complete"] and "STOP" not in text, text.strip()[:200])
e = R["equality"]
check("every run equals its archived run", all(x["runs"] == x["same_state"] and not x["largest_gap"] and not x["largest_ece_gap"] and x["without_archived_run"] == 0 and x["identical_inputs"] in (None, x["runs"]) for x in e.values()), str({k: (x["runs"], x["identical_accuracy"]) for k, x in e.items()}))
f = R["followups"]
check("interaction and comparisons of both follow-up experiments do not move", f["factorial"]["difference_repeat"] == 0 and f["search"]["difference_repeat_archived_choice"] == f["search"]["difference_repeat_own_choice"] == 0)
check("180 selections, none changed", f["search"]["selections"]["total"] == 180 and not f["search"]["selections"]["changed"], str(f["search"]["selections"]["total"]))
s = R["small_task"]["statistics"]
check("archived statistics programs: control equals the written files, no value changes", all(x["control_equals_written"] and not x["changed"] for x in s.values()), str({k: (x["control_equals_written"], x["values"], len(x["changed"])) for k, x in s.items()}))
r = R["stream"]["reading"]
summary = json.loads((P / "results/streaming_drift_20260623/streaming_summary.json").read_text(encoding="utf-8"))["electricity"]
check("Electricity: the archived summary is found again", r["archive"] == r["stream__old"] == r["stream__safe"] and abs(r["archive"]["A"] - summary["ctrl"]) < 6e-5 and abs(r["archive"]["best"] - summary["oracle"]) < 6e-5 and r["archive"]["best_constant"] == "constant %g" % summary["oracle_lam"] and abs(r["archive"]["median"] - summary["median"]) < 6e-5)
report = (WORK / "out_same/results.md").read_text(encoding="utf-8").splitlines()
tables, broken = 0, []
for a, b in zip(report, report[1:]):
    if a.startswith("|") and b.startswith("|---"):
        tables, width = tables + 1, a.count("|")
    if a.startswith("|") and a.count("|") != width:
        broken.append(a[:80])
check("every table of the report has straight columns", tables > 12 and not broken, "%d tables%s" % (tables, "; broken: %s" % broken[:2] if broken else ""))

# ---- second set: known changes
KEY = "digits__n20__ctrlB"
moved = {}


def change(u, rows, info, arrays):
    if u.startswith("factorial") and u.endswith("n20"):
        for x in rows:
            if x["arm"] in CO.OURS and x["setting"]["control"] == "online":
                x["result"]["test_acc"] += .01                                  # the mean interaction must rise by one point
    if u == "search__digits__n20":
        info["choices"][KEY]["changed"] = True
        info["choices"][KEY]["own"] = dict(info["choices"][KEY]["own"], index=99)
        for x in [x for x in rows if x["source"] == "archived_choice" and x["arm"] == "ctrlB"]:
            y = json.loads(json.dumps(x))
            y.update(source="own_choice", key=re.sub(r"__i\d+__", "__i99__", y["key"]), id="r%04d" % len(rows))
            y["setting"]["hp"]["index"] = 99
            y["result"]["accuracy"] = x["result"]["accuracy"] - .018
            rows.append(y)
    if u == "adult__safe":
        for x in rows:
            if x["source"] in ("table", "breadth") and x["arm"] in ("ctrl", "ctrlA") or x["source"] == "strong" and x["arm"] == "ctrlA":
                x["result"]["test_acc"] += .02
    if u == "stream__safe":
        for x in rows:
            if x["arm"] == "ctrl":
                x["result"]["prequential_acc"] += .1


build(WORK / "changed", units, change)
code, text, R = run(WORK / "changed", WORK / "out_changed")
f = R["followups"]
check("a shift of one point in the interaction is found and stops: exit code 3 and the file STOP in the run folder", code == 3 and abs(f["factorial"]["difference_repeat"] - 1) < 1e-9 and f["factorial"]["stop_repeat"] and "STOP: factorial, repeat:" in text
      and "factorial, repeat: the mean interaction differs" in (WORK / "STOP").read_text(encoding="utf-8"), text.strip()[-200:])
check("v8: with no other fault, the Controls section of results.md names the stop", R["faults"] == [] and "- STOP: factorial, repeat: the mean interaction differs" in (WORK / "out_changed/results.md").read_text(encoding="utf-8")
      and "not a verification ()" not in (WORK / "out_changed/results.md").read_text(encoding="utf-8"), R["faults"][:2])
(WORK / "STOP").unlink()
check("changed selection: named, and only the version with own choices moves (digits 1.8 points lower for one of two rules in one of nine sets)", list(f["search"]["selections"]["changed"]) == [KEY] and f["search"]["difference_repeat_archived_choice"] == 0 and abs(f["search"]["difference_repeat_own_choice"] + 1.8 / 2 / 9) < 1e-9, "%.4f" % f["search"]["difference_repeat_own_choice"])
e = R["equality"]
check("runs with a new choice are counted as runs without an archived run", e["own_choice (search)"]["runs"] == e["own_choice (search)"]["without_archived_run"] == 3)
s = R["small_task"]["statistics"]
check("corrected rows reach the three statistics programs", all(x["control_equals_written"] and x["changed"] for x in s.values()), str({k: (x["values"], len(x["changed"]), len(x["changed_verdicts"])) for k, x in s.items()}))
a = R["small_task"]["arms"]
key = next(k for k in a if k.startswith("table / ctrl / lr 0.003 / start 0"))
check("adult_n20 table: corrected value two points above the archive, old scaling equal", abs(a[key]["adult__safe"]["test_acc"] - a[key]["archive"]["test_acc"] - .02) < 1e-9 and abs(a[key]["adult__old"]["test_acc"] - a[key]["archive"]["test_acc"]) < 1e-12)
r = R["stream"]["reading"]
check("Electricity: the corrected rule A is ten points higher", abs(r["stream__safe"]["A"] - r["archive"]["A"] - .1) < 1e-9 and r["stream__old"] == r["archive"])
c = R["stream"]["control_old_scaling_meets_archive"]
check("Electricity: the control of the old scaling against the archive is made for every run", c["met"] and c["runs"] == c["equal"] == 40 and "40 of 40 runs with the old scaling equal their archived value" in (WORK / "out_changed/results.md").read_text(encoding="utf-8"), c)
check("records and trainings are kept apart (70 development trainings inside the two Adult units)", R["trainings"] == R["runs"] + 70, "%d records, %d trainings" % (R["runs"], R["trainings"]))

# ---- an incomplete set is refused
import shutil
part = WORK / "part"
part.mkdir()
shutil.copytree(WORK / "same/table__digits_full", part / "table__digits_full")
code, text, R = run(part, WORK / "out_part")
check("an incomplete set is refused without --partial", code == 2 and R is None)


# ---- version 5 (decision 10): D4 is compared on its own before D5 and D6; missing or unmet controls end with a failing exit code
def d4_same():
    code, text, R = run(WORK / "same", WORK / "out_d4_same", "--stage", "d4")
    ok = code == 0 and R["stage"] == "d4" and R["units"] == 54 and R["complete"] and R["faults"] == [] and "calibration" not in R and R["followups"]["factorial"]["difference_repeat"] == 0
    return ok and R["followups"]["factorial"]["archive_reproduced"] and R["followups"]["search"]["archive_reproduced"] and (WORK / "out_d4_same/results.md").exists(), (code, text.strip()[-150:])


attempt("v5: the comparison of D4 alone (54 units): exit code 0, the archived comparisons are reproduced", d4_same)


def d4_changed():
    code, text, R = run(WORK / "changed", WORK / "out_d4_changed", "--stage", "d4")
    stop = (WORK / "STOP").read_text(encoding="utf-8") if (WORK / "STOP").exists() else ""
    (WORK / "STOP").unlink(missing_ok=True)
    return code == 3 and R["followups"]["factorial"]["stop_repeat"] and "factorial, repeat" in stop and set(R["equality"]) <= {"factorial (factorial)", "development (search)", "archived_choice (search)", "own_choice (search)"}, code


attempt("v5: the comparison of D4 alone stops the work after a shift of one point: exit code 3 and STOP", d4_changed)
# version 8: the synthetic set is a test (--fixture), never a verification; "Every control was met" is tested on the same units
# under a production start record below
attempt("v5: the complete set with every control met ends with exit code 0 and names no fault",
        lambda: (lambda c, t, R: (c == 0 and R["faults"] == [] and "No control failed in this comparison, but it is not a verification (test of compare.py with synthetic units, --fixture)"
                                  in (WORK / "out_same2/results.md").read_text(encoding="utf-8"), c))(*run(WORK / "same", WORK / "out_same2")))


def control_unmet():
    """the Electricity control is not met and an archived statistics program does not give its file again: both are named, the report is
    written, and the exit code fails"""
    def other(u, rows, info, arrays):
        if u == "stream__old":
            rows[0]["result"]["prequential_acc"] += .01
    build(WORK / "control", units, other)
    keep = CO.statistics

    def spoiled(P_, source, rows, folder):
        out = keep(P_, source, rows, folder)
        return dict(out, value_that_is_not_archived=1.0) if folder.name == "table_archive" else out
    CO.statistics = spoiled
    try:
        code, text, R = run(WORK / "control", WORK / "out_control")
    finally:
        CO.statistics = keep
    f = " ".join(R["faults"]) if R else ""
    return (code == 4 and "Electricity stream is not met: 39 of 40" in f and "statistics program of the table rows does not give its archived file again" in f
            and (WORK / "out_control/results.md").exists() and "## Controls" in (WORK / "out_control/results.md").read_text(encoding="utf-8")), (code, f[:200])


attempt("v5: an unmet Electricity control and archived statistics that are not reproduced end with exit code 4 after the report is written", control_unmet)


def control_missing():
    gone = WORK / "without_controls"
    shutil.copytree(WORK / "same", gone, ignore=shutil.ignore_patterns("stream__old", "adult__safe"))
    code, text, R = run(gone, WORK / "out_without_controls", "--partial")
    f = " ".join(R["faults"]) if R else ""
    return code == 4 and "control of the Electricity stream is missing" in f and "controls of the archived statistics programs are missing" in f, (code, f[:200])


attempt("v5: missing controls end with exit code 4 (also with --partial)", control_missing)


def d4_not_reproduced():
    keep = CO.factorial_tests

    def shifted(index):
        out = keep(index)
        out["E1"][0] = dict(out["E1"][0], mean=out["E1"][0]["mean"] + 1)
        return out
    CO.factorial_tests = shifted
    try:
        code, text, R = run(WORK / "same", WORK / "out_d4_not_reproduced")
    finally:
        CO.factorial_tests = keep
    return code == 4 and R["followups"]["factorial"]["archive_reproduced"] is False and any("factorial experiment cannot be reproduced" in x for x in R["faults"]), code


attempt("v5: archived comparisons that cannot be reproduced from the archived runs end with exit code 4 after the report is written (it stopped with an assertion)", d4_not_reproduced)


# ---- version 6
def adult_control():
    """the same set: the control of Adult with the old scaling is met for every source; then the table rows of the old-scaling repeat move by
    0.6 points: the control of that source is not met, the report is written, exit code 4"""
    code, text, R = run(WORK / "same", WORK / "out_same_v6")
    c = R["small_task"]["control_old_scaling_meets_archive"]
    first = code == 0 and all(c[s]["met"] and c[s]["runs"] == n and abs(c[s]["difference_points"]) < 1e-9 for s, n in (("table", 195), ("breadth", 60), ("strong", 45)))
    first &= all("old_scaling_minus_archive" in x and not x["old_scaling_minus_archive"]["changed"] and "corrected_minus_old_scaling" in x for x in R["small_task"]["statistics"].values())

    def moved(u, rows, info, arrays):
        if u == "adult__old":
            for x in rows:
                if x["source"] == "table":
                    x["result"]["test_acc"] += .006
    build(WORK / "adult_moved", units, moved)
    code2, text2, R2 = run(WORK / "adult_moved", WORK / "out_adult_moved")
    f = " ".join(R2["faults"]) if R2 else ""
    md = (WORK / "out_adult_moved/results.md").read_text(encoding="utf-8") if R2 else ""
    second = (code2 == 4 and "control of Adult with the old scaling is not met for the table rows" in f and "breadth rows" not in f
              and "Control of the old scaling, table rows" in md and abs(R2["small_task"]["control_old_scaling_meets_archive"]["table"]["difference_points"] - .6) < 1e-6)
    return first and second, (code, code2, f[:200])


attempt("v6: the control of Adult with the old scaling: met per source in the same set; a shift of 0.6 points in one source is not met (exit code 4 after the report)", adult_control)


def adult_old_missing():
    gone = WORK / "without_adult_old"
    shutil.copytree(WORK / "same", gone, ignore=shutil.ignore_patterns("adult__old"))
    code, text, R = run(gone, WORK / "out_without_adult_old")
    f = " ".join(R["faults"]) if R else ""
    return code == 4 and R is not None and "control of Adult with the old scaling is missing for the table rows" in f and not R["complete"], (code, f[:200])


attempt("v6: a missing unit with the old scaling is a missing control: the report is written and the exit code is 4 (not 2), also without --partial", adult_old_missing)


def decisions_first():
    changed, verdicts = CO.differences({"a": {"p": 0.04999999999, "mean": 1.0}}, {"a": {"p": 0.05000000001, "mean": 1.0}})
    one_side, v2 = CO.differences({"a": {"p": .01}}, {"a": {}})
    # version 7: the empty dictionary of the second side is a value of its own, so it is named beside the missing p value
    return (changed == {} and list(verdicts) == ["a/p"] and list(one_side) == ["a", "a/p"] and list(v2) == ["a/p"]
            and CO.leaf_faults({"x": None, "y": 1.0}, {"y": 1.0}) == ["x"] and CO.leaf_faults({"y": 1.0}, {"y": "1.0"}) == ["y"] and CO.leaf_faults({"y": True}, {"y": 1}) == ["y"]
            and CO.leaf_faults({"y": 1.0, "z": "a"}, {"y": 1.0 + 1e-12, "z": "a"}) == []), (changed, verdicts)


attempt("v6: decisions are compared before numeric closeness, a value of one side only is a change, and the control compares key sets and kinds of value", decisions_first)


def program_fails():
    keep = CO.statistics

    def broken(P_, source, rows, folder):
        if folder.name == "breadth_archive":
            raise RuntimeError("the archived program stopped")
        return keep(P_, source, rows, folder)
    CO.statistics = broken
    try:
        code, text, R = run(WORK / "same", WORK / "out_program_fails")
    finally:
        CO.statistics = keep
    f = " ".join(R["faults"]) if R else ""
    md = (WORK / "out_program_fails/results.md").read_text(encoding="utf-8") if R else ""
    return code == 4 and "statistics program of the breadth rows failed: RuntimeError: the archived program stopped" in f and "the archived program FAILED" in md, (code, f[:200])


attempt("v6: an archived statistics program that fails is written into the report and gives exit code 4 (it ended the comparison before the report)", program_fails)


def broken_unit():
    bad_set = WORK / "broken_unit"
    shutil.copytree(WORK / "same", bad_set)
    q = bad_set / "table__digits_full/runs.jsonl"
    q.write_bytes(q.read_bytes() + b"\n")
    code, text, R = run(bad_set, WORK / "out_broken_unit")
    return code == 2 and R is None and "fail their check" in text, code


attempt("v6: a unit that fails its check stops the comparison with exit code 2 before anything is written (it was an assertion)", broken_unit)


def start_record():
    with_start = WORK / "with_start"
    shutil.copytree(WORK / "same", with_start / "cells")
    # version 8: a valid start record of a test, but another one than the units name
    (with_start / "start.json").write_text(json.dumps(dict(FIXTURE_START, first_started_at="another start"), sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    code, text, R = run(with_start / "cells", WORK / "out_with_start")
    return code == 2 and R is None and "another start record" in text, code


attempt("v6: units that do not name the start record of their run folder are refused (exit code 2)", start_record)


# ---- version 7
def no_start_record():
    """a complete set whose run folder has no start record: refused (exit code 2, nothing written); with --partial a trial, never a verification"""
    alone = WORK / "no_start" / "cells"
    shutil.copytree(WORK / "same", alone)
    code, text, R = run(alone, WORK / "out_no_start")
    code2, text2, R2 = run(alone, WORK / "out_no_start_partial", "--partial")
    md = (WORK / "out_no_start_partial/results.md").read_text(encoding="utf-8") if R2 else ""
    return (code == 2 and R is None and "no start record" in text and code2 == 0 and R2["partial"] and not R2["verified"] and R2["start_record"] is None
            and "not a verification (trial with --partial)" in md and "Every control was met" not in md), (code, code2)


attempt("v7: a full comparison needs the start record of the run folder (exit code 2); a trial with --partial is never called a verification", no_start_record)
# version 8: with --fixture the same set names its start record but is never a verification (the verification of the same units
# under a production start record is tested in production_start below)
attempt("v7: the full comparison of the same set names its start record; as a test (--fixture) it is not a verification",
        lambda: (lambda c, t, R: (c == 0 and not R["verified"] and R["fixture"] and not R["partial"] and R["start_record"] == START and R["start_role"] == "test of compare.py", c))(*run(WORK / "same", WORK / "out_same_v7")))


def threshold_and_empty():
    """a value within the tolerance on the other side of .05 is a fault of the control, and an empty container is a leaf of its own"""
    return (CO.leaf_faults({"a": {"p": 0.04999999999}}, {"a": {"p": 0.05000000001}}) == ["a/p"] and CO.leaf_faults({"a": {}, "b": 1.0}, {"b": 1.0}) == ["a"]
            and CO.leaf_faults({"a": []}, {"a": [1.0]}) == ["a", "a/[0]"] and                # version 8: a list position is written [i]
 CO.leaf_faults({"a": {"p": .2}, "b": []}, {"a": {"p": .2 + 1e-13}, "b": []}) == []), ""


attempt("v7: the control compares the decision of every value first (a p value on the other side of .05 within the tolerance is a fault), and an empty dictionary or list is never lost", threshold_and_empty)


def exactly_half():
    """the Adult control and the stop rule: a difference of exactly 0.5 points meets the limit, also when double precision leaves it above 0.5
    (60 runs: archive 3375/4500 each, repeat 3397/4500 and 3398/4500 in turn, a difference of exactly 0.5 points)"""
    pairs = [((3397 if i % 2 else 3398) / 4500, 3375 / 4500) for i in range(60)]
    d = 100 * (math.fsum(x for x, _ in pairs) - math.fsum(y for _, y in pairs)) / len(pairs)
    naive = 100 * (float(np.mean([x for x, _ in pairs])) - float(np.mean([y for _, y in pairs])))
    return CO.within(d) and CO.within(naive) and CO.within(-.5) and not CO.within(.5000001) and not CO.within(-.5000001), (d, naive)


attempt("v7: a difference of exactly 0.5 points meets the limit of the Adult control and of the stop rule (rounded to 1e-9 points)", exactly_half)


def unreadable_inputs():
    """an info.json without the field complete stops with exit code 2; an archived decision file that cannot be read is a fault of the control
    (exit code 4 after the report); an archive that cannot be read ends with exit code 4"""
    bad_set = WORK / "no_complete"
    shutil.copytree(WORK / "same", bad_set)
    d = bad_set / "table__digits_full"
    info = json.loads((d / "info.json").read_text(encoding="utf-8"))
    info.pop("complete")
    (d / "info.json").write_text(json.dumps(info, sort_keys=True), encoding="utf-8", newline="\n")
    (d / "done.json").write_text(json.dumps({n: RP.sha(d / n) for n in ("runs.jsonl", "arrays.npz", "info.json")}), encoding="utf-8", newline="\n")
    a = run(bad_set, WORK / "out_no_complete")

    class Damaged:
        """json with a damaged archived decision file of the factorial experiment"""
        def __getattr__(self, name):
            return getattr(json, name)

        @staticmethod
        def loads(s, *more, **kw):
            if '"E1_primary"' in s:
                raise ValueError("the archived decision file is damaged (test)")
            return json.loads(s, *more, **kw)
    keep = CO.json
    CO.json = Damaged()
    try:
        b = run(WORK / "same", WORK / "out_damaged_decision")
    finally:
        CO.json = keep
    f = " ".join(b[2]["faults"]) if b[2] else ""
    md = (WORK / "out_damaged_decision/results.md").read_text(encoding="utf-8") if b[2] else ""
    sys.argv = ["compare.py", "--project", str(WORK / "empty_project"), "--cells", str(WORK / "same"), "--out", str(WORK / "out_empty_project"), "--fixture"]
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        c = CO.main()
    # version 8: an archive that cannot be read is a fault of the control; the report is written (it ended before the report)
    return (a[0] == 2 and a[2] is None and "not readable" in a[1] and b[0] == 4 and "decision file of the factorial experiment cannot be read" in f
            and b[2]["followups"]["factorial"]["archive_reproduced"] is False and not b[2]["verified"] and "Every control was met" not in md
            and c == 4 and "archived tables cannot be read" in text.getvalue() and (WORK / "out_empty_project/results.md").exists()), (a[0], b[0], c)


attempt("v7: unreadable inputs never crash: a unit without its field complete gives exit code 2, a damaged archived decision file and an unreadable archive give exit code 4", unreadable_inputs)


# ---- version 8
def rewrite(folder, unit, rows=None, info=None, arrays=None, done=None):
    """change one unit of a set in place (rows, info and arrays by functions that change them) and write its done.json again, or the given text"""
    d = folder / unit
    if rows:
        r = [json.loads(x) for x in (d / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
        rows(r)
        (d / "runs.jsonl").write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in r), encoding="utf-8", newline="\n")
    if info:
        x = json.loads((d / "info.json").read_text(encoding="utf-8"))
        info(x)
        (d / "info.json").write_text(json.dumps(x, sort_keys=True), encoding="utf-8", newline="\n")
    if arrays:
        with np.load(d / "arrays.npz") as z:
            x = {n: z[n] for n in z.files}
        arrays(x)
        np.savez(d / "arrays.npz", **x)
    (d / "done.json").write_text(json.dumps({n: RP.sha(d / n) for n in ("runs.jsonl", "arrays.npz", "info.json")}) if done is None else done, encoding="utf-8", newline="\n")


# Version 9: a production comparison checks the actual inputs. The test builds them as a production run has them: a lock record
# that lists every program of this version (src/, repeats/), the real file of pinned container digests and a stand-in protocol, in the form
# of tools/make_lock.py; the container digest F06_IMAGE is the pinned line of f06_cpu.sif (inside the CPU container of jobs/partc6.slurm it
# already is); the start record is written by run_repeats.first_start itself. PRODUCTION_START above (lock "ab"*32, pinned file "cd"*32, an
# arbitrary container) is the synthetic record that version 8 accepted as a production run: it must now be refused.
CODE = Path(CO.__file__).resolve().parent.parent
PINS = CODE / "configs/container.sha256"
PINNED = V.pinned_image(PINS, V.CPU_IMAGE)
os.environ["F06_IMAGE"] = PINNED


def make_lock(folder):
    """LOCK.json in the form of tools/make_lock.py (paths relative to the lock record); returns its path and its digest"""
    folder.mkdir(parents=True, exist_ok=True)
    protocol = folder / "F06_MC010_PROTOCOL.md"
    protocol.write_text("# test protocol of test_compare.py\n", encoding="utf-8", newline="\n")
    files = sorted([*CODE.glob("src/*.py"), *CODE.glob("repeats/*.py")]) + [protocol, PINS]
    RR.D.write_json(folder / "LOCK.json", dict(change_id="F06-MC-010", protocol_sha256=RR.D.sha(protocol), files={os.path.relpath(f, folder).replace(os.sep, "/"): RR.D.sha(f) for f in files}))
    return folder / "LOCK.json", RR.D.sha(folder / "LOCK.json")


LOCK, PUBLISHED = make_lock(WORK / "lock")
LOCKED = ("--freeze", str(LOCK), "--lock-sha256", PUBLISHED, "--image-digest", str(PINS))


def production_folder(name, units_from=None, environment=True):
    """a run folder as run_repeats.py makes it under the lock record: its start record from first_start, the units of the same set naming it,
    with the environment of this process (environment=False keeps the environment of the synthetic units)"""
    folder = WORK / name
    folder.mkdir(parents=True)
    assert RR.first_start(folder, argparse.Namespace(trial=False, limit=0, freeze=str(LOCK), lock_sha256=PUBLISHED, image_digest=str(PINS), project=str(P))) == []
    shutil.copytree(units_from or WORK / "same", folder / "cells")
    digest, here = RP.sha(folder / "start.json"), CO.environment_here()
    for d in sorted((folder / "cells").iterdir()):
        rewrite(folder / "cells", d.name, info=lambda x: x.update(start_sha256=digest, **(dict(environment=dict(x["environment"], **here)) if environment else {})))
    return folder


def production_start():
    """The start record decides. The synthetic set (role of a test) is refused without --fixture (exit
    code 2, nothing written) and with --fixture is never a verification. The synthetic production record of version 8 (lock "ab"*32, pinned
    file "cd"*32, an arbitrary container) is refused as a production comparison, with and without the lock arguments (it was a verification);
    it is refused with --fixture too; a record of a trial, without the measured container digest, or whose lock record is not the published
    one, is refused; units that another repeat.py made than the one the record names are refused (exit code 2)"""
    c1, t1, R1 = run(WORK / "same", WORK / "out_v8_test_as_production", fixture=False)
    c2, t2, R2 = run(WORK / "same", WORK / "out_v8_fixture")
    md2 = (WORK / "out_v8_fixture/results.md").read_text(encoding="utf-8") if R2 else ""
    synthetic = WORK / "synthetic_production"
    shutil.copytree(WORK / "same", synthetic / "cells")
    (synthetic / "start.json").write_text(json.dumps(PRODUCTION_START, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    for d in sorted((synthetic / "cells").iterdir()):
        rewrite(synthetic / "cells", d.name, info=lambda x: x.update(start_sha256=RP.sha(synthetic / "start.json")))
    c3, t3, R3 = run(synthetic / "cells", WORK / "out_v9_synthetic_production", fixture=False)
    c3b, t3b, R3b = run(synthetic / "cells", WORK / "out_v9_synthetic_production_locked", *LOCKED, fixture=False)
    c4, t4, R4 = run(synthetic / "cells", WORK / "out_v8_production_as_fixture")
    refused = []
    for name, change, words in (("trial", dict(role="trial", limit=2), "role 'trial'"), ("no_image", dict(environment=dict(image="")), "measured container digest"),
                                ("lock", dict(lock_published="ef" * 32), "published digest")):
        (WORK / ("start_" + name) / "cells").mkdir(parents=True)
        (WORK / ("start_" + name) / "start.json").write_text(json.dumps(dict(PRODUCTION_START, **change)), encoding="utf-8", newline="\n")
        c, t, R = run(WORK / ("start_" + name) / "cells", WORK / ("out_v8_start_" + name), *LOCKED, fixture=False)
        refused.append(c == 2 and R is None and words in t)
    keep = (WORK / "start.json").read_bytes()                                 # units of another repeat.py: the check of the units (with --fixture)
    other = WORK / "other_program"
    shutil.copytree(WORK / "same", other / "cells")
    (other / "start.json").write_text(json.dumps(dict(FIXTURE_START, code=dict(FIXTURE_START["code"], **{"repeat.py": "00" * 32}))), encoding="utf-8", newline="\n")
    for d in sorted((other / "cells").iterdir()):
        rewrite(other / "cells", d.name, info=lambda x: x.update(start_sha256=RP.sha(other / "start.json")))
    c5, t5, R5 = run(other / "cells", WORK / "out_v8_other_program")
    return (c1 == 2 and R1 is None and "role 'test of compare.py', not 'repeats'" in t1
            and c2 == 0 and R2["fixture"] and not R2["verified"] and not R2["corrected_values_replace_archived"] and "not a verification (test of compare.py with synthetic units, --fixture)" in md2
            and "Every control was met" not in md2 and "The corrected values replace the archived ones: no" in md2
            and c3 == 2 and R3 is None and "needs the lock record (--freeze)" in t3
            and c3b == 2 and R3b is None and "not those of the start record" in t3b and "file of pinned container digests is not the one of the start record" in t3b
            and c4 == 2 and R4 is None and "not 'test of compare.py'" in t4 and all(refused) and len(refused) == 3
            and c5 == 2 and R5 is None and "another version of the program" in t5 and (WORK / "start.json").read_bytes() == keep), (c1, c2, c3, c3b, c4, refused, c5, t3b.strip()[-300:])


attempt("v8 and v9: the synthetic production record of version 8 is refused (it was a verification); the test record needs --fixture "
        "and is never one; a trial, a missing container digest, an unpublished lock record and units of another repeat.py are refused (exit code 2)", production_start)


def test_verification_logic():
    """A test of the verification logic (version 9.1: it is no evidence of a production run; the units are synthetic,
    built from archived rows, and the lock record is made by this test). Accepted case: the same units in a run folder made under that lock
    record (start record of run_repeats.first_start, units naming it, the environment of this process) pass every check of a production
    comparison at stage all (the logic would let the corrected values replace the archived ones) and give exit code 0 at stage d4. Refused
    (exit code 2, nothing written): no lock arguments (both stages), another published digest, another container (F06_IMAGE), units of
    another environment, a start record with another compare.py, with other archived inputs or with another environment"""
    prod = production_folder("production")
    c1, t1, R1 = run(prod / "cells", WORK / "out_v9_production", *LOCKED, fixture=False)
    md1 = (WORK / "out_v9_production/results.md").read_text(encoding="utf-8") if R1 else ""
    c2, t2, R2 = run(prod / "cells", WORK / "out_v9_production_d4", "--stage", "d4", *LOCKED, fixture=False)
    seen = dict(no_lock=run(prod / "cells", WORK / "out_v9_no_lock", fixture=False), no_lock_d4=run(prod / "cells", WORK / "out_v9_no_lock_d4", "--stage", "d4", fixture=False),
                digest=run(prod / "cells", WORK / "out_v9_digest", "--freeze", str(LOCK), "--lock-sha256", "0" * 64, "--image-digest", str(PINS), fixture=False))
    os.environ["F06_IMAGE"] = "f" * 64
    try:
        seen["container"] = run(prod / "cells", WORK / "out_v9_container", *LOCKED, fixture=False)
    finally:
        os.environ["F06_IMAGE"] = PINNED
    foreign = production_folder("production_foreign_environment", environment=False)
    seen["unit_environment"] = run(foreign / "cells", WORK / "out_v9_unit_environment", *LOCKED, fixture=False)
    keep = (prod / "start.json").read_bytes()
    start = json.loads(keep)
    for name, change in (("program", dict(code=dict(start["code"], **{"compare.py": "00" * 32}))), ("archived", dict(archived=dict(start["archived"], **{"code/common6.py": "00" * 32}))),
                         ("environment", dict(environment=dict(start["environment"], cpu="another processor")))):
        (prod / "start.json").write_text(json.dumps(dict(start, **change)), encoding="utf-8", newline="\n")
        seen[name] = run(prod / "cells", WORK / ("out_v9_start_" + name), *LOCKED, fixture=False)
    (prod / "start.json").write_bytes(keep)
    words = dict(no_lock="needs the lock record (--freeze)", no_lock_d4="needs the lock record (--freeze)", digest="does not have the published digest", container="not the pinned one",
                 unit_environment="do not come from the environment of this comparison", program="programs differ from those of the start record: compare.py",
                 archived="archived inputs differ", environment="environment of this comparison differs from that of the start record: cpu")
    refusals = {n: c == 2 and R is None and words[n] in t for n, (c, t, R) in seen.items()}
    return (c1 == 0 and R1["verified"] and R1["production"] and R1["corrected_values_replace_archived"] and R1["compare_program_as_started"] and R1["start_role"] == "repeats"
            and "Every control was met and every archived statistic was reproduced." in md1 and "The corrected values replace the archived ones: yes" in md1
            and c2 == 0 and R2["stage"] == "d4" and not R2["verified"] and all(refusals.values()) and len(refusals) == 8), (c1, c2, refusals, t1.strip()[-200:])


attempt("v9, a test of the verification logic with synthetic units (v9.1): only the lock record, its published digest, the pinned "
        "container, the programs, the archived inputs and the environment of the start record pass; every other production comparison is refused (exit code 2) at both stages",
        test_verification_logic)


def earlier_stop():
    """A file STOP that is already in the run folder is an unresolved stop: the report is written, it names the STOP among the
    controls, it is not a verification, the exit code is 3, and the earlier STOP is kept (accepted case: the same folder without STOP above).
    Version 9: in the run folder made under the lock record"""
    halt = WORK / "production/STOP"
    halt.write_text("compare.py, earlier comparison (test)\n", encoding="utf-8", newline="\n")
    code, text, R = run(WORK / "production/cells", WORK / "out_v8_earlier_stop", *LOCKED, fixture=False)
    md = (WORK / "out_v8_earlier_stop/results.md").read_text(encoding="utf-8") if R else ""
    kept = halt.read_text(encoding="utf-8")
    halt.unlink()
    return (code == 3 and R is not None and R["faults"] == [] and not R["verified"] and "- STOP: the run folder holds the file STOP of an earlier comparison" in md
            and kept == "compare.py, earlier comparison (test)\n"), code


attempt("v8: a STOP already in the run folder: report written, not a verification, exit code 3", earlier_stop)


def malformed_units():
    """Done.json holding [], info.json without its environment or with choices of another form, a run without its setting or with a
    seed as text, logits with one dimension and labels outside the classes: each fails the check of its unit (exit code 2, nothing written,
    also with --partial), never a traceback; the unchanged unit gives a report (accepted case)"""
    first_row = lambda f: (lambda r: f(r[0]))
    cases = dict(
        accepted=("table__digits_full", {}),
        done_list=("table__digits_full", dict(done="[]")),
        no_environment=("table__digits_full", dict(info=lambda x: x.pop("environment"))),
        choices_list=("search__qsar__n0", dict(info=lambda x: x.update(choices=[]))),
        no_setting=("table__digits_full", dict(rows=first_row(lambda r: r.pop("setting")))),
        seed_text=("table__digits_full", dict(rows=first_row(lambda r: r.update(seed="10")))),
        flat_logits=("table__digits_full", dict(arrays=lambda x: x.update(r0000_test=x["r0000_test"][:, 0]))),
        labels_outside=("table__digits_full", dict(arrays=lambda x: x.update(y_test_40=np.full(40, 5, dtype=np.int64)))))
    seen = {}
    for name, (unit, change) in cases.items():
        folder = WORK / ("v8_unit_" + name)
        shutil.copytree(WORK / "same" / unit, folder / unit)
        if change:
            rewrite(folder, unit, **change)
        seen[name] = run(folder, WORK / ("out_v8_unit_" + name), "--partial")
    ok = seen["accepted"][0] == 4 and seen["accepted"][2] is not None
    return ok and all(c == 2 and R is None and "fail their check" in t for n, (c, t, R) in seen.items() if n != "accepted"), {n: (c, t.strip()[-90:]) for n, (c, t, R) in seen.items()}


attempt("v8: a done.json of another form, missing or malformed fields and malformed arrays give exit code 2, never a traceback", malformed_units)


def archive_faults():
    """Faults at the places that read archived rows (equality, the follow-up experiments, the Electricity stream, Adult): one archived
    factorial file, every archived row of the strong baselines and one archived Electricity run cannot be read. Each fault is named, the report
    is written and every interaction that can be computed is computed: with a repeated search interaction one point above the archive the
    exit code is 3 (STOP comes first), without it 4; the undamaged set gives 0 (SAME, accepted case)"""
    # version 9.1: the interaction needs only its six online arms, so the unreadable archived run is one that it needs (rule A online)
    hole = next(r["key"] for r in units["factorial__qsar__full__n0"] if r["arm"] == "ctrlA" and r["setting"]["control"] == "online")
    keep_archive, keep_tests = CO.Archive, CO.search_tests

    class Holed(keep_archive):
        def __init__(self, P_, **more):                                       # version 9: Archive(P, tables=...)
            super().__init__(P_, **more)
            self.stream.pop(next(k for k in self.stream if k[0] == "electricity"))

        def get(self, r):
            if r["source"] == "factorial" and r["key"] == hole or r["source"] == "strong":
                raise OSError("the archived file is missing (test)")
            return keep_archive.get(self, r)
    calls = []

    def shifted(index):                                                       # make() computes the archive first, then the two repeats
        out = keep_tests(index)
        calls.append(1)
        return out if len(calls) % 3 == 1 else dict(out, interaction=dict(out["interaction"], mean=out["interaction"]["mean"] + .01))
    CO.Archive = Holed
    try:
        CO.search_tests = shifted
        c1, t1, R1 = run(WORK / "same", WORK / "out_v8_archive_stop")
        CO.search_tests = keep_tests
        stop = (WORK / "STOP").read_text(encoding="utf-8") if (WORK / "STOP").exists() else ""
        (WORK / "STOP").unlink(missing_ok=True)
        c2, t2, R2 = run(WORK / "same", WORK / "out_v8_archive_faults")
    finally:
        CO.Archive, CO.search_tests = keep_archive, keep_tests
    f1, f2 = " | ".join(R1["faults"]) if R1 else "", " | ".join(R2["faults"]) if R2 else ""
    md1 = (WORK / "out_v8_archive_stop/results.md").read_text(encoding="utf-8") if R1 else ""
    named = lambda f: all(w in f for w in ("runs of the source factorial cannot be read", "factorial experiment cannot be compared with its archive", "runs of the source strong cannot be read",
                                            "old scaling is not met for the strong rows: the archived values of these runs cannot be read", "Adult (corrected scaling) cannot be read",
                                            "Electricity stream is not met: 39 of 40", "corrected runs of the Electricity stream cannot be read"))
    return (SAME[0] == 0 and c1 == 3 and named(f1) and R1["followups"]["search"]["stop_repeat_archived_choice"] and "error" in R1["followups"]["factorial"]
            and "search, repeat_archived_choice" in stop and "- STOP: search, repeat_archived_choice" in md1 and not R1["verified"]
            and c2 == 4 and named(f2) and not (WORK / "STOP").exists() and R2["followups"]["search"]["difference_repeat_archived_choice"] == 0), (c1, c2, f2[:300])


attempt("v8: unreadable archived rows at every reading place are faults after the report; STOP keeps exit code 3 before 4", archive_faults)


def held_missing():
    """The development run of the archived choice of A on qsar with noise has no held-out logits: the calibration report names
    the missing held-out estimates with the number of runs and the reason, contrasts the other measures, keeps the crosswise diagnosis and
    ends with exit code 0; in the unchanged set every held-out estimate is there (accepted case). Version 9.1: a development run
    that completed must keep its held-out logits (otherwise its unit fails its check, test_logits), so the genuine case here is a
    development training that diverged (no result, no logits)"""
    folder = WORK / "v8_held"
    shutil.copytree(WORK / "same", folder / "cells")
    shutil.copy(WORK / "start.json", folder / "start.json")

    def drop(rows):
        chosen = {json.dumps(x["setting"].get("hp"), sort_keys=True) for x in rows if x["source"] == "archived_choice" and x["arm"] == "ctrlA"}
        for x in rows:
            if x["source"] == "development" and x["arm"] == "ctrlA" and json.dumps(x["setting"].get("hp"), sort_keys=True) in chosen:
                x["logits"], x["result"] = {}, None
    rewrite(folder / "cells", "search__qsar__n20", rows=drop)
    code, text, R = run(folder / "cells", WORK / "out_v8_held")
    m = R["calibration"]["search interaction, measures missing"] if R else {}
    md = (WORK / "out_v8_held/results.md").read_text(encoding="utf-8") if R else ""
    first = SAME[1]["calibration"]
    return (code == 0 and set(m) == {"nll_held", "ece_held"} and m["nll_held"]["runs"] == 3 and m["nll_held"]["reasons"] == {"the development run has no held-out logits (it diverged)": 3}
            and "nll_held" not in R["calibration"]["search interaction"] and "nll_cross" in R["calibration"]["search interaction"] and "search interaction, measures missing: nll_held: 3 runs" in md
            and "nll_held" in first["search interaction"] and first["search interaction, measures missing"] == {}), (code, m, text.strip()[-200:])


attempt("v8: a missing held-out estimate is reported with its count and reason, never a crash", held_missing)


def typed_trees():
    """Archived files are compared as typed trees: a list is not a dictionary with the keys "0", "1", ...; a key with "/" is not a
    deeper place; the decision fields of the archived files (p, p_raw, p_holm, the Holm block, lam_star, lam_median, ctrlB_beats_ctrlA) are
    compared before closeness, and lam_final_mean is compared exactly, as in version 7"""
    return (CO.leaf_faults({"a": [1]}, {"a": {"0": 1}}) == ["a", "a/0", "a/[0]"] and CO.leaf_faults({"a/b": 1.0}, {"a": {"b": 1.0}}) == ["a", "a/b", "a~1b"]
            and CO.leaf_faults({"a": [1.0, {"b/c": 2.0}]}, {"a": [1.0, {"b/c": 2.0 * (1 + 1e-12)}]}) == [] and CO.leaf_faults({"a": [1]}, {"a": [1]}) == []
            and CO.leaf_faults({"lam_final_mean": 1.0}, {"lam_final_mean": 1.0}) == [] and CO.leaf_faults({"lam_final_mean": 1.0}, {"lam_final_mean": 1.0 + 1e-12}) == ["lam_final_mean"] and CO.leaf_faults({"lam_star": 1.0}, {"lam_star": 3.0}) == ["lam_star"]
            and set(CO.differences({"holm_pooled_confirmatory": {"x": .04}, "tests": {"t": {"p_raw": .049, "W": 3.0}}}, {"holm_pooled_confirmatory": {"x": .06}, "tests": {"t": {"p_raw": .051, "W": 3.0}}})[1])
            == {"holm_pooled_confirmatory/x", "tests/t/p_raw"}
            and list(CO.differences({"regime": {"noisy": {"ctrlB_beats_ctrlA": 6}}}, {"regime": {"noisy": {"ctrlB_beats_ctrlA": 5}}})[1]) == ["regime/noisy/ctrlB_beats_ctrlA"]
            and list(CO.differences({"lam_final_mean": 1.0}, {"lam_final_mean": 2.0})[1]) == ["lam_final_mean"]), ""


attempt("v8: typed trees and the decision fields of the archived files", typed_trees)


# ---- version 9
def test_corrected_rows():
    """The corrected rows of adult_n20 replace the archived rows completely. Accepted case: the rows of the same set give all 195, 60
    and 45 archived rows with the archived columns. A column that the repeat lacks and no program reads (test_loss) is empty in the corrected
    row (it kept the archived value); a run that did not diverge without test_acc, a diverged run of the strong baselines, a missing run and a run
    that appears twice are refused before any statistics program runs (ValueError)"""
    A = CO.Archive(P)
    rows = [json.loads(x) for x in (WORK / "same/adult__safe/runs.jsonl").read_text(encoding="utf-8").splitlines()]
    tables = dict(table=A.table, breadth=A.breadth, strong=A.strong)
    made = {s: CO.adult_rows(rows, s, tables[s]) for s in tables}
    accepted = all(len(made[s]) == n and all(list(v) == list(tables[s][k]) for k, v in made[s].items()) for s, n in CO.ADULT_RUNS.items())
    lean = CO.adult_rows([dict(r, result={n: v for n, v in r["result"].items() if n != "test_loss"}) if r["source"] == "table" else r for r in rows], "table", A.table)
    emptied = all(v["test_loss"] == "" for v in lean.values()) and all(A.table[k]["test_loss"] != "" for k in lean)
    first = lambda source: next(i for i, r in enumerate(rows) if r["source"] == source)

    def refused(source, changed, words):
        try:
            CO.adult_rows(changed, source, tables[source])
        except ValueError as x:
            return words in str(x)
        return False
    i, j, k = first("table"), first("strong"), first("breadth")
    no_accuracy = [dict(r, result={n: v for n, v in r["result"].items() if n != "test_acc"}) if n == i else r for n, r in enumerate(rows)]
    diverged = [dict(r, result=dict(r["result"], diverged=True)) if n == j else r for n, r in enumerate(rows)]
    checks = dict(no_accuracy=refused("table", no_accuracy, "lack a measurement that the archived program reads"), diverged=refused("strong", diverged, "diverged"),
                  missing=refused("breadth", rows[:k] + rows[k + 1:], "rows of the breadth source instead of the 60 archived rows"), twice=refused("breadth", rows + [rows[k]], "appears twice"))
    return accepted and emptied and all(checks.values()), checks


attempt("v9: corrected rows replace the archived rows completely; a missing measurement, a diverged strong run, a missing or doubled run are refused", test_corrected_rows)


def test_diverged_strong():
    """End to end: one run of the strong baselines with the corrected scaling diverged. The corrected rows of that source are refused
    before its program runs (exit code 4 after the report, named among the faults and in results.md), its control with the archived rows is
    still made and met, and the two other sources are compared as before (accepted case: SAME, exit code 0)"""
    folder = WORK / "v9_diverged_strong"
    shutil.copytree(WORK / "same", folder)

    def diverge(rows):
        x = next(r for r in rows if r["source"] == "strong")
        x["result"]["diverged"], x["logits"] = True, {}                      # version 9.2: a diverged run keeps no logits
    rewrite(folder, "adult__safe", rows=diverge)
    code, text, R = run(folder, WORK / "out_v9_diverged_strong")
    s = R["small_task"]["statistics"] if R else {}
    md = (WORK / "out_v9_diverged_strong/results.md").read_text(encoding="utf-8") if R else ""
    return (SAME[0] == 0 and code == 4 and "refused" in s["strong"] and s["strong"]["control_equals_written"] and "refused" not in s["table"] and s["table"]["control_equals_written"]
            and any("corrected strong rows are refused before any statistics program runs" in f for f in R["faults"]) and "the corrected rows are REFUSED" in md), (code, R["faults"][:3] if R else text[-200:])


attempt("v9: a diverged run of the strong baselines is refused before their program runs (exit code 4 after the report); the control is still made", test_diverged_strong)


def test_own_choice_missing():
    """The three runs with a new own choice (digits with noise, rule B) diverged, and the repeated interaction with the archived choices
    lies one point above the archive. The own-choice version cannot be computed and is named among the faults; the fixed-choice difference and
    its STOP are kept, and the exit code is 3 (version 8: the whole search comparison failed, exit code 4). Accepted case: the changed set above,
    where all three versions are computed"""
    def diverged_own(u, rows, info, arrays):
        if u == "search__digits__n20":
            change(u, rows, info, arrays)
            for x in rows:
                if x["source"] == "own_choice":
                    x["result"], x["logits"] = dict(x["result"], diverged=True), {}     # version 9.2: and keeps no logits
    build(WORK / "v9_own_missing", units, diverged_own)
    keep, calls = CO.search_tests, []

    def shifted(index):                                                       # the archive first, then the version with the archived choices
        out = keep(index)
        calls.append(1)
        return dict(out, interaction=dict(out["interaction"], mean=out["interaction"]["mean"] + .01)) if len(calls) == 2 else out
    CO.search_tests = shifted
    try:
        code, text, R = run(WORK / "v9_own_missing", WORK / "out_v9_own_missing")
    finally:
        CO.search_tests = keep
    stop = (WORK / "STOP").read_text(encoding="utf-8") if (WORK / "STOP").exists() else ""
    (WORK / "STOP").unlink(missing_ok=True)
    s = R["followups"]["search"] if R else {}
    md = (WORK / "out_v9_own_missing/results.md").read_text(encoding="utf-8") if R else ""
    return (code == 3 and s.get("stop_repeat_archived_choice") is True and abs(s["difference_repeat_archived_choice"] - 1) < 1e-9 and "repeat_own_choice" in s.get("not_computed", {})
            and "difference_repeat_own_choice" not in s and any("interaction of the repeat own choice cannot be computed" in f for f in R["faults"]) and "search, repeat_archived_choice" in stop
            and "NOT COMPUTED: the interaction of the repeat own choice" in md and "difference_repeat_own_choice" in f_changed_search), (code, s.get("not_computed"), text.strip()[-200:])


f_changed_search = set(json.loads((WORK / "out_changed/results.json").read_text(encoding="utf-8"))["followups"]["search"])
attempt("v9: an own-choice result that is missing keeps the computable STOP of the fixed-choice interaction (exit code 3, not 4)", test_own_choice_missing)


def test_missing_archived_runs():
    """One archived development run and one archived run with the archived choice are missing (read through a key that the archive
    does not have). Both are faults (version 8 counted them as runs without an archived run), the complete search experiment holds 4,427 and 539
    archived runs instead of 4,428 and 540, the search experiment cannot be compared, and the exit code is 4 after the report; in the changed set
    (factorial interaction one point above the archive) the exit code is 3 (STOP first). Accepted case: the changed set itself, where only the
    three runs with a new choice lack their archived run and no fault is named"""
    # version 9.1: the missing run with the archived choice is one of rule A, which the archived interaction needs
    gone = {next(r["key"] for r in units["search__qsar__n0"] if r["source"] == s and (s == "development" or r["arm"] == "ctrlA")) for s in ("development", "archived_choice")}
    keep = CO.Archive

    class Holed(keep):
        def get(self, r):
            return keep.get(self, dict(r, key=r["key"] + "__not_archived") if r["key"] in gone else r)
    CO.Archive = Holed
    try:
        c1, t1, R1 = run(WORK / "same", WORK / "out_v9_missing_archived_runs")
        c2, t2, R2 = run(WORK / "changed", WORK / "out_v9_missing_archived_runs_stop")
    finally:
        CO.Archive = keep
    (WORK / "STOP").unlink(missing_ok=True)
    words = ("archived runs of 1 runs of the source development are missing", "archived runs of 1 runs of the source archived_choice are missing",
             "holds 4427 runs of the source development with their archived run instead of 4428", "holds 539 runs of the source archived_choice with their archived run instead of 540",
             "search experiment cannot be compared with its archive")
    named = lambda R: R is not None and all(any(w in f for f in R["faults"]) for w in words)
    changed = json.loads((WORK / "out_changed/results.json").read_text(encoding="utf-8"))
    return (c1 == 4 and named(R1) and not R1["verified"] and c2 == 3 and named(R2) and R2["followups"]["factorial"]["stop_repeat"]
            and changed["faults"] == [] and changed["equality"]["own_choice (search)"]["without_archived_run"] == 3), (c1, c2, R1["faults"][:5] if R1 else t1[-200:])


attempt("v9: a missing archived development or archived-choice run is a fault (4 after the report, 3 with STOP); only a new own choice may lack it", test_missing_archived_runs)


def test_unit_checks():
    """Each change fails the check of its unit (exit code 2, nothing written, never a
    traceback): an unknown stream method, a complete search unit without choices, a choice whose archived hyperparameters the runs do not have,
    an infinite logit, a run of a source that does not fit its unit, a run that did not diverge without test_acc. Accepted cases: the unchanged
    units give a report (with --partial the missing controls give exit code 4)"""
    def first(f):
        return lambda r: f(r[0])

    def other_choice(x):
        k = sorted(x["choices"])[0]
        x["choices"][k] = dict(x["choices"][k], own=dict(x["choices"][k]["own"], index=777), archived=dict(x["choices"][k]["archived"], index=777))
    cases = dict(
        accepted=("table__digits_full", {}, None), accepted_search=("search__qsar__n0", {}, None), accepted_stream=("stream__old", {}, None),
        stream_method=("stream__old", dict(rows=first(lambda r: r["setting"].update(method="bogus"))), "stream method 'bogus'"),
        no_choices=("search__qsar__n0", dict(info=lambda x: x.pop("choices")), "without its choices"),
        other_choice=("search__qsar__n0", dict(info=other_choice), "archived hyperparameters"),
        infinite_logit=("table__digits_full", dict(arrays=lambda x: x["r0000_test"].__setitem__((0, 0), np.inf)), "not finite"),
        wrong_source=("table__digits_full", dict(rows=first(lambda r: r.update(source="fashion"))), "source fashion in a unit of the kind table"),
        no_test_acc=("table__digits_full", dict(rows=first(lambda r: r["result"].pop("test_acc"))), "lacks a measurement that is read: test_acc"))
    seen = {}
    for name, (unit, change_, words) in cases.items():
        folder = WORK / ("v9_unit_" + name)
        shutil.copytree(WORK / "same" / unit, folder / unit)
        if change_:
            rewrite(folder, unit, **change_)
        c, t, R = run(folder, WORK / ("out_v9_unit_" + name), "--partial")
        seen[name] = (c == 4 and R is not None) if words is None else (c == 2 and R is None and "fail their check" in t and words in t)
    return all(seen.values()), seen


attempt("v9: stream methods, search choices, finite logits, sources and measurements are checked per unit (exit code 2)", test_unit_checks)


def test_stop_first():
    """A STOP that is already in the run folder comes before every refusal: a unit that fails its check, and a production comparison
    without the lock arguments, give exit code 3 with a short report that names the STOP and the refusal (version 8: exit code 2, nothing
    written); the earlier STOP is kept. Accepted cases: the same refusals without the STOP give exit code 2 and write nothing"""
    folder = WORK / "v9_stop_first"
    shutil.copytree(WORK / "same" / "table__digits_full", folder / "cells" / "table__digits_full")
    rewrite(folder / "cells", "table__digits_full", rows=lambda r: r[0].pop("setting"))
    a = run(folder / "cells", WORK / "out_v9_stop_first_plain", "--partial")
    (folder / "STOP").write_text("compare.py, earlier comparison (test)\n", encoding="utf-8", newline="\n")
    b = run(folder / "cells", WORK / "out_v9_stop_first", "--partial")
    kept = (folder / "STOP").read_text(encoding="utf-8")
    halt = WORK / "production/STOP"
    halt.write_text("compare.py, earlier comparison (test)\n", encoding="utf-8", newline="\n")
    try:
        c = run(WORK / "production/cells", WORK / "out_v9_stop_first_production", fixture=False)
    finally:
        halt.unlink()
    md = lambda o: (WORK / o / "results.md").read_text(encoding="utf-8") if (WORK / o / "results.md").exists() else ""
    return (a[0] == 2 and a[2] is None and b[0] == 3 and b[2] is not None and not b[2]["verified"] and "fail their check" in b[2]["refused"] and "- STOP: the run folder holds the file STOP" in md("out_v9_stop_first")
            and kept == "compare.py, earlier comparison (test)\n" and c[0] == 3 and "needs the lock record" in c[2]["refused"] and not c[2]["corrected_values_replace_archived"]), (a[0], b[0], c[0])


attempt("v9: an earlier STOP comes before a refusal (exit code 3, short report written, STOP kept)", test_stop_first)


def test_d4_reads_no_d5_d6_table():
    """The comparison of D4 reads no archived table of D5 or D6: with every table unreadable it ends with exit code 0 and names no
    fault (version 8: exit code 4). Accepted case of the fault: the comparison of all units with the same unreadable tables (exit code 4)"""
    keep = CO.table_rows

    def unreadable(path, key):
        raise OSError("the archived table cannot be read (test): %s" % path)
    CO.table_rows = unreadable
    try:
        a = run(WORK / "same", WORK / "out_v9_d4_without_tables", "--stage", "d4")
        b = run(WORK / "v9_unit_accepted", WORK / "out_v9_all_without_tables", "--partial")
    finally:
        CO.table_rows = keep
    return (a[0] == 0 and a[2]["faults"] == [] and a[2]["stage"] == "d4" and b[0] == 4 and any("archived tables cannot be read" in f for f in b[2]["faults"])), (a[0], b[0])


attempt("v9: stage d4 loads no archived table of D5 or D6 (no fault from unreadable tables); stage all still faults", test_d4_reads_no_d5_d6_table)


# ---- version 9.1
def test_auxiliary_missing():
    """A counterexample: both repeated search versions lie one point above the archive while one unchanged result
    of the constant 1 is unavailable (it diverged), and the repeated factorial interaction lies one point above the archive while one replayed
    result is unavailable. Only E4 and E2 of the repeats are unavailable (named among the faults); every interaction, difference and STOP is
    kept and the exit code is 3 (version 9b: the search versions were not computed, no STOP). Accepted case: SAME (exit code 0, nothing
    unavailable)"""
    def auxiliary(u, rows, info, arrays):
        if u.startswith("factorial") and u.endswith("n20"):
            change(u, rows, info, arrays)
        gone = []                                                             # version 9.2: a diverged run keeps no logits
        if u == "factorial__qsar__full__n20":
            gone.append(next(x for x in rows if x["setting"]["control"] == "replay"))
        if u == "search__adult__n0":
            gone.append(next(x for x in rows if x["source"] == "archived_choice" and x["arm"] == "fixed1"))
        for x in gone:
            x["result"], x["logits"] = dict(x["result"], diverged=True), {}
    build(WORK / "v91_auxiliary", units, auxiliary)
    keep, calls = CO.search_tests, []

    def shifted(index):                                                       # the archive first, then the two repeated versions
        out = keep(index)
        calls.append(1)
        return out if len(calls) == 1 or "interaction" not in out else dict(out, interaction=dict(out["interaction"], mean=out["interaction"]["mean"] + .01))
    CO.search_tests = shifted
    try:
        code, text, R = run(WORK / "v91_auxiliary", WORK / "out_v91_auxiliary")
    finally:
        CO.search_tests = keep
    stop = (WORK / "STOP").read_text(encoding="utf-8") if (WORK / "STOP").exists() else ""
    (WORK / "STOP").unlink(missing_ok=True)
    f, s = (R["followups"]["factorial"], R["followups"]["search"]) if R else ({}, {})
    faults = " | ".join(R["faults"]) if R else ""
    return (SAME[0] == 0 and not any("unavailable" in x for x in SAME[1]["followups"].values()) and code == 3
            and f.get("stop_repeat") is True and list(f["unavailable"]["repeat"]) == ["E2"] and "E1" in f["repeat"] and "E2" in f["archive"]
            and s.get("stop_repeat_archived_choice") is True and s.get("stop_repeat_own_choice") is True
            and list(s["unavailable"]["repeat_archived_choice"]) == ["E4"] and list(s["unavailable"]["repeat_own_choice"]) == ["E4"]
            and "E2 of the repeat cannot be computed" in faults and "E4 of the repeat archived choice cannot be computed" in faults
            and "search, repeat_archived_choice" in stop and "search, repeat_own_choice" in stop and "factorial, repeat" in stop), (code, faults[:300], text.strip()[-200:])


attempt("v9.1: an unavailable auxiliary result (constant 1, a replayed run) never hides a computable STOP (exit code 3)", test_auxiliary_missing)


def test_logits():
    """A run that completed and did not diverge must keep its logits: an empty logits dictionary of a factorial run, of a development
    run and of a run of the first table fails the check of its unit (exit code 2, nothing written; version 9b accepted it, and the calibration
    left the run out silently). Accepted cases: the unchanged units (with --partial the missing controls give exit code 4)"""
    cases = dict(accepted_factorial=("factorial__digits__full__n0", None), accepted_search=("search__qsar__n0", None), factorial=("factorial__digits__full__n0", "factorial"),
                 development=("search__qsar__n0", "development"), table=("table__digits_full", "table"))
    seen = {}
    for name, (unit, source) in cases.items():
        folder = WORK / ("v91_logits_" + name)
        shutil.copytree(WORK / "same" / unit, folder / unit)
        if source:
            rewrite(folder, unit, rows=lambda r, source=source: next(x for x in r if x["source"] == source).update(logits={}))
        c, t, R = run(folder, WORK / ("out_v91_logits_" + name), "--partial")
        seen[name] = (c == 4 and R is not None) if source is None else (c == 2 and R is None and "lack the logits that they must keep" in t)
    return all(seen.values()), seen


attempt("v9.1: a complete evaluation that did not diverge without its logits is a malformed unit (exit code 2)", test_logits)


def test_denominators():
    """A counterexample: one of the 1,080 runs of the factorial calibration interaction is missing (a run of rule A
    that diverged and kept no logits: a valid unit). The calibration interaction of the factorial experiment is not computed and is reported with
    1,079 of 1,080 runs (version 9b computed it silently without the run). Accepted case: SAME computes it from all runs"""
    folder = WORK / "v91_denominators"
    for u in units:
        if u.startswith("factorial"):
            shutil.copytree(WORK / "same" / u, folder / u)

    def drop(r):
        x = next(x for x in r if x["arm"] == "ctrlA" and x["setting"]["control"] == "online")
        x["result"], x["logits"] = dict(x["result"], diverged=True), {}
    rewrite(folder, "factorial__qsar__full__n0", rows=drop)
    code, text, R = run(folder, WORK / "out_v91_denominators", "--partial")
    cal = R["calibration"] if R else {}
    n = cal.get("factorial interaction, not computed", {})
    md = (WORK / "out_v91_denominators/results.md").read_text(encoding="utf-8") if R else ""
    return (code == 4 and "factorial interaction" not in cal and n.get("runs") == 1079 and n.get("expected") == 1080 and n.get("groups_short") == 1
            and "factorial interaction, not computed: 1079 of 1080 expected runs" in md
            and "factorial interaction" in SAME[1]["calibration"] and "factorial interaction, not computed" not in SAME[1]["calibration"]), (code, n)


attempt("v9.1: a run missing from a group of the calibration interaction is reported with the counts, never left out silently", test_denominators)


def test_electricity():
    """A counterexample: in both scalings the run of rule A with seed 4 becomes a second run with seed 0 (distinct
    record keys, the value of seed 0); version 9b reported 40 of 40 equal and met. Version 9.4 (after a cluster job): since version 9.3 two runs with one logical key make the unit malformed, so this counterexample ends with exit code 2 before the control is
    computed, writes nothing and reports nothing as met (versions 9.1 and 9.2 reported the control as not met, exit code 4). The one-to-one
    coverage of the Electricity control itself is tested with a run that passes the check of its unit: the run of rule A with seed 4 takes seed 7,
    which the archive does not hold (a distinct logical key, the same value): the control is not met (one archived run missing, one run not
    archived) and the corrected unit is a fault (exit code 4 with --partial). Accepted case: the unchanged pair meets the control"""
    def reseed(seed):
        def change_(r):
            four = next(x for x in r if x["arm"] == "ctrl" and x["seed"] == 4)
            if seed == 0:
                four["result"] = dict(next(x for x in r if x["arm"] == "ctrl" and x["seed"] == 0)["result"])
            four["seed"] = seed
        return change_
    seen = {}
    for name, change_ in (("accepted", None), ("reseeded", reseed(0)), ("unarchived_seed", reseed(7))):
        folder = WORK / ("v91_stream_" + name)
        for u in ("stream__old", "stream__safe"):
            shutil.copytree(WORK / "same" / u, folder / u)
            if change_:
                rewrite(folder, u, rows=change_)
        seen[name] = run(folder, WORK / ("out_v91_stream_" + name), "--partial")
    (ca, ta, Ra), (cb, tb, Rb), (cc, tc, Rc) = seen["accepted"], seen["reseeded"], seen["unarchived_seed"]
    fa, fc = (" | ".join(R["faults"]) if R else "" for R in (Ra, Rc))
    c = Rc["stream"]["control_old_scaling_meets_archive"] if Rc else {}
    return (ca == 4 and Ra["stream"]["control_old_scaling_meets_archive"]["met"] and "Electricity" not in fa
            and cb == 2 and Rb is None and not (WORK / "out_v91_stream_reseeded").exists() and "fail their check" in tb
            and "('stream', 'electricity', 'ctrl', 0.0, 0) appears 2 times" in tb
            and cc == 4 and c.get("met") is False and c.get("runs") == 40 and c.get("equal") == 39 and c.get("archive_unread") == 1
            and c["coverage"] == dict(c["coverage"], exact=False, duplicated=0, missing=1, unexpected=1)
            and "Electricity stream is not met: 39 of 40" in fc and "0 keys twice, 1 missing, 1 not archived" in fc
            and "corrected Electricity runs do not hold exactly the archived runs: 0 keys twice, 1 missing, 1 not archived" in fc), (ca, cb, cc, tb.strip()[-160:], fc[:300])


attempt("v9.1: the Electricity control matches stream, method, strength and seed one to one in both scalings", test_electricity)


def test_adult_keys():
    """The same weakness in the Adult control: a run of the first table with the old scaling takes the seed of another run of its arm
    (distinct record keys, the same value); the control of that source is not met ("one to one"), the two other sources are. Accepted case: the
    unchanged rows meet the control for every source"""
    A = CO.Archive(P)
    rows = [json.loads(x) for x in (WORK / "same/adult__old/runs.jsonl").read_text(encoding="utf-8").splitlines()]
    ok = CO.old_scaling_control(None, A, {"adult__old": rows})
    moved = json.loads(json.dumps(rows))
    t = [x for x in moved if x["source"] == "table"]
    a = t[0]
    b = next(x for x in t[1:] if (x["setting"]["method"], x["setting"]["lr"], x["setting"]["lam0"]) == (a["setting"]["method"], a["setting"]["lr"], a["setting"]["lam0"]) and x["seed"] != a["seed"])
    b["seed"], b["result"] = a["seed"], dict(a["result"])
    bad = CO.old_scaling_control(None, A, {"adult__old": moved})
    return (all(x["met"] for x in ok.values()) and not bad["table"]["met"] and "one to one: 1 keys twice, 1 missing" in bad["table"]["reason"]
            and bad["breadth"]["met"] and bad["strong"]["met"]), bad["table"]


attempt("v9.1: the Adult control matches its runs one to one by their logical keys", test_adult_keys)


def test_search_identities():
    """For the search experiment: a development run of qsar without noise carries the key of a development run of bank without noise
    (distinct record keys in each unit; the archived file exists). Version 9b counted 4,428 successful reads and found nothing; now the run does
    not have the setting of its archived run, the experiment holds 4,427 distinct archived development runs, and they are not the archived runs
    one to one (exit code 4 at stage d4). Accepted case: SAME at stage d4 (d4_same above, exit code 0)"""
    folder = WORK / "v91_search_identity"
    shutil.copytree(WORK / "same", folder)
    other = next(r["key"] for r in units["search__bank__n0"] if r["source"] == "development")
    rewrite(folder, "search__qsar__n0", rows=lambda r: next(x for x in r if x["source"] == "development").update(key=other))
    code, text, R = run(folder, WORK / "out_v91_search_identity", "--stage", "d4")
    f = " | ".join(R["faults"]) if R else ""
    return (code == 4 and "1 runs of the source development do not have the phase, setting or seed of their archived run" in f
            and "holds 4427 runs of the source development with their archived run instead of 4428" in f
            and "are not the archived runs of the phase development one to one: 1 keys twice, 1 missing" in f), (code, f[:300])


attempt("v9.1: the search experiment holds the distinct archived identities (phase, setting, seed) one to one", test_search_identities)


def snapshot(folder):
    """version 9.2: the file list of a folder with the sha256 of every file"""
    return {p.relative_to(folder).as_posix(): RP.sha(p) for p in sorted(folder.rglob("*")) if p.is_file()}


def test_stop_kept():
    """Versions 9.1 and 9.2: run folders with their start record and units, and the reports of their
    comparisons beside them in <run>.comparisons, as the supervisor and jobs/partcrun6.slurm place them (run_repeats.next_comparison).
    Negative case: a run folder of the unchanged units without STOP: the report goes to <run>.comparisons/d4_comparison_01 (exit code 0), and
    the run folder holds only its start record and its units, no comparison folder. Positive case: a run folder of the changed units (the
    factorial interaction one point above the archive): the first comparison trips the stop rule and writes STOP ("written", exit code 3); then
    the file list and the sha256 of every file of the run folder are taken; a second comparison that trips again (report in d4_comparison_02)
    and a third one whose output folder lies inside the run folder (it writes nothing, exit code 3) leave them unchanged byte for byte; the
    second report names the earlier STOP and the new stop, and says "kept unchanged" (version 9b appended to STOP; version 9.1 still wrote the
    reports of the job into the run folder)"""
    clean, stopped = WORK / "v92_clean", WORK / "v92_stopped"
    for folder, units_from in ((clean, WORK / "same"), (stopped, WORK / "changed")):
        shutil.copytree(units_from, folder / "cells")
        shutil.copy(WORK / "start.json", folder / "start.json")
    out0 = RR.next_comparison(clean, "d4")
    c0, t0, R0 = run(clean / "cells", out0, "--stage", "d4")
    out1 = RR.next_comparison(stopped, "d4")
    c1, t1, R1 = run(stopped / "cells", out1, "--stage", "d4")
    before, stop_bytes = snapshot(stopped), (stopped / "STOP").read_bytes() if (stopped / "STOP").exists() else b""
    out2 = RR.next_comparison(stopped, "d4")
    c2, t2, R2 = run(stopped / "cells", out2, "--stage", "d4")
    inside = stopped / "comparison_all_01"
    c3, t3, R3 = run(stopped / "cells", inside, "--stage", "d4")
    after = snapshot(stopped)
    return (c0 == 0 and out0 == WORK / "v92_clean.comparisons" / "d4_comparison_01" and (out0 / "results.json").is_file() and sorted(p.name for p in clean.iterdir()) == ["cells", "start.json"]
            and c1 == 3 and R1["stop_file"] == "written" and out1.parent == WORK / "v92_stopped.comparisons" and "STOP" in before and b"factorial, repeat" in stop_bytes
            and c2 == 3 and out2.name == "d4_comparison_02" and (out2 / "results.json").is_file() and R2["stop_file"] == "kept unchanged"
            and any("earlier comparison" in x for x in R2["stops"]) and any(x.startswith("factorial, repeat") for x in R2["stops"])
            and c3 == 3 and R3 is None and not inside.exists() and "kept unchanged byte for byte" in t3
            and after == before and (stopped / "STOP").read_bytes() == stop_bytes), (c0, c1, c2, c3, sorted(set(after) ^ set(before))[:4])


attempt("v9.1 and v9.2: after a STOP a comparison that trips again leaves the run folder unchanged byte for byte and reports beside it", test_stop_kept)


# ---- version 9.3
def own_choice_runs(seed_33_as=None):
    """a change for build(): rule B of digits with noise gets a changed own choice; its three runs lie 18 points above the archived runs of the
    same seeds; seed_33_as: the run of seed 33 takes this seed (setting and record) and the archived value of that seed, with its own record key"""
    def change_(u, rows, info, arrays):
        if u != "search__digits__n20":
            return
        info["choices"][KEY] = dict(info["choices"][KEY], own=dict(info["choices"][KEY]["own"], index=99), changed=True)
        base = {x["seed"]: x for x in rows if x["source"] == "archived_choice" and x["arm"] == "ctrlB"}
        for s, x in sorted(base.items()):
            y = json.loads(json.dumps(x))
            y.update(source="own_choice", key=re.sub(r"__i\d+__", "__i99__", y["key"]), id="r%04d" % len(rows))
            y["setting"]["hp"]["index"] = 99
            y["result"]["accuracy"] = x["result"]["accuracy"] + .18
            if seed_33_as is not None and s == 33:
                y["seed"] = y["setting"]["seed"] = seed_33_as
                y["result"]["accuracy"] = base.get(seed_33_as, x)["result"]["accuracy"]
            rows.append(y)
    return change_


def test_duplicate_seed():
    """A counterexample. Accepted case: the changed own choice with the seeds 31, 32 and 33 lies one point above the
    archive (own-choice difference 1.0, STOP, exit code 3 at stage d4). Positive cases: the run of seed 33 turned into a second run of seed 31
    (distinct record key, the archived value of seed 31) is a malformed unit (exit code 2, nothing written; version 9.2 accepted it, let the
    duplicate overwrite seed 31, kept the archived seed 33 and lost the STOP: difference 0.333, exit code 0, measured on code_v9_2); a missing
    seed (33 becomes 34) is refused as well"""
    seen = {}
    for name, as_ in (("ok", None), ("twice", 31), ("missing", 34)):
        build(WORK / ("v93_seeds_" + name), units, own_choice_runs(as_))
        seen[name] = run(WORK / ("v93_seeds_" + name), WORK / ("out_v93_seeds_" + name), "--stage", "d4")
        (WORK / "STOP").unlink(missing_ok=True)
    (c0, t0, R0), (c1, t1, R1), (c2, t2, R2) = seen["ok"], seen["twice"], seen["missing"]
    s = R0["followups"]["search"] if R0 else {}
    return (c0 == 3 and s.get("stop_repeat_own_choice") is True and abs(s.get("difference_repeat_own_choice", 0) - 1.0) < 1e-6 and s.get("difference_repeat_archived_choice") == 0
            and c1 == 2 and R1 is None and "('own_choice', 'ctrlB', 31) appears 2 times" in t1
            and c2 == 2 and R2 is None and "not the seeds 31, 32 and 33 with the own hyperparameters" in t2), (c0, c1, c2, t1.strip()[-200:])


attempt("v9.3: a duplicate or missing evaluation seed of a changed own choice is a malformed unit (exit code 2); the STOP of the valid case stays",
        test_duplicate_seed)


def test_stale_logits():
    """At the check of a unit: a development run that failed (no result) and keeps its held-out logits, a run of the first table and
    a factorial run that diverged and keep their logits, and a valtuned run without one array of its held-out grid fail the check (exit code 2;
    version 9.2 accepted the first three). Accepted cases (negative controls): the same failed and diverged runs without logits, and the unchanged
    units (with --partial the missing controls give exit code 4)"""
    def fail(source, clear):
        def change_(rows):
            x = next(x for x in rows if x["source"] == source)
            x["result"] = None if source == "development" else dict(x["result"], diverged=True)
            if clear:
                x["logits"] = {}
        return change_

    def no_grid(rows):
        next(x for x in rows if x["arm"] == "valtuned")["logits"].pop("held_0.01")
    cases = dict(dev_stale=("search__qsar__n0", fail("development", False), "may not keep"), dev_clear=("search__qsar__n0", fail("development", True), None),
                 table_stale=("table__digits_full", fail("table", False), "may not keep"), table_clear=("table__digits_full", fail("table", True), None),
                 factorial_stale=("factorial__digits__full__n0", fail("factorial", False), "may not keep"), factorial_clear=("factorial__digits__full__n0", fail("factorial", True), None),
                 valtuned_grid=("adult__old", no_grid, "lack the logits that they must keep"), valtuned_accepted=("adult__old", None, None))
    seen = {}
    for name, (unit, change_, words) in cases.items():
        folder = WORK / ("v93_logits_" + name)
        shutil.copytree(WORK / "same" / unit, folder / unit)
        if change_:
            rewrite(folder, unit, rows=change_)
        c, t, R = run(folder, WORK / ("out_v93_logits_" + name), "--partial")
        seen[name] = (c == 4 and R is not None) if words is None else (c == 2 and R is None and words in t)
    return all(seen.values()), seen


attempt("v9.3: a failed or diverged run keeps no logits, a valtuned run keeps its whole held-out grid (exact inventory, exit code 2)", test_stale_logits)


def test_calibration():
    """In the calibration itself (independent of the check of the unit): a development run that failed (no result) but keeps
    held-out logits supplies no held-out estimate, and an evaluation run that diverged but keeps its logits is left out (version 9.2: both
    counted; measured on code_v9_2). Accepted case: the same runs completed give the estimate and are counted"""
    rng = np.random.default_rng(1)
    z = {"h": rng.normal(size=(40, 2)), "t": rng.normal(size=(40, 2)), "y": np.zeros(40, dtype=np.int64)}
    cell = next(x for x in units["search__qsar__n0"] if x["source"] == "archived_choice" and x["arm"] == "ctrlA")
    two = dict(test=dict(array="t", observed="y"), train=dict(array="t", observed="y", clean="y"))

    def calibrate(failed):
        dev = dict(cell, id="d", source="development", result=None if failed else cell["result"], setting=dict(cell["setting"], phase="development"),
                   logits=dict(held=dict(array="h", observed="y", clean="y")))
        ev = dict(cell, id="e", logits=two)
        bad = dict(cell, id="b", seed=32, result=dict(cell["result"], diverged=True) if failed else cell["result"], logits=two)

        class One:
            rows, info, short = {"search__qsar__n0": [dev, ev, bad]}, {}, []

            @staticmethod
            @contextlib.contextmanager
            def arrays(u):
                yield z
        return {c["id"]: c for c in CO.calibration(One)}
    stale, valid = calibrate(True), calibrate(False)
    return (sorted(stale) == ["e"] and "T_held" not in stale["e"] and stale["e"]["held_missing"] == "the development run has no held-out logits (it diverged)"
            and sorted(valid) == ["b", "e"] and "T_held" in valid["e"] and "held_missing" not in valid["e"]), (sorted(stale), sorted(valid))


attempt("v9.3: the calibration leaves out a failed or diverged run independently of its arrays", test_calibration)
print("%d passed, %d failed" % (count["PASS"], count["FAIL"]))
sys.exit(count["FAIL"] > 0)
