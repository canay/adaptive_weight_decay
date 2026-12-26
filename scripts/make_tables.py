"""Write the tables of the paper, of its supplementary file, and of additional_tables.md again, from the result files and tables of runs here.

  python scripts/make_tables.py [--out reproduced/tables]        (from the root of the repository; standard library only, under one minute)

It writes one CSV file for each table: table_02.csv to table_11.csv and table_A1.csv to table_E2.csv for the paper (a letter at the end names a
part), table_S02.csv to table_S18.csv for the supplementary file, and table_R01.csv to table_R27.csv for results/paper_tables/additional_tables.md.
The files of the S and R tables hold one row for each printed number. All numbers have the printed digits. The program then compares its files with
those in results/paper_tables/printed/ and ends with exit code 1 if one of them differs.

Tables of single experiments are computed from the tables of runs: the numbers of runs (3), calibration (9), Fashion-MNIST and streams (11), the
factorial (D1), the validation search (D2), and most of S13 to S15. Tests, intervals, and the other tables are read from the result files of the analyses.
results/paper_tables/supplement_numbers.csv names the place of every number of the S and R tables. Table 1 compares studies and Table S1 names the
place of every planned analysis; they hold no result.
"""
import argparse
import ast
import csv
import json
import math
import re
import statistics
import sys
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
VALUES = RESULTS / "paper_tables"
TUNED = ("A", "B", "AdaDecay", "AWD", "SWD", "CWD")
SPOKEN = {"fixed": "Constant", "A": "Rule A", "B": "Rule B"}
mean = statistics.fmean


# ------------------------------------------------------------------------------------------------ reading
@lru_cache(None)
def result(name):
    """one result file by a short name"""
    if name == "human_labels":                                                # two run folders, joined by the label condition
        return {k: v for part in ("clean_and_first_label", "worst_label") for k, v in json.loads((RESULTS / "human_labels" / part / "results.json").read_text(encoding="utf-8")).items()}
    path = {"main_experiment": "main_experiment/results.json", "repeats": "repeats/results.json", "first_study": "predecessor/stats_audit.json", "second_reading": "../second_analysis/results/second_reading.json"}[name]
    return json.loads((RESULTS / path).read_text(encoding="utf-8"))


@lru_cache(None)
def table(name):
    with open(RESULTS / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def lines(pattern):
    """number of rows in all tables that fit the pattern"""
    count = 0
    for p in RESULTS.glob(pattern):
        with open(p, "rb") as f:
            count += sum(1 for _ in f) - 1
    return count


# ------------------------------------------------------------------------------------------------ printing
def num(x, digits=2):
    """fixed number of decimals, no negative zero"""
    t = "%.*f" % (digits, x)
    return t[1:] if t.startswith("-") and float(t) == 0 else t


def interval(pair, digits=2):
    return "[%s, %s]" % (num(pair[0], digits), num(pair[1], digits))


def pval(p):
    """three decimals from .001 on, five down to .0001, and two significant digits below"""
    if p >= .0001:
        return "%.*f" % (3 if p >= .001 else 5, p)
    a, b = ("%.1e" % p).split("e")
    return "%se%d" % (a, int(b))


def third(x, digits="0.001"):
    return str(Decimal(repr(x)).quantize(Decimal(digits), ROUND_HALF_UP))


def constant(x):
    """an equivalent constant in the S and R tables"""
    return "0" if x == 0 else "%.1f" % x if x >= 10 else "%.2f" % x if x >= .01 else "%.4f" % x


# ------------------------------------------------------------------------------------------------ tables of the paper
def rules():
    """Table 2: preset strengths from the locked program, delivered decay from the locked analysis"""
    text = (ROOT / "protocol_code/src/tuning.py").read_text(encoding="utf-8")
    preset = ast.literal_eval(re.search(r"^PUBLISHED = (\{.*\})$", text, re.M).group(1))
    source = {"AdaDecay": "0.0005", "AWD": "0.022", "SWD": "0.0005", "CWD": "none", "A": "this study", "B": "this study", "fixed": "n/a"}      # strengths in the papers of the rules
    signal = {"fixed": ("none", "the coefficient"), "A": ("weight-norm growth in a training window", "the coefficient it computes"), "B": ("loss progress in a training window", "the coefficient it computes"),
              "AdaDecay": ("gradient size relative to the tensor", "factor per weight, slope 4"), "AWD": ("gradient norm over weight norm", "this ratio"), "SWD": ("mean second moment of Adam", "its inverse square root"),
              "CWD": ("same sign of weight and Adam momentum", "the decay of these weights")}
    median = lambda c, r: result("main_experiment")["decay"]["%s, published, %s" % (c, r)]["median"]
    small = lambda x: "%.2f" % x if x >= .01 else "%.5f" % x
    return {"02": [["rule", "signal or mechanism", "strength multiplies", "preset strength", "strength in the source", "delivered decay, clean", "delivered decay, 20% noise"]]
            + [[SPOKEN.get(r, r), *signal[r], "%g" % preset[r], source[r], small(median("clean", r)), small(median("noisy", r))] for r in ("fixed",) + TUNED]}


def experiments():
    """Table 3: settings as text; the numbers of runs are counted in the tables of runs. Part c lists the versions behind the codes V1 to V5"""
    count = lambda name, test: sum(map(test, table(name)))
    networks = [r for r in table("human_labels/runs/networks.csv") if r["network"] == "last"]
    first, images = "predecessor/q1_suite/q1_raw.csv", lambda r: r["name"].startswith("fashion")
    runs = {"Main experiment": (sum(lines("main_experiment/runs/evaluation_networks_%s.csv" % c) for c in ("clean", "symmetric_10", "symmetric_20", "symmetric_40", "class_dependent_20")), lines("main_experiment/runs/search_candidates_*.csv")),
            "Robustness settings": (lines("main_experiment/runs/evaluation_networks_*_learning_rate_0.001.csv") + lines("main_experiment/runs/evaluation_networks_*_hidden_256_128.csv"),),
            "CIFAR-10N": tuple(sum(r["part"] == p for r in networks) for p in ("evaluation", "search")), "Repeats in one environment": (lines("repeats/repeated_runs.csv"),), "Equal-budget factorial": (lines("factorial/main_raw.csv"),),
            "Validation search": tuple(count("tuning/all_trials.csv", lambda r: r["phase"] == p) for p in ("evaluation", "development")), "18-task comparison, first run": (count(first, lambda r: not images(r)),),
            "18-task comparison, second run": (lines("locked/confirmatory_raw.csv"),), "Fashion-MNIST, first run": (count(first, images),), "Fashion-MNIST, second run": (lines("cnn/architecture_raw.csv"),),
            "First six-task study": (lines("predecessor/raw_runs.csv"),), "Streams": (lines("predecessor/streaming/streaming_raw.csv"),), "Rate by strength grid": (lines("rate_strength_grid/main_raw.csv"),)}
    upper, lower = table("paper_tables/experiments_data_and_training.csv"), table("paper_tables/experiments_runs_and_software.csv")
    versions, used = [], {}
    for r in lower:                                                           # codes in the order of the table
        used[r["experiment"]] = (r["python"], r["pytorch"], r["numpy"])
        if r["numpy"] != "not recorded" and used[r["experiment"]] not in versions:
            versions.append(used[r["experiment"]])
    used["Fashion-MNIST, second run"] = used["18-task comparison, second run"]      # its version of NumPy was not recorded
    code, total = (lambda e: "V%d" % (versions.index(used[e]) + 1)), (lambda e: "+".join("{:,}".format(n) for n in runs[e]))
    second = [["experiment", "seeds", "runs", "software"]]
    for r in lower:
        e = r["experiment"]
        if not e.endswith(", second run"):
            both = [e, e.replace(", first run", ", second run")] if e.endswith(", first run") else [e]
            second.append([e.replace(", first run", ", both runs"), r["seeds"], "; ".join(map(total, both)), "; ".join(map(code, both))])
    third_part = [["software", "python", "pytorch", "numpy"]] + [["V%d" % i, *v] for i, v in enumerate(versions, 1)]
    third_part[-1][-1] += " (not recorded for Fashion-MNIST)"
    return {"03a": [list(upper[0])] + [list(r.values()) for r in upper], "03b": second, "03c": third_part}


def interaction():
    """Table 4"""
    r = result("main_experiment")
    t, word, split, frozen = r["main"]["tests"], r["main"]["verdicts"], r["secondary"]["S19 split with constants 1 and 3"], r["frozen_constants"]
    line = lambda label, x, p="", text="": [label, num(x["mean"]), interval(x["interval"]), "%d/%d" % (x["positive"], x["n"]), p, text]
    share = r["secondary"]["S18 constants with the decay of each rule"]["share of the published interaction"]
    first = [["interaction, noise minus clean", "mean", "95% interval", "positive", "raw p", "result"], line("Preset settings", t["published"], pval(t["published"]["p"]), word["start"])]
    first += [line(a, t[k], pval(t[k]["p"])) for a, k in (("Joint search", "joint"), ("Target level 1", "level1"), ("Target level 3", "level3"), ("Preset settings with GCE", "gce"))]
    first += [line(a, t[k]) for a, k in (("Amount-matched constants", "matched"), ("Frozen constants, one per rule", "frozen"))]
    first += [line(a, split[k]) for a, k in (("A and B against both constants", "A and B against the two constants"), ("Both constants against the rules", "the two constants against the baselines"),
                                             ("A and B against constant 1", "A and B against constant 1"), ("Constant 1 against the rules", "constant 1 against the baselines"),
                                             ("A and B against constant 3", "A and B against constant 3"), ("Constant 3 against the rules", "constant 3 against the baselines"))]
    first += [["Share kept by matched constants", num(share["ratio"]), interval(share["interval"]), "", "", ""], line("Matched minus frozen constants", frozen["own decay minus frozen constants"]),
              line("Preset minus frozen constants", frozen["published minus frozen constants"])]
    second = [["tested difference", "mean", "95% interval", "positive", "Holm p", "result"], line("Preset minus joint search", t["P1"], pval(t["P1"]["holm_p"]), word["P1"]),
              line("Preset minus target level 1", t["P2_level1"], pval(t["P2"]["holm_p"]), word["P2"]), line("Preset minus target level 3", t["P2_level3"]),
              ["Less than half left at both levels", "", "", "", pval(t["P3"]["holm_p"]), word["P3"]], line("Cross-entropy minus GCE", t["LOSS"], pval(t["LOSS"]["holm_p"]), word["LOSS"]),
              line("Target level 1 minus level 3", t["LEVELS"], pval(t["LEVELS"]["holm_p"]), word["LEVELS"]),
              line("Preset minus amount-matched constants (margin 0.5)", t["EQUIV"], pval(t["EQUIV"]["holm_p"]), word["EQUIV"])]
    return {"04a": first, "04b": second}


def sides():
    """Table 5"""
    f, out = result("main_experiment")["secondary"]["S2 which side moves"], [["accuracy points"] + ["%s, %s" % (c, x) for c in ("clean", "20% noise") for x in ("mean", "95% interval", "Holm p")]]
    for label, name in (("A and B minus the published rules, preset", "A and B minus baselines, published"), ("A and B minus the published rules, joint search", "A and B minus baselines, joint"),
                        ("A and B minus the published rules, target", "A and B minus baselines, target"), ("A and B, after joint search", "A and B: joint minus published"), ("A and B, after target tuning", "A and B: target minus published"),
                        ("Published rules, after joint search", "baselines: joint minus published"), ("Published rules, after target tuning", "baselines: target minus published")):
        x = [f["%s, %s" % (name, c)] for c in ("clean", "noisy")]
        out.append([label] + [v for y in x for v in (num(y["mean"]), interval(y["interval"]), pval(y["holm_p"]))])
    return {"05": out}


def programs():
    """Table 6"""
    s = result("main_experiment")["secondary"]
    a, b, c = s["S11a simple ramp"], s["S11b other programs"], s["S4 A and B against constants"]
    first = [["program", "labels"] + ["%s, %s" % (r, x) for r in "AB" for x in ("mean", "90% t interval", "within 0.5")]]
    for l in ("clean", "noisy"):
        x = [a["%s minus simple ramp, %s" % (r, l)] for r in "AB"]
        first.append(["Simple ramp", l] + [v for y in x for v in (num(y["mean"]), interval(y["t_interval_90"]), "within" if y["equivalent"] else "no")])
    second = [["program", "labels"] + ["%s, %s" % (r, x) for r in "AB" for x in ("mean", "95% interval", "Holm p")]]
    for family, label, name in ((b, "Path of another seed", "path of another seed"), (b, "That path reversed", "that path reversed"), (b, "Constant, same total decay", "constant with the same total decay"),
                                (b, "Fixed ramp, from other data sets", "fixed ramp from other data sets"), (c, "Constant 1", "constant 1"), (c, "Constant 3", "constant 3")):
        for l in ("clean", "noisy"):
            x = [family["%s minus %s, %s" % (r, name, l)] for r in "AB"]
            second.append([label, l] + [v for y in x for v in (num(y["mean"]), interval(y["interval"]), pval(y["holm_p"]))])
    return {"06a": first, "06b": second}


def conditions():
    """Table 7"""
    r = result("main_experiment")
    main, more, other = r["main"]["tests"], r["repetitions"], r["repetitions"]["S8 other learning rate and wider network"]
    blocks = [("Symmetric 20% (main)", main, r["main"]["verdicts"], "noisy", None), ("Class-dependent 20%", more["S10a class-dependent noise, 20%"]["tests"], more["S10a class-dependent noise, 20%"]["verdicts"], "class-dependent", None),
              ("Symmetric 10%", more["S10b symmetric noise, 10%"]["tests"], more["S10b symmetric noise, 10%"]["verdicts"], "10% symmetric", None),
              ("Symmetric 40%", more["S10c symmetric noise, 40%"]["tests"], more["S10c symmetric noise, 40%"]["verdicts"], "40% symmetric", None), ("Learning rate 0.001", other["lr001"], None, "noisy", "lr001"),
              ("Network [256, 128]", other["wide"], None, "noisy", "wide")]
    first = [["condition"] + ["%s, %s" % (p, x) for p in ("preset", "joint search", "target level 1", "target level 3") for x in ("mean", "95% interval")]]
    second = [["condition", "after joint search", "Holm p", "toward the target", "Holm p", "level 1, clean, %", "level 1, noisy, %", "level 3, clean, %", "level 3, noisy, %", "largest deviation, %"]]
    for label, t, word, noise, setting in blocks:
        first.append([label] + [v for k in ("published", "joint", "level1", "level3") for v in ((num(t[k]["mean"]), interval(t[k]["interval"])) if k in t else ("not run", ""))])
        close = r["closeness_other_settings"][setting] if setting else r["closeness"]
        cells = [close["%s, level %d" % (c, n)] for n in (1, 3) for c in ("clean", noise)]
        tests = [word["P1"], pval(t["P1"]["holm_p"]), word["P2"], pval(t["P2"]["holm_p"])] if word else ["not run", "", t["verdict"], pval(t["holm_p"])]
        second.append([label] + tests + [num(100 * x["all_six_rules_hit"], 1) for x in cells] + [num(100 * max(x["rules"][k]["largest_deviation"] for x in cells for k in TUNED), 0)])
    return {"07a": first, "07b": second}


def references():
    """Table 8"""
    s = result("main_experiment")["secondary"]
    a, b, c = s["S12 robust references"], s["S14 constants"], s["S17 reference without validation"]
    ece = lambda x, l: [num(x["calibration"][l][k], 3) for k in ("this", "other")]
    first = [["method", "labels", "mean", "95% interval", "Holm p", "calibration error, method", "calibration error, searched constant"]]
    for label, name in (("GCE, searched", "searched GCE"), ("GCE, constant 1", "GCE with constant 1, no search"), ("GCE, constant 3", "GCE with constant 3, no search"), ("Early stopping, no decay", "early stopping")):
        for l in ("clean", "noisy"):
            x = a["%s minus jointly searched constant, %s" % (name, l)]
            first.append([label, l, num(x["mean"]), interval(x["interval"]), pval(x["holm_p"])] + ece(x, l))
    second = [["method"] + ["%s, %s" % (l, x) for l in ("clean", "20% noise") for x in ("mean", "95% interval", "Holm p")]]
    for label, name in (("Constant 1", "constant 1 minus jointly searched constant"), ("Constant 3", "constant 3 minus jointly searched constant"), ("Twin constant", "Twin constant minus jointly searched constant"),
                        ("Twin constant minus constant 1", "Twin constant minus constant 1")):
        x = [b["%s, %s" % (name, l)] for l in ("clean", "noisy")]
        second.append([label] + [v for y in x for v in (num(y["mean"]), interval(y["interval"]), pval(y["holm_p"]))])
    third_part = [["method and condition", "labels", "mean", "90% t interval", "raw p", "met", "calibration error, R", "calibration error, method"]]
    for label, clean, noisy in (("Its own last weights, above 0, noisy", None, "averaging helps: averaged minus last weights, noisy"),
                                ("Same with cross-entropy, above 0, noisy", None, "the loss helps: GCE minus cross-entropy, constant 1, both averaged, noisy"),
                                ("Averaged searched constant, above -0.5, both", "not worse than the searched and averaged constant, clean", "not worse than the searched and averaged constant, noisy")):
        for l, name in (("clean", clean), ("noisy", noisy)):
            x = c[name] if name else None
            test = [num(x["mean"]), interval(x["t_interval_90"]), pval(x["one_sided_t_p"]), "yes" if x["met"] else "no"] if x else ["no condition", "", "", ""]
            third_part.append([label, l] + test + ece(c[noisy], l))
    last = [["method", "labels", "mean", "95% interval", "raw p", "calibration error, R", "calibration error, method"]]
    for label, name in (("Searched constant", "searched constant"), ("Rule A, preset", "A"), ("Rule B, preset", "B")):
        for l in ("clean", "noisy"):
            x = c["reference minus %s (last weights), %s" % (name, l)]
            last.append([label, l, num(x["mean"]), interval(x["interval"]), pval(x["p"])] + ece(x, l))
    return {"08a": first, "08b": second, "08c": third_part, "08d": last}


def calibration():
    """Table 9, from the runs of the repeated factorial"""
    groups = {}
    for r in table("repeats/calibration_runs.csv"):
        if r["source"] == "factorial" and r["control"] == "online":
            groups.setdefault((r["arm"], float(r["noise"])), []).append(r)
    out = [["method"] + ["20% noise, " + x for x in ("accuracy", "confidence minus accuracy", "logit scale", "ECE", "ECE after T", "correct rows fitted", "wrong label learned", "true label predicted")]
           + ["clean, " + x for x in ("confidence minus accuracy", "ECE", "ECE after T")]]
    for arm, label in (("none", "No decay"), ("fixed1", "Constant 1"), ("ctrlA", "Rule A"), ("ctrlB", "Rule B"), ("adadecay", "AdaDecay"), ("awd", "AWD"), ("swd", "SWD"), ("cwd", "CWD")):
        noisy, clean = groups[arm, .2], groups[arm, 0.0]
        if len(noisy) != 90 or len(clean) != 90:
            raise SystemExit("another number of runs for " + arm)
        get = lambda rows, k: mean(float(r[k]) for r in rows)
        out.append([label, num(100 * get(noisy, "accuracy"), 1), num(100 * get(noisy, "over"), 1), num(get(noisy, "scale")), num(get(noisy, "ece"), 3), num(get(noisy, "ece_cross"), 3), num(100 * get(noisy, "train_correct_rows"), 1),
                    num(100 * get(noisy, "train_memorised"), 1), num(100 * get(noisy, "train_true_label"), 1), num(100 * get(clean, "over"), 1), num(get(clean, "ece"), 3), num(get(clean, "ece_cross"), 3)])
    return {"09": out}


def human_labels():
    """Table 10; scripts/recompute_human_labels.py computes the same values from the runs"""
    r = result("human_labels")
    names, labels = ("clean", "random1", "worst"), ("clean labels", "first human label", "worst human label")
    head = ["method"] + ["%s, %s" % (l, x) for l in labels for x in ("preset", "target")]
    out = {}
    for part, measure, digits in (("10a", "accuracy", 2), ("10b", "ece", 3)):
        value = lambda c, key: num(r[c]["table"][key][measure]["mean"], digits)
        out[part] = [head] + [[SPOKEN.get(k, k)] + [value(c, "%s|%s" % (arm, k)) for c in names for arm in ("published", "target")] for k in ("fixed",) + TUNED]
        if measure == "accuracy":
            ratios = {c: [x["ratio"] for k in TUNED for x in r[c]["tuning"][k]] for c in names}
            out[part] += [["Range, constant and six rules"] + [num(r[c][k]) for c in names for k in ("range_published", "range_target")], ["Runs on target"] + [v for c in names for v in ("", "%d of %d" % (r[c]["hits"], r[c]["tunings"]))],
                          ["Largest deviation"] + [v for c in names for v in ("", num(100 * max(abs(x - 1) for x in ratios[c]), 0) + "%")]]
        out[part] += [[label] + [v for c in names for v in (value(c, key), "")] for label, key in (("No decay", "none|none"), ("Early stopping, no decay", "early|none"), ("GCE, searched constant", "gce|fixed"))]
    return out


def earlier():
    """Table 11"""
    rows, out = table("paper_tables/earlier_findings.csv"), [["experiment and question", "tests", "met", "mean difference (points)", "adjusted p"]]
    pick = lambda family: [r for r in rows if r["family"] == family]
    signed = lambda x: ("+" if x > 0 else "") + num(x)
    for label, family in (("18-task comparison, second run: rules A, B, and B+ against AdaDecay, AWD, SWD, and CWD", "18-task comparison"), ("Equal-budget factorial: interaction of A and B with these four rules", "factorial interaction"),
                          ("Equal-budget factorial: a rule with feedback against its own path of another seed", "factorial feedback"), ("Equal-budget factorial: matched constant or reversed path against that path", "factorial timing"),
                          ("Validation search: interaction of A and B with these four rules, CPR, and the searched constant", "search interaction")):
        x = pick(family)
        d, p = [float(r["mean_difference_points"]) for r in x], [float(r["p_holm"]) for r in x]
        out.append([label, str(len(x)), str(sum(r["met"] == "True" for r in x)), "%s to %s" % (signed(min(d)), signed(max(d))), pval(min(p)) if min(p) == max(p) else "%s to %s" % (pval(min(p)), pval(max(p)))])
    x = next(r for r in pick("direct comparison") if r["contrast"] == "mean of eight")
    low, high = map(float, x["met"].split()[1:])
    out.append(["Factorial (full size) minus validation search, constructed afterwards", "1", "none set", "%s %s" % (signed(float(x["mean_difference_points"])), interval((low, high))), "%.4f (not adjusted)" % float(x["p_raw"])])
    images = {}
    for r in table("cnn/architecture_raw.csv"):
        images.setdefault((r["dataset"], r["arm"]), []).append(100 * float(r["test_acc"]))
    images = {k: mean(v) for k, v in images.items()}
    second = [["experiment", "condition", "rule A", "rule B", "other methods, lowest", "other methods, highest"]]
    for name, label in (("fashion_n20", "20% label noise"), ("fashion_full", "clean labels")):
        others = [v for (d, a), v in images.items() if d == name and a not in ("ctrlA", "ctrlB")]
        second.append(["Fashion-MNIST, second run", label, num(images[name, "ctrlA"], 1), num(images[name, "ctrlB"], 1), num(min(others), 1), num(max(others), 1)])
    streams = {}
    for r in table("predecessor/streaming/streaming_raw.csv"):
        streams.setdefault((r["stream"], r["method"], float(r["lam0"])), []).append(100 * float(r["prequential_acc"]))
    streams = {k: mean(v) for k, v in streams.items()}
    last = [["stream", "rule A minus no decay (points)", "rule A minus the best constant (points)"]]

    def stream(label, own, constants):
        last.append([label, num(own - constants[0.0]), num(own - max(constants.values()))])
    stream("Electricity", streams["electricity", "ctrl", 0.0], {k[2]: v for k, v in streams.items() if k[:2] == ("electricity", "fixed")})
    corrected = {r["contrast"]: float(r["mean_difference_points"]) for r in pick("stream accuracy, corrected scaling, not verified")}
    stream("Electricity, corrected scaling (not verified)", corrected["electricity, ctrl"], {float(k.split("=")[1]): v for k, v in corrected.items() if "fixed" in k})
    for name, label in (("rotating_hyperplane", "Rotating hyperplane"), ("sea", "SEA")):
        stream(label, streams[name, "ctrl", 0.0], {k[2]: v for k, v in streams.items() if k[:2] == (name, "fixed")})
    return {"11a": out, "11b": second, "11c": last}


def appendix():
    """Tables A1, B1, C1, and E1, from the values behind them"""
    sets = [["OpenML", "name", "rows", "features", "classes", "related rows", "national census"]]
    sets += [[r["openml_id"], r["name"], r["rows"], r["features"], r["classes"], "yes" if r["related_rows"] == "True" else "", "yes" if r["census"] == "True" else ""] for r in table("paper_tables/data_sets_of_the_main_experiment.csv")]
    lists = [["experiment", "rule", "settings", "strongest setting delivers, rate 0.001 / 0.003 / 0.009", "chosen setting delivers, clean / 20% noise", "largest / zero chosen"]]
    names = {"fixed1": "Constant", "ctrlA": "Rule A", "ctrlB": "Rule B", "adadecay": "AdaDecay", "awd": "AWD", "swd": "SWD", "cwd": "CWD", "cpr_native": "CPR, weights", "cpr_all": "CPR, all"}
    for r in table("paper_tables/candidate_lists.csv"):
        lists.append([r["experiment"], names.get(r["rule"], SPOKEN.get(r["rule"], r["rule"])), r["settings"], " / ".join("%.1f" % float(r["strongest_" + x]) for x in ("0.001", "0.003", "0.009")), "%.2f / %.2f" % (float(r["chosen_clean"]), float(r["chosen_noise20"])), "%s / %s" % (r["largest_chosen"], r["zero_chosen"])])
    columns = (("published", "preset"), ("joint", "joint search"), ("target1", "target level 1"), ("target3", "target level 3"), ("constant", "matched constants"), ("frozen", "frozen constants"), ("gce", "GCE"), ("difference", "preset minus matched"))
    by_set = [r for r in table("paper_tables/interaction_by_data_set.csv") if r["openml_id"]]
    value = [["data set"] + [b for _, b in columns]] + [[r["data_set"]] + [num(float(r[a + "_first"])) for a, _ in columns] for r in by_set]
    value.append(["Mean"] + [num(mean(float(r[a + "_first"]) for r in by_set)) for a, _ in columns])
    sizes = table("paper_tables/sizes_of_the_earlier_data_sets.csv")
    return {"A1": sets, "B1": lists, "C1": value, "E1": [list(sizes[0])] + [list(r.values()) for r in sizes]}


def factorial():
    """Table D1, from the 2,520 runs"""
    groups = {}
    for r in table("factorial/main_raw.csv"):
        groups.setdefault((r["arm"], r["control"], r["size"], float(r["noise"])), []).append((float(r["test_acc"]), float(r["test_ece"])))
    cells = [(s, n) for s in ("full", "half") for n in (0.0, .2)]
    out = [["arm"] + ["%s, %s, %s" % (s, "20% noise" if n else "clean", x) for s, n in cells for x in ("accuracy", "ECE")]]
    for label, arm, control in (("No decay", "none", "online"), ("Constant 1", "fixed1", "online"), ("Rule A", "ctrlA", "online"), ("Rule B", "ctrlB", "online"), ("AdaDecay", "adadecay", "online"), ("AWD", "awd", "online"), ("SWD", "swd", "online"),
                                ("CWD", "cwd", "online"), ("Rule A, path of another seed", "ctrlA", "replay"), ("Rule A, that path reversed", "ctrlA", "reverse"), ("Rule A, matched constant", "ctrlA", "constant"),
                                ("Rule B, path of another seed", "ctrlB", "replay"), ("Rule B, that path reversed", "ctrlB", "reverse"), ("Rule B, matched constant", "ctrlB", "constant")):
        rows = [groups[arm, control, s, n] for s, n in cells]
        if {len(x) for x in rows} != {45}:
            raise SystemExit("another number of runs for " + label)
        out.append([label] + [v for x in rows for v in (num(100 * mean(a for a, _ in x)), num(mean(e for _, e in x), 3))])
    return {"D1": out}


def search():
    """Table D2, from the 540 evaluation runs"""
    groups = {}
    for r in table("tuning/all_trials.csv"):
        if r["phase"] == "evaluation":
            groups.setdefault((r["arm"], float(r["noise"])), []).append((float(r["accuracy"]), float(r["ece"])))
    out = [["arm", "clean, accuracy", "clean, ECE", "20% noise, accuracy", "20% noise, ECE"]]
    for label, arm in (("No decay", "none"), ("Constant", "fixed1"), ("Rule A", "ctrlA"), ("Rule B", "ctrlB"), ("AdaDecay", "adadecay"), ("AWD", "awd"), ("SWD", "swd"), ("CWD", "cwd"), ("CPR, weights only", "cpr_native"), ("CPR, all parameters", "cpr_all")):
        rows = [groups[arm, n] for n in (0.0, .2)]
        if {len(x) for x in rows} != {27}:
            raise SystemExit("another number of runs for " + label)
        out.append([label] + [v for x in rows for v in (num(100 * mean(a for a, _ in x)), num(mean(e for _, e in x), 3))])
    return {"D2": out}


def single_tasks():
    """Table D3"""
    value, order = {}, []
    for r in table("paper_tables/calibration_single_tasks.csv"):
        key = (r["task"], r["arm"])
        order += [key] if key not in order else []
        value[key + (r["measure"],)] = float(r["first_program"]) if r["first_program"] else None
    measures = (("accuracy", 100, 1), ("over", 100, 1), ("scale", 1, 2), ("ece", 1, 3), ("ece_cross", 1, 3), ("train_correct_rows", 100, 1), ("train_memorised", 100, 1), ("train_true_label", 100, 1), ("train_gap", 100, 1), ("train_expected_gap", 100, 1))
    out = [["task", "method", "accuracy", "confidence minus accuracy", "logit scale", "ECE", "ECE after T", "correct rows fitted", "wrong label learned", "true label predicted", "gap", "expected gap"]]
    for key in order:
        x = [value.get(key + (m,)) for m, _, _ in measures]
        clean = "clean" in key[0]                                            # without wrong labels these three cells are empty
        out.append(list(key) + ["" if v is None or clean and m in ("train_memorised", "train_true_label", "train_expected_gap") else num(f * v, d) for v, (m, f, d) in zip(x, measures)])
    return {"D3": out}


def eighteen_tasks():
    """Table E2"""
    names = {"adult": "Adult", "bank": "Bank", "digits": "Digits", "phoneme": "Phoneme", "spambase": "Spambase", "qsar": "QSAR", "waveform": "Waveform", "mfeat": "MFeat", "satimage": "Satimage"}
    columns, rows = ("best", "median", "valtuned", "A", "B", "AdaDecay"), [r for r in table("paper_tables/eighteen_tasks.csv") if r["task"].endswith(("_full", "_n20"))]
    by_task = {r["task"]: r for r in rows}
    out = [["task", "best grid value on the test set: strength", "accuracy", "median grid value: strength", "accuracy", "validation tuning", "rule A", "rule B", "AdaDecay"]]
    percent = lambda x: num(100 * float(x))
    line = lambda label, r: [label, r["best_lambda"], percent(r["best"]), r["median_lambda"]] + [percent(r[c]) for c in columns[1:]]
    out += [line(n, by_task[k + "_full"]) for k, n in names.items()]
    arms = {k: v["adult__safe"]["test_acc"] for k, v in result("repeats")["small_task"]["arms"].items() if k.startswith("breadth / ")}
    grid = sorted((v, float(k.rsplit(" ", 1)[1])) for k, v in arms.items() if k.startswith("breadth / fixed / "))
    other = {n: arms["breadth / %s / lr 0.003 / start 0.0" % k] for n, k in (("valtuned", "valtuned"), ("A", "ctrlA"), ("B", "ctrlB"), ("AdaDecay", "adadecay_regime"))}
    corrected = dict(other, best=grid[-1][0], best_lambda="%g" % grid[-1][1], median=grid[3][0], median_lambda="%g" % grid[3][1])
    for k, n in names.items():
        out.append(line(n + "-S", by_task[k + "_n20"]))
        if k == "adult":
            out.append(line("Adult-S, corrected scaling", corrected))
    for label, chosen in (("Mean, nine full tasks", [r for r in rows if r["task"].endswith("_full")]), ("Mean, nine -S tasks", [r for r in rows if r["task"].endswith("_n20")]), ("Mean, all 18 tasks", rows)):
        m = [percent(mean(float(r[c]) for r in chosen)) for c in columns]
        out.append([label, "", m[0], "", *m[1:]])
    return {"E2": out}


# ------------------------------------------------------------------------------------------------ S and R tables: a number and the place where it stands
def walk(name, path):
    x = result(name)
    for k in path:
        x = next(v for v in x if v["name"] == k[5:]) if isinstance(x, list) and isinstance(k, str) and k.startswith("name=") else x[k]
    return x["float"] if isinstance(x, dict) and "float" in x else x


@lru_cache(None)
def runs_of(name):
    """means of the runs of an earlier experiment: {key: value}"""
    out, groups = {}, {}
    if name == "streams":
        for r in table("predecessor/streaming/streaming_raw.csv"):
            groups.setdefault((r["stream"], r["method"], float(r["lam0"])), []).append(float(r["prequential_acc"]))
        return {k: mean(v) for k, v in groups.items()}
    if name in ("tasks", "images"):
        for r in table("locked/confirmatory_raw.csv" if name == "tasks" else "cnn/architecture_raw.csv"):
            groups.setdefault((r["dataset"], r["arm"]), []).append((float(r["test_acc"]), float(r["test_ece"])))
        for k, x in groups.items():
            a, e = zip(*x)
            out[k + ("accuracy",)], out[k + ("sd",)], out[k + ("ece",)] = mean(a), statistics.stdev(a), mean(e)
        if name == "tasks":
            sets, arms = sorted({d for d, _ in groups}), {a for _, a in groups}
            for part, chosen in (("full", [d for d in sets if d.endswith("_full")]), ("small", [d for d in sets if d.endswith("_n20")]), ("all", sets)):
                out.update({(part, a, m): mean(out[d, a, m] for d in chosen) for a in arms for m in ("accuracy", "ece")})
        return out
    if name == "tests":
        for r in table("locked/primary_comparisons.csv"):
            for k, field in (("mean", "mean_paired_difference"), ("median", "median_paired_difference"), ("low", "cluster_bootstrap_median_ci_low"), ("high", "cluster_bootstrap_median_ci_high"), ("p", "task_level_wilcoxon_p_raw"),
                             ("holm", "task_level_wilcoxon_p_holm")):
                out[r["controller"], r["comparator"], k] = float(r[field])
        six = result("first_study")
        pooled = {"default_vs_oracle": six["pooled"]["acc_default_vs_oracle"], "default_vs_median": six["pooled"]["acc_default_vs_median"]}
        for task, tests in [(t, x["tests"]) for t, x in six["tasks"].items()] + [("pooled", pooled)]:
            for which, field in (("best", "default_vs_oracle"), ("median", "default_vs_median"), ("start", "ctrl_samelam0_vs_fixed_paired")):
                if field in tests:
                    out.update({(task, which, k): tests[field][f] for k, f in (("p", "p"), ("r", "rrb"), ("d", "dz"), ("n", "n"))})
        return out
    if name == "first_study":
        return first_study(table("predecessor/raw_runs.csv"))
    rows = []                                                                 # the same study on Adult-S with the corrected scaling, from the comparison of the repeats
    for key, versions in result("repeats")["small_task"]["arms"].items():
        source, method, lr, start = key.split(" / ")
        if source == "table":
            rows.append(dict(versions["adult__safe"], task="adult_n20", method=method, lr=lr[3:], lam0="" if start == "start None" else start[6:]))
    return {(item,): x for (_, item), x in first_study(rows).items()}


def first_study(rows):
    """the first six-task study: {(task, item): value}"""
    groups, out, grid = {}, {}, (0.0, .01, .1, 1.0, 3.0, 10.0, 30.0)
    for r in rows:
        groups.setdefault((r["task"], r["method"], float(r["lr"]), None if r["lam0"] in (None, "") else float(r["lam0"])), []).append(r)
    get = lambda key, field: mean(float(r[field]) for r in groups[key])
    for task in sorted({k[0] for k in groups}):
        for lr in (.003, .001, .01) if task.endswith("n20") else (.003,):
            accuracy = {x: get((task, "fixed", lr, x), "test_acc") for x in grid}
            order = sorted(grid, key=accuracy.get)
            for who, key in (("best", (task, "fixed", lr, order[-1])), ("median", (task, "fixed", lr, order[3])), ("A", (task, "ctrl", lr, 0.0))):
                name = "%g, %s, " % (lr, who)
                out[task, name + "accuracy"], out[task, name + "gap"], out[task, name + "ece"] = get(key, "test_acc"), get(key, "train_acc") - get(key, "test_acc"), get(key, "test_ece")
                if who != "A":
                    out[task, name + "coefficient"] = key[3]
                elif "lam_final" in groups[key][0]:
                    out[task, name + "coefficient"] = get(key, "lam_final")
                if len(groups[key]) > 1:
                    out[task, name + "sd"] = statistics.stdev(float(r["test_acc"]) for r in groups[key])
            if lr == .003:
                for name, method in (("constants", "fixed"), ("starts", "ctrl")):
                    seven = [get((task, method, lr, x), "test_acc") for x in grid]
                    out[task, "best minus median, " + name] = max(seven) - statistics.median(seven)
                    for which, part in (("quartiles, ", seven), ("quartiles to 10, ", seven[:-1])):
                        low, _, high = statistics.quantiles(part, n=4, method="inclusive")
                        out[task, which + name] = high - low
        for method in ("adadecay_default", "adadecay_regime", "adamp_proj", "cosine_wd", "step_early_wd"):
            out[task, method] = get((task, method, .003, None), "test_acc")
    return out


@lru_cache(None)
def by_set(name):
    if name == "data_set_values":
        out = {}
        for r in table("main_experiment/data_set_values.csv"):
            if r["setting"] == "main":
                out.setdefault((r["condition"], r["arm"], r["rule"]), []).append(r)
        return out
    keys = ("data_set", "size", "label_noise", "arm", "program") if name == "factorial_by_data_set" else ("data_set", "label_noise", "arm")
    path = "paper_tables/equal_budget_factorial_by_data_set.csv" if name == "factorial_by_data_set" else "paper_tables/validation_search_by_data_set.csv"
    return {tuple(r[k] for k in keys): {"accuracy": float(r["accuracy_mean"]), "ece": float(r["ece_mean"])} for r in table(path)}


def holm_two(a, b):
    """the p-value of one of two tests after the Holm adjustment"""
    return min(1.0, 2 * a) if a <= b else max(min(1.0, 2 * b), a)


def find(key):
    """the value that a key of supplement_numbers.csv names"""
    head, rest = key[0], key[1:]
    if head in ("main_experiment", "repeats", "human_labels", "second_reading"):
        return walk(head, rest)
    if head == "times":
        return rest[0] * find(rest[1])
    if head == "holm two":
        return holm_two(find(rest[0]), find(rest[1]))
    if head == "quotient":
        return find(rest[0]) / find(rest[1])
    if head == "larger":
        return max(find(k) for k in rest)
    if head == "shown":
        return find(rest) < .05
    if head == "in list":
        return rest[0] in find(rest[1:])
    if head == "held":                                                        # a count that a file leaves out if it is zero
        return walk(rest[0][0], rest[0][1:]).get(rest[1], 0)
    if head == "screening":
        return int(next(r for r in table("paper_tables/screening_of_the_data_sets.csv") if int(r["step"]) == rest[0])["sets_left"])
    if head == "data_set_values":
        rows = by_set(head)[tuple(rest[:3])]
        if len(rows) != 28:
            raise SystemExit("%d data sets for %s" % (len(rows), key))
        return mean(float(r[rest[3]]) for r in rows)
    if head in ("factorial_by_data_set", "search_by_data_set"):
        return by_set(head)[tuple(rest[:-1])][rest[-1]]
    return runs_of(head)[tuple(rest)]


FORMATS = {
    "by seed": lambda a, b, c: "%.2f, %.2f, %.2f" % (a, b, c), "strengths": lambda a, b, c: ", ".join("%.3g" % x for x in (a, b, c)), "strength": lambda x: "%.3g" % x, "points": num, "points interval": lambda a, b: interval((a, b)),
    "error": lambda x: num(x, 3), "error interval": lambda a, b: interval((a, b), 3), "error4": lambda x: num(x, 4), "error4 interval": lambda a, b: interval((a, b), 4), "p": pval, "positive": lambda a, n: "%d/%d" % (a, n),
    "count": lambda x: format(x, ","), "percent": lambda x: num(100 * x, 1), "percent0": lambda x: num(100 * x, 0), "one": lambda x: num(x, 1), "two": num, "three": lambda x: num(x, 3), "four": lambda x: num(x, 4), "constant": constant,
    "word": lambda x: {True: "shown", False: "not shown"}[x] if isinstance(x, bool) else x, "met": lambda x: "met" if x else "not met", "p3": third, "share points": lambda x: num(100 * x), "negative": lambda x: "negative" if x else "",
    "accuracy": lambda x: num(100 * x), "accuracy sd": lambda m, s: "%s (%s)" % (num(100 * m), num(100 * s)), "share interval": lambda a, b: interval((100 * a, 100 * b)), "setting": lambda x: "%g" % x,
    "p4": lambda x: third(x, "0.0001") if x >= .001 else pval(x), "whole": lambda x: num(x, 0)}


def supplement():
    out = {}
    for r in table("paper_tables/supplement_numbers.csv"):
        text = FORMATS[r["format"]](*[find(k) for k in json.loads(r["keys"])])
        out.setdefault(r["table"], [["row", "column", "value"]]).append([r["row"], r["column"], text])
    return out


# ------------------------------------------------------------------------------------------------ all tables
def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--out", type=Path, default=ROOT / "reproduced/tables")
    a = a.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    tables = {}
    for make in (rules, experiments, interaction, sides, programs, conditions, references, calibration, human_labels, earlier, appendix, factorial, search, single_tasks, eighteen_tasks, supplement):
        tables.update(make())
    stored, different, missing = VALUES / "printed", [], []
    for name, rows in tables.items():
        path = a.out / ("table_%s.csv" % name)
        with open(path, "w", encoding="utf-8", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)
        reference = stored / path.name
        if not reference.is_file():
            missing.append(path.name)
        elif reference.read_bytes() != path.read_bytes():
            different.append(path.name)
    lost = sorted(p.name for p in stored.glob("table_*.csv") if p.name[6:-4] not in tables) if stored.is_dir() else []
    print("%d files with %d rows in %s" % (len(tables), sum(len(r) - 1 for r in tables.values()), a.out))
    print("different from results/paper_tables/printed: %s; not there: %s; not made: %s" % tuple(", ".join(x) or "none" for x in (different, missing, lost)))
    return 1 if different or missing or lost else 0


if __name__ == "__main__":
    sys.exit(main())
