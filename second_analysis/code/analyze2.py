#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F06-MC-010, Part A: independent second analysis (protocol version 9.2, Section 17, "Two analyses").

Written from the locked protocol alone (Sections 3 to 11 and Appendix A) and from the raw records of
the cells. It never reads the frozen analysis, its outputs or its tests.

    python analyze2.py --run <run folder> --out <output folder>
    python analyze2.py --selftest

It reads <run>/start.json, the file done.json of every cell <run>/cells/<data set>_s<split>_<condition>/ and, for
the cells of the two main conditions in the main setting (clean, sym20), selection.json and runs.jsonl.
It writes <out>/analysis2.json and <out>/analysis2.md and nothing else.

Exit codes: 0 done; 1 a self-test failed; 3 refused (a cell, a file or a field that is needed is missing or
contradicts another record; nothing is guessed).

Scope of this pass: protocol Section 6 (start, both families, companions) and Section 7 (clauses), with the
outcomes of Section 5 and the counts of Section 4.12. The secondary analyses S1 to S22 are not computed.
"""
import argparse
import datetime
import hashlib
import json
import math
import os
import random
import sys
import time
from bisect import bisect_left, bisect_right
from fractions import Fraction
from itertools import product

import numpy as np

SCHEMA = "f06-mc010-analysis2/1"
CHANGE_ID, PROTOCOL_VERSION = "F06-MC-010", "9.2"
PART = "main tests"
SOURCE = "the locked protocol alone"

# ---------------------------------------------------------------------------------------------- design (protocol Sections 3 to 5)
OPENML_IDS = (3, 23, 31, 32, 46, 1462, 1475, 1486, 1501, 4534, 23517, 40499, 40668, 40975, 40982, 40984, 41027, 44089, 44122,
              44123, 44125, 44128, 45020, 45021, 45022, 45026, 45028, 45035)   # Section 3.2, in the order of the index 9 to 36
DATASETS = tuple("d%d" % i for i in OPENML_IDS)
SPLITS, SEEDS, LEVELS = (0, 1, 2), (0, 1, 2), (1, 3)
MAIN_CONDITIONS = ("clean", "sym20")                                           # Section 3.4: the two main conditions
CELL_SUFFIXES = ("clean", "sym20", "sym10", "sym40", "cls20", "clean_wide", "sym20_wide", "clean_lr001", "sym20_lr001")
CONTROLLERS, BASELINES = ("A", "B"), ("AdaDecay", "AWD", "SWD", "CWD")         # Section 5: the eight pairs of the interaction
SIX = CONTROLLERS + BASELINES
ALPHA, LIMIT, HALF = Fraction(1, 20), Fraction(1, 2), Fraction(1, 2)           # Section 10: p = .05 does not pass; a mean of 0.5 passes
BOOT_SEED, BOOT_N = 580000, 20000                                              # Section 3.5 and Appendix A.8
HALVINGS = 200                                                                 # bisection of the inverted interval
ONE_CLASS_ARMS = ("joint", "target1", "target3")                               # Section 8, "Networks that predict one class"


def _all(arm):
    return {rule: arm for rule in SIX}


def _exact(level):
    """exact-match arm (Section 4.8): only A and B change; the four baselines stay on the target path of the level"""
    arms = {rule: "target%d" % level for rule in BASELINES}
    arms.update({rule: "exact%d" % level for rule in CONTROLLERS})
    return arms


# name, label, arm of the assignment "<arm>|<rule>|<seed>" for each of the six rules
PATHS = (
    ("gamma_pub", "Γ_pub", _all("published")),
    ("gamma_joint", "Γ_joint", _all("joint")),
    ("gamma_1", "Γ_1", _all("target1")),
    ("gamma_3", "Γ_3", _all("target3")),
    ("gamma_gce", "Γ_GCE", _all("gce")),
    ("gamma_matched", "Γ_matched", _all("constant")),
    ("gamma_frozen", "Γ_frozen", _all("frozen")),
    ("gamma_exact_1", "Γ_exact,1", _exact(1)),
    ("gamma_exact_3", "Γ_exact,3", _exact(3)),
)
# name, label, linear combination of the interactions (one value per data set)
CONTRASTS = (
    ("p1", "Γ_pub − Γ_joint", ((1, "gamma_pub"), (-1, "gamma_joint"))),
    ("p2_level1", "Γ_pub − Γ_1", ((1, "gamma_pub"), (-1, "gamma_1"))),
    ("p2_level3", "Γ_pub − Γ_3", ((1, "gamma_pub"), (-1, "gamma_3"))),
    ("p3_half_minus_1", "½Γ_pub − Γ_1", ((HALF, "gamma_pub"), (-1, "gamma_1"))),
    ("p3_half_plus_1", "½Γ_pub + Γ_1", ((HALF, "gamma_pub"), (1, "gamma_1"))),
    ("p3_half_minus_3", "½Γ_pub − Γ_3", ((HALF, "gamma_pub"), (-1, "gamma_3"))),
    ("p3_half_plus_3", "½Γ_pub + Γ_3", ((HALF, "gamma_pub"), (1, "gamma_3"))),
    ("loss", "Γ_pub − Γ_GCE", ((1, "gamma_pub"), (-1, "gamma_gce"))),
    ("levels", "Γ_1 − Γ_3", ((1, "gamma_1"), (-1, "gamma_3"))),
    ("equiv", "Γ_pub − Γ_matched", ((1, "gamma_pub"), (-1, "gamma_matched"))),
    ("pub_minus_frozen", "Γ_pub − Γ_frozen", ((1, "gamma_pub"), (-1, "gamma_frozen"))),
    ("matched_minus_frozen", "Γ_matched − Γ_frozen", ((1, "gamma_matched"), (-1, "gamma_frozen"))),
    ("exact_minus_main_1", "Γ_exact,1 − Γ_1", ((1, "gamma_exact_1"), (-1, "gamma_1"))),
    ("exact_minus_main_3", "Γ_exact,3 − Γ_3", ((1, "gamma_exact_3"), (-1, "gamma_3"))),
)
P3_PARTS = ("p3_half_minus_1", "p3_half_plus_1", "p3_half_minus_3", "p3_half_plus_3")

NEEDED = []                                                                    # every (arm, rule) whose three seeds are read in a cell
for _name, _label, _arms in PATHS:
    for _rule in SIX:
        if (_arms[_rule], _rule) not in NEEDED:
            NEEDED.append((_arms[_rule], _rule))
ARM_ORDER = []
for _arm, _rule in NEEDED:
    if _arm not in ARM_ORDER:
        ARM_ORDER.append(_arm)
P3_COUNTS = ("pairs", "substitutes", "replaced_online", "replaced_program", "replaced_scores", "substitute_and_replaced", "without_match")

# fixed sentences of protocol Section 7 (word for word)
LOSS_SENTENCES = {
    "smaller": "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was smaller "
               "with generalized cross-entropy than with cross-entropy.",
    "smaller, below the limit": "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise "
                                "was smaller with generalized cross-entropy than with cross-entropy, but the observed mean is below the "
                                "limit of 0.50 points.",
    "not shown": "At the published settings, the paired comparison did not show that generalized cross-entropy reduces the interaction "
                 "between the weight-decay rules and 20% symmetric label noise. This is no evidence that the interaction stayed the same.",
    "larger, below the limit": "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise "
                               "was larger with generalized cross-entropy than with cross-entropy, but the observed mean is below the "
                               "limit of 0.50 points.",
    "larger": "At the published settings, the interaction between the weight-decay rules and 20% symmetric label noise was larger with "
              "generalized cross-entropy than with cross-entropy.",
    "not tested": "At the published settings, the comparison of the two losses was not tested, because the start, P1 and P2 were not all "
                  "shown.",
}
CONDITION_SENTENCE = "There was no established interaction at the published settings, so a smaller value is not called a reduction of it."
MARGIN_SENTENCE = ("The margin of 0.50 points is the same practical limit as in P1 and P2; the development difference of 0.27 accuracy "
                   "points was known when the margin was chosen, and no independent justification of the margin is claimed.")
FROZEN_SENTENCE = ("The frozen-constant arm removes the adaptation to the data set, the label condition and the seed at once, and "
                   "therefore cannot isolate the feedback.")
EXACT_SENTENCE = ("Exact match (secondary): at level %s, the interaction differed between A and B tuned toward the target decay and their "
                  "open-loop replay scaled exactly to it; only A and B change, and this is no test of P2.")
MODEL_SENTENCE = ("Model of every test: the differences of the data sets are independent and symmetric about one common value, and the "
                  "claim concerns this value. If the centres differ between the data sets, only the null hypothesis that every centre lies "
                  "on its null side is protected (for EQUIV: every centre at or below -0.5, or every centre at or above +0.5), and the "
                  "mean over the data sets has no finite-sample guarantee.")
SHIFTED_SENTENCE = ("Each shifted sign test leaves out the data sets that lie exactly at its bound and is conditional on the remaining "
                    "sets; it is a description outside the error guarantee.")
PHRASE = {
    "smaller": "smaller",
    "smaller, below the limit": "smaller, but the observed mean is below the limit of 0.50 points",
    "not shown": "not shown to differ, which is no evidence that the interaction stayed the same",
    "larger, below the limit": "larger, but the observed mean is below the limit of 0.50 points",
    "larger": "larger",
}
NOT_COMPUTED = [
    "the secondary analyses S1 to S22 of protocol Section 8, among them the repetitions of Sections 6 and 7 with balanced accuracy and "
    "calibration error (S7), without related rows (S9a) and census sets (S9c), with other label noise (S10) and the robustness settings (S8)",
    "of the result-dependent sensitivity analysis of Section 8 only what Section 6 prints beside P1: the raw sign-flip p of P1 and its "
    "Holm p (with P2 of the same data sets) without the data sets with a one-class network",
    "the additions of the Loss clause that come from S6: the interaction as a share of the noise loss of the network without decay, the "
    "total decay of A and B with GCE relative to cross-entropy, and the excess of learned wrong labels (the clean part and the noise part "
    "of every interaction are given)",
    "the exact-match rows of Section 8 beyond the rule of Section 7 (P2 and the halves of P3 with the exact-match arm)",
    "the checks of a cell that the frozen analysis repeats (every decision from the stored runs, every score from the stored logits); this "
    "program checks the checksums of the files it reads, and the unit, start record and environment of every cell",
]


class Refuse(Exception):
    """a cell, a file or a field that the analysis needs is missing or contradicts another record"""


# ---------------------------------------------------------------------------------------------- exact arithmetic (Appendix A.8)
def frac(x):
    return "%d/%d" % (x.numerator, x.denominator)


def num(x):
    """an exact rational number as it is written: the fraction and the nearest double"""
    return {"fraction": frac(x), "float": float(x)}


def pvalue(test):
    """an exact p-value as it is written: the count of sign patterns, their number, the fraction and the nearest double"""
    return {"count": test["count"], "patterns": test["patterns"], "fraction": frac(test["p"]), "float": float(test["p"])}


def mean_of(values):
    return sum(values, Fraction(0)) / len(values)


def to_integers(values):
    """"all values are brought to integers with a common denominator" (Appendix A.8)"""
    den = 1
    for v in values:
        den = den // math.gcd(den, v.denominator) * v.denominator
    return [v.numerator * (den // v.denominator) for v in values]


def signed_sums(ints):
    """the sums of all sign patterns of a list of integers"""
    sums = [0]
    for v in ints:
        sums = [s + v for s in sums] + [s - v for s in sums]
    return sums


def subset_sums(ints):
    """the sums of all subsets of a list of integers (the empty subset included)"""
    sums = [0]
    for v in ints:
        sums = sums + [s + v for s in sums]
    return sums


def count_at_least(ints, bound):
    """number of sign patterns e in {+1, -1}^n with sum(e_i * ints_i) >= bound, "counted by splitting the sample into two halves\""""
    half = len(ints) // 2
    left, right = signed_sums(ints[:half]), sorted(signed_sums(ints[half:]))
    size = len(right)
    return sum(size - bisect_left(right, bound - a) for a in left)


def flip_two_sided(values):
    """exact two-sided sign-flip test of the mean: patterns with |sum| >= |observed sum|; p = 1 if the observed sum is 0.
    Patterns with sum >= T and with sum <= -T are equally many (change every sign) and, for T > 0, different."""
    ints = to_integers(values)
    patterns = 1 << len(ints)
    observed = abs(sum(ints))
    count = patterns if observed == 0 else 2 * count_at_least(ints, observed)
    return {"count": count, "patterns": patterns, "p": Fraction(count, patterns)}


def flip_greater(values):
    """one-sided sign-flip p-value of "mean > 0": patterns whose sum is at least the observed sum"""
    ints = to_integers(values)
    patterns = 1 << len(ints)
    count = count_at_least(ints, sum(ints))
    return {"count": count, "patterns": patterns, "p": Fraction(count, patterns)}


def flip_less(values):
    """one-sided sign-flip p-value of "mean < 0": the same for the negated values"""
    return flip_greater([-v for v in values])


def equiv_test(values):
    """EQUIV: the larger of the one-sided p-values of "mean > 0" for the values plus 0.5 and of "mean < 0" for the values minus 0.5"""
    lower = flip_greater([v + LIMIT for v in values])                          # against "mean <= -0.5"
    upper = flip_less([v - LIMIT for v in values])                             # against "mean >= +0.5"
    return {"lower": lower, "upper": upper, "p": max(lower["p"], upper["p"])}


def holm(ps):
    """"the sorted p-values are multiplied by m, m - 1, ..., 1, limited to 1 and made non-decreasing"; returned in the given order"""
    m = len(ps)
    out, running = [None] * m, Fraction(0)
    for rank, i in enumerate(sorted(range(m), key=lambda j: ps[j])):
        running = max(running, min(Fraction(1), ps[i] * (m - rank)))
        out[i] = running
    return out


def binomial_tail(m, a):
    """P(X >= a) for a binomial X with m trials and probability one half, as an exact fraction; 1 if m = 0"""
    if a <= 0:
        return Fraction(1)
    if a > m:
        return Fraction(0)
    return Fraction(sum(math.comb(m, j) for j in range(a, m + 1)), 1 << m)


def sign_test(values):
    """exact two-sided sign test without zeros: twice the tail of the larger group, limited to 1"""
    positive, negative = sum(1 for v in values if v > 0), sum(1 for v in values if v < 0)
    m = positive + negative
    p = min(Fraction(1), 2 * binomial_tail(m, max(positive, negative)))
    return {"positive": positive, "negative": negative, "zeros": len(values) - m, "p": p}


def shifted_sign_tests(values):
    """companions of EQUIV: "median > -0.5" without the sets exactly at -0.5, "median < 0.5" without the sets exactly at 0.5"""
    left = [v for v in values if v != -LIMIT]
    above = sum(1 for v in left if v > -LIMIT)
    right = [v for v in values if v != LIMIT]
    below = sum(1 for v in right if v < LIMIT)
    return {"median_above_minus_limit": {"sets": len(left), "left_out": len(values) - len(left), "count": above, "p": binomial_tail(len(left), above)},
            "median_below_plus_limit": {"sets": len(right), "left_out": len(values) - len(right), "count": below, "p": binomial_tail(len(right), below)}}


def interval_rank(n):
    """K + 1 with K = ceil(.05 * 2^n) - 2 (Appendix A.8); below 1 for fewer than five data sets"""
    return -((-(1 << n)) // 20) - 1


def count_means_at_most(values, delta):
    """number of non-empty subsets of the values whose mean is <= delta; values and delta are exact fractions.
    mean(S) <= delta if and only if the sum over S of (value - delta) is <= 0."""
    ints = to_integers([v - delta for v in values])
    half = len(ints) // 2
    left, right = subset_sums(ints[:half]), sorted(subset_sums(ints[half:]))
    return sum(bisect_right(right, -a) for a in left) - 1                      # minus the empty subset, whose sum is 0


def smallest_shift(values, rank):
    """the `rank`-th smallest mean of a non-empty subset, found by bisection in double precision: the smallest double d for
    which at least `rank` subsets have a mean <= d. Every count is exact (the double is taken as the fraction it represents)."""
    lo, hi = float(min(values)) - 1.0, float(max(values)) + 1.0                # no subset mean is <= lo; every subset mean is <= hi
    mid = 0.0 if lo < 0.0 < hi else lo + (hi - lo) / 2                         # zero first, so that an end at exactly 0 is returned as 0.0
    for _ in range(HALVINGS):
        if not lo < mid < hi:
            break
        if count_means_at_most(values, Fraction(mid)) >= rank:
            hi = mid
        else:
            lo = mid
        mid = lo + (hi - lo) / 2
    return hi


def flip_interval(values):
    """90% interval of EQUIV by inverting the sign-flip test: the (K + 1)-th smallest and the (K + 1)-th largest mean of a
    non-empty subset of the values. Returns (low, high, K + 1); the ends are None if no shift is rejected (fewer than five sets)."""
    rank = interval_rank(len(values))
    if rank < 1:
        return None, None, rank
    low, high = smallest_shift(values, rank), -smallest_shift([-v for v in values], rank)
    return low + 0.0, high + 0.0, rank                                         # + 0.0 writes an end of -0.0 as 0.0


class Bootstrap:
    """one fixed table of 20,000 resamples of the data sets, seed 580000 (Appendix A.8); one table for each number of data sets"""

    def __init__(self):
        self.tables = {}

    def table(self, n):
        if n not in self.tables:
            self.tables[n] = np.random.default_rng(BOOT_SEED).integers(0, n, size=(BOOT_N, n))
        return self.tables[n]

    def means(self, values):
        x = np.array([float(v) for v in values], dtype=np.float64)
        return x[self.table(len(x))].mean(axis=1)

    def interval(self, values):
        low, high = np.percentile(self.means(values), [2.5, 97.5])
        return float(low), float(high)

    def ratio_interval(self, numerator, denominator):
        """paired: the ratio of the two means in every resample; None if a resample has a denominator of zero"""
        a, b = self.means(numerator), self.means(denominator)
        if np.any(b == 0):
            return None
        low, high = np.percentile(a / b, [2.5, 97.5])
        return float(low), float(high)


# ---------------------------------------------------------------------------------------------- records of a cell
def sha256_hex(raw):
    return hashlib.sha256(raw).hexdigest()


def read_bytes(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError as x:
        raise Refuse("cannot read %s (%s)" % (path, x))


def _no_constant(name):
    raise ValueError("%s is not a number of a record" % name)


def parse_json(raw, where):
    try:
        return json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw, parse_constant=_no_constant)
    except (ValueError, UnicodeDecodeError) as x:
        raise Refuse("%s is not valid JSON (%s)" % (where, x))


def need(record, name, where, kind=None):
    """the field `name` of a record; refuses if it is missing or of another kind"""
    if not isinstance(record, dict) or name not in record:
        raise Refuse("%s: the field %r is missing" % (where, name))
    if kind is not None and not isinstance(record[name], kind):
        raise Refuse("%s: the field %r is not of the expected kind" % (where, name))
    return record[name]


def is_count(x):
    return type(x) is int


def is_number(x):
    return type(x) in (int, float) and math.isfinite(x)


def read_score(record, where):
    """(correct test rows, test rows, share of the most frequent prediction, score replaced by the class shares) of a run"""
    test = need(record, "test", where, dict)
    correct, rows, top = need(test, "correct", where + ", test"), need(test, "n", where + ", test"), need(test, "top_share", where + ", test")
    if not (is_count(correct) and is_count(rows) and rows > 0 and 0 <= correct <= rows):
        raise Refuse("%s: test.correct and test.n are not counts with 0 <= correct <= n (%r, %r)" % (where, correct, rows))
    if not (is_number(top) and 0 < top <= 1):
        raise Refuse("%s: test.top_share is not a share (%r)" % (where, top))
    replaced = need(record, "replaced", where)
    if type(replaced) is not bool:
        raise Refuse("%s: the field 'replaced' is not true or false (%r)" % (where, replaced))
    return correct, rows, top, replaced


def load_main_cell(folder, unit, done):
    """selection.json and runs.jsonl of a cell of the two main conditions, checked against the checksums of done.json"""
    files = need(done, "files", unit + "/done.json", dict)
    raw = {}
    for name in ("selection.json", "runs.jsonl"):
        raw[name] = read_bytes(os.path.join(folder, name))
        if sha256_hex(raw[name]) != need(files, name, unit + "/done.json, files"):
            raise Refuse("%s: the checksum of %s differs from done.json" % (unit, name))
    selection = parse_json(raw["selection.json"], unit + "/selection.json")
    if need(selection, "unit", unit + "/selection.json") != unit:
        raise Refuse("%s: selection.json belongs to the unit %r" % (unit, selection["unit"]))
    cell = {"unit": unit}
    for name in ("roles", "substitutes", "tuning"):
        cell[name] = need(selection, name, unit + "/selection.json", dict)
    lines = raw["runs.jsonl"].decode("utf-8").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    runs = {}
    for number, line in enumerate(lines, 1):
        where = "%s/runs.jsonl, line %d" % (unit, number)
        record = parse_json(line, where)
        rid = need(record, "id", where, str)
        if rid in runs:
            raise Refuse("%s: the run %s is stored twice" % (where, rid))
        runs[rid] = {name: record[name] for name in ("test", "replaced", "replace_reason") if name in record}   # only what is used
    cell["runs"] = runs
    return cell


def read_run(run, datasets):
    """every cell of the run folder is present and belongs to its start; the main cells of every data set are read.
    Returns ({data set: collected values}, facts about the input)."""
    cells_dir = os.path.join(run, "cells")
    if not os.path.isdir(cells_dir):
        raise Refuse("%s is not a folder" % cells_dir)
    start_raw = read_bytes(os.path.join(run, "start.json"))
    start_sha = sha256_hex(start_raw)
    environment = need(parse_json(start_raw, "start.json"), "environment", "start.json", dict)
    units = ["%s_s%d_%s" % (d, s, c) for d in datasets for s in SPLITS for c in CELL_SUFFIXES]
    present = set(os.listdir(cells_dir))
    missing = [u for u in units if u not in present]
    if missing:
        raise Refuse("%d of %d cells are missing in %s, for example %s" % (len(missing), len(units), cells_dir, ", ".join(missing[:8])))
    done = {}
    for unit in units:
        folder = os.path.join(cells_dir, unit)
        if not os.path.isdir(folder):
            raise Refuse("the cell %s is not a folder" % folder)
        where = unit + "/done.json"
        record = parse_json(read_bytes(os.path.join(folder, "done.json")), where)
        if need(record, "unit", where) != unit:
            raise Refuse("%s names the unit %r" % (where, record["unit"]))
        if need(record, "start", where) != start_sha:
            raise Refuse("%s: the cell belongs to another start of the run (%r, start.json has %s)" % (where, record["start"], start_sha))
        mine = need(record, "environment", where, dict)
        for name, value in environment.items():
            if mine.get(name) != value:
                raise Refuse("%s: the cell was computed in another environment (%s: %r instead of %r)" % (where, name, mine.get(name), value))
        done[unit] = record
    collected, read = {}, 0
    for key in datasets:
        cells = {}
        for split in SPLITS:
            test_files = set()
            for cond in MAIN_CONDITIONS:
                unit = "%s_s%d_%s" % (key, split, cond)
                cells[(split, cond)] = load_main_cell(os.path.join(cells_dir, unit), unit, done[unit])
                test_files.add(need(need(done[unit], "data", unit + "/done.json", dict), "test", unit + "/done.json, data", str))
                read += 1
            if len(test_files) != 1:
                raise Refuse("%s, split %d: the clean and the noisy cell name different test files" % (key, split))
        collected[key] = collect_data_set(key, cells)
    info = {"run": run, "start_sha256": start_sha, "environment": environment, "cells_expected": len(units), "cells_present": len(units),
            "cells_read": read, "unexpected_entries": sorted(present - set(units))}
    return collected, info


# ---------------------------------------------------------------------------------------------- one data set
def collect_data_set(key, cells):
    """everything that this pass needs of one data set, from its 3 x 2 cells of the two main conditions.

    cells: {(split, condition): {"unit", "roles", "substitutes", "tuning", "runs"}}.
    The value of a data set is the mean over its three splits and three seeds (Section 5) of the accuracy correct / n of each run.
    A substitute and a replaced score are used as they are stored: nothing is dropped (Section 4.12)."""
    sums, rows_of_split, all_runs, one_class = {}, {}, set(), []
    counts = {(arm, cond): {"assignments": 0, "substitutes": 0, "replaced_scores": 0, "class_shares": 0, "one_class": 0, "runs": set()}
              for arm in ARM_ORDER for cond in MAIN_CONDITIONS}
    program3, program3_reasons = {name: 0 for name in P3_COUNTS}, {}
    exact = {level: {"assignments": 0, "substitutes": 0, "replaced_scores": 0, "reasons": {}} for level in LEVELS}
    hits = {(level, cond, rule): {"assigned": 0, "hits": 0, "far": 0, "no_usable_run": 0, "largest_deviation": None}
            for level in LEVELS for cond in MAIN_CONDITIONS for rule in SIX}
    for split in SPLITS:
        for cond in MAIN_CONDITIONS:
            unit = "%s_s%d_%s" % (key, split, cond)
            cell = cells.get((split, cond))
            if cell is None:
                raise Refuse("the cell %s is missing" % unit)
            roles, subs, runs, tuning = cell["roles"], cell["substitutes"], cell["runs"], cell["tuning"]

            def look(role):
                """(run id, accuracy, share of the most frequent prediction, score replaced) of an assignment"""
                if role not in roles:
                    raise Refuse("%s: selection.json has no assignment %s" % (unit, role))
                rid = roles[role]
                if not isinstance(rid, str) or rid not in runs:
                    raise Refuse("%s: runs.jsonl has no record %r for the assignment %s" % (unit, rid, role))
                correct, rows, top, replaced = read_score(runs[rid], "%s, run %s (%s)" % (unit, rid, role))
                if rows_of_split.setdefault(split, rows) != rows:
                    raise Refuse("%s, run %s: %d test rows, but %d in another run of the same split" % (unit, rid, rows, rows_of_split[split]))
                return rid, Fraction(correct, rows), top, replaced

            # accuracy of every assignment that an interaction uses
            for arm, rule in NEEDED:
                for seed in SEEDS:
                    role = "%s|%s|%d" % (arm, rule, seed)
                    rid, accuracy, top, replaced = look(role)
                    sums[(arm, rule, cond)] = sums.get((arm, rule, cond), Fraction(0)) + accuracy
                    c = counts[(arm, cond)]
                    c["assignments"] += 1
                    c["substitutes"] += role in subs
                    c["replaced_scores"] += replaced
                    c["class_shares"] += rid == "shares"
                    c["one_class"] += top == 1
                    c["runs"].add((unit, rid))
                    all_runs.add((unit, rid))
                    # Section 8: a network of the six rules after joint search or at a target level that predicts one class only;
                    # "an assignment that got a substitute and a score that was replaced by the class shares never cause an exclusion"
                    if arm in ONE_CLASS_ARMS and top == 1 and role not in subs and not replaced:
                        one_class.append({"unit": unit, "assignment": role, "run": rid})
            # program 3 (Section 4.9): pairs of the online run and its amount-matched constant (Section 4.12, "Real matches")
            for rule in SIX:
                for seed in SEEDS:
                    online_role, program_role = "published|%s|%d" % (rule, seed), "constant|%s|%d" % (rule, seed)
                    online, program = look(online_role), look(program_role)
                    if online_role in subs:
                        raise Refuse("%s: the published assignment %s is listed as a substitute; the protocol has no such case" % (unit, online_role))
                    substitute = program_role in subs
                    if substitute and program[0] != online[0]:
                        raise Refuse("%s: %s is listed as a substitute, but it is not the online run" % (unit, program_role))
                    replaced = online[3] or program[3]
                    program3["pairs"] += 1
                    program3["substitutes"] += substitute
                    program3["replaced_online"] += online[3]
                    program3["replaced_program"] += program[3]
                    program3["replaced_scores"] += replaced
                    program3["substitute_and_replaced"] += substitute and replaced
                    program3["without_match"] += substitute or replaced
                    if substitute:
                        reason = str(subs[program_role])
                        program3_reasons[reason] = program3_reasons.get(reason, 0) + 1
            # exact-match arm (Section 4.8): assignments, substitutes with their reasons, replaced scores
            for level in LEVELS:
                for rule in CONTROLLERS:
                    for seed in SEEDS:
                        role = "exact%d|%s|%d" % (level, rule, seed)
                        replaced = look(role)[3]
                        e = exact[level]
                        e["assignments"] += 1
                        e["replaced_scores"] += replaced
                        if role in subs:
                            e["substitutes"] += 1
                            e["reasons"][str(subs[role])] = e["reasons"].get(str(subs[role]), 0) + 1
            # how close the tuned runs came to the target (Sections 4.7 and 9)
            for level in LEVELS:
                for rule in SIX:
                    h = hits[(level, cond, rule)]
                    for seed in SEEDS:
                        name = "target%d|%s|%d" % (level, rule, seed)
                        where = "%s/selection.json, tuning, %s" % (unit, name)
                        note = need(tuning, name, "%s/selection.json, tuning" % unit, dict)
                        hit, far, ratio = need(note, "hit", where), need(note, "far", where), need(note, "ratio", where)
                        if type(hit) is not bool or type(far) is not bool or not (ratio is None or is_number(ratio)):
                            raise Refuse("%s: hit, far or ratio is not of the expected kind (%r, %r, %r)" % (where, hit, far, ratio))
                        h["assigned"] += 1
                        h["hits"] += hit
                        h["far"] += far
                        if ratio is None:
                            h["no_usable_run"] += 1
                        else:
                            deviation = abs(Fraction(ratio) - 1)
                            if h["largest_deviation"] is None or deviation > h["largest_deviation"]:
                                h["largest_deviation"] = deviation
    runs_each = len(SPLITS) * len(SEEDS)
    return {
        "accuracy": {k: v * 100 / runs_each for k, v in sums.items()},        # accuracy points
        "test_rows": rows_of_split,
        "runs_read": len(all_runs),
        "counts": {k: {"assignments": v["assignments"], "distinct_runs": len(v["runs"]), "substitutes": v["substitutes"],
                       "replaced_scores": v["replaced_scores"], "class_shares": v["class_shares"], "one_class": v["one_class"]}
                   for k, v in counts.items()},
        "program3": program3, "program3_reasons": program3_reasons, "exact": exact, "hits": hits, "one_class": one_class,
    }


def interaction(accuracy, arms):
    """Γ of one data set and path (Section 5): the mean over the eight pairs (A or B, one of AdaDecay, AWD, SWD, CWD) of
    [accuracy difference under symmetric noise - accuracy difference on clean labels], in accuracy points.
    Returns (Γ, noise part, clean part) with Γ = noise part - clean part."""
    noisy, clean = [], []
    for c in CONTROLLERS:
        for b in BASELINES:
            noisy.append(accuracy[(arms[c], c, "sym20")] - accuracy[(arms[b], b, "sym20")])
            clean.append(accuracy[(arms[c], c, "clean")] - accuracy[(arms[b], b, "clean")])
    noise_part, clean_part = mean_of(noisy), mean_of(clean)
    return noise_part - clean_part, noise_part, clean_part


# ---------------------------------------------------------------------------------------------- tests and decisions (Sections 6 and 7)
def direction_code(means, p_holm):
    """one of the five results of P1, P2 and the loss test. "Smaller" needs every observed mean >= 0.5; a significant effect in the
    opposite direction is "larger", never a pass; p = .05 does not pass"""
    if not p_holm < ALPHA:
        return "not shown"
    if all(m >= LIMIT for m in means):
        return "smaller"
    if all(m > 0 for m in means):
        return "smaller, below the limit"
    if all(m <= -LIMIT for m in means):
        return "larger"
    if all(m < 0 for m in means):
        return "larger, below the limit"
    raise AssertionError("a p-value below .05 with an observed mean of zero or with means of different signs")


def family(gamma, contrast, keys):
    """the start and the main family (P1, P2; Holm over two) for the data sets `keys`"""
    pub = [gamma["gamma_pub"][d] for d in keys]
    start_test, start_mean = flip_two_sided(pub), mean_of(pub)
    if start_test["p"] < ALPHA:
        start_code = "established" if start_mean >= LIMIT else "above zero, but below the limit" if start_mean > 0 else "negative"
    else:
        start_code = "not shown"
    p1_values = [contrast["p1"][d] for d in keys]
    p1_test, p1_mean = flip_two_sided(p1_values), mean_of(p1_values)
    level_values = [[contrast["p2_level%d" % level][d] for d in keys] for level in LEVELS]
    level_tests, level_means = [flip_two_sided(v) for v in level_values], [mean_of(v) for v in level_values]
    different = level_means[0] * level_means[1] < 0                            # "1 if the two observed means have different signs"
    p2_raw = Fraction(1) if different else max(t["p"] for t in level_tests)
    p1_holm, p2_holm = holm([p1_test["p"], p2_raw])
    return {
        "start": {"mean": start_mean, "test": start_test, "code": start_code, "established": start_code == "established"},
        "p1": {"mean": p1_mean, "test": p1_test, "holm": p1_holm, "code": direction_code([p1_mean], p1_holm)},
        "p2": {"means": level_means, "tests": level_tests, "different_signs": different, "raw": p2_raw, "holm": p2_holm,
               "code": direction_code(level_means, p2_holm)},
    }


def describe(values, keys, boot):
    """estimate, spread and interval of one quantity over the data sets `keys`; values: {data set: exact fraction}"""
    xs = [values[d] for d in keys]
    low, high = boot.interval(xs)
    ordered, middle = sorted(xs), len(xs) // 2
    median = ordered[middle] if len(xs) % 2 else (ordered[middle - 1] + ordered[middle]) / 2
    return {
        "n": len(xs),
        "mean": num(mean_of(xs)),
        "bootstrap_95": {"low": low, "high": high},
        "lower_end_exceeds_limit": low > float(LIMIT),
        "min": num(ordered[0]), "median": num(median), "max": num(ordered[-1]), "spread": num(ordered[-1] - ordered[0]),
        "n_positive": sum(1 for x in xs if x > 0), "n_negative": sum(1 for x in xs if x < 0), "n_zero": sum(1 for x in xs if x == 0),
        "per_data_set": {d: num(values[d]) for d in keys},
    }


def analyse(collected, order):
    """every number of this pass. collected: {data set: result of collect_data_set}; order: the data sets, in the order of the protocol"""
    order = list(order)
    n = len(order)
    if n < 1:
        raise Refuse("there is no data set to analyse")
    boot = Bootstrap()

    # ---- interactions and contrasts of every data set, as exact fractions
    gamma, noise, clean = {}, {}, {}
    for name, _label, arms in PATHS:
        gamma[name], noise[name], clean[name] = {}, {}, {}
        for d in order:
            gamma[name][d], noise[name][d], clean[name][d] = interaction(collected[d]["accuracy"], arms)
    contrast = {name: {d: sum((c * gamma[p][d] for c, p in terms), Fraction(0)) for d in order} for name, _label, terms in CONTRASTS}

    def col(values, keys=None):
        return [values[d] for d in (order if keys is None else keys)]

    def avg(values, keys=None):
        return mean_of(col(values, keys))

    paths_out, contrasts_out = {}, {}
    for name, label, arms in PATHS:
        block = {"label": label, "arms": dict(arms)}
        block.update(describe(gamma[name], order, boot))
        block["noise_part_mean"], block["clean_part_mean"] = num(avg(noise[name])), num(avg(clean[name]))
        paths_out[name] = block
    for name, label, terms in CONTRASTS:
        block = {"label": label, "terms": [[frac(Fraction(c)), p] for c, p in terms]}
        block.update(describe(contrast[name], order, boot))
        contrasts_out[name] = block

    # ---- counts (Section 4.12)
    by_arm = {}
    for arm in ARM_ORDER:
        by_arm[arm] = {}
        for cond in MAIN_CONDITIONS:
            total = {"assignments": 0, "distinct_runs": 0, "substitutes": 0, "replaced_scores": 0, "class_shares": 0, "one_class": 0}
            for d in order:
                for name in total:
                    total[name] += collected[d]["counts"][(arm, cond)][name]
            by_arm[arm][cond] = total
    p3c = {name: sum(collected[d]["program3"][name] for d in order) for name in P3_COUNTS}
    p3_reasons = {}
    for d in order:
        for reason, k in collected[d]["program3_reasons"].items():
            p3_reasons[reason] = p3_reasons.get(reason, 0) + k
    affected = [d for d in order if collected[d]["program3"]["without_match"] > 0]
    unaffected = [d for d in order if d not in affected]
    matched = p3c["without_match"] == 0
    unmatched_code = "not tested: %d of %d pairs without a match" % (p3c["without_match"], p3c["pairs"])
    exact_counts = {}
    for level in LEVELS:
        reasons = {}
        for d in order:
            for reason, k in collected[d]["exact"][level]["reasons"].items():
                reasons[reason] = reasons.get(reason, 0) + k
        assignments = sum(collected[d]["exact"][level]["assignments"] for d in order)
        substitutes = sum(collected[d]["exact"][level]["substitutes"] for d in order)
        exact_counts[str(level)] = {"assignments": assignments, "actual_replays": assignments - substitutes, "substitutes": substitutes,
                                    "substitute_reasons": reasons, "replaced_scores": sum(collected[d]["exact"][level]["replaced_scores"] for d in order)}
    counts_out = {
        "data_sets": n,
        "splits_per_data_set": len(SPLITS), "seeds_per_split": len(SEEDS), "runs_per_value": len(SPLITS) * len(SEEDS),
        "main_cells": n * len(SPLITS) * len(MAIN_CONDITIONS),
        "distinct_runs_read": sum(collected[d]["runs_read"] for d in order),
        "assignments_read": sum(by_arm[arm][cond]["assignments"] for arm in ARM_ORDER for cond in MAIN_CONDITIONS),
        "by_arm_and_condition": by_arm,
        "program3": dict(p3c, real_matches=p3c["pairs"] - p3c["substitutes"], real_matches_with_own_scores=p3c["pairs"] - p3c["without_match"],
                         substitute_reasons=p3_reasons, affected_data_sets=affected),
        "exact_match": exact_counts,
        "test_rows": {d: {str(s): collected[d]["test_rows"][s] for s in SPLITS} for d in order},
    }

    # ---- start and main family
    fam = family(gamma, contrast, order)
    start, p1, p2 = fam["start"], fam["p1"], fam["p2"]
    established, pub_mean = start["established"], start["mean"]
    second_open = established and p1["code"] == "smaller" and p2["code"] == "smaller"
    closed_because = []
    if not established:
        closed_because.append("the start is not established (%s)" % start["code"])
    if p1["code"] != "smaller":
        closed_because.append("P1 is not \"smaller\" (%s)" % p1["code"])
    if p2["code"] != "smaller":
        closed_because.append("P2 is not \"smaller\" (%s)" % p2["code"])

    def remaining(path):
        """the remaining value with the addition "as observed and not tested" (Section 7); the share only if the start is established"""
        m = avg(gamma[path])
        changed = m * pub_mean < 0
        return {"quantity": path, "mean": num(m), "sign_changed": changed,
                "remaining_larger_in_size": (abs(m) > abs(pub_mean)) if changed else None,
                "share_left": num(m / pub_mean) if established else None}

    tests = {}
    tests["start"] = {"quantity": "gamma_pub", "n": n, "mean": num(pub_mean), "p_raw": pvalue(start["test"]), "established": established,
                      "code": start["code"]}
    tests["main_family"] = {
        "holm_over": 2,
        "p1": {"quantity": "p1", "mean": num(p1["mean"]), "p_raw": pvalue(p1["test"]), "p_holm": num(p1["holm"]), "code": p1["code"],
               "remaining": remaining("gamma_joint")},
        "p2": {"quantities": ["p2_level1", "p2_level3"], "means": [num(m) for m in p2["means"]],
               "p_raw_levels": [pvalue(x) for x in p2["tests"]], "different_signs": p2["different_signs"], "p_raw": num(p2["raw"]),
               "p_holm": num(p2["holm"]), "code": p2["code"], "remaining": {"1": remaining("gamma_1"), "3": remaining("gamma_3")}},
    }

    # ---- second family (Holm over four), opened only if the start is established and P1 and P2 are both "smaller"
    part_means = [avg(contrast[x]) for x in P3_PARTS]
    loss_mean, levels_mean, equiv_mean = avg(contrast["loss"]), avg(contrast["levels"]), avg(contrast["equiv"])
    not_positive = any(m <= 0 for m in part_means)
    second = {"open": second_open, "closed_because": closed_because, "holm_over": 4}
    second["p3"] = {"parts": list(P3_PARTS), "means": [num(m) for m in part_means], "any_mean_not_positive": not_positive,
                    "p_raw_parts": None, "p_raw": None, "p_holm": None, "code": "not tested"}
    second["loss"] = {"quantity": "loss", "mean": num(loss_mean), "p_raw": None, "p_holm": None, "code": "not tested"}
    second["levels"] = {"quantity": "levels", "mean": num(levels_mean), "p_raw": None, "p_holm": None, "code": "not tested"}
    second["equiv"] = {"quantity": "equiv", "mean": num(equiv_mean), "tested": False, "pairs": p3c["pairs"],
                       "pairs_without_match": p3c["without_match"], "p_lower": None, "p_upper": None, "p_raw": None, "p_in_holm": None,
                       "p_holm": None, "code": "not tested" if matched else unmatched_code}
    equiv = None
    if second_open:
        part_tests = [flip_two_sided(col(contrast[x])) for x in P3_PARTS]
        p3_raw = Fraction(1) if not_positive else max(x["p"] for x in part_tests)   # "1 if any observed mean is not positive"
        loss_test, levels_test = flip_two_sided(col(contrast["loss"])), flip_two_sided(col(contrast["levels"]))
        if matched:
            equiv = equiv_test(col(contrast["equiv"]))
        equiv_raw = equiv["p"] if matched else Fraction(1)                     # not tested: it enters Holm over four with p = 1
        adjusted = holm([p3_raw, loss_test["p"], levels_test["p"], equiv_raw])
        second["p3"].update(p_raw_parts=[pvalue(x) for x in part_tests], p_raw=num(p3_raw), p_holm=num(adjusted[0]),
                            code="less than half left" if adjusted[0] < ALPHA else "not shown")
        second["loss"].update(p_raw=pvalue(loss_test), p_holm=num(adjusted[1]), code=direction_code([loss_mean], adjusted[1]))
        second["levels"].update(p_raw=pvalue(levels_test), p_holm=num(adjusted[2]),
                                code=("differed" if abs(levels_mean) >= LIMIT else "differed, below the limit") if adjusted[2] < ALPHA else "not shown")
        second["equiv"].update(p_in_holm=num(equiv_raw), p_holm=num(adjusted[3]))
        if matched:
            second["equiv"].update(tested=True, p_lower=pvalue(equiv["lower"]), p_upper=pvalue(equiv["upper"]), p_raw=num(equiv["p"]),
                                   code="within" if adjusted[3] < ALPHA else "not shown")
    second["loss"]["sentence"] = LOSS_SENTENCES[second["loss"]["code"]]
    second["loss"]["remaining"] = remaining("gamma_gce")
    tests["second_family"] = second

    # ---- companions of EQUIV (descriptive) and the numbers of the Amount clause
    eq = col(contrast["equiv"])
    low90, high90, rank = flip_interval(eq)
    inside = low90 is not None and low90 > -float(LIMIT) and high90 < float(LIMIT)
    shifted = shifted_sign_tests(eq)
    companions = {
        "above_plus_limit": sum(1 for v in eq if v > LIMIT), "below_minus_limit": sum(1 for v in eq if v < -LIMIT),
        "exactly_plus_limit": sum(1 for v in eq if v == LIMIT), "exactly_minus_limit": sum(1 for v in eq if v == -LIMIT),
        "strictly_between": sum(1 for v in eq if -LIMIT < v < LIMIT),
        "interval_90_flip": {"low": low90, "high": high90, "unbounded": low90 is None, "rank": rank, "inside_margin": inside,
                             "consistent_with_raw_p": (inside == (equiv["p"] < ALPHA)) if equiv is not None else None},
        "shifted_sign_tests": None,
        "shifted_sign_tests_note": "printed only while the second family is open and EQUIV is tested (Section 6)",
        "share_of_gamma_pub": None,
        "share_note": "given only if the start is established (Section 7)",
        "margin_more_than_half_of_gamma_pub": bool(established and LIMIT <= pub_mean < 1),
        "with_and_without_affected_sets": None,
    }
    if equiv is not None:
        companions["shifted_sign_tests"] = {name: {"sets": x["sets"], "left_out": x["left_out"], "count": x["count"], "p": num(x["p"])}
                                            for name, x in shifted.items()}
    if established:
        ratio = boot.ratio_interval(col(gamma["gamma_matched"]), col(gamma["gamma_pub"]))
        companions["share_of_gamma_pub"] = {"ratio": num(avg(gamma["gamma_matched"]) / pub_mean),
                                            "bootstrap_95": None if ratio is None else {"low": ratio[0], "high": ratio[1]}}
    if affected:
        reduced = None
        if unaffected:
            interval = boot.interval(col(contrast["equiv"], unaffected))
            reduced = {"n": len(unaffected), "mean": num(avg(contrast["equiv"], unaffected)), "bootstrap_95": {"low": interval[0], "high": interval[1]}}
        companions["with_and_without_affected_sets"] = {
            "affected_data_sets": affected,
            "all": {"n": n, "mean": num(equiv_mean), "bootstrap_95": contrasts_out["equiv"]["bootstrap_95"]},
            "without_affected": reduced,
            "note": None if unaffected else "every data set is affected; no reduced estimate exists"}
    tests["equiv_companions"] = companions

    # ---- Reversal (secondary): Γ_1 or Γ_3 with a mean <= -0.5 and p < .05, Holm over the two
    level_tests = [flip_two_sided(col(gamma["gamma_%d" % level])) for level in LEVELS]
    level_holm = holm([x["p"] for x in level_tests])
    reversal = {"holm_over": 2, "levels": {}, "clause_levels": []}
    for i, level in enumerate(LEVELS):
        m = avg(gamma["gamma_%d" % level])
        negative = bool(m <= -LIMIT and level_holm[i] < ALPHA)
        reversal["levels"][str(level)] = {"quantity": "gamma_%d" % level, "mean": num(m), "p_raw": pvalue(level_tests[i]),
                                          "p_holm": num(level_holm[i]), "negative": negative}
        if negative:
            reversal["clause_levels"].append(level)
    tests["reversal"] = reversal

    # ---- Exact match (secondary): a difference of at least 0.5 points in size with p < .05 (paired, uncorrected)
    exact = {"levels": {}, "clause_level": None}
    exact_levels = []
    for level in LEVELS:
        name = "exact_minus_main_%d" % level
        test, m = flip_two_sided(col(contrast[name])), avg(contrast[name])
        differs = bool(abs(m) >= LIMIT and test["p"] < ALPHA)
        exact["levels"][str(level)] = {"quantity": name, "mean": num(m), "p_raw": pvalue(test), "exact_match_differs": differs}
        if differs:
            exact_levels.append(str(level))
    if exact_levels:
        exact["clause_level"] = " and ".join(exact_levels)
    tests["exact_match"] = exact

    # ---- P1 without the data sets with a one-class network (Section 6, beside the main result; Section 8)
    excluded = [d for d in order if collected[d]["one_class"]]
    kept = [d for d in order if not collected[d]["one_class"]]
    sensitivity = {
        "rule": "a data set leaves if any evaluation run of the six rules after joint search or at a target level (assignments joint, "
                "target1, target3; clean and sym20; every split and seed) predicts one class only (test.top_share = 1); an assignment that "
                "got a substitute and a score replaced by the class shares never cause an exclusion",
        "decided_from": "selection.json (roles, substitutes) and runs.jsonl (test.top_share, replaced)",
        "excluded_data_sets": excluded, "n_excluded": len(excluded), "n_remaining": len(kept),
        "triggers": {d: {"assignments": len(collected[d]["one_class"]), "first": collected[d]["one_class"][:5]} for d in excluded},
        "start": None, "p1": None, "p2": None, "reason_not_computed": None,
    }
    if not kept:
        sensitivity["reason_not_computed"] = "every data set has an evaluation run that predicts one class only; no data set is left"
    else:
        reduced = fam if not excluded else family(gamma, contrast, kept)
        interval = boot.interval(col(contrast["p1"], kept))
        sensitivity["start"] = {"mean": num(reduced["start"]["mean"]), "p_raw": pvalue(reduced["start"]["test"]), "code": reduced["start"]["code"]}
        sensitivity["p1"] = {"mean": num(reduced["p1"]["mean"]), "bootstrap_95": {"low": interval[0], "high": interval[1]},
                             "p_raw": pvalue(reduced["p1"]["test"]), "p_holm": num(reduced["p1"]["holm"]), "code": reduced["p1"]["code"]}
        sensitivity["p2"] = {"means": [num(m) for m in reduced["p2"]["means"]], "p_raw_levels": [pvalue(x) for x in reduced["p2"]["tests"]],
                             "different_signs": reduced["p2"]["different_signs"], "p_raw": num(reduced["p2"]["raw"]),
                             "p_holm": num(reduced["p2"]["holm"]), "code": reduced["p2"]["code"]}
    tests["p1_sensitivity"] = sensitivity

    # ---- hit rates and the largest deviation from the target (Section 7, "Rules for every result"; Section 9)
    target_hits = {}
    for level in LEVELS:
        target_hits[str(level)] = {}
        for cond in MAIN_CONDITIONS:
            rows = {}
            for rule in SIX + ("all_six_rules",):
                acc = {"assigned": 0, "hits": 0, "far": 0, "no_usable_run": 0}
                largest = None
                for d in order:
                    for r in (SIX if rule == "all_six_rules" else (rule,)):
                        h = collected[d]["hits"][(level, cond, r)]
                        for name in acc:
                            acc[name] += h[name]
                        if h["largest_deviation"] is not None and (largest is None or h["largest_deviation"] > largest):
                            largest = h["largest_deviation"]
                acc["hit_share"] = num(Fraction(acc["hits"], acc["assigned"]))
                acc["largest_deviation_percent"] = None if largest is None else float(largest * 100)
                rows[rule] = acc
            target_hits[str(level)][cond] = rows
    tests["target_hits"] = target_hits

    # ---- p-values and sign tests that stand beside the estimates (Section 6, "Assumptions")
    closed_note = "not printed: the second family is closed (Section 6)"
    for name in paths_out:
        if name == "gamma_pub":
            note, show = "the start test", True
        elif name in ("gamma_joint", "gamma_1", "gamma_3"):
            note, show = "raw sign-flip p against zero; it carries no claim", True
        elif name == "gamma_gce":
            note, show = ("raw sign-flip p against zero; it carries no claim", True) if second_open else (closed_note, False)
        else:
            note, show = "printed without a p-value (Section 6)", False
        paths_out[name]["p_raw"] = pvalue(flip_two_sided(col(gamma[name]))) if show else None
        paths_out[name]["p_raw_note"] = note
    signs = sign_test(col(gamma["gamma_pub"]))
    paths_out["gamma_pub"]["sign_test"] = {"positive": signs["positive"], "negative": signs["negative"], "zeros": signs["zeros"], "p": num(signs["p"])}
    for name in contrasts_out:
        if name in ("p1", "p2_level1", "p2_level3"):
            note, show_p, show_sign = "raw sign-flip p; the Holm p of the claim is in tests.main_family", True, True
        elif name in P3_PARTS or name in ("loss", "levels"):
            note, show_p, show_sign = ("raw sign-flip p; the Holm p of the claim is in tests.second_family", True, True) if second_open else (closed_note, False, False)
        elif name == "equiv":
            note, show_p, show_sign = "EQUIV has two one-sided p-values (tests.second_family.equiv); the shifted sign tests take the place of the sign test", False, False
        elif name.startswith("exact_minus_main"):
            note, show_p, show_sign = "raw sign-flip p (paired, uncorrected), used by the exact-match rule of Section 7", True, False
        else:
            note, show_p, show_sign = "descriptive: printed without a p-value", False, False
        contrasts_out[name]["p_raw"] = pvalue(flip_two_sided(col(contrast[name]))) if show_p else None
        contrasts_out[name]["p_raw_note"] = note
        if show_sign:
            signs = sign_test(col(contrast[name]))
            contrasts_out[name]["sign_test"] = {"positive": signs["positive"], "negative": signs["negative"], "zeros": signs["zeros"], "p": num(signs["p"])}
        else:
            contrasts_out[name]["sign_test"] = None

    # ---- the claim that a quantity belongs to, repeated in its block: raw p, Holm p and coded outcome as in `tests`
    claims = {"p1": ("P1", tests["main_family"]["p1"]), "p2_level1": ("P2", tests["main_family"]["p2"]),
              "p2_level3": ("P2", tests["main_family"]["p2"]), "loss": ("Loss", second["loss"]), "levels": ("Levels", second["levels"]),
              "equiv": ("EQUIV", second["equiv"])}
    for name in P3_PARTS:
        claims[name] = ("P3", second["p3"])
    for name, block in contrasts_out.items():
        if name in claims:
            claim, source = claims[name]
            block["claim"] = {"name": claim, "p_raw": source["p_raw"], "p_holm": source["p_holm"], "code": source["code"]}
        elif name.startswith("exact_minus_main"):
            source = exact["levels"][name[-1]]
            block["claim"] = {"name": "Exact match", "p_raw": source["p_raw"], "p_holm": None,
                              "code": "differs" if source["exact_match_differs"] else "does not differ"}
        else:
            block["claim"] = None
    for name, block in paths_out.items():
        block["claim"] = None
    paths_out["gamma_pub"]["claim"] = {"name": "Start", "p_raw": tests["start"]["p_raw"], "p_holm": None, "code": tests["start"]["code"]}
    for level in LEVELS:
        source = reversal["levels"][str(level)]
        paths_out["gamma_%d" % level]["claim"] = {"name": "Reversal", "p_raw": source["p_raw"], "p_holm": source["p_holm"],
                                                  "code": "negative" if source["negative"] else "not negative"}

    accuracy_out = {}
    for arm, rule in NEEDED:
        accuracy_out.setdefault(arm, {})[rule] = {cond: {d: num(collected[d]["accuracy"][(arm, rule, cond)]) for d in order} for cond in MAIN_CONDITIONS}

    result = {"counts": counts_out, "accuracy": accuracy_out, "paths": paths_out, "contrasts": contrasts_out, "tests": tests}
    result["clauses"] = clauses(result)
    result["not_computed"] = list(NOT_COMPUTED)
    return result


def clauses(r):
    """the fixed list of clauses of Section 7: every clause is printed in every case, and no clause replaces another one"""
    t, paths, cons, counts = r["tests"], r["paths"], r["contrasts"], r["counts"]
    second, companions = t["second_family"], t["equiv_companions"]

    def est(block):
        return "%.2f points (95%% bootstrap interval %.2f to %.2f)" % (block["mean"]["float"], block["bootstrap_95"]["low"], block["bootstrap_95"]["high"])

    def p_of(x):
        return "%.3g" % x["float"]

    def addition(rem):
        if not rem["sign_changed"]:
            return ""
        return (" Observed, not tested: the sign changed, and in absolute size the remaining value is %s the published interaction."
                % ("larger than" if rem["remaining_larger_in_size"] else "not larger than"))

    def share(rem):
        return "" if rem["share_left"] is None else " Share that is left: %.2f of the published interaction." % rem["share_left"]["float"]

    out = []
    start = t["start"]
    out.append({"clause": "Start", "code": start["code"],
                "text": "Γ_pub = %s; exact two-sided sign-flip p = %s: %s." % (est(paths["gamma_pub"]), p_of(start["p_raw"]), start["code"])})
    p1 = t["main_family"]["p1"]
    out.append({"clause": "P1", "code": p1["code"],
                "text": "After joint search the interaction was %s. Difference Γ_pub − Γ_joint = %s; raw p = %s, Holm p = %s. Remaining value "
                        "Γ_joint = %s.%s%s" % (PHRASE[p1["code"]], est(cons["p1"]), p_of(p1["p_raw"]), p_of(p1["p_holm"]), est(paths["gamma_joint"]),
                                               share(p1["remaining"]), addition(p1["remaining"]))})
    p2 = t["main_family"]["p2"]
    text = ("With every rule tuned toward the same target decay the interaction was %s (level 1 and level 3 together). Differences: "
            "Γ_pub − Γ_1 = %s, Γ_pub − Γ_3 = %s; raw p = %s (the larger of %s and %s), Holm p = %s. Remaining values: Γ_1 = %s, Γ_3 = %s."
            % (PHRASE[p2["code"]], est(cons["p2_level1"]), est(cons["p2_level3"]), p_of(p2["p_raw"]), p_of(p2["p_raw_levels"][0]),
               p_of(p2["p_raw_levels"][1]), p_of(p2["p_holm"]), est(paths["gamma_1"]), est(paths["gamma_3"])))
    for level in LEVELS:
        rem = p2["remaining"][str(level)]
        if rem["share_left"] is not None:
            text += " Share that is left at level %d: %.2f." % (level, rem["share_left"]["float"])
        if rem["sign_changed"]:
            text += " Level %d:%s" % (level, addition(rem))
    if p2["different_signs"]:
        text += " The two levels point in opposite directions, and no common direction is claimed."
    out.append({"clause": "P2", "code": p2["code"], "text": text})
    reduction = ("smaller", "smaller, below the limit")
    applies = (not start["established"]) and (p1["code"] in reduction or p2["code"] in reduction)
    out.append({"clause": "Condition", "code": "applies" if applies else "does not apply",
                "text": CONDITION_SENTENCE if applies else "Does not apply (the start is established, or neither P1 nor P2 is \"smaller\")."})
    p3 = second["p3"]
    parts = "; ".join("%s = %s" % (cons[x]["label"], est(cons[x])) for x in P3_PARTS)
    if p3["code"] == "less than half left":
        text = "At both levels less than half of the published interaction is left, in both directions (Holm p = %s)." % p_of(p3["p_holm"])
    elif p3["code"] == "not shown":
        text = ("It was not shown that less than half is left at both levels in both directions (Holm p = %s), which is no evidence that "
                "half or more of the published interaction is left." % p_of(p3["p_holm"]))
    else:
        text = "Not tested, because the start, P1 and P2 were not all shown."
    out.append({"clause": "P3", "code": p3["code"], "text": text + " The four parts, as estimates without inference: " + parts + "."})
    loss = second["loss"]
    text = "%s Difference Γ_pub − Γ_GCE = %s. Remaining value Γ_GCE = %s." % (loss["sentence"], est(cons["loss"]), est(paths["gamma_gce"]))
    if loss["p_holm"] is not None:
        text += " Raw p = %s, Holm p = %s." % (p_of(loss["p_raw"]), p_of(loss["p_holm"]))
    out.append({"clause": "Loss", "code": loss["code"], "text": text + share(loss["remaining"]) + addition(loss["remaining"])})
    levels = second["levels"]
    text = {"differed": "The interaction differed between the two levels.",
            "differed, below the limit": "The interaction differed between the two levels, but the observed mean is below the limit of 0.50 points.",
            "not shown": "A difference between the two levels was not shown, which is no evidence that the interaction was the same at both levels.",
            "not tested": "Not tested, because the start, P1 and P2 were not all shown."}[levels["code"]]
    text += " Difference Γ_1 − Γ_3 = %s." % est(cons["levels"])
    if levels["p_holm"] is not None:
        text += " Raw p = %s, Holm p = %s." % (p_of(levels["p_raw"]), p_of(levels["p_holm"]))
    out.append({"clause": "Levels", "code": levels["code"], "text": text})
    equiv, p3counts = second["equiv"], counts["program3"]
    if equiv["code"] == "within":
        text = ("With every rule replaced by the constant that delivers that rule's own total decay in the same run, the mean interaction "
                "over the data sets stayed within 0.5 points of the published one.")
    elif equiv["code"] == "not shown":
        text = ("It was not shown that, with every rule replaced by the constant that delivers that rule's own total decay in the same run, "
                "the mean interaction over the data sets stays within 0.5 points of the published one; this is no evidence that it differs "
                "from the published one by more than 0.5 points.")
    elif equiv["code"] == "not tested":
        text = "Not tested, because the start, P1 and P2 were not all shown."
    else:
        text = equiv["code"][0].upper() + equiv["code"][1:] + "."
        if not second["open"]:
            text += " The second family is closed as well, because the start, P1 and P2 were not all shown."
    text += " Mean of Γ_pub − Γ_matched = %s; Γ_matched alone = %s." % (est(cons["equiv"]), est(paths["gamma_matched"]))
    if equiv["p_raw"] is not None:
        text += (" One-sided sign-flip p of \"mean > −0.5\" = %s and of \"mean < 0.5\" = %s; raw p = %s, Holm p = %s."
                 % (p_of(equiv["p_lower"]), p_of(equiv["p_upper"]), p_of(equiv["p_raw"]), p_of(equiv["p_holm"])))
    text += (" Per-set differences: smallest %.2f, median %.2f, largest %.2f; %d sets above +0.5, %d below −0.5, %d exactly at +0.5, "
             "%d exactly at −0.5." % (cons["equiv"]["min"]["float"], cons["equiv"]["median"]["float"], cons["equiv"]["max"]["float"],
                                      companions["above_plus_limit"], companions["below_minus_limit"], companions["exactly_plus_limit"],
                                      companions["exactly_minus_limit"]))
    text += (" Program 3: %d pairs, %d real matches, %d substitutes, %d pairs with a replaced score (%d pairs without a match)."
             % (p3counts["pairs"], p3counts["real_matches"], p3counts["substitutes"], p3counts["replaced_scores"], p3counts["without_match"]))
    interval = companions["interval_90_flip"]
    if interval["unbounded"]:
        text += " 90% interval by inverting the sign-flip test: unbounded (fewer than five data sets)."
    else:
        text += (" 90%% interval by inverting the sign-flip test: %.4f to %.4f (it agrees with the raw p-value of EQUIV, not with the "
                 "Holm-adjusted one)." % (interval["low"], interval["high"]))
    if companions["shifted_sign_tests"] is not None:
        s = companions["shifted_sign_tests"]
        text += (" Shifted sign tests: p of \"median > −0.5\" = %s (%d of %d sets above), p of \"median < 0.5\" = %s (%d of %d sets below). %s"
                 % (p_of(s["median_above_minus_limit"]["p"]), s["median_above_minus_limit"]["count"], s["median_above_minus_limit"]["sets"],
                    p_of(s["median_below_plus_limit"]["p"]), s["median_below_plus_limit"]["count"], s["median_below_plus_limit"]["sets"],
                    SHIFTED_SENTENCE))
    if companions["share_of_gamma_pub"] is not None:
        s = companions["share_of_gamma_pub"]
        text += " Share Γ_matched / Γ_pub = %.2f" % s["ratio"]["float"]
        text += "." if s["bootstrap_95"] is None else " (paired 95%% bootstrap interval %.2f to %.2f)." % (s["bootstrap_95"]["low"], s["bootstrap_95"]["high"])
    if companions["margin_more_than_half_of_gamma_pub"]:
        text += " The margin is more than half of the published interaction."
    both = companions["with_and_without_affected_sets"]
    if both is not None:
        if both["without_affected"] is None:
            text += " Every data set is affected by a pair without a match; no reduced estimate exists."
        else:
            text += (" Without the %d affected sets the mean of Γ_pub − Γ_matched is %.2f points (95%% bootstrap interval %.2f to %.2f, "
                     "%d sets), as a description." % (len(both["affected_data_sets"]), both["without_affected"]["mean"]["float"],
                                                      both["without_affected"]["bootstrap_95"]["low"],
                                                      both["without_affected"]["bootstrap_95"]["high"], both["without_affected"]["n"]))
    text += " Γ_frozen = %s. %s %s %s" % (est(paths["gamma_frozen"]), FROZEN_SENTENCE, MARGIN_SENTENCE, MODEL_SENTENCE)
    out.append({"clause": "Amount (EQUIV)", "code": equiv["code"], "text": text})
    reversal = t["reversal"]
    if reversal["clause_levels"]:
        text = " ".join("At level %d the interaction was negative (mean %.2f points, Holm p = %s)."
                        % (level, reversal["levels"][str(level)]["mean"]["float"], p_of(reversal["levels"][str(level)]["p_holm"]))
                        for level in reversal["clause_levels"])
    else:
        text = "Not added: neither Γ_1 nor Γ_3 has a mean of −0.5 points or less with p < .05 (Holm over the two)."
    out.append({"clause": "Reversal (secondary)", "code": "added" if reversal["clause_levels"] else "not added", "text": text})
    exact = t["exact_match"]
    if exact["clause_level"] is not None:
        text = EXACT_SENTENCE % exact["clause_level"]
    else:
        text = "Not added: at neither level the interaction of the exact-match arm differs from the main path by at least 0.5 points with p < .05."
    text += " " + " ".join("Level %s: Γ_exact − Γ = %.2f points, raw p = %s." % (level, x["mean"]["float"], p_of(x["p_raw"]))
                           for level, x in exact["levels"].items())
    out.append({"clause": "Exact match (secondary)", "code": "added" if exact["clause_level"] is not None else "not added", "text": text})
    return out


# ---------------------------------------------------------------------------------------------- output
def build_result(collected, order, info):
    order = list(order)
    result = {
        "schema": SCHEMA,
        "program": {"file": "analyze2.py", "sha256": sha256_hex(read_bytes(os.path.abspath(__file__))), "written_from": SOURCE,
                    "part": PART, "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                    "python": sys.version.split()[0], "numpy": np.__version__},
        "protocol": {"change_id": CHANGE_ID, "version": PROTOCOL_VERSION, "sections": "5, 6, 7, 4.12, 10, Appendix A.8; Section 17, \"Two analyses\""},
        "input": info,
        "design": {
            "data_sets": [{"key": d, "position": i, "openml_id": int(d[1:]) if d[:1] == "d" and d[1:].isdigit() else None} for i, d in enumerate(order)],
            "splits": list(SPLITS), "seeds": list(SEEDS), "conditions": list(MAIN_CONDITIONS), "controllers": list(CONTROLLERS),
            "baselines": list(BASELINES), "unit": "accuracy points (100 x correct test rows / test rows)",
            "alpha": frac(ALPHA), "limit_points": frac(LIMIT),
            "bootstrap": {"seed": BOOT_SEED, "resamples": BOOT_N, "percentiles": [2.5, 97.5],
                          "table": "numpy.random.default_rng(seed).integers(0, n, size=(resamples, n)); numpy.percentile, linear"},
        },
    }
    result.update(analyse(collected, order))
    return result


def report(r):
    """the same numbers as analysis2.json, for reading"""
    t, paths, cons, counts = r["tests"], r["paths"], r["contrasts"], r["counts"]
    out = []
    w = out.append

    def interval(block):
        return "%.4f to %.4f" % (block["bootstrap_95"]["low"], block["bootstrap_95"]["high"])

    def pv(x):
        return "not printed" if x is None else "%.6g (%s)" % (x["float"], x["fraction"])

    w("# F06-MC-010, Part A: second analysis (protocol Section 17, \"Two analyses\")")
    w("")
    w("Date/time: %s" % r["program"]["generated_at"])
    w("Tool: analyze2.py (independent second analysis of protocol version %s)" % r["protocol"]["version"])
    w("Program written from: %s" % r["program"]["written_from"])
    w("Part: %s" % r["program"]["part"])
    w("")
    w("Program sha256: `%s`. Python %s, NumPy %s." % (r["program"]["sha256"], r["program"]["python"], r["program"]["numpy"]))
    w("Run folder: `%s`; start record sha256 `%s`." % (r["input"]["run"], r["input"]["start_sha256"]))
    w("Cells: %d expected, %d present, %d read (clean and sym20, main setting). Entries of `cells/` that the design does not name: %d."
      % (r["input"]["cells_expected"], r["input"]["cells_present"], r["input"]["cells_read"], len(r["input"]["unexpected_entries"])))
    w("")
    w("All values are accuracy points on the clean test labels. The value of a data set is the mean over its three splits and three seeds.")
    w("p-values are exact (count of sign patterns / 2^n); every p-value is labelled raw or Holm. Intervals: 95% percentile bootstrap,")
    w("20,000 resamples of the data sets, seed 580000 (this program's own table).")
    w("")
    w("## Counts")
    w("")
    w("Data sets: %d. Main cells read: %d. Assignments read: %d. Distinct runs read: %d."
      % (counts["data_sets"], counts["main_cells"], counts["assignments_read"], counts["distinct_runs_read"]))
    w("")
    w("| Arm | Condition | Assignments | Distinct runs | Substitutes | Replaced scores | Class shares | One class predicted |")
    w("|---|---|---:|---:|---:|---:|---:|---:|")
    for arm, by_condition in counts["by_arm_and_condition"].items():
        for cond, c in by_condition.items():
            w("| %s | %s | %d | %d | %d | %d | %d | %d |" % (arm, cond, c["assignments"], c["distinct_runs"], c["substitutes"], c["replaced_scores"],
                                                        c["class_shares"], c["one_class"]))
    w("")
    p3 = counts["program3"]
    w("Program 3 (amount-matched constant replay), both main conditions: %d pairs; %d real matches (assignments that are no substitute); "
      "%d substitutes; %d pairs with a replaced score (online %d, program %d; %d of them are substitutes as well); %d pairs without a match; "
      "%d pairs that are a real match with both scores from their own networks. Affected data sets: %s."
      % (p3["pairs"], p3["real_matches"], p3["substitutes"], p3["replaced_scores"], p3["replaced_online"], p3["replaced_program"],
         p3["substitute_and_replaced"], p3["without_match"], p3["real_matches_with_own_scores"], ", ".join(p3["affected_data_sets"]) or "none"))
    for level, e in counts["exact_match"].items():
        w("Exact-match arm, level %s: %d assignments, %d actual replays, %d substitutes %s, %d replaced scores."
          % (level, e["assignments"], e["actual_replays"], e["substitutes"], json.dumps(e["substitute_reasons"], sort_keys=True), e["replaced_scores"]))
    w("")
    w("## Interactions")
    w("")
    w("| Interaction | n | Mean | 95% bootstrap interval | Raw sign-flip p against zero | Positive / negative / zero | Smallest | Largest | Noise part | Clean part |")
    w("|---|---:|---:|---|---|---|---:|---:|---:|---:|")
    for name, b in paths.items():
        w("| %s (`%s`) | %d | %.4f | %s | %s | %d / %d / %d | %.4f | %.4f | %.4f | %.4f |"
          % (b["label"], name, b["n"], b["mean"]["float"], interval(b), pv(b["p_raw"]), b["n_positive"], b["n_negative"], b["n_zero"],
             b["min"]["float"], b["max"]["float"], b["noise_part_mean"]["float"], b["clean_part_mean"]["float"]))
    w("")
    w("Only the p-value of Γ_pub is a test (the start); the other raw p-values carry no claim. Γ_matched, Γ_frozen and the exact-match")
    w("interactions are printed without a p-value; Γ_GCE has one only while the second family is open.")
    w("")
    w("## Contrasts")
    w("")
    w("| Contrast | n | Mean | 95% bootstrap interval | Lower end above 0.5 | Raw sign-flip p | Sign test without zeros (p) | Positive / negative / zero | Smallest | Largest |")
    w("|---|---:|---:|---|---|---|---|---|---:|---:|")
    for name, b in cons.items():
        sign = "not printed" if b["sign_test"] is None else "%.6g" % b["sign_test"]["p"]["float"]
        w("| %s (`%s`) | %d | %.4f | %s | %s | %s | %s | %d / %d / %d | %.4f | %.4f |"
          % (b["label"], name, b["n"], b["mean"]["float"], interval(b), "yes" if b["lower_end_exceeds_limit"] else "no", pv(b["p_raw"]), sign,
             b["n_positive"], b["n_negative"], b["n_zero"], b["min"]["float"], b["max"]["float"]))
    w("")
    w("## Tests")
    w("")
    s = t["start"]
    w("**Start.** Γ_pub: mean %.4f, raw p = %s; result: %s." % (s["mean"]["float"], pv(s["p_raw"]), s["code"]))
    w("")
    m = t["main_family"]
    w("**Main family (Holm over two).**")
    w("")
    w("- P1 (Γ_pub − Γ_joint): mean %.4f; raw p = %s; Holm p = %s; result: %s." % (m["p1"]["mean"]["float"], pv(m["p1"]["p_raw"]), pv(m["p1"]["p_holm"]), m["p1"]["code"]))
    w("- P2 (Γ_pub − Γ_1, Γ_pub − Γ_3): means %.4f and %.4f; raw p of the levels = %s and %s; means of different signs: %s; raw p = %s; Holm p = %s; result: %s."
      % (m["p2"]["means"][0]["float"], m["p2"]["means"][1]["float"], pv(m["p2"]["p_raw_levels"][0]), pv(m["p2"]["p_raw_levels"][1]),
         "yes" if m["p2"]["different_signs"] else "no", pv(m["p2"]["p_raw"]), pv(m["p2"]["p_holm"]), m["p2"]["code"]))
    w("")
    f = t["second_family"]
    w("**Second family (Holm over four): %s.**%s" % ("open" if f["open"] else "closed, not tested",
                                                   "" if f["open"] else " Reason: " + "; ".join(f["closed_because"]) + ". No p-value of its members is printed."))
    w("")
    w("- P3: means of the four parts %s; raw p of the parts = %s; raw p = %s; Holm p = %s; result: %s."
      % (", ".join("%.4f" % x["float"] for x in f["p3"]["means"]),
         "not printed" if f["p3"]["p_raw_parts"] is None else ", ".join("%.6g" % x["float"] for x in f["p3"]["p_raw_parts"]),
         pv(f["p3"]["p_raw"]), pv(f["p3"]["p_holm"]), f["p3"]["code"]))
    w("- Loss (Γ_pub − Γ_GCE): mean %.4f; raw p = %s; Holm p = %s; result: %s." % (f["loss"]["mean"]["float"], pv(f["loss"]["p_raw"]), pv(f["loss"]["p_holm"]), f["loss"]["code"]))
    w("- Levels (Γ_1 − Γ_3): mean %.4f; raw p = %s; Holm p = %s; result: %s." % (f["levels"]["mean"]["float"], pv(f["levels"]["p_raw"]), pv(f["levels"]["p_holm"]), f["levels"]["code"]))
    w("- EQUIV (Γ_pub − Γ_matched): mean %.4f; one-sided p of \"mean > −0.5\" = %s; of \"mean < 0.5\" = %s; raw p = %s; p in Holm = %s; Holm p = %s; result: %s."
      % (f["equiv"]["mean"]["float"], pv(f["equiv"]["p_lower"]), pv(f["equiv"]["p_upper"]), pv(f["equiv"]["p_raw"]), pv(f["equiv"]["p_in_holm"]),
         pv(f["equiv"]["p_holm"]), f["equiv"]["code"]))
    w("")
    c = t["equiv_companions"]
    w("**Companions of EQUIV (descriptive).** Sets above +0.5: %d; below −0.5: %d; exactly at +0.5: %d; exactly at −0.5: %d; strictly between: %d."
      % (c["above_plus_limit"], c["below_minus_limit"], c["exactly_plus_limit"], c["exactly_minus_limit"], c["strictly_between"]))
    i90 = c["interval_90_flip"]
    if i90["unbounded"]:
        w("90%% interval by inverting the sign-flip test: unbounded (rank %d)." % i90["rank"])
    else:
        w("90%% interval by inverting the sign-flip test: %.9f to %.9f (rank K + 1 = %d); inside the margin of ±0.5: %s; consistent with the raw p: %s."
          % (i90["low"], i90["high"], i90["rank"], "yes" if i90["inside_margin"] else "no",
             "not applicable" if i90["consistent_with_raw_p"] is None else "yes" if i90["consistent_with_raw_p"] else "NO"))
    if c["shifted_sign_tests"] is None:
        w("Shifted sign tests: not printed (%s)." % c["shifted_sign_tests_note"])
    else:
        for name, x in c["shifted_sign_tests"].items():
            w("Shifted sign test `%s`: %d of %d sets (%d left out at the bound); p = %s." % (name, x["count"], x["sets"], x["left_out"], pv(x["p"])))
    if c["share_of_gamma_pub"] is None:
        w("Share Γ_matched / Γ_pub: not given (%s)." % c["share_note"])
    else:
        x = c["share_of_gamma_pub"]
        w("Share Γ_matched / Γ_pub: %.4f; paired 95%% bootstrap interval %s." % (x["ratio"]["float"], "not available" if x["bootstrap_95"] is None
                                                                             else "%.4f to %.4f" % (x["bootstrap_95"]["low"], x["bootstrap_95"]["high"])))
    w("Margin more than half of the published interaction (start established and 0.5 <= mean Γ_pub < 1.0): %s."
      % ("yes" if c["margin_more_than_half_of_gamma_pub"] else "no"))
    w("")
    rv = t["reversal"]
    w("**Reversal (secondary, Holm over the two levels).** " + " ".join(
        "Level %s: mean %.4f, raw p = %s, Holm p = %s, negative: %s." % (level, x["mean"]["float"], pv(x["p_raw"]), pv(x["p_holm"]), "yes" if x["negative"] else "no")
        for level, x in rv["levels"].items()))
    w("")
    ex = t["exact_match"]
    w("**Exact match (secondary, uncorrected).** " + " ".join(
        "Level %s: Γ_exact − Γ = %.4f, raw p = %s, rule met: %s." % (level, x["mean"]["float"], pv(x["p_raw"]), "yes" if x["exact_match_differs"] else "no")
        for level, x in ex["levels"].items()))
    w("")
    sn = t["p1_sensitivity"]
    w("**P1 without the data sets with a one-class network (result-dependent sensitivity).** Excluded: %d (%s); remaining: %d."
      % (sn["n_excluded"], ", ".join(sn["excluded_data_sets"]) or "none", sn["n_remaining"]))
    if sn["p1"] is None:
        w("Not computed: %s." % sn["reason_not_computed"])
    else:
        w("P1: mean %.4f (95%% bootstrap interval %.4f to %.4f); raw p = %s; Holm p = %s (with P2 of the same sets: raw p = %s); result: %s."
          % (sn["p1"]["mean"]["float"], sn["p1"]["bootstrap_95"]["low"], sn["p1"]["bootstrap_95"]["high"], pv(sn["p1"]["p_raw"]), pv(sn["p1"]["p_holm"]),
             pv(sn["p2"]["p_raw"]), sn["p1"]["code"]))
    w("")
    w("**Hit rates of the tuning (description; hit: within 10% of the target; far: more than 25% off or no usable run).**")
    w("")
    w("| Level | Condition | Rule | Assigned | Hits | Far | No usable run | Largest deviation (%) |")
    w("|---|---|---|---:|---:|---:|---:|---:|")
    for level, by_condition in t["target_hits"].items():
        for cond, rows in by_condition.items():
            for rule, h in rows.items():
                w("| %s | %s | %s | %d | %d | %d | %d | %s |" % (level, cond, rule, h["assigned"], h["hits"], h["far"], h["no_usable_run"],
                                                            "none" if h["largest_deviation_percent"] is None else "%.4f" % h["largest_deviation_percent"]))
    w("")
    w("## Clauses (protocol Section 7)")
    w("")
    for x in r["clauses"]:
        w("- **%s** [%s]: %s" % (x["clause"], x["code"], x["text"]))
    w("")
    w("## Interactions of every data set")
    w("")
    names = list(paths)
    w("| Data set | " + " | ".join(paths[x]["label"] for x in names) + " |")
    w("|---|" + "---:|" * len(names))
    for d in paths[names[0]]["per_data_set"]:
        w("| %s | " % d + " | ".join("%.4f" % paths[x]["per_data_set"][d]["float"] for x in names) + " |")
    w("")
    w("## Not computed in this pass")
    w("")
    for x in r["not_computed"]:
        w("- " + x)
    return "\n".join(out) + "\n"


def run_analysis(run, out):
    began = time.time()
    run, out = os.path.realpath(run), os.path.realpath(out)
    if out == run or out.startswith(run + os.sep):
        raise Refuse("the output folder %s lies inside the run folder; the run folder is read only" % out)
    targets = {name: os.path.join(out, name) for name in ("analysis2.json", "analysis2.md")}
    for path in targets.values():
        if os.path.exists(path):
            raise Refuse("%s exists; an earlier result is never written over" % path)
    collected, info = read_run(run, DATASETS)
    print("read %d cells of %d data sets in %.1f s" % (info["cells_read"], len(DATASETS), time.time() - began), flush=True)
    result = build_result(collected, DATASETS, info)
    text = {"analysis2.json": json.dumps(result, indent=1, ensure_ascii=False, allow_nan=False) + "\n", "analysis2.md": report(result)}
    os.makedirs(out, exist_ok=True)
    for name, path in targets.items():
        with open(path, "x", encoding="utf-8", newline="\n") as f:
            f.write(text[name])
    t, c = result["tests"], result["counts"]
    for unit in info["unexpected_entries"]:
        print("WARNING: %s in cells/ is not a cell of the design and was not read" % unit.encode("ascii", "replace").decode("ascii"), file=sys.stderr, flush=True)
    if t["equiv_companions"]["interval_90_flip"]["consistent_with_raw_p"] is False:
        print("WARNING: the inverted 90% interval of EQUIV does not agree with its raw p-value", file=sys.stderr, flush=True)
    show = lambda x: "not printed" if x is None else "%.6g" % x["float"]
    print("data sets %d, assignments read %d, distinct runs read %d" % (c["data_sets"], c["assignments_read"], c["distinct_runs_read"]))
    print("program 3: pairs %d, real matches %d, substitutes %d, replaced scores %d, without a match %d"
          % tuple(c["program3"][x] for x in ("pairs", "real_matches", "substitutes", "replaced_scores", "without_match")))
    for name, block in result["paths"].items():
        print("%-22s mean %9.4f   interval %9.4f to %9.4f   raw p %s" % (name, block["mean"]["float"], block["bootstrap_95"]["low"],
                                                                         block["bootstrap_95"]["high"], show(block["p_raw"])))
    for name, block in result["contrasts"].items():
        print("%-22s mean %9.4f   interval %9.4f to %9.4f   raw p %s" % (name, block["mean"]["float"], block["bootstrap_95"]["low"],
                                                                         block["bootstrap_95"]["high"], show(block["p_raw"])))
    print("start: %s (raw p %s)" % (t["start"]["code"], show(t["start"]["p_raw"])))
    print("P1: %s (raw p %s, Holm p %s)" % (t["main_family"]["p1"]["code"], show(t["main_family"]["p1"]["p_raw"]), show(t["main_family"]["p1"]["p_holm"])))
    print("P2: %s (raw p %s, Holm p %s)" % (t["main_family"]["p2"]["code"], show(t["main_family"]["p2"]["p_raw"]), show(t["main_family"]["p2"]["p_holm"])))
    print("second family: %s" % ("open" if t["second_family"]["open"] else "closed"))
    for name in ("p3", "loss", "levels", "equiv"):
        print("%s: %s (Holm p %s)" % (name, t["second_family"][name]["code"], show(t["second_family"][name]["p_holm"])))
    print("reversal: levels %s; exact match: level %s" % (t["reversal"]["clause_levels"] or "none", t["exact_match"]["clause_level"] or "none"))
    print("P1 sensitivity: %d data sets excluded, %d remaining" % (t["p1_sensitivity"]["n_excluded"], t["p1_sensitivity"]["n_remaining"]))
    for name, path in targets.items():
        print("wrote %s  sha256 %s" % (path, sha256_hex(text[name].encode("utf-8"))))
    print("done in %.1f s" % (time.time() - began), flush=True)
    return 0


# ---------------------------------------------------------------------------------------------- self-test
def _brute_sums(values):
    """the sums of all 2^n sign patterns as exact fractions, without a common denominator"""
    return [sum(combo, Fraction(0)) for combo in product(*[(v, -v) for v in values])]


def _brute_subset_means(values):
    """the means of all non-empty subsets, sorted"""
    n, out = len(values), []
    for mask in range(1, 1 << n):
        chosen = [values[i] for i in range(n) if mask >> i & 1]
        out.append(sum(chosen, Fraction(0)) / len(chosen))
    return sorted(out)


def _invented_cells(key, correct_of, rows_of=lambda split: 1000):
    """the six main cells of an invented data set; correct_of(arm, rule, condition, split, seed) gives the correct test rows"""
    cells = {}
    for split in SPLITS:
        for cond in MAIN_CONDITIONS:
            roles, runs = {}, {}
            for arm, rule in NEEDED:
                for seed in SEEDS:
                    rid = "%s.%s.%d" % (arm, rule, seed)
                    roles["%s|%s|%d" % (arm, rule, seed)] = rid
                    runs[rid] = {"test": {"correct": correct_of(arm, rule, cond, split, seed), "n": rows_of(split), "top_share": 0.5},
                                 "replaced": False, "replace_reason": None}
            tuning = {"target%d|%s|%d" % (level, rule, seed): {"hit": seed != 2, "far": False, "ratio": 1.0 + 0.0625 * seed, "state": "reached"}
                      for level in LEVELS for rule in SIX for seed in SEEDS}
            cells[(split, cond)] = {"unit": "%s_s%d_%s" % (key, split, cond), "roles": roles, "substitutes": {}, "tuning": tuning, "runs": runs}
    return cells


def _direct_gamma(cells, arms):
    """Γ of an invented data set, straight from the definition of Section 5, without collect_data_set"""
    def accuracy(rule, cond):
        total = Fraction(0)
        for split in SPLITS:
            cell = cells[(split, cond)]
            for seed in SEEDS:
                test = cell["runs"][cell["roles"]["%s|%s|%d" % (arms[rule], rule, seed)]]["test"]
                total += Fraction(test["correct"], test["n"])
        return 100 * total / 9
    pairs = [(accuracy(c, "sym20") - accuracy(b, "sym20")) - (accuracy(c, "clean") - accuracy(b, "clean")) for c in CONTROLLERS for b in BASELINES]
    return sum(pairs, Fraction(0)) / 8


def selftest():
    began = time.time()
    results = []

    def check(name, bad):
        """bad: None if the check passed, otherwise the first case that failed"""
        results.append(bad is None)
        print("%s  %s%s" % ("PASS" if bad is None else "FAIL", name, "" if bad is None else "  [%s]" % bad), flush=True)

    rng = random.Random(20261222)

    def invented(n, kind):
        if kind == 0:                                                          # small denominators: zeros and ties
            return [Fraction(rng.randint(-6, 6), rng.choice((1, 2, 3, 4))) for _ in range(n)]
        if kind == 1:                                                          # mostly positive: small p-values
            return [Fraction(rng.randint(-1, 9), rng.choice((1, 2, 5))) for _ in range(n)]
        if kind == 2:                                                          # near the margin of EQUIV, at times exactly at +0.5 or -0.5
            return [Fraction(rng.randint(-12, 12), 20) for _ in range(n)]
        return [Fraction(rng.randint(-999, 999), rng.choice((7, 11, 13, 1000))) for _ in range(n)]

    samples = [[Fraction(0)] * 3, [Fraction(1, 2)] * 5, [Fraction(-1, 2)] * 6, [Fraction(3), Fraction(-3)], [Fraction(1, 3), Fraction(0), Fraction(-1, 3), Fraction(0)],
               [Fraction(1, 10)] * 7, [Fraction(-2, 5), Fraction(2, 5)] * 4, [Fraction(1, 4), Fraction(1, 5), Fraction(3, 10), Fraction(0), Fraction(-1, 10), Fraction(2, 5)]]
    for n in range(1, 13):
        for j in range(10 if n <= 8 else 5 if n <= 10 else 3):
            samples.append(invented(n, j % 4))

    # 1 to 3: the exact sign-flip counts against the enumeration of all sign patterns
    bad = {"two": None, "greater": None, "less": None, "equiv": None}
    for values in samples:
        sums, observed, patterns = _brute_sums(values), sum(values, Fraction(0)), 1 << len(values)
        want = sum(1 for s in sums if abs(s) >= abs(observed))
        got = flip_two_sided(values)
        if bad["two"] is None and (got["count"], got["patterns"], got["p"]) != (want, patterns, Fraction(want, patterns)):
            bad["two"] = "%s: count %d instead of %d" % ([str(v) for v in values], got["count"], want)
        want = sum(1 for s in sums if s >= observed)
        got = flip_greater(values)
        if bad["greater"] is None and (got["count"], got["p"]) != (want, Fraction(want, patterns)):
            bad["greater"] = "%s: count %d instead of %d" % ([str(v) for v in values], got["count"], want)
        want = sum(1 for s in sums if -s >= -observed)
        got = flip_less(values)
        if bad["less"] is None and (got["count"], got["p"]) != (want, Fraction(want, patterns)):
            bad["less"] = "%s: count %d instead of %d" % ([str(v) for v in values], got["count"], want)
        up, down = [v + Fraction(1, 2) for v in values], [Fraction(1, 2) - v for v in values]
        lower = sum(1 for s in _brute_sums(up) if s >= sum(up, Fraction(0)))
        upper = sum(1 for s in _brute_sums(down) if s >= sum(down, Fraction(0)))
        got = equiv_test(values)
        if bad["equiv"] is None and (got["lower"]["count"], got["upper"]["count"], got["p"]) != (lower, upper, Fraction(max(lower, upper), patterns)):
            bad["equiv"] = "%s: counts %d and %d instead of %d and %d" % ([str(v) for v in values], got["lower"]["count"], got["upper"]["count"], lower, upper)
    check("two-sided sign-flip count equals the enumeration of all sign patterns (n = 1 to 12, %d samples)" % len(samples), bad["two"])
    check("one-sided count of \"mean > 0\" equals the enumeration", bad["greater"])
    check("one-sided count of \"mean < 0\" equals the enumeration", bad["less"])
    check("EQUIV: both one-sided counts and the larger p equal the enumeration", bad["equiv"])

    # 4: the inverted 90% interval against the sorted means of all non-empty subsets, and against the two one-sided tests
    bad = {"ends": None, "inward": None, "definition": None, "agrees": None, "unbounded": None}
    for values in samples:
        n = len(values)
        low, high, rank = flip_interval(values)
        inside = low is not None and low > -0.5 and high < 0.5
        if bad["agrees"] is None and inside != (equiv_test(values)["p"] < ALPHA):
            bad["agrees"] = "%s: interval %r to %r, EQUIV p %s" % ([str(v) for v in values], low, high, equiv_test(values)["p"])
        if n < 5:
            if bad["unbounded"] is None and (low is not None or high is not None or rank >= 1):
                bad["unbounded"] = "%d values: %r to %r, rank %d" % (n, low, high, rank)
            continue
        means = _brute_subset_means(values)
        k = -((-(1 << n)) // 20) - 2                                           # K = ceil(.05 * 2^n) - 2, typed again
        want_low, want_high = means[k], means[len(means) - 1 - k]              # the (K + 1)-th smallest and the (K + 1)-th largest
        if bad["ends"] is None and (rank != k + 1 or abs(low - float(want_low)) > 1e-12 * max(1.0, abs(want_low)) or abs(high - float(want_high)) > 1e-12 * max(1.0, abs(want_high))):
            bad["ends"] = "%s: %r to %r instead of %s to %s" % ([str(v) for v in values], low, high, want_low, want_high)
        if bad["inward"] is None and not (Fraction(low) >= want_low and Fraction(high) <= want_high):
            bad["inward"] = "%s: %r to %r lies outside %s to %s" % ([str(v) for v in values], low, high, want_low, want_high)
        # "contains every shift for which neither one-sided sign-flip p-value of the values minus the shift is below .05"
        ok = flip_greater([v - want_low for v in values])["p"] >= ALPHA and flip_less([v - want_high for v in values])["p"] >= ALPHA
        below, above = [x for x in means if x < want_low], [x for x in means if x > want_high]
        if below:
            ok = ok and flip_greater([v - below[-1] for v in values])["p"] < ALPHA
        if above:
            ok = ok and flip_less([v - above[0] for v in values])["p"] < ALPHA
        if bad["definition"] is None and not ok:
            bad["definition"] = "%s: the ends %s and %s are not the last shifts that are not rejected" % ([str(v) for v in values], want_low, want_high)
    check("inverted interval: ends equal the (K + 1)-th smallest and largest subset mean (n = 5 to 12)", bad["ends"])
    check("inverted interval: the double ends lie inside the exact ends", bad["inward"])
    check("inverted interval: the exact ends are the last shifts that neither one-sided test rejects", bad["definition"])
    check("inverted interval inside (-0.5, 0.5) exactly when the raw p of EQUIV is below .05", bad["agrees"])
    check("inverted interval: unbounded with fewer than five values", bad["unbounded"])

    # 5: Holm on invented p-values
    F = Fraction
    cases = [([F(1, 100), F(4, 100)], [F(2, 100), F(4, 100)]), ([F(4, 100), F(1, 100)], [F(4, 100), F(2, 100)]),
             ([F(3, 100), F(3, 100)], [F(6, 100), F(6, 100)]), ([F(1, 2), F(9, 10)], [F(1), F(1)]),
             ([F(1, 100), F(2, 100), F(3, 100), F(4, 100)], [F(4, 100), F(6, 100), F(6, 100), F(6, 100)]),
             ([F(1), F(1, 1000), F(2, 1000), F(3, 1000)], [F(1), F(4, 1000), F(6, 1000), F(6, 1000)]),
             ([F(2, 256), F(2, 256), F(1), F(1, 256)], [F(6, 256), F(6, 256), F(1), F(4, 256)]),
             ([F(1, 80)], [F(1, 80)]), ([F(1, 80), F(1)], [F(1, 40), F(1)])]
    bad = None
    for ps, want in cases:
        if holm(ps) != want:
            bad = "%s gives %s instead of %s" % ([str(p) for p in ps], [str(p) for p in holm(ps)], [str(p) for p in want])
            break
    check("Holm: sorted p-values times m, m - 1, ..., 1, limited to 1, non-decreasing (%d invented families)" % len(cases), bad)

    # 6: sign tests against the enumeration of all outcomes
    bad = None
    for values in samples:
        signs = sign_test(values)
        m = signs["positive"] + signs["negative"]
        larger = max(signs["positive"], signs["negative"])
        outcomes = [sum(x) for x in product((0, 1), repeat=m)] if m <= 12 else None
        want = min(Fraction(1), Fraction(sum(1 for x in outcomes if x >= larger or x <= m - larger), 1 << m)) if larger * 2 != m else Fraction(1)
        if signs["p"] != want or signs["zeros"] != sum(1 for v in values if v == 0):
            bad = "%s: sign test %s instead of %s" % ([str(v) for v in values], signs["p"], want)
            break
        shifted = shifted_sign_tests(values)
        for name, bound, side in (("median_above_minus_limit", Fraction(-1, 2), 1), ("median_below_plus_limit", Fraction(1, 2), -1)):
            rest = [v for v in values if v != bound]
            count = sum(1 for v in rest if (v - bound) * side > 0)
            want = Fraction(sum(1 for x in product((0, 1), repeat=len(rest)) if sum(x) >= count), 1 << len(rest))
            if (shifted[name]["sets"], shifted[name]["count"], shifted[name]["p"]) != (len(rest), count, want):
                bad = "%s: %s gives %s instead of %s" % ([str(v) for v in values], name, shifted[name]["p"], want)
        if bad:
            break
    check("sign test without zeros and the two shifted sign tests equal the enumeration of all outcomes", bad)

    # 7: 28 values, where the counts are known in closed form
    bad = None
    ones = [Fraction(1)] * 28
    tail = sum(math.comb(28, j) for j in range(0, 9))
    mixed = [Fraction(1)] * 20 + [Fraction(-1)] * 8
    quarter = [Fraction(1, 4)] * 28
    facts = [
        ("two-sided, 28 equal values", flip_two_sided(ones)["count"], 2),
        ("two-sided, 27 ones and one -1", flip_two_sided([Fraction(1)] * 27 + [Fraction(-1)])["count"], 58),
        ("two-sided, 20 ones and 8 minus ones", flip_two_sided(mixed)["count"], 2 * tail),
        ("one-sided, 20 ones and 8 minus ones", flip_greater(mixed)["count"], tail),
        ("patterns", flip_two_sided(ones)["patterns"], 1 << 28),
        ("EQUIV of 28 zeros, lower", equiv_test([Fraction(0)] * 28)["lower"]["count"], 1),
        ("EQUIV of 28 zeros, upper", equiv_test([Fraction(0)] * 28)["upper"]["count"], 1),
        ("EQUIV of 28 zeros, p", equiv_test([Fraction(0)] * 28)["p"], Fraction(1, 1 << 28)),
        ("rank of the interval", interval_rank(28), 13421772),
        ("interval of 28 equal values", flip_interval(quarter)[:2], (0.25, 0.25)),
    ]
    for name, got, want in facts:
        if got != want:
            bad = "%s: %r instead of %r" % (name, got, want)
            break
    check("28 values: counts, the smallest p-values 2^-27 and 2^-28, and the interval in known cases", bad)

    # 8: the bootstrap table
    boot = Bootstrap()
    table = boot.table(28)
    bad = None
    if table.shape != (BOOT_N, 28) or table.min() < 0 or table.max() > 27 or not np.array_equal(table, Bootstrap().table(28)):
        bad = "the table of 28 data sets has shape %s, smallest %d, largest %d, or is not reproduced" % (table.shape, table.min(), table.max())
    elif boot.interval([Fraction(3, 4)] * 28) != (0.75, 0.75):
        bad = "equal values give the interval %r" % (boot.interval([Fraction(3, 4)] * 28),)
    else:
        values = [Fraction(j, 7) for j in range(-5, 23)]
        low, high = boot.interval(values)
        if not (float(min(values)) < low < float(mean_of(values)) < high < float(max(values))) or boot.ratio_interval(values, [Fraction(0)] * 28) is not None:
            bad = "interval %r to %r of values with the mean %r" % (low, high, float(mean_of(values)))
    check("bootstrap: one fixed table of 20,000 resamples (seed 580000), percentiles inside the range", bad)

    # 9: from invented cells to the interaction, the counts and the exclusions
    bad = None
    table_of = {}
    cells = _invented_cells("t", lambda *k: table_of.setdefault(k, rng.randint(500, 1000)), rows_of=lambda split: 1000 + 7 * split)
    got = collect_data_set("t", cells)
    for name, _label, arms in PATHS:
        if interaction(got["accuracy"], arms)[0] != _direct_gamma(cells, arms):
            bad = "%s: %s instead of %s" % (name, interaction(got["accuracy"], arms)[0], _direct_gamma(cells, arms))
    if bad is None and (got["program3"]["pairs"], got["program3"]["without_match"], len(got["one_class"]), got["runs_read"]) != (108, 0, 0, 6 * 3 * len(NEEDED)):
        bad = "counts of a plain data set: %r, %d exclusions, %d runs" % (got["program3"], len(got["one_class"]), got["runs_read"])
    if bad is None:
        cell = cells[(0, "clean")]
        cell["substitutes"]["constant|A|0"] = "the online run is not usable"
        cell["roles"]["constant|A|0"] = cell["roles"]["published|A|0"]
        cells[(1, "sym20")]["runs"]["published.B.1"]["replaced"] = True
        cells[(1, "sym20")]["runs"]["joint.SWD.2"]["test"]["top_share"] = 1.0
        cells[(2, "clean")]["runs"]["target1.CWD.0"]["test"]["top_share"] = 1.0
        cells[(2, "clean")]["runs"]["target1.CWD.0"]["replaced"] = True
        cells[(2, "sym20")]["substitutes"]["exact3|B|2"] = "the replay is not usable"
        got = collect_data_set("t", cells)
        want = {"pairs": 108, "substitutes": 1, "replaced_online": 1, "replaced_program": 0, "replaced_scores": 1, "substitute_and_replaced": 0, "without_match": 2}
        if got["program3"] != want:
            bad = "program 3: %r instead of %r" % (got["program3"], want)
        elif got["one_class"] != [{"unit": "t_s1_sym20", "assignment": "joint|SWD|2", "run": "joint.SWD.2"}]:
            bad = "exclusions: %r" % got["one_class"]
        elif (got["exact"][3]["substitutes"], got["exact"][3]["assignments"], got["exact"][1]["substitutes"]) != (1, 36, 0):
            bad = "exact-match arm: %r" % got["exact"]
        elif (got["hits"][(1, "clean", "A")]["hits"], got["hits"][(1, "clean", "A")]["assigned"], got["hits"][(3, "sym20", "CWD")]["largest_deviation"]) != (6, 9, Fraction(1, 8)):
            bad = "hits: %r" % got["hits"][(1, "clean", "A")]
    if bad is None:
        for broken in ("role", "cell", "field"):
            cells = _invented_cells("t", lambda *k: 700)
            if broken == "role":
                del cells[(2, "sym20")]["roles"]["frozen|CWD|1"]
            elif broken == "cell":
                del cells[(1, "clean")]
            else:
                del cells[(0, "sym20")]["runs"]["gce.AWD.0"]["test"]["correct"]
            try:
                collect_data_set("t", cells)
                bad = "a missing %s is not refused" % broken
            except Refuse:
                pass
    check("invented cells: interaction as in Section 5, counts of program 3 and of the exact-match arm, exclusions, refusals", bad)

    # 10: thresholds (Section 10) and a whole invented analysis with a known result
    bad = None
    low, pass_ = Fraction(1, 25), Fraction(1, 20)
    codes = [(direction_code([Fraction(1, 2)], low), "smaller"), (direction_code([Fraction(49, 100)], low), "smaller, below the limit"),
             (direction_code([Fraction(1, 2)], pass_), "not shown"), (direction_code([Fraction(-1, 2)], low), "larger"),
             (direction_code([Fraction(-49, 100)], low), "larger, below the limit"), (direction_code([Fraction(1, 2), Fraction(3)], low), "smaller"),
             (direction_code([Fraction(2), Fraction(2, 5)], low), "smaller, below the limit"), (direction_code([Fraction(-1), Fraction(-1, 2)], low), "larger"),
             (direction_code([Fraction(-1), Fraction(-1, 4)], low), "larger, below the limit"), (direction_code([Fraction(5), Fraction(5)], Fraction(1)), "not shown")]
    for got, want in codes:
        if got != want:
            bad = "decision %r instead of %r" % (got, want)

    def scenario(j):
        return lambda arm, rule, cond, split, seed: 900 + 10 * j if cond == "sym20" and rule in CONTROLLERS and arm in ("published", "constant") else 800

    info = {"run": "invented", "start_sha256": "invented", "environment": {}, "cells_expected": 0, "cells_present": 0, "cells_read": 0, "unexpected_entries": []}
    order = ["t%d" % j for j in range(8)]
    if bad is None:
        result = build_result({d: collect_data_set(d, _invented_cells(d, scenario(j))) for j, d in enumerate(order)}, order, info)
        json.dumps(result, allow_nan=False)
        report(result)
        t, c = result["tests"], result["counts"]
        got = (result["paths"]["gamma_pub"]["mean"]["fraction"], result["paths"]["gamma_pub"]["per_data_set"]["t3"]["fraction"], t["start"]["code"],
               t["start"]["p_raw"]["count"], t["main_family"]["p1"]["code"], t["main_family"]["p1"]["p_holm"]["fraction"], t["main_family"]["p2"]["code"],
               t["second_family"]["open"], t["second_family"]["p3"]["code"], t["second_family"]["p3"]["p_holm"]["fraction"], t["second_family"]["loss"]["code"],
               t["second_family"]["levels"]["code"], t["second_family"]["levels"]["p_holm"]["fraction"], t["second_family"]["equiv"]["code"],
               t["second_family"]["equiv"]["p_raw"]["fraction"], t["second_family"]["equiv"]["p_holm"]["fraction"],
               t["equiv_companions"]["interval_90_flip"]["low"], t["equiv_companions"]["interval_90_flip"]["high"],
               t["equiv_companions"]["interval_90_flip"]["consistent_with_raw_p"], t["equiv_companions"]["share_of_gamma_pub"]["ratio"]["fraction"],
               t["reversal"]["clause_levels"], t["exact_match"]["clause_level"], t["p1_sensitivity"]["n_excluded"], c["program3"]["pairs"],
               c["program3"]["real_matches"], c["by_arm_and_condition"]["published"]["sym20"]["assignments"], len(result["clauses"]))
        want = ("27/2", "13/1", "established", 2, "smaller", "1/64", "smaller", True, "less than half left", "3/128", "smaller", "not shown", "1/1", "within",
                "1/256", "1/64", 0.0, 0.0, True, "1/1", [], None, 0, 864, 864, 432, 10)
        if got != want:
            bad = "invented analysis, open second family: %r instead of %r" % (got, want)
    if bad is None:
        collected = {}
        for j, d in enumerate(order):
            cells = _invented_cells(d, scenario(j))
            if j == 0:
                cells[(0, "clean")]["substitutes"]["constant|A|0"] = "the online run is not usable"
                cells[(0, "clean")]["roles"]["constant|A|0"] = cells[(0, "clean")]["roles"]["published|A|0"]
            if j == 1:
                cells[(1, "sym20")]["runs"]["joint.SWD.2"]["test"]["top_share"] = 1.0
            collected[d] = collect_data_set(d, cells)
        result = build_result(collected, order, info)
        json.dumps(result, allow_nan=False)
        report(result)
        t = result["tests"]
        got = (t["second_family"]["open"], t["second_family"]["equiv"]["code"], t["second_family"]["equiv"]["p_raw"], t["second_family"]["equiv"]["p_holm"]["fraction"],
               t["second_family"]["p3"]["p_holm"]["fraction"], t["second_family"]["loss"]["code"], t["equiv_companions"]["shifted_sign_tests"],
               t["equiv_companions"]["with_and_without_affected_sets"]["without_affected"]["n"], t["p1_sensitivity"]["excluded_data_sets"],
               t["p1_sensitivity"]["n_remaining"], t["p1_sensitivity"]["p1"]["p_raw"]["fraction"], t["p1_sensitivity"]["p1"]["p_holm"]["fraction"],
               t["p1_sensitivity"]["p1"]["code"], result["counts"]["program3"]["substitutes"], result["counts"]["program3"]["affected_data_sets"])
        want = (True, "not tested: 1 of 864 pairs without a match", None, "1/1", "1/32", "smaller", None, 7, ["t1"], 7, "1/64", "1/32", "smaller", 1, ["t0"])
        if got != want:
            bad = "invented analysis, one pair without a match: %r instead of %r" % (got, want)
    if bad is None:
        table_of = {}

        def mixed(d):
            """invented accuracies; the first two data sets get a published interaction of +40 and of -40 points, so the start cannot be established"""
            def correct_of(arm, rule, cond, split, seed):
                if arm == "published" and d in order[:2]:
                    if rule in CONTROLLERS:
                        return 1000 if (cond == "sym20") == (d == order[0]) else 600
                    return 800
                return table_of.setdefault((d, arm, rule, cond, split, seed), rng.randint(600, 1000))
            return correct_of

        collected = {d: collect_data_set(d, _invented_cells(d, mixed(d))) for d in order[:6]}
        result = build_result(collected, order[:6], info)
        json.dumps(result, allow_nan=False)
        report(result)
        t = result["tests"]
        closed = [t["second_family"][x] for x in ("p3", "loss", "levels", "equiv")]
        if t["second_family"]["open"] or any(x["p_raw"] is not None or x["p_holm"] is not None or not x["code"].startswith("not tested") for x in closed) \
                or result["paths"]["gamma_gce"]["p_raw"] is not None or result["contrasts"]["loss"]["sign_test"] is not None \
                or t["equiv_companions"]["shifted_sign_tests"] is not None:
            bad = "invented analysis with a closed second family prints a p-value of one of its members"
    check("thresholds of Section 10 and three invented analyses (open family, a pair without a match, closed family)", bad)

    print("%d checks, %d failed, %.1f s" % (len(results), results.count(False), time.time() - began), flush=True)
    return 0 if all(results) else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="F06-MC-010 Part A: independent second analysis (protocol Section 17, \"Two analyses\")")
    parser.add_argument("--run", help="run folder; only cells/*/ and start.json are read")
    parser.add_argument("--out", help="output folder for analysis2.json and analysis2.md")
    parser.add_argument("--selftest", action="store_true", help="check the statistics against brute-force enumeration and exit")
    a = parser.parse_args(argv)
    if a.selftest:
        if a.run or a.out:
            parser.error("--selftest runs alone")
        return selftest()
    if not (a.run and a.out):
        parser.error("--run and --out are needed (or --selftest)")
    try:
        return run_analysis(a.run, a.out)
    except Refuse as x:
        print("REFUSED: %s" % x, file=sys.stderr, flush=True)
        return 3


if __name__ == "__main__":
    sys.exit(main())
