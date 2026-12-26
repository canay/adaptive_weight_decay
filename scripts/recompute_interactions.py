"""Recompute the interactions of the main result table from the tables of runs and compare them with the locked analysis.

  python scripts/recompute_interactions.py            (from the root of the repository; standard library only, about one minute)

For every data set the accuracy of a rule on a path is the mean over three splits and three seeds of correct / all test rows. The interaction is
the mean over the eight pairs of a controller (A, B) and a published rule (AdaDecay, AWD, SWD, CWD) of the difference with 20% symmetric label
noise minus the difference on clean labels, in accuracy points. All sums are exact fractions of counts. The means over the 28 data sets are
compared with results/main_experiment/results.json, and the interaction of every data set with the accuracies in data_set_values.csv. The
program also counts the networks, candidates, and trainings that the paper names. Exit code 1 if any value differs by more than 1e-9.
"""
import csv
import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "results/main_experiment"
CONTROLLERS, PUBLISHED = ("A", "B"), ("AdaDecay", "AWD", "SWD", "CWD")
PATHS = (("preset", "published", "published"), ("joint_search", "joint", "joint"), ("target_level_1", "level1", "target1"), ("target_level_3", "level3", "target3"),
         ("amount_matched_constant", "matched", "constant"), ("frozen_constant", "frozen", "frozen"), ("gce_preset", "gce", "gce"))
CONDITIONS = {"clean": "clean", "symmetric_20": "sym20"}


def rows(name):
    with open(ROOT / "runs" / name, encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def accuracies():
    """(path, rule, data set, condition) -> list of exact accuracies in percent, one for each split and seed"""
    out = {}
    for condition in CONDITIONS:
        for r in rows("evaluation_networks_%s.csv" % condition):
            for role in filter(None, r["paths"].split(";")):
                path, rule = role.split(":")
                out.setdefault((path, rule, r["openml_id"], condition), []).append(Fraction(100 * int(r["test_correct"]), int(r["test_rows"])))
    return out


def interaction(acc, path, data_set):
    mean = lambda rule, c: sum(acc[path, rule, data_set, c]) / len(acc[path, rule, data_set, c])
    pairs = [(mean(a, "symmetric_20") - mean(b, "symmetric_20")) - (mean(a, "clean") - mean(b, "clean")) for a in CONTROLLERS for b in PUBLISHED]
    return sum(pairs) / len(pairs)


def main():
    acc = accuracies()
    sets = sorted({k[2] for k in acc}, key=int)
    blocks = {len(v) for (path, rule, _, _), v in acc.items() if path in {p[0] for p in PATHS} and rule in CONTROLLERS + PUBLISHED}
    if len(sets) != 28 or blocks != {9}:
        print("the tables are not complete: %d data sets, runs for each mean %s" % (len(sets), sorted(blocks)))
        return 1
    locked = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))["main"]["tests"]
    with open(ROOT / "data_set_values.csv", encoding="utf-8", newline="") as f:
        values = {(r["arm"], r["rule"], r["data_set"][1:], r["condition"]): float(r["acc"]) for r in csv.DictReader(f) if r["setting"] == "main" and r["condition"] in CONDITIONS.values()}
    worst = 0.0
    print("%-26s %14s %14s %10s" % ("path", "from the runs", "locked file", "difference"))
    for path, key, arm in PATHS:
        by_set = {d: interaction(acc, path, d) for d in sets}
        mean = float(sum(by_set.values()) / len(sets))
        for d in sets:
            v = lambda rule, c: values[arm, rule, d, CONDITIONS[c]]
            other = sum((v(a, "symmetric_20") - v(b, "symmetric_20")) - (v(a, "clean") - v(b, "clean")) for a in CONTROLLERS for b in PUBLISHED) / 8
            worst = max(worst, abs(other - float(by_set[d])))
        gap = abs(mean - locked[key]["mean"])
        worst = max(worst, gap)
        print("%-26s %14.10f %14.10f %10.1e" % (path, mean, locked[key]["mean"], gap))
    print("largest difference, single data sets included: %.1e" % worst)
    count = {}
    for f in sorted((ROOT / "runs").glob("evaluation_networks_*.csv")):
        group = "robustness settings" if "learning_rate" in f.name or "hidden" in f.name else "main setting"
        c = count.setdefault(group, dict.fromkeys(("evaluation networks", "trainings", "not finite after the repeat", "a decay factor not positive", "of these finite"), 0))
        for r in rows(f.name):
            c["evaluation networks"] += 1
            c["trainings"] += int(r["attempts"])
            c["not finite after the repeat"] += r["finite"] == "0"
            c["a decay factor not positive"] += r["factor_not_positive"] == "1"
            c["of these finite"] += r["factor_not_positive"] == "1" and r["finite"] == "1"
    count["main setting"]["candidates of the searches"] = sum(1 for f in (ROOT / "runs").glob("search_candidates_*.csv") for _ in rows(f.name))
    for group, c in count.items():
        print(group + ": " + ", ".join("%s %d" % x for x in c.items()))
    return 1 if worst > 1e-9 else 0


if __name__ == "__main__":
    sys.exit(main())
