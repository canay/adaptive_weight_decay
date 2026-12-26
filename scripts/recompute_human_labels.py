"""Recompute the results of the CIFAR-10N experiment from its tables of runs, and compare them with both analyses.

  python scripts/recompute_human_labels.py            (from the root of the repository; standard library only, a few seconds)

Every choice is made again from results/human_labels/runs/: the reference constant, the constant for GCE, and the stopping epoch from the correct
held-out images, judged by the given labels, and the target from the reference constant and the learning rate of every step. Then the program
computes means and standard deviations over three seeds, the range of the constant and the six rules at the preset strengths and at the target,
and the hits of the target. It compares all of them with the locked analysis (results/human_labels/*/results.json) and with the second analysis
(second_analysis/results/human_labels_*.json) and prints the table of the paper. Exit code 1 if a value differs by more than a relative 1e-9.
"""
import csv
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE, SECOND = ROOT / "results/human_labels", ROOT / "second_analysis/results"
CONDITIONS = (("clean", "clean", "Clean labels"), ("first_label", "random1", "First label"), ("worst_label", "worst", "Worst label"))
RULES = ("constant", "A", "B", "AdaDecay", "AWD", "SWD", "CWD")
PROGRAM = {"preset": "published", "target": "target", "exact_match": "exact", "no_decay": "none", "early_stopping": "early", "gce_search": "gce", "constant": "fixed"}
OTHERS = (("no_decay", "none", "No decay"), ("early_stopping", "none", "Early stopping, no decay"), ("gce_search", "constant", "GCE, searched constant"))
EXACT = (("exact_match", "A"), ("exact_match", "B"))
faults, compared = [], 0


def rows(name):
    with open(HERE / "runs" / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def same(what, mine, *others):
    """mine against the value of the locked and of the second analysis"""
    global compared
    for x in others:
        compared += 1
        if mine != x and not (isinstance(mine, float) and x is not None and math.isclose(mine, x, rel_tol=1e-9, abs_tol=1e-9)):
            faults.append("%s: %r here, %r there" % (what, mine, x))
    return mine


def total_decay(constant, steps, epochs, rate):
    """sum of -log(1 - learning rate x constant) over all steps under the cosine schedule"""
    n = steps * epochs
    return math.fsum(-math.log1p(-rate * (1 + math.cos(math.pi * t / n)) / 2 * constant) for t in range(n))


def main():
    networks, epochs = rows("networks.csv"), {}
    for r in rows("epochs.csv"):
        epochs.setdefault(r["run_id"], []).append(r)
    locked, second = {}, {}
    for folder in ("clean_and_first_label", "worst_label"):
        locked.update(json.loads((HERE / folder / "results.json").read_text(encoding="utf-8")))
        second.update(json.loads((SECOND / ("human_labels_%s.json" % folder)).read_text(encoding="utf-8"))["conditions"])
    for r in networks:                                                       # the decay of a run is the sum over its epochs
        if r["total_decay"]:
            same(r["run_id"] + ": total decay of the epochs", math.fsum(float(e["total_decay"]) for e in epochs[r["run_id"]][:int(r["epochs"])]), float(r["total_decay"]))
    trained = [r for r in networks if r["network"] == "last"]
    print("trained networks %d: %d for evaluation, %d in the searches" % (len(trained), sum(r["part"] == "evaluation" for r in trained), sum(r["part"] == "search" for r in trained)))
    shown = {}
    for c, name, label in CONDITIONS:
        one, two, mine = locked[name], second[name], [r for r in networks if r["label_condition"] == c]
        search = {(r["loss"], float(r["strength"] or 0)): r for r in mine if r["part"] == "search"}
        best = lambda loss, least: min((-int(r["held_out_correct"]), s) for (x, s), r in search.items() if x == loss and s >= least and r["usable"] == "1")[1]
        reference = same(c + ": reference constant", best("cross_entropy", 1e-12), float(one["reference"]["chosen"]), float(two["reference"]))
        same(c + ": constant for GCE", best("gce", 0), float(one["gce"]["chosen"]), float(two["gce_constant"]))
        counts = [int(e["held_out_correct"]) for e in epochs[search["cross_entropy", 0.0]["run_id"]]]
        stop = same(c + ": stopping epoch", counts.index(max(counts)) + 1, one["early"]["epoch"], two["early"]["epoch"])
        run = next(r for r in mine if r["part"] == "evaluation")
        target = same(c + ": target", total_decay(reference, int(run["steps_per_epoch"]), int(run["epochs"]), float(run["learning_rate"])), one["goal"], two["target"])
        role = {}
        for r in mine:
            for x in filter(None, r["roles"].split(";")):
                role.setdefault(tuple(x.split(":")), {})[int(r["seed"])] = r
        if {len(v) for v in role.values()} != {3} or len(role) != 19 or {r["epochs"] for r in role["early_stopping", "none"].values()} != {str(stop)}:
            faults.append(c + ": the roles are not complete")
        mean, seeds = {}, {}
        for (arm, rule), v in sorted(role.items()):
            key, x, y = "%s|%s" % (PROGRAM[arm], PROGRAM.get(rule, rule)), None, None
            x, y = one["table"][key], two["means"][PROGRAM[arm]][PROGRAM.get(rule, rule)]
            accuracy = seeds[arm, rule] = [100 * int(v[s]["test_correct"]) / int(v[s]["test_images"]) for s in range(3)]
            mean[arm, rule] = same("%s, %s: accuracy" % (c, key), statistics.fmean(accuracy), x["accuracy"]["mean"], 100 * y["accuracy"]["mean"])
            same("%s, %s: standard deviation" % (c, key), statistics.stdev(accuracy), x["accuracy"]["sd"], 100 * y["accuracy"]["sd"])
            mean[arm, rule, "ece"] = same("%s, %s: calibration error" % (c, key), statistics.fmean(float(v[s]["test_ece"]) for s in range(3)), x["ece"]["mean"], y["ece"]["mean"])
            if c != "clean":
                same("%s, %s: wrong labels learned" % (c, key), statistics.fmean(float(v[s]["wrong_labels_learned"]) for s in range(3)), x["train_wrong_labels"]["mean"], y["learned_share"]["mean"])
        spread = lambda get: max(map(get, RULES)) - min(map(get, RULES))
        width = {arm: spread(lambda k: mean[arm, k]) for arm in ("preset", "target")}
        same(c + ": range, preset", width["preset"], one["range_published"])
        same(c + ": range, target", width["target"], one["range_target"])
        for s in range(3):
            for arm in ("preset", "target"):
                same("%s, seed %d: range, %s" % (c, s, arm), spread(lambda k: seeds[arm, k][s]), one["range_by_seed"][PROGRAM[arm]][s])
        ratio = {(k, s): float(role["target", k][s]["total_decay"]) / target for k in RULES[1:] for s in range(3)}
        hits = same(c + ": hits", sum(abs(x - 1) <= .1 for x in ratio.values()), one["hits"], two["tuning_summary"]["hits"])
        largest = same(c + ": largest deviation", max(abs(x - 1) for x in ratio.values()), two["tuning_summary"]["largest_deviation"])
        for x in (role["target", "constant"], role["exact_match", "A"], role["exact_match", "B"]):
            for r in x.values():
                if abs(float(r["total_decay"]) / target - 1) > 1e-6:
                    faults.append("%s: %s does not deliver the target" % (c, r["run_id"]))
        shown[c] = dict(mean=mean, width=width, hits=hits, largest=largest, reference=reference, stop=stop, target=target)
        print("%s: reference constant %g, target total decay %.4f, stopping epoch %d" % (label, reference, target, stop))
    line = lambda name, cells: print("%-26s" % name + "".join("%10s%10s" % x for x in cells))
    order = [c for c, _, _ in CONDITIONS]
    for measure, digits in ((None, "%.2f"), ("ece", "%.3f")):
        key = lambda arm, rule: (arm, rule, measure) if measure else (arm, rule)
        print("\n" + ("Calibration error" if measure else "Accuracy (%)"))
        line("", [(label.split()[0], label.split()[1]) for _, _, label in CONDITIONS])
        line("", [("preset", "target")] * 3)
        for k in RULES:
            line(k, [(digits % shown[c]["mean"][key("preset", k)], digits % shown[c]["mean"][key("target", k)]) for c in order])
        if not measure:
            line("range", [("%.2f" % shown[c]["width"]["preset"], "%.2f" % shown[c]["width"]["target"]) for c in order])
            line("hits of the target", [("", "%d of 18" % shown[c]["hits"]) for c in order])
            line("largest deviation", [("", "%.0f%%" % (100 * shown[c]["largest"])) for c in order])
        for arm, rule, name in OTHERS:
            line(name, [(digits % shown[c]["mean"][key(arm, rule)], "") for c in order])
    print("\n%d comparisons, %d differences" % (compared, len(faults)))
    print("\n".join(faults[:40]))
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main())
