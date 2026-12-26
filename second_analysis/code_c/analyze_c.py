"""F06-MC-010, Part C (repeats of archived experiments: D4, D5, D6): second, independent analysis.

  python analyze_c.py --selftest
  python analyze_c.py --run <run folder with cells/ and start.json> --archive <archive folder P> --checksums <FILES.sha256> --out <new folder>

Written from the protocol (version 9.3, Section 16 and Appendix A.8) and the program that writes the units
(repeats/repeat.py). The first program (repeats/compare.py), its results and its report were not opened.

Output: results_c.json (every number, full precision), runs_c.jsonl (every run with its measures), results_c.md (short report),
inputs_c.sha256 (every file of the units that was read).
"""
import argparse
import json
import os
import platform
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from math import inf, isfinite
from pathlib import Path

import numpy as np
import scipy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import calib_c as C
import read_c as R
import stats_c as S

RULES, BASELINES = ("ctrlA", "ctrlB"), ("adadecay", "awd", "swd", "cwd")
EIGHT = [(a, b) for a in RULES for b in BASELINES]
TWELVE = EIGHT + [(a, b) for a in RULES for b in ("cpr_native", "fixed1")]
ARITHMETIC = ("acc", "conf", "conf_minus_acc", "logit_scale", "nll", "ece", "ece_cross", "nll_cross", "conf_cross", "ece_cross_mean_of_halves", "ece_all",
              "ece_held_observed", "nll_held_observed", "ece_held_clean", "nll_held_clean", "wrong_share", "train_agree", "train_agree_correct_rows",
              "train_agree_wrong_rows", "train_true_wrong_rows", "train_true_all_rows", "gap", "gap_expected")
TEMPERATURES = ("t_cross", "t_all", "t_held_observed", "t_held_clean")
CONTRASTED = ("ece", "ece_cross", "conf_minus_acc", "logit_scale")
name_of = lambda pair: "%s - %s" % pair


# ------------------------------------------------------------------------------------------------------------------------------- A

def agreement(pairs):
    """pairs: (repeated run, archived run). Exact equality of the stored accuracies, mean absolute and largest difference in points"""
    both = [(r, a) for r, a in pairs if r["usable"] and "stored_acc" in a]
    stored = [100 * abs(S.exact(r["stored_acc"]) - S.exact(a["stored_acc"])) for r, a in both]
    counted = [(r["correct"] if "correct" in r else r["held_correct"], a["correct"], a["n"]) for r, a in both]
    assert all((r.get("n") or r["held_n"]) == a["n"] for r, a in both)
    exact = [100 * abs(Fraction(k - q, n)) for k, q, n in counted]
    worst = max(range(len(both)), key=lambda i: exact[i])
    return dict(runs=len(pairs), compared=len(both), state_differs=sum(r["usable"] != ("stored_acc" in a) for r, a in pairs), equal=sum(r["stored_acc"] == a["stored_acc"] for r, a in both),
                equal_by_counts=sum(k == q for k, q, _ in counted), mean_absolute_points=float(S.mean(stored)), largest_points=float(max(stored)),
                mean_absolute_points_by_counts=float(S.mean(exact)), largest_points_by_counts=float(max(exact)), largest_run=both[worst][0]["key"],
                mean_signed_points=float(S.mean([100 * (S.exact(r["stored_acc"]) - S.exact(a["stored_acc"])) for r, a in both])),
                same_start_weights=sum(r["start_hash"].lower() == a["start_hash"].lower() for r, a in both), same_minibatches=sum(r["batch_hash"].lower() == a["batch_hash"].lower() for r, a in both),
                same_final_weights=sum(r["final_hash"].lower() == a["final_hash"].lower() for r, a in both))


# ------------------------------------------------------------------------------------------------------------------------------- B

def table_of(runs, value, expected):
    """(set, noise, arm) -> mean over the runs as a fraction; every group must hold the expected number of runs"""
    groups = defaultdict(list)
    for r in runs:
        groups[r["set"], r["noise"], r["arm"]].append(S.exact(value(r)))
    assert {len(v) for v in groups.values()} == {expected}, "runs per group: %s" % Counter(len(v) for v in groups.values())
    return {k: S.mean(v) for k, v in groups.items()}


def per_set(table, pair, scale=100):
    a, b = pair
    return [scale * ((table[d, 20, a] - table[d, 20, b]) - (table[d, 0, a] - table[d, 0, b])) for d in R.SETS]


def interaction(table, boot, pairs, scale=100, limit=S.LIMIT_POINTS):
    """the mean over the eight pairs per data set, and every pair of the family by itself"""
    single = {name_of(p): per_set(table, p, scale) for p in pairs}
    joint = [S.mean([single[name_of(p)][i] for p in EIGHT]) for i in range(len(R.SETS))]
    row = S.summary(joint, boot)[0]
    row["per_set"] = {d: float(v) for d, v in zip(R.SETS, joint)}
    family = S.family(single, boot, limit)
    for n in family:
        family[n]["per_set"] = {d: float(v) for d, v in zip(R.SETS, single[n])}
    out = dict(eight_pairs=row, single_pairs=family)
    if limit is not None:
        out["passed"] = sum(x["passed"] for x in family.values())
    return out


def stored(r):
    return r["stored_acc"]


def counted(r):
    return Fraction(r["correct"], r["n"])


def feedback(online, replay, value, boot):
    """A and B online minus the replay of another seed's path; both noise levels and both sizes together"""
    out = {}
    for a in RULES:
        by = {}
        for kind, runs in (("online", online), ("replay", replay)):
            for d in R.SETS:
                v = [S.exact(value(r)) for r in runs if r["arm"] == a and r["set"] == d]
                assert len(v) == 20, "online or replay runs per set: %d" % len(v)
                by[kind, d] = S.mean(v)
        out["%s online - replay" % a] = [100 * (by["online", d] - by["replay", d]) for d in R.SETS]
    family = S.family(out, boot)
    for n in family:
        family[n]["per_set"] = {d: float(v) for d, v in zip(R.SETS, out[n])}
    return dict(comparisons=family, passed=sum(x["passed"] for x in family.values()))


# ------------------------------------------------------------------------------------------------------------------------------- C

def group(runs, task):
    """mean over the runs of a task, then over the tasks; temperatures: geometric means. Limits (0, infinity) are counted and kept"""
    tasks = defaultdict(list)
    for r in runs:
        tasks[task(r)].append(r)
    out = dict(runs=len(runs), tasks=len(tasks), runs_per_task=sorted({len(v) for v in tasks.values()}))
    by_task = {t: {} for t in tasks}
    for m in ARITHMETIC + TEMPERATURES:
        have = {t: [r[m] for r in v if r.get(m) is not None] for t, v in tasks.items()}
        n = sum(map(len, have.values()))
        if not n:
            continue
        if n != len(runs):
            out.setdefault("runs_without_the_measure", {})[m] = len(runs) - n
        average = C.geometric if m in TEMPERATURES else lambda xs: float(S.mean(xs)) if all(map(isfinite, xs)) else inf
        for t, v in have.items():
            if v:
                by_task[t][m] = average(v)
        out[m] = average([by_task[t][m] for t in tasks if m in by_task[t]])
        if m in TEMPERATURES:
            limits = [x for v in have.values() for x in v if x in (0., inf)]
            if limits:
                out.setdefault("temperatures_at_a_limit", {})[m] = dict(zero=sum(x == 0. for x in limits), infinite=sum(x == inf for x in limits))
                rest = {t: [x for x in v if x not in (0., inf)] for t, v in have.items()}
                out[m + "_without_limits"] = C.geometric([C.geometric(v) for v in rest.values() if v])
    out["by_task"] = by_task
    return out


def calibration_contrasts(runs, expected, boot):
    runs = [r for r in runs if r["arm"] in RULES + BASELINES]
    return {m: interaction(table_of(runs, lambda r: r[m], expected), boot, EIGHT, scale=1, limit=None) for m in CONTRASTED}


# ------------------------------------------------------------------------------------------------------------------------------- D

def arm_name(r):
    if r["source"] == "table":
        return "%s lr=%g%s" % (r["arm"], r["lr"], "" if r["lam0"] is None else " lam0=%g" % r["lam0"])
    if r["source"] == "breadth" and r["arm"] == "fixed" or r["source"] == "stream" and r["arm"] == "fixed":
        return "fixed lam0=%g" % r["lam0"]
    return r["arm"]


def plain_mean(xs):
    xs = [x for x in xs if x is not None]
    return float(S.mean(xs)) if xs else None


def adult_scaling(old, safe, archive):
    out = {}
    for source, wanted in (("table", 195), ("breadth", 60), ("strong", 45)):
        rows = {"old": [r for r in old if r["source"] == source], "safe": [r for r in safe if r["source"] == source]}
        keys = [r["key"] for r in rows["old"]]
        assert len(keys) == wanted and len(set(keys)) == wanted and sorted(keys) == sorted(r["key"] for r in rows["safe"]), "Adult runs of " + source
        assert set(keys) == {k for s, k in archive if s == source and k.startswith("adult_n20__")}, "Adult runs of %s against the archive" % source
        rows["archive"] = [dict(archive[source, r["key"]], source=source, arm=r["arm"], lam0=r["lam0"], lr=r["lr"], key=r["key"]) for r in rows["old"]]
        assert all(r["seed"] == a["seed"] for r, a in zip(rows["old"], rows["archive"]))
        usable = {v: [r for r in rows[v] if r.get("usable", True)] for v in rows}
        arms = {}
        for a in dict.fromkeys(arm_name(r) for r in rows["old"]):
            arms[a] = {}
            for v in ("archive", "old", "safe"):
                mine = [r for r in usable[v] if arm_name(r) == a]
                arms[a][v] = dict(runs=len(mine), acc=plain_mean([r["stored_acc"] for r in mine]), ece=plain_mean([r["stored_ece"] for r in mine]))
                if v != "archive":
                    arms[a][v].update(acc_from_logits=plain_mean([Fraction(r["correct"], r["n"]) for r in mine]), ece_from_logits=plain_mean([r["ece"] for r in mine]))
        found = {r["key"]: r for r in usable["old"]}
        pairs = [(found[a["key"]], a) for a in rows["archive"] if a["key"] in found]
        diffs = [100 * (S.exact(r["stored_acc"]) - S.exact(a["stored_acc"])) for r, a in pairs]
        worst = max(range(len(diffs)), key=lambda i: abs(diffs[i]))
        means = {v: dict(acc=plain_mean([r["stored_acc"] for r in usable[v]]), ece=plain_mean([r["stored_ece"] for r in usable[v]]), runs=len(usable[v])) for v in ("archive", "old", "safe")}
        exact_mean = {v: S.mean([r["stored_acc"] for r in usable[v]]) for v in usable}
        ece_pairs = [100 * abs(S.exact(r["stored_ece"]) - S.exact(a["stored_ece"])) for r, a in pairs if r["stored_ece"] is not None and a["stored_ece"] is not None]
        out[source] = dict(runs=wanted, diverged={v: wanted - len(usable[v]) for v in ("old", "safe")}, mean=means, old_minus_archive_points=float(100 * (exact_mean["old"] - exact_mean["archive"])),
                           safe_minus_old_points=float(100 * (exact_mean["safe"] - exact_mean["old"])), safe_minus_archive_points=float(100 * (exact_mean["safe"] - exact_mean["archive"])),
                           largest_run_difference_points=float(abs(diffs[worst])), largest_run=pairs[worst][1]["key"], runs_equal=sum(x == 0 for x in diffs), mean_absolute_run_difference_points=float(S.mean([abs(x) for x in diffs])),
                           largest_run_difference_of_the_calibration_error_points=float(max(ece_pairs)), arms=arms)
    return out


def stream_scaling(old, safe, archive):
    known = {k: a for (s, k), a in archive.items() if s == "stream"}
    assert len(known) == len(old) == len(safe) == 40 and {r["key"] for r in old} == {r["key"] for r in safe} == set(known), "runs of the Electricity stream"
    versions = dict(archive=[dict(a, key=k, source="stream") for k, a in known.items()], old=old, safe=safe)
    means, arms = {}, {}
    for v, rows in versions.items():
        groups = defaultdict(list)
        for r in rows:
            groups[arm_name(r)].append(S.exact(r["stored_acc"]))
        assert len(groups) == 8 and {len(x) for x in groups.values()} == {5}
        means[v] = {a: S.mean(x) for a, x in groups.items()}
    for a in sorted(means["old"]):
        arms[a] = {v: float(means[v][a]) for v in versions}
    diffs = {r["key"]: S.exact(r["stored_acc"]) - S.exact(known[r["key"]]["stored_acc"]) for r in old}
    against = {}
    for v in versions:
        constants = {a: m for a, m in means[v].items() if a.startswith("fixed")}
        assert len(constants) == 5
        best = max(constants.values())
        against[v] = dict(best_constant=[a for a, m in constants.items() if m == best], minus_best_constant_points=float(100 * (means[v]["ctrl"] - best)),
                          minus_adadecay_default_points=float(100 * (means[v]["ctrl"] - means[v]["adadecay_default"])), minus_adadecay_regime_points=float(100 * (means[v]["ctrl"] - means[v]["adadecay_regime"])))
    worst = max(diffs, key=lambda k: abs(diffs[k]))
    return dict(runs=40, mean_accuracy=arms, old_equal_to_archive_within_1e_9=sum(abs(x) <= Fraction(1, 10 ** 9) for x in diffs.values()), old_exactly_equal=sum(x == 0 for x in diffs.values()),
                largest_difference_points=float(100 * abs(diffs[worst])), largest_run=worst, mean_absolute_difference_points=float(100 * S.mean([abs(x) for x in diffs.values()])), rule_A=against)


# --------------------------------------------------------------------------------------------------------------------- the whole analysis

def choose(rows, accuracy):
    """the candidate with the highest held-out accuracy; a tie goes to the lowest index"""
    return min(rows, key=lambda r: (-accuracy(r), r["hp_index"]))


def analyse(units, cells, archive, selection):
    """units: results of measure_unit(); cells: results of archived_cell(); archive: archived_tables(); selection: archived SELECTION.json"""
    runs, inv = [r for u in units for r in u["runs"]], {}
    by_source = Counter(r["source"] if not r["unit"].startswith(("adult", "fashion")) else r["unit"].split("__")[0] + ":" + r["source"] for r in runs)
    changed_in_info = sum(x["changed"] for u in units for x in u["info"].get("choices", {}).values())
    inv["runs_by_source"] = dict(by_source)
    assert len(runs) == 8434 + 3 * changed_in_info, "number of runs: %d" % len(runs)
    assert by_source["factorial"] == 2520 and by_source["development"] == 4428 and by_source["archived_choice"] == 540 and by_source["own_choice"] == 3 * changed_in_info
    assert by_source["table"] == 200 and by_source["fashion:fashion"] == 48 and by_source["fashion:breadth"] == 18 and by_source["stream"] == 80
    inv["runs"], inv["runs_not_usable"] = len(runs), [(r["unit"], r["key"], r["source"]) for r in runs if not r["usable"]]
    inv["accuracy_equals_single_precision_of_count_over_rows"] = sum(u["single_precision_equal"] for u in units)
    inv["runs_with_tied_largest_test_logits"] = sum(r.get("tied_rows", 0) > 0 for r in runs)
    inv["tied_test_rows"] = sum(r.get("tied_rows", 0) for r in runs)

    old_f, old_s = {c["key"]: c for c in cells if "control" in c}, {c["key"]: c for c in cells if "phase" in c}
    assert len(old_f) == 2520 and len(old_s) == 4968 and len(cells) == 7488
    fact, dev = [r for r in runs if r["source"] == "factorial"], [r for r in runs if r["source"] == "development"]
    kept, own = [r for r in runs if r["source"] == "archived_choice"], [r for r in runs if r["source"] == "own_choice"]
    assert len({r["key"] for r in fact}) == 2520 and {r["key"] for r in fact} == set(old_f), "factorial keys"
    assert {r["key"] for r in dev} == {k for k, c in old_s.items() if c["phase"] == "development"} and len({r["key"] for r in dev}) == 4428, "development keys"
    assert {r["key"] for r in kept} == {k for k, c in old_s.items() if c["phase"] == "evaluation"} and len({r["key"] for r in kept}) == 540, "evaluation keys"
    for r in fact:
        a = old_f[r["key"]]
        assert all(r[n] == a[n] for n in ("set", "size", "noise", "arm", "control", "seed"))
    for r in dev + kept:
        a = old_s[r["key"]]
        assert all(r[n] == a[n] for n in ("set", "noise", "arm", "phase", "hp", "seed"))
    online, replay = [r for r in fact if r["control"] == "online"], [r for r in fact if r["control"] == "replay"]
    assert len(online) == 1440 and Counter((r["set"], r["size"], r["noise"], r["arm"]) for r in online) == {(d, s, n, a): 5 for d in R.SETS for s in ("full", "half") for n in (0, 20) for a in R.ONLINE}
    assert len(replay) == 360 and {r["seed"] for r in fact} == {10, 11, 12, 13, 14}
    assert Counter((r["set"], r["noise"], r["arm"]) for r in kept) == {(d, n, a): 3 for d in R.SETS for n in (0, 20) for a in R.SEARCHED} and {r["seed"] for r in kept + own} <= {31, 32, 33}
    assert Counter((r["set"], r["noise"], r["arm"]) for r in dev) == {(d, n, a): 3 if a == "none" else 27 for d in R.SETS for n in (0, 20) for a in R.SEARCHED}

    # choices: made again here from the stored held-out logits (repeat) and from the archived held-out accuracies
    choices, info = {}, {k: x for u in units for k, x in u["info"].get("choices", {}).items()}
    assert len(info) == len(selection["selected"]) == 180 and set(info) == set(selection["selected"])
    pool, pool_old = defaultdict(list), defaultdict(list)
    for r in dev:
        if r["usable"]:
            pool[r["set"], r["noise"], r["arm"]].append(r)
        if "stored_acc" in old_s[r["key"]]:
            pool_old[r["set"], r["noise"], r["arm"]].append(old_s[r["key"]])
    for (d, n, a), rows in pool.items():
        k, new, old = "%s__n%d__%s" % (d, n, a), choose(rows, lambda r: r["held_correct"]), choose(pool_old[d, n, a], lambda c: c["stored_acc"])
        assert new["hp"] == info[k]["own"] and old["hp"] == info[k]["archived"] == selection["selected"][k]["hp"], "choice of " + k
        assert info[k]["changed"] == (new["hp"] != old["hp"]), "changed choice of " + k
        choices[k] = dict(repeat=new["hp"], archive=old["hp"], changed=new["hp"] != old["hp"])
    changed = {k for k, x in choices.items() if x["changed"]}
    assert len(choices) == 180 and len(changed) == changed_in_info
    evaluated = lambda rows: Counter("%s__n%d__%s" % (r["set"], r["noise"], r["arm"]) for r in rows)
    assert evaluated(own) == {k: 3 for k in changed} and all(r["hp"] == choices["%s__n%d__%s" % (r["set"], r["noise"], r["arm"])]["repeat"] for r in own)
    assert all(r["hp"] == choices["%s__n%d__%s" % (r["set"], r["noise"], r["arm"])]["archive"] for r in kept)
    mixed = [r for r in kept if "%s__n%d__%s" % (r["set"], r["noise"], r["arm"]) not in changed] + own
    assert Counter((r["set"], r["noise"], r["arm"]) for r in mixed) == {(d, n, a): 3 for d in R.SETS for n in (0, 20) for a in R.SEARCHED}

    boot = S.Bootstrap(len(R.SETS))
    a_part = dict(factorial=agreement([(r, old_f[r["key"]]) for r in fact]), search_evaluation_archived_choice=agreement([(r, old_s[r["key"]]) for r in kept]),
                  search_development=agreement([(r, old_s[r["key"]]) for r in dev]), factorial_online=agreement([(r, old_f[r["key"]]) for r in online]))
    extra = {}
    for name, rows in (("first_table_five_tasks", [r for r in runs if r["source"] == "table" and r["unit"].startswith("table__")]), ("fashion_48", [r for r in runs if r["source"] == "fashion"]),
                       ("fashion_18_other_preprocessing", [r for r in runs if r["source"] == "breadth" and r["unit"].startswith("fashion__")])):
        pairs = [(r, archive[r["source"], archive["fashion_names"].get(r["key"], r["key"])]) for r in rows]
        diffs = [100 * abs(S.exact(r["stored_acc"]) - S.exact(a["stored_acc"])) for r, a in pairs if r["usable"]]
        extra[name] = dict(runs=len(pairs), equal=sum(x == 0 for x in diffs), mean_absolute_points=float(S.mean(diffs)), largest_points=float(max(diffs)))
    a_part["extra_d5_against_archive"] = extra

    f_old, s_old = [old_f[r["key"]] for r in online], [old_s[r["key"]] for r in kept]
    replay_old = [old_f[r["key"]] for r in replay]
    b_part = dict(factorial={}, search={})
    for label, value in (("stored", stored), ("counts", counted)):
        for version, on, rep in (("archived", f_old, replay_old), ("repeated", online, replay)):
            b_part["factorial"].setdefault(version, {})[label] = dict(interaction(table_of(on, value, 10), boot, EIGHT), online_minus_replay=feedback([r for r in on if r["arm"] in RULES], rep, value, boot))
        for version, rows in (("archived", s_old), ("repeated_archived_choice", kept), ("repeated_own_choice", mixed)):
            b_part["search"].setdefault(version, {})[label] = interaction(table_of(rows, value, 3), boot, TWELVE)
    moved = lambda new, old: new["eight_pairs"]["mean"] - old["eight_pairs"]["mean"]
    b_part["repeated_minus_archived_points"] = dict(factorial=moved(b_part["factorial"]["repeated"]["counts"], b_part["factorial"]["archived"]["counts"]),
                                                    **{"search_" + v: moved(b_part["search"][v]["counts"], b_part["search"]["archived"]["counts"]) for v in ("repeated_archived_choice", "repeated_own_choice")})
    b_part["choices"] = dict(selections=180, changed=len(changed), changed_names=sorted(changed), changed_by_noise={str(n): sum("__n%d__" % n in k for k in changed) for n in (0, 20)},
                             changed_by_arm={a: sum(k.endswith("__" + a) for k in changed) for a in R.SEARCHED}, all=choices)

    by = lambda rows, noise, arm: [r for r in rows if r["noise"] == noise and r["arm"] == arm]
    groups = dict(factorial={"n%d" % n: {a: group(by(online, n, a), lambda r: r["set"]) for a in R.ONLINE} for n in (0, 20)},
                  search_archived_choice={"n%d" % n: {a: group(by(kept, n, a), lambda r: r["set"]) for a in R.SEARCHED} for n in (0, 20)},
                  search_own_choice={"n%d" % n: {a: group(by(mixed, n, a), lambda r: r["set"]) for a in R.SEARCHED} for n in (0, 20)})
    eight = ["constant %g" % g for g in R.GRID] + ["rule A"]

    def first_table_arm(r):
        """the eight arms of D5: the seven constants and Rule A from zero at the learning rate .003"""
        if r["source"] != "table" or r["lr"] != .003:
            return None
        return "constant %g" % r["lam0"] if r["arm"] == "fixed" else "rule A" if r["arm"] == "ctrl" and r["lam0"] == 0. else None

    first = defaultdict(list)
    for r in runs:
        arm = first_table_arm(r)
        if arm:
            first["adult_n20 (%s scaling)" % ("old" if r["scaling"] == "old" else "corrected") if r["scaling"] else r["task"], arm].append(r)
    names = ["adult_full", "bank_full", "digits_full", "adult_n20 (old scaling)", "adult_n20 (corrected scaling)", "bank_n20", "digits_n20"]
    assert set(first) == {(t, a) for t in names for a in eight} and {len(v) for v in first.values()} == {5}, "arms of the first table"
    pick = lambda tasks, a: [r for t in tasks for r in first[t, a]]
    together = {"three complete tasks": names[:3], "three small noisy tasks, Adult with the old scaling": [names[3]] + names[5:], "three small noisy tasks, Adult with the corrected scaling": [names[4]] + names[5:],
                "six tasks, Adult with the old scaling": names[:4] + names[5:], "six tasks, Adult with the corrected scaling": names[:3] + names[4:]}
    groups["first_table"] = {t: {a: group(first[t, a], lambda r: r["task"]) for a in eight} for t in names}
    groups["first_table_together"] = {g: {a: group(pick(ts, a), lambda r: r["task"]) for a in eight} for g, ts in together.items()}
    fashion = defaultdict(list)
    for r in runs:
        if r["unit"].startswith("fashion__"):
            fashion[r["task"], r["arm"] if r["source"] == "fashion" else "constant %g (other preprocessing in the archive)" % r["lam0"]].append(r)
    assert len(fashion) == 2 * 11 and {len(v) for v in fashion.values()} == {3}
    groups["fashion"] = {t: {a: group(v, lambda r: r["task"]) for (u, a), v in fashion.items() if u == t} for t in ("fashion_full", "fashion_n20")}
    c_part = dict(groups=groups, interactions=dict(factorial=calibration_contrasts(online, 10, boot), search_archived_choice=calibration_contrasts(kept, 3, boot), search_own_choice=calibration_contrasts(mixed, 3, boot)))

    in_unit = lambda name: [r for r in runs if r["unit"] == name]
    tables = {k: v for k, v in archive.items() if k != "fashion_names"}
    d_part = dict(adult=adult_scaling(in_unit("adult__old"), in_unit("adult__safe"), tables), electricity=stream_scaling(in_unit("stream__old"), in_unit("stream__safe"), tables))
    reached = {r["reached_rows"] for r in in_unit("adult__old") if "reached_rows" in r}
    d_part["adult_test_rows_with_a_value_above_1000"] = dict(old=sorted(reached), corrected=sorted({r["reached_rows"] for r in in_unit("adult__safe") if "reached_rows" in r}))
    d_part["units"] = {u["unit"]: {n: u["info"][n] for n in ("constant_columns", "scaling", "largest_test_value", "largest_test_value_with_old_scaling", "largest_value", "largest_value_with_old_scaling", "share_of_rows_reached") if n in u["info"]}
                       for u in units if u["unit"].startswith(("adult__", "stream__"))}
    inv["temperatures_at_a_limit"] = {m: dict(Counter("%s: %s" % (r["source"] if not r["unit"].startswith("adult") else r["unit"], "T = 0" if r[m] == 0. else "T = infinity") for r in runs if r.get(m) in (0., inf))) for m in ("t_even", "t_odd", "t_all", "t_held_observed", "t_held_clean")}
    inv["temperature_not_defined"] = sum(r.get(m, 1.) is None for r in runs for m in ("t_even", "t_odd", "t_all", "t_held_observed", "t_held_clean"))
    inv["evaluation_runs_without_held_out_logits"] = sum(bool(r.get("held_missing")) for r in kept + own)
    return dict(invariants=inv, A_agreement=a_part, B_interaction=b_part, C_calibration=c_part, D_corrected_scaling=d_part), runs


def clean(x):
    """JSON without NaN or Infinity: limits are written as the text "infinity"; anything else that is not a number is a fault"""
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, (np.floating, np.integer, np.bool_)):
        x = x.item()
    if isinstance(x, float) and not isfinite(x):
        assert x == inf, "a value that is not a number"
        return "infinity"
    return x


def report(res, meta):
    """short report in Markdown"""
    p = lambda x, n=3: "-" if x is None else "∞" if x in (inf, "infinity") else ("%%.%df" % n) % x
    ci = lambda r: "[%.3f, %.3f]" % (r["interval"]["low"], r["interval"]["high"])
    a, b, c, d, L = res["A_agreement"], res["B_interaction"], res["C_calibration"], res["D_corrected_scaling"], []
    L += ["# F06-MC-010, Part C: second analysis (results_c)", "", "Date/time: %s" % meta["finished_at"], "Program: analyze_c.py", "Written from: protocol, Section 16", "Subject: repeats of the earlier experiments", "",
          "Computed from the raw records of the repeats and the archived runs without sight of the first program or its results. Full precision: `results_c.json`.", "",
          "## A. Repeated against archived runs (D4)", "", "| Runs | Number | Equal test accuracy | Mean absolute difference (points) | Largest (points) |", "|---|---|---|---|---|"]
    for n, t in (("factorial", "Factorial experiment"), ("search_evaluation_archived_choice", "Search, evaluation, archived choice"), ("search_development", "Search, development (held-out accuracy)")):
        L.append("| %s | %d | %d | %.4f | %.4f |" % (t, a[n]["runs"], a[n]["equal"], a[n]["mean_absolute_points"], a[n]["largest_points"]))
    L += ["", "## B. Interaction (points; mean over nine data sets)", "", "| Version | Mean over eight pairs | p | 95% interval | Single pairs passed |", "|---|---|---|---|---|"]
    versions = [("Factorial, " + v, b["factorial"][v]["stored"]) for v in ("archived", "repeated")] + [("Search, " + v.replace("_", " "), b["search"][v]["stored"]) for v in ("archived", "repeated_archived_choice", "repeated_own_choice")]
    for t, x in versions:
        L.append("| %s | %.4f | %s | %s | %d of %d |" % (t, x["eight_pairs"]["mean"], "%d/512" % x["eight_pairs"]["p_count"], ci(x["eight_pairs"]), x["passed"], len(x["single_pairs"])))
    L += ["", "| Version | Comparison | Mean | Raw p | Holm p | 95% interval | Passed |", "|---|---|---|---|---|---|---|"]
    for t, x in versions:
        for n, y in x["single_pairs"].items():
            L.append("| %s | %s | %.4f | %d/512 | %.6f | %s | %s |" % (t, n, y["mean"], y["p_count"], y["p_holm"], ci(y), "yes" if y["passed"] else "no"))
    for v in ("archived", "repeated"):
        for n, y in b["factorial"][v]["stored"]["online_minus_replay"]["comparisons"].items():
            L.append("| Factorial, %s | %s | %.4f | %d/512 | %.6f | %s | %s |" % (v, n, y["mean"], y["p_count"], y["p_holm"], ci(y), "yes" if y["passed"] else "no"))
    L += ["", "Changed choices: %d of 180." % b["choices"]["changed"], "", "## C. Calibration (means over the runs of a task, then over the tasks; temperatures: geometric means)", ""]
    head = "| Group | Arm | Accuracy | Confidence − accuracy | Logit scale | NLL | ECE | T crosswise | ECE after | NLL after | Observed label, correct rows | Observed label, wrong rows | True label, wrong rows | Gap | Expected gap |"
    L += [head, "|" + "---|" * 15]
    for g, x in c["groups"].items():
        for h, arms in x.items():
            for n, y in arms.items():
                L.append("| %s %s | %s | " % (g, h, n) + " | ".join(p(y.get(m), 4) for m in ("acc", "conf_minus_acc", "logit_scale", "nll", "ece", "t_cross", "ece_cross", "nll_cross", "train_agree_correct_rows", "train_agree_wrong_rows", "train_true_wrong_rows", "gap", "gap_expected")) + " |")
    L += ["", "| Search, temperature from the held-out rows | Arm | T (observed) | ECE | NLL | T (clean) | ECE | NLL |", "|" + "---|" * 8]
    for g in ("search_archived_choice", "search_own_choice"):
        for h, arms in c["groups"][g].items():
            for n, y in arms.items():
                L.append("| %s %s | %s | " % (g, h, n) + " | ".join(p(y.get(m), 4) for m in ("t_held_observed", "ece_held_observed", "nll_held_observed", "t_held_clean", "ece_held_clean", "nll_held_clean")) + " |")
    L += ["", "| Interaction of | Experiment | Mean over eight pairs | p | 95% interval |", "|---|---|---|---|---|"]
    for g, x in c["interactions"].items():
        for m, y in x.items():
            L.append("| %s | %s | %.5f | %d/512 | [%.5f, %.5f] |" % (m, g, y["eight_pairs"]["mean"], y["eight_pairs"]["p_count"], y["eight_pairs"]["interval"]["low"], y["eight_pairs"]["interval"]["high"]))
    L += ["", "## D. Corrected scaling (D6)", "", "| Adult, small noisy training part | Runs | Archive: accuracy, ECE | Old scaling | Corrected | Old − archive (points) | Largest run difference | Equal runs |", "|---|---|---|---|---|---|---|---|"]
    for s, x in d["adult"].items():
        L.append("| %s | %d | %s | %.4f | %.4f | %d |" % (s, x["runs"], " | ".join("%.5f, %.5f" % (x["mean"][v]["acc"], x["mean"][v]["ece"]) for v in ("archive", "old", "safe")), x["old_minus_archive_points"], x["largest_run_difference_points"], x["runs_equal"]))
    L += ["", "| Source | Arm | Archive: accuracy, ECE | Old scaling | Corrected |", "|---|---|---|---|---|"]
    for s, x in d["adult"].items():
        for n, y in x["arms"].items():
            L.append("| %s | %s | %s |" % (s, n, " | ".join("%s, %s" % (p(y[v]["acc"], 5), p(y[v]["ece"], 5)) for v in ("archive", "old", "safe"))))
    e = d["electricity"]
    L += ["", "| Electricity stream, arm | Archive | Old scaling | Corrected |", "|---|---|---|---|"] + ["| %s | %.6f | %.6f | %.6f |" % (n, y["archive"], y["old"], y["safe"]) for n, y in e["mean_accuracy"].items()]
    L += ["", "Old scaling equal to the archive within 1e-9: %d of 40 runs; largest difference %.4f points." % (e["old_equal_to_archive_within_1e_9"], e["largest_difference_points"]), "",
          "| Rule A minus | Archive | Old scaling | Corrected |", "|---|---|---|---|"]
    for m, t in (("minus_best_constant_points", "best constant"), ("minus_adadecay_default_points", "AdaDecay, default strength"), ("minus_adadecay_regime_points", "AdaDecay, strength 1")):
        L.append("| %s | %s |" % (t, " | ".join("%.4f%s" % (e["rule_A"][v][m], " (%s)" % ", ".join(e["rule_A"][v]["best_constant"]) if m == "minus_best_constant_points" else "") for v in ("archive", "old", "safe"))))
    return "\n".join(L) + "\n"


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--selftest", action="store_true")
    a.add_argument("--run")
    a.add_argument("--archive")
    a.add_argument("--checksums")
    a.add_argument("--out")
    a.add_argument("--workers", type=int, default=8)
    a = a.parse_args()
    if a.selftest:
        import selftest_c
        return selftest_c.main()
    began, run, out = time.time(), Path(a.run), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    assert not any((out / n).exists() for n in ("results_c.json", "results_c.md", "runs_c.jsonl", "inputs_c.sha256")), "the output folder holds results"
    start_bytes = (run / "start.json").read_bytes()
    start = json.loads(start_bytes)
    names = sorted(p.name for p in (run / "cells").iterdir())
    assert names == sorted(R.expected_units()) and len(names) == 65, "units: %d" % len(names)
    by_size = sorted(names, key=lambda n: -(run / "cells" / n / "arrays.npz").stat().st_size)
    archive = R.Archive(a.archive, a.checksums)
    jobs = [(a.archive, "%s/%s" % (f, n), archive.known["P/%s/%s" % (f, n)]) for f in (R.FACTORIAL_CELLS, R.SEARCH_CELLS) for n in archive.names(f)]
    with ProcessPoolExecutor(a.workers) as pool:
        units = list(pool.map(R.measure_unit, [str(run / "cells" / n) for n in by_size]))
        print("units measured: %d, %.0f s" % (len(units), time.time() - began), flush=True)
        cells = list(pool.map(R.archived_cell, jobs, chunksize=64))
        print("archived cells read: %d, %.0f s" % (len(cells), time.time() - began), flush=True)
    units.sort(key=lambda u: names.index(u["unit"]))
    tables, selection = R.archived_tables(archive), archive.json(R.SELECTION)
    assert {u["info"]["start_sha256"] for u in units} == {R.digest(start_bytes)}, "a unit names another start record"
    assert len({u["info"]["program"] for u in units}) == 1 and units[0]["info"]["program"] == start["code"]["repeat.py"], "program of the units"
    assert len({json.dumps(u["info"]["environment"], sort_keys=True) for u in units}) == 1, "environment of the units"
    assert start["role"] == "repeats" and start["limit"] == 0
    results, runs = analyse(units, cells, tables, selection)
    finished = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    meta = dict(change_id="F06-MC-010", part="C", analysis="second, independent", subject="repeats of the earlier experiments", main_program="analyze_c.py", basis="protocol, Section 16", finished_at=finished,
                job=os.environ.get("SLURM_JOB_ID"), seconds=round(time.time() - began, 1), workers=a.workers, python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                programs={n: R.digest((HERE / n).read_bytes()) for n in ("analyze_c.py", "read_c.py", "calib_c.py", "stats_c.py", "selftest_c.py")}, start_sha256=R.digest(start_bytes), unit_program_sha256=units[0]["info"]["program"],
                environment_of_the_units=units[0]["info"]["environment"], archived_files_read=archive.read + len(cells), bootstrap=dict(draws=S.DRAWS, seed=S.SEED, percentiles=[2.5, 97.5]))
    full = clean(dict(meta=meta, **results))
    (out / "results_c.json").write_text(json.dumps(full, indent=1, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    with open(out / "runs_c.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in runs:
            f.write(json.dumps(clean(r), sort_keys=True, allow_nan=False) + "\n")
    (out / "inputs_c.sha256").write_text("".join("%s  cells/%s/%s\n" % (h, u["unit"], n) for u in units for n, h in sorted(u["files"].items())) + "%s  start.json\n" % R.digest(start_bytes), encoding="utf-8", newline="\n")
    (out / "results_c.md").write_text(report(results, meta), encoding="utf-8", newline="\n")
    print("done: %d runs, %d archived files, %.0f s" % (len(runs), archive.read + len(cells), time.time() - began), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
