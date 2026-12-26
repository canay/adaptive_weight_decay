#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F06-MC-010, Part A: independent second analysis, pass 2: the secondary analyses (protocol version 9.2, Sections 8 and 9, S21).

    python analyze3.py --run <run folder> --out <new output folder>
    python analyze3.py --selftest

It reads <run>/start.json and, of every one of the 756 cells <run>/cells/<data set>_s<split>_<suffix>/, the files done.json,
selection.json and runs.jsonl. It writes <out>/analysis3.json and <out>/analysis3.md and nothing else.

Exit codes: 0 done; 1 a self-test failed; 3 refused (a cell, a file or a field that is needed is missing or contradicts another
record, or the program of pass 1 is not the expected one; nothing is guessed and nothing is written).

Three files: analyze3.py (this file: command line, output, report, self-test), core3.py (records, values, tests) and families3.py
(the families). The exact statistics are imported from pass 1 (../code/analyze2.py), which is checked by its sha256.
"""
import sys

sys.dont_write_bytecode = True                                                 # before the other files of the program are imported

import argparse
import datetime
import json
import math
import os
import random
import time
import traceback
from fractions import Fraction
from itertools import product

import core3 as C
import families3 as F
from core3 import A2, Refuse

SCHEMA = "f06-mc010-analysis3/1"
CHANGE_ID, PROTOCOL_VERSION = "F06-MC-010", "9.2"
PART, OUTPUT = "secondary analyses", "analysis3"
SOURCE = "the locked protocol alone"
FILES = ("analyze3.py", "core3.py", "families3.py")
NOT_COMPUTED = [
    "Tier 2, \"Networks that predict one class\": the agreement between the predictions of the six rules. It needs the logits of arrays.npz, "
    "which this program does not read. The other parts of the block are in "
    "tier2.networks_that_predict_one_class.",
    "Tier 2, the peak-norm condition: how often it was followed by an update and how often it lowered the coefficient, as networks and as "
    "windows. They need the traces of arrays.npz. tier2.peak_norm_condition gives the networks and the windows in which the condition held, "
    "from the stored counter `releases`.",
    "S18 as a family of its own: its quantities (matched, EQUIV) are rows of the main tests of pass 1 and of the reference family here.",
    "The clauses of Section 7 as sentences for the repetitions (S7, S9, S10, one-class): their coded outcomes are in `verdicts`. The "
    "exact-match rule is given for the main setting only.",
    "The figure of S22 and the files of the frozen report (the per-data-set values of every row are in `per_data_set`).",
    "Of \"Also reported, without claims\" (Section 8): noisy accuracy and clean-validation diagnosis, the share of wrong labels in the inner "
    "parts, accuracy on the correctly labelled and on the corrupted training rows, the decay of each layer, the share before window 16 and "
    "the smallest decay factor, the numbers of repeated and replaced runs with their reasons, the realised transition matrix, and the counts "
    "of trained networks, attempts and assigned scores of the run report.",
    "The checks of a cell that the frozen analysis repeats (every decision from the stored runs, every score from the stored logits). This "
    "program checks the checksums of selection.json and runs.jsonl of every cell and its unit, start record, environment and test file.",
]


def build_result(D, info, say=None):
    """every number of this pass, as it is written to analysis3.json"""
    families, close, decay, counts, tier2 = F.build(D, A2.Bootstrap(), say)
    points = C.UNIT["ece"] == 100
    return {
        "schema": SCHEMA,
        "program": {"files": {name: A2.sha256_hex(A2.read_bytes(os.path.join(C.HERE, name))) for name in FILES},
                    "pass1": {"file": "../code/analyze2.py", "sha256": C.PASS1_SHA256}, "written_from": SOURCE, "part": PART,
                    "output": OUTPUT, "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                    "python": sys.version.split()[0], "numpy": A2.np.__version__, "t_distribution": C.T_SOURCE},
        "protocol": {"change_id": CHANGE_ID, "version": PROTOCOL_VERSION,
                     "sections": "8 and 9, with 4.6, 4.7, 4.12, 5, 6, 7, 10 and Appendix A.8; Section 17, \"Two analyses\""},
        "input": info,
        "design": {"data_sets": list(D.order), "splits": list(C.SPLITS), "seeds": list(C.SEEDS), "kinds_of_cell": list(C.SUFFIXES),
                   "unit": "accuracy and balanced accuracy in points (100 x share); the value of a data set is the mean over its nine runs",
                   "calibration_error": {"scale": int(C.UNIT["ece"]),
                                         "unit": "percentage points (100 x test.ece)" if points else "the stored share test.ece (0 to 1)"},
                   "alpha": C.frac(C.ALPHA), "limit_points": C.frac(C.LIMIT),
                   "bootstrap": {"seed": A2.BOOT_SEED, "resamples": A2.BOOT_N, "percentiles": [2.5, 97.5],
                                 "table": "that of pass 1: numpy.random.default_rng(seed).integers(0, n, size=(resamples, n)), one for each n"},
                   "per_data_set": "doubles, in the order of `data_sets` of the family (or of the row, if the row has its own list)"},
        "families": families, "closeness": close, "delivered_decay": decay, "counts": counts, "tier2": tier2, "not_computed": list(NOT_COMPUTED),
    }


# ---------------------------------------------------------------------------------------------- report
def fnum(x, digits=4):
    if x is None:
        return "-"
    return "%.*f" % (digits, x["float"] if isinstance(x, dict) else x)


def fp(x):
    if x is None:
        return "-"
    return "%.6g" % (x["float"] if isinstance(x, dict) else x)


def fint(x):
    return "-" if x is None or x.get("low") is None else "%.4f to %.4f" % (x["low"], x["high"])


def row_line(name, row):
    more = []
    if "largest_p" in row:                                                    # S9b: one data set left out at a time
        if "smallest_mean" in row:
            more.append("smallest mean %s (without %s), largest mean %s (without %s)"
                        % (fnum(row["smallest_mean"]), row["left_out_at_smallest_mean"], fnum(row["largest_mean"]), row["left_out_at_largest_mean"]))
        more.append("largest raw p %s (without %s)" % (fp(row["largest_p"]), row["left_out_at_largest_p"]))
    if row.get("means") is not None:
        more.append("means " + ", ".join(fnum(m) for m in row["means"]))
    if "code" in row:
        more.append("result: %s" % row["code"])
    if row.get("t_interval_90") is not None:
        more.append("90%% t interval %s" % fint(row["t_interval_90"]))
    for key, text in (("p_t", "one-sided t p"), ("p_t_above_minus_limit", "t p of \"mean > -0.5\""), ("p_t_below_plus_limit", "t p of \"mean < 0.5\"")):
        if row.get(key) is not None:
            more.append("%s %.6g" % (text, row[key]))
    if row.get("t_bound") is not None:
        more.append("bound %s" % row["t_bound"])
    for key in ("within", "holds"):
        if row.get(key) is not None:
            more.append("%s: %s" % (key, "yes" if row[key] else "no"))
    if row.get("p_lower") is not None:
        more.append("one-sided p of \"mean > -0.5\" %s, of \"mean < 0.5\" %s" % (fp(row["p_lower"]), fp(row["p_upper"])))
    if row.get("p_in_holm") is not None:
        more.append("p in Holm %s" % fp(row["p_in_holm"]))
    if row.get("interval_90_flip") is not None:
        more.append("90%% interval by inverting the sign-flip test %s" % fint(row["interval_90_flip"]))
    if "pairs_without_match" in row:
        more.append("%d of %d pairs without a match" % (row["pairs_without_match"], row["pairs"]))
    if row.get("shifted_sign_tests") is not None:
        more.append("shifted sign tests " + ", ".join("%s p %s" % (k, fp(v["p"])) for k, v in row["shifted_sign_tests"].items()))
    if row.get("p_holm_reversal") is not None:
        more.append("Holm p of the Reversal rule %s" % fp(row["p_holm_reversal"]))
    if row.get("without_affected_sets") is not None:
        x = row["without_affected_sets"]
        more.append("without the affected sets: %s (%s, %d sets)" % (fnum(x["mean"]), fint(x["bootstrap_95"]), x["n"]))
    if row.get("left_out"):
        more.append("left out: " + ", ".join(row["left_out"]))
    return "| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
        name, row.get("n", "-"), fnum(row.get("mean")), fint(row.get("bootstrap_95")), fp(row.get("p_raw")), fp(row.get("p_holm")),
        fp(row.get("sign_test_p")), "-" if row.get("positive") is None else row["positive"], "; ".join(more))


def estimate_text(x):
    return "-" if x is None else "%s (%s)" % (fnum(x["mean"]), fint(x["bootstrap_95"]))


def family_text(heading, fam, w):
    w("## " + heading)
    w("")
    w("Data sets: %d%s." % (len(fam["data_sets"]), "; left out: " + ", ".join(fam["excluded_data_sets"]) if fam["excluded_data_sets"] else ""))
    if isinstance(fam["holm_over"], dict):
        w("Holm over: %s." % "; ".join("%s: %d" % kv for kv in fam["holm_over"].items()))
    elif fam["holm_over"] is not None:
        w("Holm over: %d." % fam["holm_over"])
    if fam["verdicts"]:
        w("Verdicts: `%s`." % json.dumps(fam["verdicts"], ensure_ascii=False))
    for note in fam["notes"]:
        w("Note: %s." % note)
    w("")
    if fam["rows"]:
        w("| Row | n | Mean | 95% bootstrap interval | Raw p | Holm p | Sign test p | Positive | More |")
        w("|---|---:|---:|---|---|---|---|---:|---|")
        for name, row in fam["rows"].items():
            w(row_line(name, row))
        w("")
    with_calibration = [(name, row["calibration"]) for name, row in fam["rows"].items() if "calibration" in row]
    if with_calibration:
        w("| Calibration error of the row | After clean training: this | other | difference | 95% interval | After noisy training: this | other | difference | 95% interval |")
        w("|---|---:|---:|---:|---|---:|---:|---:|---|")
        for name, x in with_calibration:
            w("| %s | %s |" % (name, " | ".join("%s | %s | %s | %s" % (fnum(x[k]["this"]), fnum(x[k]["other"]), fnum(x[k]["difference"]), fint(x[k]["bootstrap_95"]))
                                               for k in ("clean", "noisy"))))
        w("")
    if "p2_of_the_three_conditions" in fam:
        w("P2 of the three conditions of S10, Holm over three: " + "; ".join("%s raw p %s, Holm p %s" % (s, fp(v["p_raw"]), fp(v["p_holm"]))
                                                                             for s, v in fam["p2_of_the_three_conditions"]["conditions"].items()) + ".")
        w("")
    if "counts" in fam:
        c = fam["counts"]
        w("Exact-match arm, two main conditions: %d assignments, %d actual replays, %d substitutes %s, %d replaced scores."
          % (c["assignments"], c["actual_replays"], c["substitutes"], json.dumps(c["substitute_reasons"], sort_keys=True), c["replaced_scores"]))
        w("")
    if "pairs" in fam:
        c = fam["pairs"]
        w("Program 4: %d pairs, %d real matches, %d substitutes, %d pairs with a replaced score, %d pairs without a match."
          % (c["pairs"], c["real_matches"], c["substitutes"], c["replaced_scores"], c["without_match"]))
        w("")
    if "accuracy_of_every_rule" in fam:
        w("| Accuracy of every rule: path, rate | " + " | ".join(C.RULES7) + " |")
        w("|---|" + "---:|" * len(C.RULES7))
        for path, rates in fam["accuracy_of_every_rule"].items():
            for rate, rules in rates.items():
                w("| %s, %s | %s |" % (path, rate, " | ".join(fnum(rules[rule]["mean"]) for rule in C.RULES7)))
        w("")
    if "interaction_as_share_of_noise_loss" in fam:
        for name, x in fam["interaction_as_share_of_noise_loss"].items():
            w("Interaction as a share of the noise loss of the network without decay, %s: %s (interaction %s, noise loss %s; paired 95%% bootstrap interval %s)."
              % (name, fnum(x["share"]), fnum(x["interaction"]), fnum(x["noise_loss"]), fint(x["bootstrap_95"])))
        w("")
        w("| Learned wrong labels: loss, rule | Data sets | Left out | Pairs | Pairs left out | Share, noisy run (%) | Share, clean run (%) | Excess |")
        w("|---|---:|---:|---:|---:|---|---|---|")
        for loss, rules in fam["learned_wrong_labels"].items():
            for rule, x in rules.items():
                w("| %s, %s | %d | %d | %d | %d | %s | %s | %s |" % (loss, rule, x["data_sets"], len(x["data_sets_left_out"]), x["pairs"], x["pairs_left_out"],
                                                              estimate_text(x["share_noisy"]), estimate_text(x["share_clean"]), estimate_text(x["excess"])))
        w("")
        w("| Total decay with GCE relative to cross-entropy | Usable pairs | Left out | Zero decay under cross-entropy | Data sets | Mean of the data-set ratios | Median | Smallest | Largest | Ratio of the totals |")
        w("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for rule, by in fam["decay_of_a_and_b_with_gce_relative_to_cross_entropy"].items():
            for label, x in by.items():
                s = x["data_set_ratios"] or {}
                w("| %s, %s | %d | %d | %d | %d | %s | %s | %s | %s | %s |" % (rule, label, x["usable_pairs"], x["pairs_left_out"], x["pairs_with_zero_decay_under_cross_entropy"],
                                                                         x["data_sets"], fnum(x["mean_of_data_set_ratios"]), fnum(s.get("median")), fnum(s.get("min")),
                                                                         fnum(s.get("max")), fnum(x["ratio_of_totals"])))
        w("")


def tail_text(r, w):
    """Section 9, S21, the counts and the parts of tier 2"""
    w("## Section 9: how close the runs came to the target")
    w("")
    for suffix, levels in r["closeness"].items():
        for level, e in levels.items():
            w("**%s, level %s.** Blocks: %d; all four baselines hit: %d (share %s); all six tuned rules hit: %d (share %s)."
              % (suffix, level, e["blocks"], e["blocks_all_four_baselines_hit"], fnum(e["share_all_four_baselines_hit"]), e["blocks_all_six_rules_hit"],
                 fnum(e["share_all_six_rules_hit"])))
            w("")
            w("| Rule | Assigned | Hits | Hit share | More than 25% off | No usable run | Largest deviation (%) | Mean trials | Mean known runs | Why the tuning ended |")
            w("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
            for rule, x in e["rules"].items():
                w("| %s | %d | %d | %s | %d | %d | %s | %s | %s | %s |" % (
                    rule, x["assigned"], x["hits"], fnum(x["hit_share"]), x["more_than_25_percent_off"], x["no_usable_run"], fnum(x["largest_deviation_percent"]),
                    fnum(x["mean_trials"]), fnum(x["mean_known_runs"]), ", ".join("%s: %d" % kv for kv in x["ended_because"].items())))
            w("")
            if "transfer" in e:
                w("| Transfer runs (seeds 1 and 2) | Assigned | Hits | Hit share | Class shares | Not usable | Accuracy minus the tuned run | 95% bootstrap interval |")
                w("|---|---:|---:|---:|---:|---:|---:|---|")
                for rule, x in e["transfer"].items():
                    w("| %s | %d | %d | %s | %d | %d | %s | %s |" % (rule, x["assigned"], x["hits"], fnum(x["hit_share"]), x["class_shares"], x["not_usable"],
                                                                 fnum(x["accuracy_minus_tuned"]["mean"]), fint(x["accuracy_minus_tuned"]["bootstrap_95"])))
                w("")
    w("## S21 delivered decay: equivalent constant of the usable runs")
    w("")
    w("| Kind of cell | Path | Rule | Assignments | Usable runs | Median over runs | Smallest | Largest | Data sets | Median over data-set means | Smallest | Largest |")
    w("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for suffix, arms in r["delivered_decay"].items():
        for arm, rules in arms.items():
            for rule, x in rules.items():
                a, b = x["over_runs"] or {}, x["over_data_set_means"] or {}
                w("| %s | %s | %s | %d | %d | %s | %s | %s | %d | %s | %s | %s |" % (
                    suffix, arm, rule, x["assignments"], x["usable_runs"], fp(a.get("median")), fp(a.get("min")), fp(a.get("max")),
                    x["data_sets_with_a_usable_run"], fp(b.get("median")), fp(b.get("min")), fp(b.get("max"))))
    w("")
    w("## Counts")
    w("")
    for name, text in (("program3", "Program 3 (amount-matched constant replay)"), ("program4", "Program 4 (simple ramp)")):
        c = r["counts"][name]
        w("%s, two main conditions: %d pairs, %d real matches, %d substitutes %s, %d pairs with a replaced score (online %d, program %d), %d pairs "
          "without a match; affected data sets: %s." % (text, c["pairs"], c["real_matches"], c["substitutes"], json.dumps(c["substitute_reasons"], sort_keys=True),
                                                        c["replaced_scores"], c["replaced_online"], c["replaced_program"], c["without_match"],
                                                        ", ".join(c["affected_data_sets"]) or "none"))
    for suffix, sets in r["counts"]["one_class"].items():
        w("Data sets with a one-class network after joint search or at a target level, cells clean and %s: %s."
          % (suffix, ", ".join("%s (%d assignments)" % (d, x["assignments"]) for d, x in sets.items()) or "none"))
    w("")
    w("## Tier 2: counts of Section 4.6 (cells in which a choice has the property)")
    w("")
    names = ("cells", "no_usable_candidate", "ties", "strength_end_low", "strength_end_high", "rate_end_low", "rate_end_high", "zero_decay_chosen",
             "clean_labels_choose_another")
    w("| Condition | Path and rule | " + " | ".join(x.replace("_", " ") for x in names) + " |")
    w("|---|---|" + "---:|" * len(names))
    for suffix, by in r["tier2"]["selection_counts_section_4_6"].items():
        for key, c in by.items():
            w("| %s | %s | %s |" % (suffix, key, " | ".join(str(c[x]) for x in names)))
    w("")
    w("## Tier 2: networks that predict one class (without the agreement between the predictions)")
    w("")
    w("| Condition | Path | Cells | Assignments | Mean share of the most frequent prediction (%) | Share that predicts one class | Scored by their own network | "
      "One-class share among them | Share scored by the class shares | Mean accuracy minus share of the largest class |")
    w("|---|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for suffix, paths in r["tier2"]["networks_that_predict_one_class"].items():
        for path, parts in paths.items():
            for part, x in parts.items():
                w("| %s | %s | %s (%d) | %d | %.4f | %s | %d | %s | %s | %s |" % (
                    suffix, path, part, x["cells"], x["assignments"], x["mean_share_of_the_most_frequent_prediction_percent"],
                    fnum(x["share_of_assignments_that_predict_one_class"]), x["assignments_scored_by_their_own_network"],
                    fnum(x["share_of_one_class_networks_among_them"]), fnum(x["share_of_assignments_scored_by_the_class_shares"]),
                    fnum(x["mean_accuracy_minus_share_of_the_largest_class"])))
    w("")
    for label, x in r["tier2"]["peak_norm_condition"].items():
        w("Peak-norm variant of B, %s training: %d networks; the condition held in %d networks and in %d windows."
          % (label, x["networks"], x["networks_in_which_the_condition_held"], x["windows_in_which_the_condition_held"]))
    w("")


def report(r):
    """the same numbers as analysis3.json, as tables for reading"""
    out = []
    w = out.append
    p, i = r["program"], r["input"]
    w("# F06-MC-010, Part A: second analysis, pass 2 (secondary analyses, protocol Sections 8 and 9)")
    w("")
    w("Date/time: %s" % p["generated_at"])
    w("Tool: analyze3.py (independent second analysis of protocol version %s, pass 2)" % r["protocol"]["version"])
    w("Program written from: %s" % p["written_from"])
    w("Part: %s (output %s)" % (p["part"], p["output"]))
    w("")
    w("Program sha256: %s. Pass 1 (`%s`): `%s`." % (", ".join("%s `%s`" % kv for kv in p["files"].items()), p["pass1"]["file"], p["pass1"]["sha256"]))
    w("Python %s, NumPy %s; t distribution: %s." % (p["python"], p["numpy"], p["t_distribution"]))
    w("Run folder: `%s`; start record sha256 `%s`. Cells: %d expected, %d present, %d read. Entries of `cells/` that the design does not name: %d."
      % (i["run"], i["start_sha256"], i["cells_expected"], i["cells_present"], i["cells_read"], len(i["unexpected_entries"])))
    w("")
    w("Accuracy and balanced accuracy are in points; calibration error: %s. The value of a data set is the mean over its three splits and"
      % r["design"]["calibration_error"]["unit"])
    w("three seeds. p-values are exact (count of sign patterns / 2^n) unless a row names a t test; a column says whether a p-value is raw or")
    w("Holm-adjusted. Intervals: 95% percentile bootstrap, 20,000 resamples of the data sets, seed 580000 (the table of pass 1). A dash stands")
    w("for a value that the protocol does not print or that does not exist.")
    w("")
    for heading, fam in r["families"].items():
        family_text(heading, fam, w)
    tail_text(r, w)
    w("## Not computed in this pass")
    w("")
    for x in r["not_computed"]:
        w("- " + x)
    return "\n".join(out) + "\n"


def brief(fam):
    """one line about a family for the log"""
    v = fam["verdicts"]
    if "start" in v:
        second = ", ".join("%s %s" % (k, v[k]) for k in C.SECOND if k in v)
        return "start %s; P1 %s; P2 %s; second family %s" % (v["start"], v["P1"], v["P2"], "open: " + second if v["second_family_open"] else "closed")
    if v and all(type(x) is bool for x in v.values()):
        return "%d of %d rows with p < .05" % (sum(v.values()), len(v))
    return json.dumps(v, ensure_ascii=False) if v else "descriptive"


def run_analysis(run, out):
    began = time.time()
    run, out = os.path.realpath(run), os.path.realpath(out)
    if out == run or out.startswith(run + os.sep):
        raise Refuse("the output folder %s lies inside the run folder; the run folder is read only" % out)
    targets = {name: os.path.join(out, name) for name in ("analysis3.json", "analysis3.md")}
    for path in targets.values():
        if os.path.exists(path):
            raise Refuse("%s exists; an earlier result is never written over" % path)

    def say(text):
        print("%7.1f s  %s" % (time.time() - began, text), flush=True)

    D, info = C.read_run(run, say=say)
    say("read %d cells of %d data sets" % (info["cells_read"], len(D.order)))
    result = build_result(D, info, say)
    text = {"analysis3.json": json.dumps(result, indent=1, ensure_ascii=False, allow_nan=False) + "\n", "analysis3.md": report(result)}
    os.makedirs(out, exist_ok=True)
    for name, path in targets.items():
        with open(path, "x", encoding="utf-8", newline="\n") as f:
            f.write(text[name])
    for unit in info["unexpected_entries"]:
        print("WARNING: %s in cells/ is not a cell of the design and was not read" % unit.encode("ascii", "replace").decode("ascii"), file=sys.stderr, flush=True)
    for heading, fam in result["families"].items():
        print("%-112s rows %3d  %s" % (heading, len(fam["rows"]), brief(fam)))
    for name in ("program3", "program4"):
        print("%s: pairs %d, substitutes %d, replaced scores %d, without a match %d"
              % tuple([name] + [result["counts"][name][x] for x in ("pairs", "substitutes", "replaced_scores", "without_match")]))
    for suffix, sets in result["counts"]["one_class"].items():
        print("one-class data sets, clean and %s: %s" % (suffix, ", ".join(sets) or "none"))
    for name, path in targets.items():
        print("wrote %s  sha256 %s" % (path, A2.sha256_hex(text[name].encode("utf-8"))))
    say("done")
    return 0


# ---------------------------------------------------------------------------------------------- self-test
INFO = {"run": "invented", "start_sha256": "invented", "environment": {}, "cells_expected": 0, "cells_present": 0, "cells_read": 0,
        "files_read_per_cell": [], "unexpected_entries": []}
# heading: (number of rows, first row, last row), typed from row_names.md; S8 has one more row than row_names.md (the claim P2)
NAMES = {
    F.H_S19: (6, "A and B against the two constants", "A and B against constant 3"),
    F.H_FROZEN: (3, "interaction with the frozen constants", "published minus frozen constants"),
    F.H_PATHS: (2, "rate", "strength"),
    F.H_S22: (16, "A and B minus baselines, published, 0%", "A and B minus baselines, target3, 40%"),
    F.H_EXACT % 1: (5, "interaction", "half plus rest"), F.H_EXACT % 3: (5, "interaction", "half plus rest"),
    F.H_S7A: (19, "published", "P3: the four parts together"), F.H_S7B: (19, "published", "P3: the four parts together"),
    "S8 learning rate .001": (6, "published", "P2: both levels together"), "S8 network [256, 128]": (6, "published", "P2: both levels together"),
    F.H_S9A: (19, "published", "P3: the four parts together"), F.H_S9B: (5, "published", "P2: both levels together"),
    "S9c without d44123": (19, "published", "P3: the four parts together"), "S9c without d45028": (19, "published", "P3: the four parts together"),
    "S10a class-dependent noise, 20%": (14, "published", "P3: the four parts together"),
    "S10b symmetric noise, 10%": (14, "published", "P3: the four parts together"),
    "S10c symmetric noise, 40%": (14, "published", "P3: the four parts together"),
    "S10c symmetric noise, 40%, without data sets with a one-class network (result-dependent sensitivity analysis)": (14, "published", "P3: the four parts together"),
    F.H_S1: (24, "published: A against AdaDecay", "target: B against CWD"),
    F.H_S2: (18, "baselines: joint minus published, clean", "A and B minus baselines, target, noisy"),
    F.H_S3: (16, "AdaDecay: target minus published, clean", "CWD: target minus strength, noisy"),
    F.H_S4: (8, "A minus constant 1, clean", "B minus constant 3, noisy"),
    F.H_S5: (4, "level 1 minus published, clean", "level 3 minus published, noisy"),
    F.H_S6: (24, "A and B minus baselines, cross-entropy, clean", "calibration error, GCE minus cross-entropy: CWD, noisy"),
    F.H_S11A: (4, "A minus simple ramp, clean", "B minus simple ramp, noisy"),
    F.H_S11B: (16, "A minus path of another seed, clean", "B minus fixed ramp from other data sets, noisy"),
    F.H_S12: (8, "searched GCE minus jointly searched constant, clean", "early stopping minus jointly searched constant, noisy"),
    F.H_S13: (4, "variant minus B, acc, clean", "variant minus B, ece, noisy"),
    F.H_S14: (8, "Twin constant minus jointly searched constant, clean", "constant 3 minus jointly searched constant, noisy"),
    F.H_S15: (6, "A minus CPR, joint search, clean", "B minus CPR, joint search, noisy minus clean"),
    F.H_S16: (4, "interaction", "the same, noisy"),
    F.H_S17: (26, "averaging helps: averaged minus last weights, noisy", "calibration error, reference minus searched and averaged constant, noisy"),
    F.H_S20: (2, "level 1", "level 3"), F.H_MAIN: (19, "published", "P3: the four parts together"), F.H_ONE: (19, "published", "P3: the four parts together"),
}


def invent(order, correct_of, tuning_of=None, change=None, ece_of=None, raw=None):
    """invented records of every kind of cell: each assignment has a run of its own, with 1000 test rows in two classes of 500.
    correct_of(j, suffix, arm, rule, split, seed) gives the correct test rows; change(unit, selection, records) may alter a cell;
    raw: a dictionary that receives the two main cells of every split in the form that pass 1 reads."""
    cells = {}
    for j, d in enumerate(order):
        cells[d] = {}
        for suffix in C.SUFFIXES:
            for split in C.SPLITS:
                unit = "%s_s%d_%s" % (d, split, suffix)
                roles, records, tuning, choices = {}, {}, {}, {}
                for arm, rule, seeds in C.expected_roles(suffix):
                    for seed in seeds:
                        rid, correct = "%s.%s.%d" % (arm, rule, seed), correct_of(j, suffix, arm, rule, split, seed)
                        score = {"correct": correct, "n": 1000, "class_correct": [min(correct, 500), correct - min(correct, 500)], "class_n": [500, 500],
                                 "ece": 0.125 if ece_of is None else ece_of(j, suffix, arm, rule), "top_share": 0.5}
                        records[rid] = {"id": rid, "test": score, "test_average": dict(score), "replaced": False, "replace_reason": None, "usable": True,
                                        "finite": True, "dose": 0.5, "spec": {"lr": 0.003, "rule": rule}, "marked_n": 200,
                                        "marked_predicted": 20 if suffix == "sym20" else 0, "releases": 2 if rule == "Bpeak" else 0, "attempts": 1}
                        roles["%s|%s|%d" % (arm, rule, seed)] = rid
                for level in C.LEVELS:
                    for rule in C.SIX:
                        for seed in C.SEEDS:
                            note = {"hit": True, "far": False, "ratio": 1.0, "state": "reached", "trials": 2, "known_runs": 3, "target": 0.5 * level,
                                    "run": "target%d.%s.%d" % (level, rule, seed)}
                            if tuning_of is not None:
                                note.update(tuning_of(j, suffix, split, level, rule, seed))
                            tuning["target%d|%s|%d" % (level, rule, seed)] = note
                if suffix in C.MAIN_SETTING:
                    for path in ("rate", "strength", "joint", "positive"):
                        for rule in C.RULES7 + ("CPR", "GCE"):
                            choices["%s|%s" % (path, rule)] = {"run": "x", "ties": 2 if rule == "A" else 1, "strength_end": "low" if rule == "B" else None,
                                                               "rate_end": None, "spec": {"rule": "none" if rule == "CWD" else "fixed"},
                                                               "clean_labels_choose": "y" if rule == "SWD" else "x"}
                selection = {"unit": unit, "roles": roles, "substitutes": {}, "tuning": tuning, "choices": choices, "steps": 8 + j}
                if change is not None:
                    change(unit, selection, records)
                if raw is not None and suffix in C.FURTHER:
                    raw.setdefault(d, {})[(split, suffix)] = {"unit": unit, "roles": roles, "substitutes": selection["substitutes"], "tuning": tuning, "runs": records}
                cells[d][(suffix, split)] = C.digest_cell(unit, suffix, selection, records)
    return C.Data(cells, order)


def scenario(j, suffix, arm, rule, split, seed):
    """the invented counts of the self-test of pass 1: under symmetric noise A and B gain 10 + j points at the published settings and as
    matched constants; everything else has 80 points"""
    return 900 + 10 * j if suffix == "sym20" and rule in C.CONTROLLERS and arm in ("published", "constant") else 800


def direct_rows(correct_of, n):
    """S1 to S5 typed a second time from Section 8, straight from the invented counts: {(heading, row): mean over the data sets}"""
    ab, base, both = ("A", "B"), ("AdaDecay", "AWD", "SWD", "CWD"), (("clean", "clean"), ("noisy", "sym20"))
    mean = lambda xs: sum(xs, Fraction(0)) / len(xs)

    def value(j, s, arm, rule):                                               # accuracy points, mean over the nine runs of 1000 test rows
        return Fraction(sum(correct_of(j, s, arm, rule, split, seed) for split in C.SPLITS for seed in C.SEEDS), 90)

    def path(j, s, name, rule):
        return (value(j, s, "target1", rule) + value(j, s, "target3", rule)) / 2 if name == "target" else value(j, s, name, rule)

    def grp(j, s, name, rules):
        return mean([path(j, s, name, r) for r in rules])

    def gam(j, pa, pb):
        return (grp(j, "sym20", pa, ab) - grp(j, "sym20", pb, base)) - (grp(j, "clean", pa, ab) - grp(j, "clean", pb, base))

    def rng(j, s, arm):
        xs = [value(j, s, arm, r) for r in ("fixed",) + ab + base]
        return max(xs) - min(xs)

    rows = {}

    def put(heading, name, per_set):
        rows[(heading, name)] = mean([per_set(j) for j in range(n)])

    for p in ("published", "joint", "target"):
        for c in ab:
            for b in base:
                put(F.H_S1, "%s: %s against %s" % (p, c, b), lambda j: (path(j, "sym20", p, c) - path(j, "sym20", p, b)) - (path(j, "clean", p, c) - path(j, "clean", p, b)))
    for who, rules in (("baselines", base), ("A and B", ab)):
        for p in ("joint", "target"):
            for label, s in both:
                put(F.H_S2, "%s: %s minus published, %s" % (who, p, label), lambda j: grp(j, s, p, rules) - grp(j, s, "published", rules))
    for p in ("joint", "target"):
        put(F.H_S2, "interaction if only the baselines are tuned (%s)" % p, lambda j: gam(j, "published", p))
        put(F.H_S2, "interaction if only A and B are tuned (%s)" % p, lambda j: gam(j, p, "published"))
    for p in ("published", "joint", "target"):
        for label, s in both:
            put(F.H_S2, "A and B minus baselines, %s, %s" % (p, label), lambda j: grp(j, s, p, ab) - grp(j, s, p, base))
    for b in base:
        for other in ("published", "strength"):
            for label, s in both:
                put(F.H_S3, "%s: target minus %s, %s" % (b, other, label), lambda j: path(j, s, "target", b) - value(j, s, other, b))
    for c in ab:
        for k, arm in ((1, "published"), (3, "target3")):
            for label, s in both:
                put(F.H_S4, "%s minus constant %d, %s" % (c, k, label), lambda j: value(j, s, "published", c) - value(j, s, arm, "fixed"))
    for level in (1, 3):
        for label, s in both:
            put(F.H_S5, "level %d minus published, %s" % (level, label), lambda j: rng(j, s, "target%d" % level) - rng(j, s, "published"))
    return rows


def selftest():
    began, results = time.time(), []
    C.UNIT["ece"] = Fraction(1)
    boot, rng, F_ = A2.Bootstrap(), random.Random(20261222), Fraction
    order = ["t%d" % j for j in range(8)]

    def check(name, test):
        """test(): None if the check passed, otherwise the first case that failed; an error inside a check is a failure of that check"""
        try:
            bad = test()
        except Exception:
            bad = "the check ended with an error:\n" + traceback.format_exc()
        results.append(bad is None)
        print("%s  %s%s" % ("PASS" if bad is None else "FAIL", name, "" if bad is None else "  [%s]" % bad), flush=True)

    def design():
        if C.SUFFIXES != A2.CELL_SUFFIXES or C.DATASETS != A2.DATASETS or len(C.DATASETS) != 28 or C.WINDOWS != 30:
            return "the kinds of cell or the data sets differ from pass 1"
        got = tuple(sum(len(seeds) for _, _, seeds in C.expected_roles(s)) for s in ("clean", "sym20", "sym10", "sym40", "cls20", "clean_wide", "sym20_lr001"))
        if got != (297, 297, 171, 171, 171, 63, 63):                          # counted in the sample cells of d1462, split 0
            return "assignments per kind of cell: %r" % (got,)
        if not set(C.RELATED + C.CENSUS) <= set(C.DATASETS) or len(C.RELATED) != 7 or len(C.CENSUS) != 2:
            return "the data sets of S9a and S9c are not among the data sets"
        return None
    check("design: kinds of cell and data sets as in pass 1; 297, 171 and 63 assignments per kind of cell", design)

    def holm_families():
        typed = {16: [16, 30, 42, 52, 60, 66, 70, 72] + [72] * 8, 18: [18, 34, 48, 60, 70, 78, 84, 88, 90] + [90] * 9,
                 24: [24, 46, 66, 84, 100, 114, 126, 136, 144, 150, 154, 156] + [156] * 12}
        for m, want in typed.items():                                         # p-values 1/1000, ..., m/1000, given in another order
            index = list(range(m))
            rng.shuffle(index)
            got = A2.holm([F_(i + 1, 1000) for i in index])
            if got != [F_(want[i], 1000) for i in index]:
                return "family of %d: %s" % (m, [str(x) for x in got])
        for m in (2, 3, 4, 6, 8, 16, 18, 24):                                 # against the definition written in another way, with ties and with the limit 1
            for _ in range(20):
                ps = [F_(rng.randint(0, 40), rng.choice((40, 400, 4000))) for _ in range(m)]
                want = [max(min(F_(1), (m - k) * q) for k, q in enumerate(sorted(x for x in ps if x <= p))) for p in ps]
                if A2.holm(ps) != want:
                    return "family of %d: %s gives %s" % (m, [str(x) for x in ps], [str(x) for x in A2.holm(ps)])
        return None
    check("Holm over families of 16, 18 and 24: typed values, any order of the input, ties and the limit 1", holm_families)

    def doubles():
        samples = [[0.1, 0.2, -0.3], [0.1, 0.2, -0.30000000000000004], [0.5, 0.25, -0.75], [1e-17, 1.0, -1.0], [0.1] * 5, [0.3, -0.1, -0.1, -0.1]]
        samples += [[rng.choice((-1, 1)) * rng.random() * 10 ** rng.randint(-3, 1) for _ in range(n)] for n in range(1, 11) for _ in range(4)]
        for xs in samples:
            values = [F_(x) for x in xs]                                      # every double as the rational number that it represents
            sums, observed = [sum(combo, F_(0)) for combo in product(*[(v, -v) for v in values])], abs(sum(values, F_(0)))
            want, got = sum(1 for s in sums if abs(s) >= observed), A2.flip_two_sided(values)
            if (got["count"], got["patterns"], got["p"]) != (want, 1 << len(values), F_(want, 1 << len(values))):
                return "%r: count %d instead of %d" % (xs, got["count"], want)
        if C.error_of({"ece": 0.1}, "invented") != F_(3602879701896397, 36028797018963968):
            return "the calibration error 0.1 does not enter as the rational number that the double represents"
        return None
    check("exact test on doubles equals the enumeration of all sign patterns (n = 1 to 10, %d samples)" % 46, doubles)

    def scores():
        record = {"id": "r", "test": {"correct": 700, "n": 1000, "class_correct": [600, 100], "class_n": [800, 200], "ece": 0.125, "top_share": 0.9},
                  "replaced": False, "usable": True, "finite": True, "dose": 0.25, "spec": {"lr": 0.003}}
        f = C.run_facts(record, "invented")
        if (f["acc"], f["bacc"], f["ece"], f["one_class"], f["largest_class"]) != (F_(70), F_(125, 2), F_(1, 8), False, F_(80)):
            return "accuracy, balanced accuracy, calibration error: %s, %s, %s" % (f["acc"], f["bacc"], f["ece"])
        for bad in ([800, 0], [800, 100], [500, 500, 0]):
            try:
                C.run_facts(dict(record, test=dict(record["test"], class_n=bad)), "invented")
                return "class counts %r are not refused" % bad
            except Refuse:
                pass
        return None
    check("scores of a run: accuracy 70 and balanced accuracy 62.5 points, calibration error 0.125; wrong class counts are refused", scores)

    def t_distribution():
        table = {1: 6.314, 2: 2.920, 3: 2.353, 4: 2.132, 5: 2.015, 9: 1.833, 10: 1.812, 20: 1.725, 27: 1.703, 30: 1.697}   # t(.95, df), typed from a table
        for df, want in table.items():
            for name, ppf, sf in (("used", C.t_ppf, C.t_sf), ("own", C.own_t_ppf, C.own_t_sf)):
                q = ppf(0.95, df)
                if abs(q - want) > 0.00051 or abs(sf(q, df) - 0.05) > 1e-9 or abs(sf(-q, df) - 0.95) > 1e-9:
                    return "%s t(.95, %d) = %r, upper tail %r" % (name, df, q, sf(q, df))
            if abs(C.t_ppf(0.95, df) - C.own_t_ppf(0.95, df)) > 1e-9 or abs(C.t_sf(1.25, df) - C.own_t_sf(1.25, df)) > 1e-12:
                return "the two implementations differ at %d degrees of freedom" % df
        low, high, m, se, df = C.t_interval([F_(x) for x in (1, 2, 3, 4, 5)])   # mean 3, sd = sqrt(2.5), se = sqrt(.5)
        if abs(low - (3 - 2.132 * 0.7071068)) > 0.0005 or abs(high - (3 + 2.132 * 0.7071068)) > 0.0005 or (m, df) != (3.0, 4) or abs(se - 0.7071067811865476) > 1e-12:
            return "interval of 1, ..., 5: %r to %r" % (low, high)
        if abs(C.t_p_above(m, se, df, low) - 0.05) > 1e-9 or abs(C.t_p_below(m, se, df, high) - 0.05) > 1e-9:
            return "the one-sided p-values at the ends of the interval are not .05"
        low, high = C.t_interval([F_(1, 2)] * 5)[:2]
        if (low, high) != (0.5, 0.5) or (low > -0.5 and high < 0.5) or C.t_p_below(0.5, 0.0, 4, 0.5) != 1.0:
            return "equal values at the bound: %r to %r" % (low, high)
        return None
    check("t intervals: t(.95, df) against table values, SciPy against the second implementation, an end at the bound fails", t_distribution)

    def structured():
        ece_of = lambda j, suffix, arm, rule: 0.126 if suffix == "sym20" and rule in C.CONTROLLERS and arm == "published" else 0.125
        r = build_result(invent(order, scenario, ece_of=ece_of), INFO)
        fam = r["families"]
        want = {
            (F.H_MAIN, "published", "mean"): "27/2", (F.H_MAIN, "P1", "p_holm"): "1/64", (F.H_MAIN, "P3: the four parts together", "p_holm"): "3/128",
            (F.H_MAIN, "LOSS", "p_holm"): "3/128", (F.H_MAIN, "LEVELS", "p_holm"): "1/1", (F.H_MAIN, "EQUIV", "p_raw"): "1/256",
            (F.H_MAIN, "EQUIV", "p_holm"): "1/64", (F.H_S7A, "published", "mean"): "27/2", (F.H_S7A, "EQUIV", "p_holm"): "1/64",
            (F.H_S7B, "P3: the four parts together", "p_holm"): "3/128", (F.H_S7B, "P1", "p_holm"): "1/64",
            (F.H_S7B, "published", "mean"): C.frac(F_(0.126) - F_(0.125)),
            (F.H_S1, "published: A against AdaDecay", "mean"): "27/2", (F.H_S1, "published: B against CWD", "p_holm"): "3/16",
            (F.H_S1, "joint: A against AWD", "p_holm"): "1/1", (F.H_S2, "A and B: joint minus published, noisy", "mean"): "-27/2",
            (F.H_S2, "interaction if only the baselines are tuned (target)", "p_holm"): "9/64",
            (F.H_S2, "interaction if only A and B are tuned (joint)", "mean"): "0/1", (F.H_S2, "A and B minus baselines, published, noisy", "mean"): "27/2",
            (F.H_S3, "SWD: target minus strength, noisy", "mean"): "0/1", (F.H_S3, "SWD: target minus strength, noisy", "p_holm"): "1/1",
            (F.H_S4, "A minus constant 3, noisy", "mean"): "27/2", (F.H_S4, "B minus constant 1, noisy", "p_holm"): "1/16",
            (F.H_S4, "B minus constant 1, clean", "p_holm"): "1/1", (F.H_S5, "level 3 minus published, noisy", "mean"): "-27/2",
            (F.H_S5, "level 1 minus published, noisy", "p_holm"): "1/32", (F.H_EXACT % 1, "P2", "mean"): "27/2",
        }
        for (heading, name, field), text in want.items():
            if fam[heading]["rows"][name][field]["fraction"] != text:
                return "%s, %s, %s: %s instead of %s" % (heading, name, field, fam[heading]["rows"][name][field]["fraction"], text)
        v = fam[F.H_MAIN]["verdicts"]
        got = (v["start"], v["P1"], v["P2"], v["second_family_open"], v["P3"], v["LOSS"], v["LEVELS"], v["EQUIV"], v["reversal_levels"])
        if got != ("established", "smaller", "smaller", True, "less than half left", "smaller", "not shown", "within", []):
            return "main tests: %r" % (got,)
        v, rows = fam[F.H_S7B]["verdicts"], fam[F.H_S7B]["rows"]              # no limit of 0.5: a mean of 0.001 is "established" and "smaller"
        got = (v["start"], v["P1"], v["P2"], v["second_family_open"], v["P3"], v["LOSS"], v["LEVELS"], "EQUIV" in v, "EQUIV" in rows,
               rows["published minus matched constants"]["p_raw"], fam[F.H_S7B]["holm_over"]["second family (P3, LOSS, LEVELS)"], fam[F.H_S7B]["limit_points"])
        if got != ("established", "smaller", "smaller", True, "less than half left", "smaller", "not shown", False, False, None, 3, None):
            return "S7b: %r" % (got,)
        got = (fam[F.H_S1]["holm_over"], fam[F.H_S2]["holm_over"], fam[F.H_S3]["holm_over"], fam[F.H_S4]["holm_over"], fam[F.H_S5]["holm_over"],
               fam[F.H_S11B]["holm_over"], fam[F.H_S12]["holm_over"], fam[F.H_S13]["holm_over"], fam[F.H_S14]["holm_over"], fam[F.H_S15]["holm_over"],
               fam["S8 learning rate .001"]["holm_over"], fam["S8 network [256, 128]"]["verdicts"]["P2"], fam["S10b symmetric noise, 10%"]["verdicts"]["start"],
               fam[F.H_S11A]["verdicts"]["code"], fam[F.H_S20]["rows"]["level 3"]["mean"]["fraction"], r["closeness"]["cls20"]["3"]["blocks_all_six_rules_hit"])
        if got != (24, 18, 16, 8, 4, 16, 8, 4, 8, 6, 2, "not shown", "not shown", "not all four intervals within", "0/1", 72):
            return "sizes of the Holm families and plain results: %r" % (got,)
        return None
    check("invented records with a known answer: S1 to S5 (means, Holm over 24, 18, 16, 8 and 4), Sections 6 and 7, S7b without a limit", structured)

    def random_world():
        table, raw = {}, {}

        def correct_of(*key):
            if key not in table:
                table[key] = scenario(*key) + rng.randint(-8, 8)
            return table[key]

        r = build_result(invent(order, correct_of, raw=raw), INFO)
        fam = r["families"]
        json.dumps(r, allow_nan=False)
        text = report(r)
        for heading, (count, first, last) in NAMES.items():
            names = list(fam[heading]["rows"])
            if (len(names), names[0], names[-1]) != (count, first, last) or ("## " + heading) not in text:
                return "%s: %d rows, from %r to %r" % (heading, len(names), names[0], names[-1])
        if len(fam) != len(NAMES) + 2 or len(r["closeness"]) != 9:            # NAMES leaves out the one-class repetitions of S10a and S10b
            return "%d families, %d kinds of cell in Section 9" % (len(fam), len(r["closeness"]))
        direct = direct_rows(correct_of, len(order))
        if len(direct) != 70:
            return "%d rows typed a second time" % len(direct)
        for (heading, name), want in direct.items():
            if fam[heading]["rows"][name]["mean"]["fraction"] != C.frac(want):
                return "%s, %s: mean %s instead of %s" % (heading, name, fam[heading]["rows"][name]["mean"]["fraction"], C.frac(want))
        # the main tests of this program against the program of pass 1 on the same invented records
        one = A2.analyse({d: A2.collect_data_set(d, raw[d]) for d in order}, order)
        mine, t1 = fam[F.H_MAIN]["rows"], one["tests"]
        pairs_of = [("paths", "gamma_pub", "published"), ("paths", "gamma_joint", "joint"), ("paths", "gamma_1", "level1"), ("paths", "gamma_3", "level3"),
                    ("paths", "gamma_gce", "gce"), ("paths", "gamma_matched", "matched"), ("paths", "gamma_frozen", "frozen"), ("contrasts", "p1", "P1"),
                    ("contrasts", "p2_level1", "P2_level1"), ("contrasts", "p2_level3", "P2_level3"), ("contrasts", "p3_half_minus_1", "P3 level 1, upper"),
                    ("contrasts", "p3_half_plus_1", "P3 level 1, lower"), ("contrasts", "p3_half_minus_3", "P3 level 3, upper"),
                    ("contrasts", "p3_half_plus_3", "P3 level 3, lower"), ("contrasts", "loss", "LOSS"), ("contrasts", "levels", "LEVELS"), ("contrasts", "equiv", "EQUIV")]
        for kind, theirs, name in pairs_of:
            a, b = one[kind][theirs], mine[name]
            if a["mean"] != b["mean"] or a["bootstrap_95"] != b["bootstrap_95"] or (name != "EQUIV" and a["p_raw"] != b["p_raw"]):
                return "pass 1 and this program differ in %s: %r and %r" % (name, a["mean"], b["mean"])
        m, s, v = t1["main_family"], t1["second_family"], fam[F.H_MAIN]["verdicts"]
        same = [(t1["start"]["code"], v["start"]), (m["p1"]["code"], v["P1"]), (m["p1"]["p_holm"], mine["P1"]["p_holm"]), (m["p2"]["code"], v["P2"]),
                (m["p2"]["p_raw"], mine["P2: both levels together"]["p_raw"]), (m["p2"]["p_holm"], mine["P2: both levels together"]["p_holm"]),
                (s["open"], v["second_family_open"]), (s["p3"]["code"], v["P3"]), (s["p3"]["p_raw"], mine["P3: the four parts together"]["p_raw"]),
                (s["p3"]["p_holm"], mine["P3: the four parts together"]["p_holm"]), (s["loss"]["code"], v["LOSS"]), (s["loss"]["p_holm"], mine["LOSS"]["p_holm"]),
                (s["levels"]["code"], v["LEVELS"]), (s["levels"]["p_holm"], mine["LEVELS"]["p_holm"]), (s["equiv"]["code"], v["EQUIV"]),
                (s["equiv"]["p_raw"], mine["EQUIV"]["p_raw"]), (s["equiv"]["p_holm"], mine["EQUIV"]["p_holm"]), (s["equiv"]["p_lower"], mine["EQUIV"]["p_lower"]),
                (t1["reversal"]["clause_levels"], v["reversal_levels"]),
                (t1["equiv_companions"]["interval_90_flip"]["low"], mine["EQUIV"]["interval_90_flip"]["low"]),
                (t1["equiv_companions"]["interval_90_flip"]["high"], mine["EQUIV"]["interval_90_flip"]["high"]),
                (one["counts"]["program3"]["pairs"], r["counts"]["program3"]["pairs"]), (one["counts"]["program3"]["without_match"], r["counts"]["program3"]["without_match"]),
                (one["contrasts"]["matched_minus_frozen"]["mean"], fam[F.H_FROZEN]["rows"]["own decay minus frozen constants"]["mean"]),
                (one["contrasts"]["pub_minus_frozen"]["bootstrap_95"], fam[F.H_FROZEN]["rows"]["published minus frozen constants"]["bootstrap_95"])]
        for level in C.LEVELS:
            exact, hits = fam[F.H_EXACT % level], t1["target_hits"][str(level)]["sym20"]["A"]
            same += [(one["paths"]["gamma_exact_%d" % level]["mean"], exact["rows"]["interaction"]["mean"]),
                     (one["contrasts"]["exact_minus_main_%d" % level]["mean"], exact["rows"]["exact minus tuned"]["mean"]),
                     (one["contrasts"]["exact_minus_main_%d" % level]["p_raw"], exact["rows"]["exact minus tuned"]["p_raw"]),
                     (t1["exact_match"]["levels"][str(level)]["exact_match_differs"], exact["verdicts"]["exact_match_differs"]),
                     (hits["hits"], r["closeness"]["sym20"][str(level)]["rules"]["A"]["hits"]),
                     (hits["largest_deviation_percent"], r["closeness"]["sym20"][str(level)]["rules"]["A"]["largest_deviation_percent"])]
        for k, (a, b) in enumerate(same):
            if a != b:
                return "pass 1 and this program differ in comparison %d: %r and %r" % (k, a, b)
        decay = r["delivered_decay"]["clean"]["published"]["A"]
        want = (1 - math.exp(-0.5 / (30 * 8))) / 0.003                         # Appendix A.4, for the data set with 8 steps per window
        if decay["usable_runs"] != 72 or abs(decay["over_runs"]["max"] / want - 1) > 1e-9 or decay["over_runs"]["min"] >= decay["over_runs"]["median"]:
            return "equivalent constant: %r instead of %r" % (decay["over_runs"], want)
        return None
    check("random invented records: every row name of row_names.md, S1 to S5 typed a second time, the main tests equal to pass 1, report and JSON", random_world)

    def one_class():
        def change(unit, selection, records):
            if unit == "t1_s1_sym20":
                records["joint.SWD.2"]["test"]["top_share"] = 1.0
            if unit == "t2_s2_clean":                                         # a replaced score never causes an exclusion
                records["target1.CWD.0"]["test"]["top_share"], records["target1.CWD.0"]["replaced"] = 1.0, True
            if unit == "t3_s0_sym20":                                         # a substitute never causes an exclusion
                records["target3.A.1"]["test"]["top_share"], selection["substitutes"]["target3|A|1"] = 1.0, "no usable run"
            if unit == "t4_s0_clean":                                         # not after joint search and not at a target level
                records["rate.A.0"]["test"]["top_share"] = 1.0
            if unit == "t5_s0_cls20":
                records["joint.B.0"]["test"]["top_share"] = 1.0
            if unit == "t6_s1_clean":
                records["target1.B.2"]["test"]["top_share"] = 1.0
            if unit == "t0_s0_clean":                                         # program 4: the online run takes the place of the ramp
                selection["roles"]["ramp|A|0"], selection["substitutes"]["ramp|A|0"] = selection["roles"]["published|A|0"], "the online run is not usable"
        D = invent(order, scenario, change=change)
        got = [list(C.one_class_sets(D, s)) for s in ("sym20", "cls20", "sym10", "sym40")]
        if got != [["t1", "t6"], ["t5", "t6"], ["t6"], ["t6"]]:
            return "data sets that leave: %r" % (got,)
        leave = C.one_class_sets(D, "sym20")
        fam = F.subset(D, boot, F.interactions(D, "acc"), [d for d in order if d not in leave], list(leave), [])
        rows, v = fam["rows"], fam["verdicts"]
        got = (rows["published"]["n"], rows["published"]["mean"]["fraction"], rows["P1"]["p_holm"]["fraction"], v["start"], v["P1"], v["second_family_open"],
               v["P3"], v["EQUIV"], rows["LOSS"]["p_raw"], rows["gce"]["p_raw"], rows["P3 level 1, upper"]["p_raw"], rows["EQUIV"]["p_raw"], rows["EQUIV"]["tested"],
               rows["P3: the four parts together"]["p_raw"], fam["excluded_data_sets"])
        if got != (6, "27/2", "1/16", "established", "not shown", False, "not tested", "not tested", None, None, None, None, False, None, ["t1", "t6"]):
            return "repetition without the one-class data sets (the second family is closed and prints no p-value): %r" % (got,)
        fam = F.s11a(D, boot, C.pairs(D, order, "ramp", C.CONTROLLERS))
        row = fam["rows"]["A minus simple ramp, clean"]
        got = (fam["verdicts"]["code"], fam["verdicts"]["tested"], row["t_interval_90"], row["within"], row["without_affected_sets"]["n"], fam["excluded_data_sets"])
        if got != ("not tested: 1 of 288 pairs without a match", False, None, None, 7, ["t0"]):
            return "S11a with a pair without a match: %r" % (got,)
        return None
    check("one-class exclusion: joint and target levels only, never by a substitute or a replaced score; a closed family prints no p; S11a not tested", one_class)

    def blocks():
        def notes(j, suffix, split, level, rule, seed):
            missing = {"hit": False, "far": True, "ratio": None, "state": "no usable run", "run": None}
            if j == 3 and suffix == "clean" and level == 3 and rule in C.CONTROLLERS:
                return missing
            if rule == "AWD" and seed == 2 or rule == "A" and split == 0 and seed == 0:
                return {"hit": False}
            if rule == "B" and seed == 1:
                return {"hit": False, "ratio": 1.25}
            return missing if rule == "CWD" and level == 3 and split == 2 and seed == 0 else {}
        four = ["u0", "u1", "u2", "u3"]
        D = invent(four, lambda *key: 800, tuning_of=notes)
        close = F.closeness(D, boot)
        a, b, wide = close["sym10"]["1"], close["sym10"]["3"], close["clean_wide"]["3"]
        got = (a["blocks"], a["blocks_all_four_baselines_hit"], a["blocks_all_six_rules_hit"], b["blocks_all_four_baselines_hit"], b["blocks_all_six_rules_hit"],
               b["rules"]["AWD"]["hits"], b["rules"]["A"]["hits"], b["rules"]["B"]["hits"], b["rules"]["B"]["largest_deviation_percent"], b["rules"]["CWD"]["hits"],
               b["rules"]["CWD"]["no_usable_run"], b["rules"]["CWD"]["more_than_25_percent_off"], b["rules"]["CWD"]["ended_because"],
               b["rules"]["SWD"]["mean_trials"]["fraction"], b["rules"]["SWD"]["mean_known_runs"]["fraction"], a["share_all_six_rules_hit"]["fraction"],
               a["transfer"]["all six rules"]["assigned"], a["transfer"]["all six rules"]["hits"], b["transfer"]["all six rules"]["hits"],
               a["transfer"]["A"]["assigned"], "transfer" in wide, wide["blocks_all_six_rules_hit"])
        want = (36, 24, 8, 20, 4, 24, 32, 24, 25.0, 32, 4, 4, {"no usable run": 4, "reached": 32}, "2/1", "3/1", "2/9", 144, 144, 0, 24, False, 4)
        if got != want:
            return "Section 9: %r instead of %r" % (got, want)
        rows = F.s20(D, boot)["rows"]
        got = (rows["level 1"]["n"], rows["level 1"]["left_out"], rows["level 1"]["mean"]["fraction"], rows["level 3"]["n"], rows["level 3"]["left_out"])
        if got != (4, [], "0/1", 3, ["u3"]):
            return "S20: %r" % (got,)
        return None
    check("Section 9: blocks, hits of the four baselines and of the six rules, deviations, reasons, transfer runs; S20 leaves a set out", blocks)

    def refusals():
        for broken in ("assignment", "record", "field", "averaged score", "tuning note"):
            def change(unit, selection, records, broken=broken):
                if unit != "v0_s1_sym20":
                    return
                if broken == "assignment":
                    del selection["roles"]["frozen|CWD|1"]
                elif broken == "record":
                    del records["gce.AWD.0"]
                elif broken == "field":
                    del records["joint.B.2"]["test"]["correct"]
                elif broken == "averaged score":
                    del records["gce.fixed.0"]["test_average"]
                else:
                    del selection["tuning"]["target3|SWD|2"]["hit"]
            try:
                D = invent(["v0"], lambda *key: 800, change=change)
                if broken == "tuning note":
                    F.closeness(D, boot)
                return "a missing %s is not refused" % broken
            except Refuse:
                pass
        return None
    check("refusals: a missing assignment, record, field, averaged score or tuning note", refusals)

    print("%d checks, %d failed, %.1f s" % (len(results), results.count(False), time.time() - began), flush=True)
    return 0 if all(results) else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="F06-MC-010 Part A: independent second analysis, pass 2 (protocol Sections 8 and 9)")
    parser.add_argument("--run", help="run folder; start.json and cells/*/{done.json, selection.json, runs.jsonl} are read")
    parser.add_argument("--out", help="output folder for analysis3.json and analysis3.md")
    parser.add_argument("--selftest", action="store_true", help="check the program on invented records and exit")
    parser.add_argument("--ece-scale", choices=("1", "100"), default="1",
                        help="unit of the calibration error: 1 = the stored share from 0 to 1 (default), 100 = percentage points; p-values do not depend on it")
    a = parser.parse_args(argv)
    if a.selftest:
        if a.run or a.out:
            parser.error("--selftest runs alone")
        return selftest()
    if not (a.run and a.out):
        parser.error("--run and --out are needed (or --selftest)")
    C.UNIT["ece"] = Fraction(int(a.ece_scale))
    try:
        return run_analysis(a.run, a.out)
    except Refuse as x:
        print("REFUSED: %s" % x, file=sys.stderr, flush=True)
        return 3


if __name__ == "__main__":
    sys.exit(main())
