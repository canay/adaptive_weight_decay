#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F06-MC-010, Part A: independent second analysis, pass 2 (protocol version 9.2, Sections 8 and 9) -- the shared part.

Written from the locked protocol alone (Sections 3 to 11 and Appendix A) and from the raw records of the cells.
It never reads the frozen analysis, its outputs or its tests.

    core3.py      this file: the program of pass 1 (imported only with its expected sha256), the records of all 756 cells, the
                  value of a data set, rows with their exact tests, the t interval, and Sections 6 and 7 for any outcome,
                  label condition and set of data sets
    families3.py  the families of Section 8, Section 9 and S21
    analyze3.py   command line, output, report and self-test

The exact statistics (sign-flip counts, Holm, sign tests, the inverted interval, the bootstrap table) are those of pass 1.
"""
import hashlib
import importlib.util
import math
import os
import sys
from fractions import Fraction

sys.dont_write_bytecode = True                                                 # nothing is written beside a program, also not into ../code/

HERE = os.path.dirname(os.path.abspath(__file__))
PASS1_PATH = os.path.normpath(os.path.join(HERE, os.pardir, "code", "analyze2.py"))
PASS1_SHA256 = "5430b37167eb4433c93fe4866742a2b2473bef86162ebe9b4e1bab129c12c1d4"


def _load_pass1():
    """the program of pass 1, imported from ../code/ only if its sha256 is the expected one"""
    try:
        with open(PASS1_PATH, "rb") as f:
            raw = f.read()
    except OSError as x:
        return None, "cannot read the program of pass 1, %s (%s)" % (PASS1_PATH, x)
    digest = hashlib.sha256(raw).hexdigest()
    if digest != PASS1_SHA256:
        return None, "the program of pass 1, %s, has the sha256 %s instead of %s" % (PASS1_PATH, digest, PASS1_SHA256)
    spec = importlib.util.spec_from_file_location("analyze2", PASS1_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["analyze2"] = module
    spec.loader.exec_module(module)
    return module, None


A2, _fault = _load_pass1()
if A2 is None:
    print("REFUSED: %s" % _fault, file=sys.stderr, flush=True)
    sys.exit(3)

Refuse, need, num, frac, pvalue, mean_of = A2.Refuse, A2.need, A2.num, A2.frac, A2.pvalue, A2.mean_of

# ---------------------------------------------------------------------------------------------- design (protocol Sections 3 to 5)
DATASETS, SPLITS, SEEDS, LEVELS = A2.DATASETS, A2.SPLITS, A2.SEEDS, A2.LEVELS
CONTROLLERS, BASELINES, SIX, ALPHA, LIMIT = A2.CONTROLLERS, A2.BASELINES, A2.SIX, A2.ALPHA, A2.LIMIT
HALF, WINDOWS = Fraction(1, 2), 30
RULES7 = ("fixed",) + SIX                                                      # Section 4.2: the seven rules that take all six paths
MAIN_SETTING = ("clean", "sym20", "sym10", "sym40", "cls20")                   # Section 3.4: the five label conditions, main setting
FURTHER = ("clean", "sym20")                                                   # the two main conditions: further arms and programs
ROBUST = ("clean_wide", "sym20_wide", "clean_lr001", "sym20_lr001")            # Section 4.11
SUFFIXES = MAIN_SETTING + ROBUST                                               # the nine kinds of cell: <data set>_s<split>_<suffix>
CONDS = (("clean", "clean"), ("noisy", "sym20"))                               # Section 8: "clean" and "noisy" are the two main conditions
RELATED = ("d32", "d1462", "d1486", "d1501", "d40499", "d40984", "d45022")     # Section 3.2: the seven sets with related rows (S9a)
CENSUS = ("d44123", "d45028")                                                  # Section 3.2: house_16H and california (S9c)
# Section 4.10, "Averaged weights": the assignments whose averaged weights are scored as well
AVERAGED = (("none", "none"), ("published", "fixed"), ("published", "A"), ("published", "B"), ("joint", "fixed"), ("average", "fixed"),
            ("gce", "fixed"))
UNIT = {"ece": Fraction(1)}                                                    # calibration error as stored, "from 0 to 1" (Section 5); 100: points
P3_PARTS = ("P3 level 1, upper", "P3 level 1, lower", "P3 level 3, upper", "P3 level 3, lower")
SECOND = ("P3", "LOSS", "LEVELS", "EQUIV")                                     # Section 6: the second family, in this order


def expected_roles(suffix):
    """every assignment of a complete cell as (arm, rule, seeds): protocol Sections 4.4 and 4.7 to 4.11"""
    arms = [("published", r) for r in RULES7] + [("target%d" % n, r) for n in LEVELS for r in RULES7]
    late = []
    if suffix in MAIN_SETTING:
        arms += [("none", "none")] + [(p, r) for p in ("rate", "strength", "joint") for r in RULES7] + [("strength", "CPR"), ("joint", "CPR")]
        arms += [("exact%d" % n, r) for n in LEVELS for r in CONTROLLERS]
        late = [("transfer%d" % n, r) for n in LEVELS for r in SIX]            # Section 4.7, "Transfer": seeds 1 and 2 only
        if suffix in FURTHER:
            arms += [("published", "Bpeak"), ("gce", "none"), ("gce3", "fixed"), ("joint", "GCE"), ("twin", "fixed"), ("early", "none"),
                     ("average", "fixed")]
            arms += [("gce", r) for r in RULES7] + [("positive", r) for r in RULES7 + ("CPR",)]
            arms += [(p, r) for p in ("constant", "frozen") for r in SIX]
            arms += [(p, r) for p in ("other", "reversed", "ramp", "schedule") for r in CONTROLLERS]
    return [(a, r, SEEDS) for a, r in arms] + [(a, r, SEEDS[1:]) for a, r in late]


# ---------------------------------------------------------------------------------------------- t distribution (S11a and S17)
def _beta_fraction(a, b, x):
    """continued fraction of the incomplete beta function (modified Lentz method)"""
    tiny = 1e-300
    c, d = 1.0, 1.0 - (a + b) * x / (a + 1.0)
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 2000):
        for step in (m * (b - m) * x / ((a + 2 * m - 1.0) * (a + 2 * m)), -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1.0))):
            d = 1.0 + step * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + step / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1.0) < 3e-16:
            break
    return h


def _beta_regularized(a, b, x):
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _beta_fraction(a, b, x) / a
    return 1.0 - front * _beta_fraction(b, a, 1.0 - x) / b


def own_t_sf(t, df):
    """P(T >= t) for Student's t distribution with df degrees of freedom, without SciPy"""
    tail = 0.5 * _beta_regularized(0.5 * df, 0.5, df / (df + t * t))
    return tail if t >= 0 else 1.0 - tail


def own_t_ppf(q, df):
    """the quantile q of Student's t distribution, by bisection, without SciPy"""
    lo, hi = -1e6, 1e6
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if 1.0 - own_t_sf(mid, df) < q:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


try:
    import scipy
    from scipy import stats as _stats
    T_SOURCE = "scipy %s (scipy.stats.t)" % scipy.__version__

    def t_sf(t, df):
        return float(_stats.t.sf(t, df))

    def t_ppf(q, df):
        return float(_stats.t.ppf(q, df))
except ImportError:
    T_SOURCE = "own implementation (SciPy is not installed)"
    t_sf, t_ppf = own_t_sf, own_t_ppf


def t_interval(xs):
    """90% t interval of the mean of exact fractions: mean +- t(.95, n - 1) * sd / sqrt(n) (Appendix A.8).
    Returns (low, high, mean, standard error, degrees of freedom); the standard deviation has the divisor n - 1."""
    n = len(xs)
    if n < 2:
        raise Refuse("a t interval needs at least two data sets")
    m = mean_of(xs)
    se = math.sqrt(float(sum(((x - m) ** 2 for x in xs), Fraction(0)) / (n - 1) / n))
    q = t_ppf(0.95, n - 1)
    return float(m) - q * se, float(m) + q * se, float(m), se, n - 1


def t_p_above(m, se, df, bound):
    """one-sided t p-value of "mean > bound": P(T >= (mean - bound) / standard error)"""
    if se == 0:
        return 0.0 if m > bound else 1.0
    return t_sf((m - bound) / se, df)


def t_p_below(m, se, df, bound):
    """one-sided t p-value of "mean < bound": P(T <= (mean - bound) / standard error)"""
    if se == 0:
        return 0.0 if m < bound else 1.0
    return t_sf((bound - m) / se, df)


# ---------------------------------------------------------------------------------------------- records of a cell
def error_of(test, where):
    """the calibration error of a score as the rational number that the stored double represents (Section 10), times UNIT["ece"]"""
    ece = need(test, "ece", where)
    if not (A2.is_number(ece) and ece >= 0):
        raise Refuse("%s: ece is not a calibration error (%r)" % (where, ece))
    return Fraction(ece) * UNIT["ece"]


def run_facts(record, where):
    """what the analysis uses of one stored run: its scores as exact fractions (accuracy and balanced accuracy in points, the calibration
    error as stored) and the fields of Sections 4.3, 4.12 and 5"""
    correct, rows, top, replaced = A2.read_score(record, where)
    test = record["test"]
    per_class, class_rows = need(test, "class_correct", where + ", test", list), need(test, "class_n", where + ", test", list)
    if (len(per_class) != len(class_rows) or len(class_rows) < 2 or not all(A2.is_count(x) for x in per_class + class_rows)
            or any(n < 1 or not 0 <= c <= n for c, n in zip(per_class, class_rows)) or sum(class_rows) != rows or sum(per_class) != correct):
        raise Refuse("%s: test.class_correct and test.class_n are not the counts of every class, adding up to test.correct and test.n" % where)
    spec = record.get("spec")
    return {"rid": record["id"], "rows": rows, "acc": Fraction(100 * correct, rows),
            "bacc": 100 * sum((Fraction(c, n) for c, n in zip(per_class, class_rows)), Fraction(0)) / len(class_rows),
            "ece": error_of(test, where + ", test"), "top": top, "one_class": top == 1, "replaced": replaced, "shares": record["id"] == "shares",
            "largest_class": Fraction(100 * max(class_rows), rows), "usable": record.get("usable"), "finite": record.get("finite"),
            "dose": record.get("dose"), "lr": spec.get("lr") if isinstance(spec, dict) else None, "marked_n": record.get("marked_n"),
            "marked_predicted": record.get("marked_predicted"), "marked": "marked_n" in record and "marked_predicted" in record,
            "releases": record.get("releases"), "attempts": record.get("attempts")}


def add_average(facts, record, where):
    """the score of the averaged weights (Section 4.10). The record of the class shares has no averaged weights: Section 4.12 puts the
    class shares in their place, which is the score of that record itself."""
    if facts["shares"]:
        facts["acc_avg"], facts["ece_avg"] = facts["acc"], facts["ece"]
        return
    test = need(record, "test_average", where, dict)
    correct, rows = need(test, "correct", where + ", test_average"), need(test, "n", where + ", test_average")
    if not (A2.is_count(correct) and A2.is_count(rows) and rows == facts["rows"] and 0 <= correct <= rows):
        raise Refuse("%s: test_average.correct and test_average.n are not counts on the test rows of the run (%r, %r)" % (where, correct, rows))
    facts["acc_avg"], facts["ece_avg"] = Fraction(100 * correct, rows), error_of(test, where + ", test_average")


def digest_cell(unit, suffix, selection, records):
    """the facts of one cell. selection: the parsed selection.json; records: {run id: parsed line of runs.jsonl}.
    Every assignment that the protocol gives to this kind of cell must exist with its run; nothing is guessed."""
    where = unit + "/selection.json"
    if need(selection, "unit", where) != unit:
        raise Refuse("%s belongs to the unit %r" % (where, selection["unit"]))
    roles, steps = need(selection, "roles", where, dict), need(selection, "steps", where)
    if not (A2.is_count(steps) and steps > 0):
        raise Refuse("%s: steps is not a positive count (%r)" % (where, steps))
    cell = {"unit": unit, "steps": steps, "subs": need(selection, "substitutes", where, dict), "tuning": need(selection, "tuning", where, dict),
            "choices": need(selection, "choices", where, dict), "roles": {}}
    facts = {}
    for arm, rule, seeds in expected_roles(suffix):
        for seed in seeds:
            role = "%s|%s|%d" % (arm, rule, seed)
            rid = roles.get(role)
            if not isinstance(rid, str):
                raise Refuse("%s has no assignment %s" % (where, role))
            if rid not in records:
                raise Refuse("%s/runs.jsonl has no record %r for the assignment %s" % (unit, rid, role))
            at = "%s, run %s (%s)" % (unit, rid, role)
            if rid not in facts:
                facts[rid] = run_facts(records[rid], at)
            if suffix in FURTHER and (arm, rule) in AVERAGED and "acc_avg" not in facts[rid]:
                add_average(facts[rid], records[rid], at)
            cell["roles"][role] = facts[rid]
    rows = sorted({f["rows"] for f in facts.values()})
    if len(rows) != 1:
        raise Refuse("%s: the runs have different numbers of test rows (%s)" % (unit, rows))
    cell["rows"] = rows[0]
    return cell


def read_cell(folder, unit, suffix, done):
    """selection.json and runs.jsonl of a cell, checked against the checksums of done.json"""
    files = need(done, "files", unit + "/done.json", dict)
    raw = {}
    for name in ("selection.json", "runs.jsonl"):
        raw[name] = A2.read_bytes(os.path.join(folder, name))
        if A2.sha256_hex(raw[name]) != need(files, name, unit + "/done.json, files"):
            raise Refuse("%s: the checksum of %s differs from done.json" % (unit, name))
    try:
        lines = raw["runs.jsonl"].decode("utf-8").split("\n")
    except UnicodeDecodeError as x:
        raise Refuse("%s/runs.jsonl is not UTF-8 (%s)" % (unit, x))
    if lines and lines[-1] == "":
        lines.pop()
    records = {}
    for number, line in enumerate(lines, 1):
        at = "%s/runs.jsonl, line %d" % (unit, number)
        record = A2.parse_json(line, at)
        rid = need(record, "id", at, str)
        if rid in records:
            raise Refuse("%s: the run %s is stored twice" % (at, rid))
        records[rid] = record
    return digest_cell(unit, suffix, A2.parse_json(raw["selection.json"], unit + "/selection.json"), records)


def read_run(run, datasets=DATASETS, say=None):
    """Every cell of the run folder exists and belongs to the start record and its environment; selection.json and runs.jsonl of every
    cell have the checksums of done.json; the cells of a split name the same test file and the same number of test rows.
    Returns (Data, facts about the input)."""
    cells_dir = os.path.join(run, "cells")
    if not os.path.isdir(cells_dir):
        raise Refuse("%s is not a folder" % cells_dir)
    start_raw = A2.read_bytes(os.path.join(run, "start.json"))
    start_sha = A2.sha256_hex(start_raw)
    environment = need(A2.parse_json(start_raw, "start.json"), "environment", "start.json", dict)
    units = [(d, split, suffix, "%s_s%d_%s" % (d, split, suffix)) for d in datasets for split in SPLITS for suffix in SUFFIXES]
    present = set(os.listdir(cells_dir))
    missing = [unit for _, _, _, unit in units if unit not in present]
    if missing:
        raise Refuse("%d of %d cells are missing in %s, for example %s" % (len(missing), len(units), cells_dir, ", ".join(missing[:8])))
    cells, test_part = {d: {} for d in datasets}, {}
    for number, (d, split, suffix, unit) in enumerate(units, 1):
        folder, where = os.path.join(cells_dir, unit), unit + "/done.json"
        if not os.path.isdir(folder):
            raise Refuse("the cell %s is not a folder" % folder)
        done = A2.parse_json(A2.read_bytes(os.path.join(folder, "done.json")), where)
        if need(done, "unit", where) != unit:
            raise Refuse("%s names the unit %r" % (where, done["unit"]))
        if need(done, "start", where) != start_sha:
            raise Refuse("%s: the cell belongs to another start of the run (%r, start.json has %s)" % (where, done["start"], start_sha))
        mine = need(done, "environment", where, dict)
        for name, value in environment.items():
            if mine.get(name) != value:
                raise Refuse("%s: the cell was computed in another environment (%s: %r instead of %r)" % (where, name, mine.get(name), value))
        cell = read_cell(folder, unit, suffix, done)
        part = (need(need(done, "data", where, dict), "test", where + ", data", str), cell["rows"])
        if test_part.setdefault((d, split), part) != part:
            raise Refuse("%s: another test file or another number of test rows than in another cell of the same split" % unit)
        cells[d][(suffix, split)] = cell
        if say is not None and number % 126 == 0:
            say("read %d of %d cells" % (number, len(units)))
    info = {"run": run, "start_sha256": start_sha, "environment": environment, "cells_expected": len(units), "cells_present": len(units),
            "cells_read": len(units), "files_read_per_cell": ["done.json", "selection.json", "runs.jsonl"],
            "unexpected_entries": sorted(present - {unit for _, _, _, unit in units})}
    return Data(cells, datasets), info


class Data:
    """the facts of every cell, and the values of the data sets: "The value of a data set is the mean over its three splits and three
    seeds" (Section 5). A substitute and a replaced score are used as they are stored: nothing is dropped (Section 4.12)."""

    def __init__(self, cells, order):
        self.cells, self.order, self.cache = cells, list(order), {}

    def facts(self, d, suffix, split, role):
        cell = self.cells[d][(suffix, split)]
        if role not in cell["roles"]:
            raise Refuse("%s: the assignment %s does not belong to this kind of cell" % (cell["unit"], role))
        return cell["roles"][role]

    def value(self, metric, suffix, arm, rule):
        """{data set: mean over the nine runs of the assignment arm|rule}; metric: acc, bacc, ece (last network), acc_avg, ece_avg"""
        key = (metric, suffix, arm, rule)
        if key not in self.cache:
            out = {}
            for d in self.order:
                total = Fraction(0)
                for split in SPLITS:
                    for seed in SEEDS:
                        role = "%s|%s|%d" % (arm, rule, seed)
                        f = self.facts(d, suffix, split, role)
                        if f.get(metric) is None:
                            raise Refuse("%s_s%d_%s, %s: the run %s has no value %s" % (d, split, suffix, role, f["rid"], metric))
                        total += f[metric]
                out[d] = total / (len(SPLITS) * len(SEEDS))
            self.cache[key] = out
        return self.cache[key]


def lin(*terms):
    """a linear combination of values of the data sets; terms: (coefficient, {data set: fraction})"""
    return {d: sum((c * v[d] for c, v in terms), Fraction(0)) for d in terms[0][1]}


def sub(a, b):
    return lin((1, a), (-1, b))


def avg(*vs):
    return lin(*[(Fraction(1, len(vs)), v) for v in vs])


# ---------------------------------------------------------------------------------------------- rows of a family
class Rows:
    """the rows of one family over the data sets `keys`: estimate and 95% bootstrap interval, and where asked the exact two-sided
    sign-flip test with the sign test without zeros beside it (Sections 6 and 8, Appendix A.8)"""

    def __init__(self, keys, boot):
        self.keys, self.boot = list(keys), boot
        self.rows, self.raw, self.mean, self.adjusted = {}, {}, {}, {}

    def add(self, name, values, test=False):
        if name in self.rows:
            raise AssertionError("the row %r is written twice" % name)
        xs = [values[d] for d in self.keys]
        low, high = self.boot.interval(xs)
        self.mean[name] = mean_of(xs)
        row = {"n": len(xs), "mean": num(self.mean[name]), "bootstrap_95": {"low": low, "high": high}, "p_raw": None, "p_holm": None,
               "sign_test_p": None, "positive": sum(1 for x in xs if x > 0), "negative": sum(1 for x in xs if x < 0),
               "zero": sum(1 for x in xs if x == 0), "min": num(min(xs)), "max": num(max(xs)), "per_data_set": [float(x) for x in xs]}
        if test:
            result = A2.flip_two_sided(xs)
            self.raw[name] = result["p"]
            row["p_raw"], row["sign_test_p"] = pvalue(result), num(A2.sign_test(xs)["p"])
        self.rows[name] = row
        return row

    def holm(self, names=None):
        """Holm over the tested rows `names` (all tested rows if None), in the order of the rows; returns the size of the family"""
        names = list(self.raw) if names is None else list(names)
        for name, p in zip(names, A2.holm([self.raw[x] for x in names])):
            self.adjusted[name] = p
            self.rows[name]["p_holm"] = num(p)
        return len(names)

    def shown(self):
        """{row: Holm p < .05}; p = .05 does not pass (Section 10)"""
        return {name: bool(p < ALPHA) for name, p in self.adjusted.items()}


def family(rows, holm_over=None, verdicts=None, excluded=(), notes=(), **more):
    out = {"rows": rows.rows, "holm_over": holm_over, "verdicts": {} if verdicts is None else verdicts, "excluded_data_sets": list(excluded),
           "notes": list(notes), "data_sets": list(rows.keys)}
    out.update(more)
    return out


def estimate(values, keys, boot):
    xs = [values[d] for d in keys]
    low, high = boot.interval(xs)
    return {"n": len(xs), "mean": num(mean_of(xs)), "bootstrap_95": {"low": low, "high": high}}


# ---------------------------------------------------------------------------------------------- fields used by several families
def tuning_note(cell, level, rule, seed):
    """the note of one tuning toward the target (Section 4.7), with the fields that Section 9 needs"""
    name = "target%d|%s|%d" % (level, rule, seed)
    where = "%s/selection.json, tuning, %s" % (cell["unit"], name)
    note = need(cell["tuning"], name, "%s/selection.json, tuning" % cell["unit"], dict)
    hit, far, ratio, target = need(note, "hit", where), need(note, "far", where), need(note, "ratio", where), need(note, "target", where)
    trials, known = need(note, "trials", where), need(note, "known_runs", where)
    need(note, "state", where, str)
    if (type(hit) is not bool or type(far) is not bool or not (ratio is None or A2.is_number(ratio)) or not (A2.is_number(target) and target > 0)
            or not (A2.is_count(trials) and A2.is_count(known))):
        raise Refuse("%s: hit, far, ratio, target, trials or known_runs is not of the expected kind" % where)
    return note


def usable_dose(facts, where):
    """the total decay of a usable run as an exact fraction; None if the run is not usable ("Such a run has no total decay in any
    report", Section 4.5) or if the assignment has no network (the record of the class shares)"""
    if type(facts["usable"]) is not bool:
        raise Refuse("%s: the field 'usable' is missing or not true or false (%r)" % (where, facts["usable"]))
    if not facts["usable"]:
        return None
    if not A2.is_number(facts["dose"]):
        raise Refuse("%s: a usable run without a total decay (%r)" % (where, facts["dose"]))
    return Fraction(facts["dose"])


def one_class_sets(D, noisy):
    """Section 8, "Networks that predict one class": {data set: assignments that make it leave}. A data set leaves if any evaluation run
    of the six rules after joint search or at a target level predicts one class only, in its clean cells or in its cells of the condition
    `noisy`; "An assignment that got a substitute and a score that was replaced by the class shares never cause an exclusion." """
    out = {}
    for d in D.order:
        found = []
        for suffix in ("clean", noisy):
            for split in SPLITS:
                cell = D.cells[d][(suffix, split)]
                for arm in A2.ONE_CLASS_ARMS:
                    for rule in SIX:
                        for seed in SEEDS:
                            role = "%s|%s|%d" % (arm, rule, seed)
                            f = cell["roles"][role]
                            if f["one_class"] and role not in cell["subs"] and not f["replaced"]:
                                found.append("%s: %s" % (cell["unit"], role))
        if found:
            out[d] = found
    return out


def pairs(D, keys, arm, rules):
    """the pairs of an online run (published|rule|seed) and its program (arm|rule|seed) in the two main conditions (Section 4.12, "Real
    matches"): a substitute is an assignment listed in `substitutes`; a pair has a replaced score if the online record or the program
    record was replaced by the class shares; a pair is without a match if it is a substitute or has a replaced score"""
    count = {name: 0 for name in ("pairs", "substitutes", "replaced_online", "replaced_program", "replaced_scores", "without_match")}
    affected, reasons = [], {}
    for d in keys:
        before = count["without_match"]
        for suffix in FURTHER:
            for split in SPLITS:
                cell = D.cells[d][(suffix, split)]
                for rule in rules:
                    for seed in SEEDS:
                        role = "%s|%s|%d" % (arm, rule, seed)
                        online, program, substitute = cell["roles"]["published|%s|%d" % (rule, seed)], cell["roles"][role], role in cell["subs"]
                        replaced = online["replaced"] or program["replaced"]
                        count["pairs"] += 1
                        count["substitutes"] += substitute
                        count["replaced_online"] += online["replaced"]
                        count["replaced_program"] += program["replaced"]
                        count["replaced_scores"] += replaced
                        count["without_match"] += substitute or replaced
                        if substitute:
                            reasons[str(cell["subs"][role])] = reasons.get(str(cell["subs"][role]), 0) + 1
        if count["without_match"] > before:
            affected.append(d)
    count.update(real_matches=count["pairs"] - count["substitutes"], affected_data_sets=affected, substitute_reasons=reasons)
    return count


# ---------------------------------------------------------------------------------------------- Sections 6 and 7 for one outcome
def start_code(mean, p, limit):
    """Section 6, "Start": established if the mean is at least the limit and p < .05; without a limit (S7b) the direction decides"""
    if not p < ALPHA:
        return "not shown"
    if limit is None:
        return "established" if mean > 0 else "negative"
    return "established" if mean >= limit else "above zero, but below the limit" if mean > 0 else "negative"


def direction_code(means, p, limit):
    """one of the five results of P1, P2 and the loss test. "Smaller" needs every observed mean at or above the limit; a significant
    effect in the opposite direction is "larger", never a pass; p = .05 does not pass. Without a limit only the direction counts."""
    if not p < ALPHA:
        return "not shown"
    if all(m > 0 for m in means):
        return "smaller" if limit is None or all(m >= limit for m in means) else "smaller, below the limit"
    if all(m < 0 for m in means):
        return "larger" if limit is None or all(m <= -limit for m in means) else "larger, below the limit"
    raise AssertionError("a p-value below .05 with an observed mean of zero or with means of different signs")


def claim_row(n, means, p_raw, p_holm, code, **more):
    """the row of a claim with several quantities (P2: both levels; P3: the four parts): p-values and a result, but no single estimate"""
    row = {"n": n, "mean": None, "means": [num(m) for m in means], "bootstrap_95": None, "p_raw": None if p_raw is None else num(p_raw),
           "p_holm": None if p_holm is None else num(p_holm), "sign_test_p": None, "positive": None, "code": code}
    row.update(more)
    return row


def section6(g, keys, boot, limit=LIMIT, members=SECOND, unmatched=None, equiv_row="EQUIV", excluded=(), notes=()):
    """Sections 6 and 7 for one outcome, one noise condition and the data sets `keys`.

    g: the interaction of every data set, {"published", "joint", "level1", "level3"[, "gce", "matched", "frozen"]: {data set: fraction}}.
    members: the members of the second family. unmatched: (pairs of program 3 without a match, pairs) in these data sets; EQUIV is tested
    only if no pair is without a match, otherwise it enters Holm with p = 1. limit: 0.5 points, or None (S7b: "No limit of 0.5").
    A closed second family prints no p-value of a member. Returns (family, {"p2_raw", "open"})."""
    R = Rows(keys, boot)
    pub = g["published"]
    for name in ("published", "joint", "level1", "level3"):                    # only the p-value of the published interaction is a test (the start)
        R.add(name, g[name], test=True)
    R.add("P1", sub(pub, g["joint"]), test=True)
    for level in LEVELS:
        R.add("P2_level%d" % level, sub(pub, g["level%d" % level]), test=True)
    m, raw = R.mean, R.raw
    start = start_code(m["published"], raw["published"], limit)
    different = m["P2_level1"] * m["P2_level3"] < 0                            # "1 if the two observed means have different signs"
    p2_raw = Fraction(1) if different else max(raw["P2_level1"], raw["P2_level3"])
    p1_holm, p2_holm = A2.holm([raw["P1"], p2_raw])
    R.rows["P1"]["p_holm"] = num(p1_holm)
    p1_code, p2_code = direction_code([m["P1"]], p1_holm, limit), direction_code([m["P2_level1"], m["P2_level3"]], p2_holm, limit)
    is_open = start == "established" and p1_code == "smaller" and p2_code == "smaller"
    closed_because = [text for text, bad in (("the start is not established (%s)" % start, start != "established"),
                                             ("P1 is not \"smaller\" (%s)" % p1_code, p1_code != "smaller"),
                                             ("P2 is not \"smaller\" (%s)" % p2_code, p2_code != "smaller")) if bad]
    second = [x for x in SECOND if x in members]
    for level in LEVELS:
        R.add("P3 level %d, upper" % level, lin((HALF, pub), (-1, g["level%d" % level])), test=is_open)      # half of Γ_pub minus Γ_level
        R.add("P3 level %d, lower" % level, lin((HALF, pub), (1, g["level%d" % level])), test=is_open)       # half of Γ_pub plus Γ_level
    R.add("LEVELS", sub(g["level1"], g["level3"]), test=is_open)
    if "gce" in g:
        R.add("gce", g["gce"], test=is_open)                                  # "printed only while the second family is open"
        R.add("LOSS", sub(pub, g["gce"]), test=is_open)
    equiv_values = None
    if "matched" in g:
        R.add("matched", g["matched"])
        R.add(equiv_row, sub(pub, g["matched"]))
        equiv_values = [pub[d] - g["matched"][d] for d in R.keys]
    if "frozen" in g:
        R.add("frozen", g["frozen"])
    codes = {x: "not tested" for x in second}
    no_match = "EQUIV" in second and unmatched[0] > 0
    if no_match:
        codes["EQUIV"] = "not tested: %d of %d pairs without a match" % (unmatched[0], unmatched[1])
    if "EQUIV" in second:
        R.rows[equiv_row].update(p_lower=None, p_upper=None, p_in_holm=None)
    not_positive = any(m[x] <= 0 for x in P3_PARTS)                            # "1 if any observed mean is not positive"
    p3_raw = p3_holm = equiv = None
    if is_open:
        p3_raw = Fraction(1) if not_positive else max(raw[x] for x in P3_PARTS)
        ps = {"P3": p3_raw, "LEVELS": raw["LEVELS"]}
        if "LOSS" in second:
            ps["LOSS"] = raw["LOSS"]
        if "EQUIV" in second:
            if not no_match:
                equiv = A2.equiv_test(equiv_values)
            ps["EQUIV"] = Fraction(1) if no_match else equiv["p"]
        adjusted = dict(zip(second, A2.holm([ps[x] for x in second])))
        p3_holm = adjusted["P3"]
        codes["P3"] = "less than half left" if p3_holm < ALPHA else "not shown"
        R.rows["LEVELS"]["p_holm"] = num(adjusted["LEVELS"])
        if adjusted["LEVELS"] < ALPHA:
            codes["LEVELS"] = "differed" if limit is None or abs(m["LEVELS"]) >= limit else "differed, below the limit"
        else:
            codes["LEVELS"] = "not shown"
        if "LOSS" in second:
            R.rows["LOSS"]["p_holm"] = num(adjusted["LOSS"])
            codes["LOSS"] = direction_code([m["LOSS"]], adjusted["LOSS"], limit)
        if "EQUIV" in second:
            R.rows[equiv_row].update(p_in_holm=num(ps["EQUIV"]), p_holm=num(adjusted["EQUIV"]))
            if equiv is not None:
                R.rows[equiv_row].update(p_lower=pvalue(equiv["lower"]), p_upper=pvalue(equiv["upper"]), p_raw=num(equiv["p"]))
                codes["EQUIV"] = "within" if adjusted["EQUIV"] < ALPHA else "not shown"
    if "EQUIV" in second:                                                      # companions of EQUIV (descriptive, Section 6)
        low, high, rank = A2.flip_interval(equiv_values)
        R.rows[equiv_row].update(
            tested=equiv is not None, pairs=unmatched[1], pairs_without_match=unmatched[0],
            above_plus_limit=sum(1 for v in equiv_values if v > LIMIT), below_minus_limit=sum(1 for v in equiv_values if v < -LIMIT),
            exactly_plus_limit=sum(1 for v in equiv_values if v == LIMIT), exactly_minus_limit=sum(1 for v in equiv_values if v == -LIMIT),
            interval_90_flip={"low": low, "high": high, "rank": rank}, shifted_sign_tests=None)
        if equiv is not None:
            R.rows[equiv_row]["shifted_sign_tests"] = {name: {"sets": x["sets"], "left_out": x["left_out"], "count": x["count"], "p": num(x["p"])}
                                                       for name, x in A2.shifted_sign_tests(equiv_values).items()}
    R.rows["P2: both levels together"] = claim_row(len(R.keys), [m["P2_level1"], m["P2_level3"]], p2_raw, p2_holm, p2_code, different_signs=different)
    R.rows["P3: the four parts together"] = claim_row(len(R.keys), [m[x] for x in P3_PARTS], p3_raw, p3_holm, codes["P3"],
                                                      any_mean_not_positive=not_positive)
    reversal = []                                                              # Section 7, Reversal: Holm over the two levels
    for level, p in zip(LEVELS, A2.holm([raw["level1"], raw["level3"]])):
        R.rows["level%d" % level]["p_holm_reversal"] = num(p)
        mean = m["level%d" % level]
        if p < ALPHA and (mean < 0 if limit is None else mean <= -limit):
            reversal.append(level)
    verdicts = {"start": start, "P1": p1_code, "P2": p2_code, "second_family_open": is_open, "closed_because": closed_because}
    verdicts.update(codes)
    verdicts["reversal_levels"] = reversal
    holm_over = {"main family (P1, P2)": 2, "second family (%s)" % ", ".join(second): len(second), "Reversal (level1, level3)": 2}
    return family(R, holm_over, verdicts, excluded, notes, limit_points=None if limit is None else frac(limit)), {"p2_raw": p2_raw, "open": is_open}
