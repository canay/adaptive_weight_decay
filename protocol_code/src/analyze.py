"""F06-MC-010 analysis (protocol Sections 5 to 10).

  python src/analyze.py --run <run folder> --data <prepared data> --config <datasets.json> --ramps <ramps.json> --role new
                        --freeze <LOCK.json> --lock-sha256 <published digest of LOCK.json> --image-digest <configs/container.sha256> --out <folder>

Every cell is checked first (verify.py): it must belong to the start of the run (start.json), to the environment recorded there, and
for the new data sets to the published lock record. With --image-digest (needed for the new data sets; the file must be listed in the
lock record) the container of the start record and of every cell must be the pinned processor container, never empty. A missing or
damaged cell of the two main conditions stops the analysis, and so does (version 9) a record in <run>/failed_checks/ without a
valid dated note, exactly as at every start of src/run.py, and (version 9.1) failure evidence that the supervisor has not
reconciled into records yet (verify.failure_evidence). Writes
results.json, results.md, data_set_values.csv and s22_noise_rates.csv. The data set is the unit of analysis: one number per data set
is the mean over splits and seeds. Accuracy and balanced accuracy are in points (0 to 100), calibration error is from 0 to 1 and is
always measured on the clean test labels. The rules of the statements are in judge.py. Every p value of a table is labelled: "raw"
is the value of the test itself, "Holm" the value after the correction over its family.
"""
import argparse
import csv
import json
import sys
from fractions import Fraction as Fr
from itertools import combinations, product
from pathlib import Path

import numpy as np

import data as D
import judge as J
import tuning as T
import verify as V
from judge import average, describe, equivalent, family, mean, minus, one_sided, quiet
from plan import AVERAGED, SEEDS

A_B, BASE = T.CONTROLLERS, T.BASELINES
SIX, SEVEN, LEVELS = A_B + BASE, T.RULES, T.LEVELS
CLEAN, NOISY, MAIN = "clean", "sym20", D.CONDITIONS[:2]
OTHER_NOISE = {"cls20": "S10a class-dependent noise, 20%", "sym10": "S10b symmetric noise, 10%", "sym40": "S10c symmetric noise, 40%"}
SHORT = {CLEAN: "clean", NOISY: "noisy", "cls20": "class-dependent", "sym10": "10% symmetric", "sym40": "40% symmetric"}
FURTHER_SETTINGS = [x for x in V.SETTINGS if x != "main"]
CENSUS = ("d44123", "d45028")                                                # house_16H and california: the same census at two resolutions
PATHS = ("published", "rate", "strength", "joint", "target1", "target3")      # version 8: the six paths of protocol Section 4.4
MEASURES = {
    "acc": lambda t: Fr(100 * t["correct"], t["n"]),
    "bal": lambda t: 100 * mean(Fr(a, b) for a, b in zip(t["class_correct"], t["class_n"])),
    "ece": lambda t: Fr(t["ece"]),
    "nll": lambda t: Fr(t["nll"]),
    "confidence": lambda t: Fr(t["confidence"]),
    "logit_scale": lambda t: Fr(t["logit_scale"]),
}
KEEP = ("test", "test_average", "dose", "dose_early", "dose_layers", "factor_min", "attempts", "releases", "finite", "replaced", "replace_reason", "average_replace_reason", "nonpositive", "usable",
        "train_n", "train_correct", "wrong_n", "wrong_reproduced", "wrong_repaired", "marked_n", "marked_predicted", "counts_reason")


def pairs(path, rules):
    """(arm, rule) of several rules on one path. "target" is both levels. The four published rules have no exact-match arm."""
    if path in ("target", "exact"):
        return [x for n in LEVELS for x in pairs("%s%d" % (path, n), rules)]
    return [(path.replace("exact", "target") if r in BASE else path, r) for r in rules]


# ---------------------------------------------------------------------------------------------- results of the cells
def identity(run, data, config, ramps, role, freeze=None, lock_sha256=None, image_digest=None):
    """the record of the first start against the inputs of this analysis (protocol Sections 12 and 17).
    Returns (record, what every cell must name, faults)."""
    path = Path(run) / "start.json"
    try:
        start = V.read_json(path)
    except (OSError, ValueError) as x:
        return None, None, ["the run folder has no readable start.json: %s" % type(x).__name__]
    sha = lambda p: None if p is None else D.sha(p)
    here = dict(role=role, code=dict(V.code_hashes(), **{"run.py": D.sha(V.SRC / "run.py")}), config=sha(config), ramps=sha(ramps), lock=sha(freeze), lock_published=lock_sha256,
                data=sha(Path(data) / "MANIFEST.json"), image_digest_file=sha(image_digest))
    faults = ["start.json: %s differs from the inputs of this analysis" % n for n in here if start.get(n) != here[n]]
    if role == "new" and not (freeze and lock_sha256):
        faults.append("the new data sets need the lock record and its published digest")
    if role == "new" and not image_digest:
        faults.append("the new data sets need the file with the pinned container digests (--image-digest)")
    pinned = None
    if image_digest:
        try:
            pinned = V.pinned_image(image_digest, V.CPU_IMAGE)
        except (OSError, ValueError) as x:
            faults.append("the pinned container digests cannot be read: %s" % x)
    if freeze:
        faults += ["lock record: " + x for x in V.frozen(freeze, [config, ramps] + ([image_digest] if image_digest else []), lock_sha256)]
    env = start.get("environment")
    if not isinstance(env, dict) or set(env) != set(V.IDENTITY):
        faults.append("start.json: the environment is not complete")
        env = {}
    if pinned is not None:
        faults += ["start.json: " + x for x in V.image_faults(env.get("image"), pinned)]
    return start, dict(start=D.sha(path), environment=env, image=pinned), faults


class Results:
    def __init__(self, run, data, config, ramps, role, thorough=True, freeze=None, lock_sha256=None, image_digest=None):
        """ramps: path of the ramps file. Every cell must name the start record of the run and have its environment, and with image_digest
        the pinned container."""
        self.cells, self.role, self.memory, self.unit = Path(run) / "cells", role, {}, {}
        self.infos, faults = V.prepared(data, config, role, lock_sha256=lock_sha256 if role == "new" else None)
        self.ramps = V.read_json(ramps)
        start, expect, wrong = identity(run, data, config, ramps, role, freeze, lock_sha256, image_digest)
        faults += wrong
        # version 9: the analysis run alone refuses, like every start of the supervisor, while a failed scientific check of the run
        # has no valid dated note (protocol Section 12); the same records and the same rule as src/run.py (verify.unresolved)
        faults += ["%s/%s: a failed scientific check is not resolved: %s" % (V.FAILED_CHECKS, k, why) for k, why in sorted(V.unresolved(run).items())]
        # version 9.1: failure evidence that no record covers yet (an interrupted record, a line of units.jsonl or a worker log
        # that shows a failed check without its record, an unfinished move) also stops the analysis, until the supervisor has reconciled it
        # (any start of src/run.py, also --dry-run, does so) and a dated note resolves the record
        faults += ["failure evidence not reconciled by the supervisor (%s, %s%s): start src/run.py (also --dry-run) on this run folder first"
                   % (e["kind"], e["unit"], ", " + (e.get("path") or e.get("source") or e.get("record") or "")) for e in V.failure_evidence(run)]
        self.identity = None if start is None else dict(start_sha256=expect["start"], environment=expect["environment"], lock_sha256=start.get("lock"), lock_published=start.get("lock_published"),
                                                        first_started_at=start.get("first_started_at"), pinned_container=expect["image"], exclusions_named=start.get("exclusions"))
        self.sets = sorted((x for x in self.infos.values() if not x["problems"]), key=lambda x: x["index"])
        self.keys, self.excluded = [x["key"] for x in self.sets], {k: x["problems"] for k, x in self.infos.items() if x["problems"]}
        if start is not None and (role == "new" or start.get("exclusions") is not None) and start.get("exclusions") != self.excluded:
            faults.append("start.json: the exclusions named at the first start differ from the recorded ones")
        wanted = [u for u, _, _ in V.units(self.infos)]
        there = {p.name for p in self.cells.iterdir()}
        faults += ["unknown cell " + u for u in sorted(there - set(wanted))]
        self.absent = {u for u in wanted if u not in there}
        for u in wanted if expect is not None else ():
            if u in there:
                found = V.check_cell(self.cells / u, u, data, self.ramps, thorough, expect)
                faults += ["%s: %s" % (u, x) for x in found[:3]]
                if not found:
                    self.unit[u] = self.read(u)
        if faults:
            raise SystemExit("The results cannot be used:\n  " + "\n  ".join(faults[:20]))

    def read(self, name):
        """decisions, the small part of every record, and what needs the large arrays"""
        sel, runs, a = V.load_cell(self.cells / name)
        lr, steps = V.SETTINGS[V.parse(name)[3]][0], sel["steps"]
        roles, out = sel["roles"], dict(sel, lr=lr)
        guess = {x: V.full(z).argmax(1).astype(np.int8) for x, z in zip(a["ids"], a["logits"])}
        out["agreement"] = {}
        for p in PATHS:                                                      # version 8: all six paths of Section 4.4
            if p + "|A|0" in roles:
                out["agreement"][p] = float(np.mean([(guess[roles["%s|%s|%d" % (p, x, r)]] == guess[roles["%s|%s|%d" % (p, y, r)]]).mean() for x, y in combinations(SIX, 2) for r in SEEDS]))
        if "published|Bpeak|0" in roles:
            b = [runs[roles["published|Bpeak|%d" % r]]["trace"] for r in SEEDS if roles["published|Bpeak|%d" % r] != "shares"]
            fell = lambda x: np.diff(x[:, 0])[x[:-1, 6] > 0] < 0                            # windows with the condition after which the internal value fell
            out["peak"] = dict(runs=len(b), condition_held=sum(bool(np.nansum(x[:, 6])) for x in b), before_the_last_update=sum(bool(np.nansum(x[1:29, 6])) for x in b),
                               coefficient_fell=sum(bool(fell(x).any()) for x in b), events=int(sum(np.nansum(x[:, 6]) for x in b)),
                               events_before_an_update=int(sum(np.nansum(x[1:29, 6]) for x in b)), events_with_a_lower_coefficient=int(sum(fell(x).sum() for x in b)))
        dev = {}
        for rule in T.searched("joint|GCE" in sel["choices"]) if sel["choices"] else ():
            for key, s in T.candidates(rule):
                r = runs[V.run_id(dict(spec=s, part="inner", seed=V.DEV, hidden=[64, 32]))]
                dev.setdefault(rule, {})[key] = T.constant_for(r["dose"], key[2], steps) if r["usable"] else None
        out["candidates"] = {"%s %g" % (rule, lr_): dict(usable=sum(v[k] is not None for k in v if k[2] == lr_), largest=max([v[k] for k in v if k[2] == lr_ and v[k] is not None], default=None)) for rule, v in dev.items() for lr_ in T.RATES}
        # version 6: a candidate that the list of a rate lacks was not tried there (CWD 60 at .001 and .003; CWD 200 at .009, where its
        # factor 1 - .009 * 200 = -0.8 is impossible). A winner counts as usable at all three rates only if it was observed usable at all three.
        state = lambda v, k: ("not usable" if v[k] is None else "usable") if k in v else "not tried"
        seen = {rule: [state(v, (*note["key"][:2], q)) for q in T.RATES] for rule, v in dev.items() for note in [sel["choices"]["joint|" + rule]] if note["run"]}
        out["winner_not_usable_everywhere"] = {rule: any(s != "usable" for s in x) for rule, x in seen.items()}
        out["winner_lost_only_because_not_tried"] = {rule: "not tried" in x and "not usable" not in x for rule, x in seen.items()}
        out["runs"] = {x: dict({n: r[n] for n in KEEP if n in r}, equivalent=None) for x, r in runs.items() if r["part"] == "outer"}
        for x, r in runs.items():                                           # the equivalent constant of a run that is not usable is not defined (S21)
            if x in out["runs"] and r["spec"] is not None:
                out["runs"][x].update(spec_rule=r["spec"]["rule"], equivalent=T.constant_for(r["dose"], r["spec"]["lr"], steps) if r["usable"] else None)
        return out

    def splits(self, key):
        return tuple(range(len(self.infos[key]["splits"])))

    def names(self, conditions, setting="main"):
        return ["%s_s%d_%s%s" % (k, s, c, "" if setting == "main" else "_" + setting) for k in self.keys for s in self.splits(k) for c in conditions]

    def missing(self, conditions, setting="main"):
        return [u for u in self.names(conditions, setting) if u not in self.unit]

    def record(self, key, s, condition, arm, rule, r, setting="main"):
        u = self.unit["%s_s%d_%s%s" % (key, s, condition, "" if setting == "main" else "_" + setting)]
        return u["runs"][u["roles"]["%s|%s|%d" % (arm, rule, r)]]

    def value(self, measure, arm, rule, condition, setting="main", seeds=SEEDS):
        """one exact number per data set. An arm that ends with "+" is scored with the averaged weights."""
        where = (measure, arm, rule, condition, setting, seeds)
        if where not in self.memory:
            field, name = ("test_average", arm[:-1]) if arm.endswith("+") else ("test", arm)
            pick = lambda rec: rec[field if "spec_rule" in rec else "test"]           # the class shares have no averaged weights
            self.memory[where] = [mean(MEASURES[measure](pick(self.record(k, s, condition, name, rule, r, setting))) for s in self.splits(k) for r in seeds) for k in self.keys]
        return self.memory[where]

    def side(self, arms, condition, measure="acc", setting="main"):
        return average(*(self.value(measure, a, r, condition, setting) for a, r in arms))

    def lead(self, ours, theirs, condition, measure="acc", setting="main"):
        return minus(self.side(ours, condition, measure, setting), self.side(theirs, condition, measure, setting))

    def between(self, ours, theirs, measure="acc", noisy=NOISY, setting="main"):
        """how much the lead of `ours` over `theirs` grows from clean to noisy labels"""
        return minus(self.lead(ours, theirs, noisy, measure, setting), self.lead(ours, theirs, CLEAN, measure, setting))

    def gamma(self, path, measure="acc", base_path=None, ours=A_B, theirs=BASE, noisy=NOISY, setting="main"):
        """the interaction of protocol Section 5"""
        return self.between(pairs(path, ours), pairs(base_path or path, theirs), measure, noisy, setting)

    def all_records(self, condition, arms, setting="main"):
        return [self.record(k, s, condition, a, b, r, setting) for a, b in arms for k in self.keys for s in self.splits(k) for r in SEEDS]


# ---------------------------------------------------------------------------------------------- main result and its repetitions
def interactions(R, measure="acc", noisy=NOISY, keep=None):
    """the vectors of the main tests. In the two main conditions also GCE, the constants with the decay of each run (EQUIV) and the frozen
    constants (described in the Amount clause)"""
    g = dict(pub=R.gamma("published", measure, noisy=noisy), joint=R.gamma("joint", measure, noisy=noisy), l1=R.gamma("target1", measure, noisy=noisy), l3=R.gamma("target3", measure, noisy=noisy))
    if noisy == NOISY:
        g["gce"], g["matched"], g["frozen"] = R.gamma("gce", measure), R.gamma("constant", measure), R.gamma("frozen", measure)
    return g if keep is None else {k: [x for x, ok in zip(v, keep) if ok] for k, v in g.items()}


ratio = J.ratio


def matches(R, arm="constant", rules=T.TUNED, keep=None):
    """the pairs of a program arm with the published run of the same rule, data set, split, condition and seed in the two main conditions
    (cross-entropy, main setting). A real match is an assignment that got a run of its own (no substitute: the online run standing in for
    itself is one). A pair counts only if it is a real match and both of its scores come from their own networks: a score replaced by the
    class shares does not, a successful second attempt does. affected: for every data set, whether it holds a pair that does not count."""
    out, affected = dict(pairs=0, real_matches=0, substitutes=0, replaced_scores=0, without_a_match=0), []
    for k in [k for k, ok in zip(R.keys, keep or [True] * len(R.keys)) if ok]:
        bad = False
        for s, c, rule, r in product(R.splits(k), MAIN, rules, SEEDS):
            u = R.unit["%s_s%d_%s" % (k, s, c)]
            role = "%s|%s|%d" % (arm, rule, r)
            sub = role in u["substitutes"]
            replaced = u["runs"][u["roles"]["published|%s|%d" % (rule, r)]]["replaced"] or u["runs"][u["roles"][role]]["replaced"]
            out["pairs"] += 1
            out["real_matches"] += not sub
            out["substitutes"] += sub
            out["replaced_scores"] += bool(replaced)
            out["without_a_match"] += sub or bool(replaced)
            bad = bad or sub or bool(replaced)
        affected.append(bad)
    return dict(out, affected=affected)


def calibrated(R, entry, this, other):
    """protocol Section 7: an accuracy gain of GCE or of the reference stands with the calibration error (clean test labels) of both arms
    and their difference, in clean and in noisy training, in the same table"""
    entry["calibration"] = {}
    for w, c in (("clean", CLEAN), ("noisy", NOISY)):
        a, b = R.value("ece", *this, c), R.value("ece", *other, c)
        d = minus(a, b)
        entry["calibration"][w] = dict(this=float(mean(a)), other=float(mean(b)), difference=float(mean(d)), interval=J.interval(d))
    return entry


def s11a(rows, ramp):
    """S11a (protocol Section 8): rows {name: differences of the data sets} for A and B minus program 4, clean and noisy; ramp: the pairs of
    the ramps (matches). One claim over the four equivalence intervals, made only if every pair is a real match. Version 6:
    otherwise the four rows are descriptions without any test or decision field, given with and without the affected data sets; if every
    data set is affected, this is said instead of being skipped."""
    eq = {k: equivalent(v) for k, v in rows.items()}
    claim = J.ramp_claim(eq, ramp)
    if ramp["without_a_match"]:
        for x in eq.values():
            for f in ("tost_t_p", "equivalent"):
                x.pop(f, None)
    out = dict(eq, all_equivalent=claim["all_equivalent"], claim=claim["claim"], sentence=claim["sentence"], pairs={k: ramp[k] for k in ramp if k != "affected"})
    if ramp["without_a_match"]:
        keep = [not x for x in ramp["affected"]]
        if any(keep):
            out.update({k + ", without the affected data sets": quiet(describe([x for x, ok in zip(v, keep) if ok])) for k, v in rows.items()})
        else:
            out["without the affected data sets"] = dict(data_sets=0, reason="every data set holds a pair without a match")
    return out


def secondary(R, start):
    """start: result of the start test of the main result; a share of the published interaction is given only if it is established"""
    acc, N, C, out = (lambda arm, rule, c: R.value("acc", arm, rule, c)), NOISY, CLEAN, {}
    both = ("clean", C), ("noisy", N)
    out["S1 pairs of rules"] = family({"%s: %s against %s" % (p, a, b): R.gamma(p, ours=(a,), theirs=(b,)) for p in ("published", "joint", "target") for a in A_B for b in BASE})
    t = {}
    for (name, rules), p, (w, c) in product((("baselines", BASE), ("A and B", A_B)), ("joint", "target"), both):
        t["%s: %s minus published, %s" % (name, p, w)] = minus(R.side(pairs(p, rules), c), R.side(pairs("published", rules), c))
    for p in ("joint", "target"):
        t["interaction if only the baselines are tuned (%s)" % p] = R.gamma("published", base_path=p)
        t["interaction if only A and B are tuned (%s)" % p] = R.gamma(p, base_path="published")
    for p, (w, c) in product(("published", "joint", "target"), both):
        t["A and B minus baselines, %s, %s" % (p, w)] = R.lead(pairs(p, A_B), pairs(p, BASE), c)
    out["S2 which side moves"] = family(t)
    out["S3 baselines at the target"] = family({"%s: target minus %s, %s" % (b, p, w): minus(R.side(pairs("target", (b,)), c), acc(p, b, c)) for b in BASE for p in ("published", "strength") for w, c in both})
    out["S4 A and B against constants"] = family({"%s minus constant %d, %s" % (a, n, w): minus(acc("published", a, c), acc("target%d" % n, "fixed", c)) for a in A_B for n in LEVELS for w, c in both})

    def spread(arm, c):
        return [max(x) - min(x) for x in zip(*(acc(arm, r, c) for r in SEVEN))]
    out["S5 spread of the seven rules"] = family({"level %d minus published, %s" % (n, w): minus(spread("target%d" % n, c), spread("published", c)) for n in LEVELS for w, c in both})
    # loss (descriptive: no p value)
    t = {}
    for w, c in both:
        ce, g = (R.lead(pairs(p, A_B), pairs(p, BASE), c) for p in ("published", "gce"))
        t.update({"A and B minus baselines, cross-entropy, %s" % w: quiet(describe(ce)), "A and B minus baselines, GCE, %s" % w: quiet(describe(g)), "cross-entropy minus GCE, %s" % w: quiet(describe(minus(ce, g)))})
    for name, p, none in (("cross-entropy", "published", "none"), ("GCE", "gce", "gce")):
        damage = minus(acc(none, "none", C), acc(none, "none", N))
        t["noise loss without decay, " + name] = quiet(describe(damage))
        t["interaction as a share of that loss, " + name] = ratio(R.gamma(p), damage)
    t["wrong labels"] = {"%s, %s" % (r, name): wrong_labels(R, p, r) for r in ("none",) + SEVEN for name, p in (("cross-entropy", "none" if r == "none" else "published"), ("GCE", "gce"))}
    t["decay with GCE relative to cross-entropy, median of the runs"] = {"%s, %s" % (a, w): float(np.median([g["dose"] / o["dose"] for o, g in zip(R.all_records(c, [("published", a)]), R.all_records(c, [("gce", a)]))
                                                                                                         if o["usable"] and g["usable"] and o["dose"] > 0] or [np.nan])) for a in A_B for w, c in both}
    error = {(r, name, w): R.value("ece", none if r == "none" else p, r, c) for r in ("none",) + SEVEN for name, p, none in (("cross-entropy", "published", "none"), ("GCE", "gce", "gce")) for w, c in both}
    t["calibration error"] = {"%s, %s, %s" % x: float(mean(v)) for x, v in error.items()}
    t.update({"calibration error, GCE minus cross-entropy: %s, %s" % (r, w): quiet(describe(minus(error[r, "GCE", w], error[r, "cross-entropy", w]))) for r in ("none",) + SEVEN for w, c in both})
    out["S6 loss: parts of the contrast"] = t
    # programs without feedback. S11a: one claim, made only if every pair of a ramp with its published run is a real match (as EQUIV)
    out["S11a simple ramp"] = s11a({"%s minus simple ramp, %s" % (a, w): minus(acc("published", a, c), acc("ramp", a, c)) for a in A_B for w, c in both}, matches(R, "ramp", A_B))
    names = {"other": "path of another seed", "reversed": "that path reversed", "constant": "constant with the same total decay", "schedule": "fixed ramp from other data sets"}
    out["S11b other programs"] = family({"%s minus %s, %s" % (a, names[p], w): minus(acc("published", a, c), acc(p, a, c)) for a in A_B for p in names for w, c in both})
    joint = {c: acc("joint", "fixed", c) for c in (C, N)}
    refs = (("searched GCE", "joint", "GCE"), ("GCE with constant 1, no search", "gce", "fixed"), ("GCE with constant 3, no search", "gce3", "fixed"), ("early stopping", "early", "none"))
    out["S12 robust references"] = family({"%s minus jointly searched constant, %s" % (n, w): minus(acc(arm, r, c), joint[c]) for n, arm, r in refs for w, c in both})
    for n, arm, r in refs:
        for w, c in both:
            calibrated(R, out["S12 robust references"]["%s minus jointly searched constant, %s" % (n, w)], (arm, r), ("joint", "fixed"))
    out["S13 peak-norm variant"] = family({"variant minus B, %s, %s" % (m, w): minus(R.value(m, "published", "Bpeak", c), R.value(m, "published", "B", c)) for m in ("acc", "ece") for w, c in both})
    two = (("Twin constant", "twin", "jointly searched constant", "joint"), ("Twin constant", "twin", "constant 1", "target1"), ("constant 1", "target1", "jointly searched constant", "joint"), ("constant 3", "target3", "jointly searched constant", "joint"))
    out["S14 constants"] = family({"%s minus %s, %s" % (n1, n2, w): minus(acc(a1, "fixed", c), acc(a2, "fixed", c)) for n1, a1, n2, a2 in two for w, c in both})
    t = {}
    for a in A_B:
        d = {c: minus(acc("joint", a, c), acc("joint", "CPR", c)) for c in (C, N)}
        t.update({"%s minus CPR, joint search, clean" % a: d[C], "%s minus CPR, joint search, noisy" % a: d[N], "%s minus CPR, joint search, noisy minus clean" % a: minus(d[N], d[C])})
    out["S15 CPR"] = family(t)
    positive = R.gamma("positive")                                          # descriptive: no p value
    out["S16 search without zero decay"] = {"interaction": quiet(describe(positive)), "published minus this (P1)": quiet(describe(minus(R.gamma("published"), positive))),
                                            "accuracy of the searched rules: without zero minus with zero, clean": quiet(describe(minus(R.side(pairs("positive", SIX), C), R.side(pairs("joint", SIX), C)))),
                                            "the same, noisy": quiet(describe(minus(R.side(pairs("positive", SIX), N), R.side(pairs("joint", SIX), N))))}
    mine, ref, need = {c: acc("gce+", "fixed", c) for c in (C, N)}, ("gce+", "fixed"), {}
    for name, other, c, bound in (("averaging helps: averaged minus last weights, noisy", ("gce", "fixed"), N, 0), ("the loss helps: GCE minus cross-entropy, constant 1, both averaged, noisy", ("published+", "fixed"), N, 0),
                                  ("not worse than the searched and averaged constant, clean", ("average+", "fixed"), C, -J.LIMIT), ("not worse than the searched and averaged constant, noisy", ("average+", "fixed"), N, -J.LIMIT)):
        need[name] = calibrated(R, one_sided(minus(mine[c], acc(*other, c)), bound), ref, other)
    also = {"reference minus searched constant (last weights), %s" % w: calibrated(R, describe(minus(mine[c], joint[c])), ref, ("joint", "fixed")) for w, c in both}
    also.update({"reference minus %s (last weights), %s" % (a, w): calibrated(R, describe(minus(mine[c], acc("published", a, c))), ref, ("published", a)) for a in A_B for w, c in both})
    also.update({"averaged minus last weights: %s, %s" % (n, w): quiet(describe(minus(acc(p + "+", r, c), acc(p, r, c)))) for n, p, r in (("no decay", "none", "none"), ("constant 1", "published", "fixed"), ("A", "published", "A"), ("B", "published", "B"),
                                                                                                                                  ("searched constant", "joint", "fixed")) for w, c in both})     # descriptive: no p value
    also.update({"calibration error, reference minus %s, %s" % (n, w): quiet(describe(minus(R.value("ece", "gce+", "fixed", c), R.value("ece", p, "fixed", c))))     # descriptive: no p value
                 for n, p in (("constant 1 (last weights)", "published"), ("searched constant (last weights)", "joint"), ("searched and averaged constant", "average+")) for w, c in both})
    also["calibration error"] = {"%s, %s" % (n, w): float(mean(R.value("ece", p, "fixed", c))) for n, p in (("reference", "gce+"), ("constant 1 (last weights)", "published"), ("searched constant (last weights)", "joint"),
                                                                                                            ("searched and averaged constant", "average+")) for w, c in both}
    out["S17 reference without validation"] = dict(need, all_four_conditions_met=all(x["met"] for x in need.values()), **also)
    pub, same = R.gamma("published"), R.gamma("constant")                   # the test of this difference is EQUIV in the main result
    out["S18 constants with the decay of each rule"] = {"interaction of these constants": quiet(describe(same)), "published minus this": dict(quiet(describe(minus(pub, same))), test="EQUIV, main result"),
                                                        "share of the published interaction": ratio(same, pub) if start == "established" else dict(ratio=None, interval=None, reason="the start is not established")}
    c13 = [("target1", "fixed"), ("target3", "fixed")]
    out["S19 split with constants 1 and 3"] = {n: quiet(describe(R.between(a, b))) for n, a, b in (
        ("A and B against the two constants", pairs("published", A_B), c13), ("the two constants against the baselines", c13, pairs("published", BASE)), ("constant 1 against the baselines", c13[:1], pairs("published", BASE)),
        ("constant 3 against the baselines", c13[1:], pairs("published", BASE)), ("A and B against constant 1", pairs("published", A_B), c13[:1]), ("A and B against constant 3", pairs("published", A_B), c13[1:]))}
    out["S20 error of the target decay"] = target_error(R)
    return out


def wrong_labels(R, arm, rule):
    """share of the corrupted training labels that the network predicts, and its excess over the network trained on clean labels, on the
    same rows. Only pairs of runs (same set, split and seed) in which both runs are finite; a data set without such a pair is left out."""
    per = []
    counted = lambda x: x["finite"] and x.get("marked_n") and x.get("marked_predicted") is not None        # a count that is missing with its reason is left out
    for k in R.keys:
        both = [(n["marked_predicted"] / n["marked_n"], c["marked_predicted"] / c["marked_n"]) for s in R.splits(k) for q in SEEDS
                for n, c in [(R.record(k, s, NOISY, arm, rule, q), R.record(k, s, CLEAN, arm, rule, q))] if counted(n) and counted(c)]
        if both:
            per.append((np.mean([x for x, _ in both]), np.mean([y for _, y in both])))
    noisy, clean = np.array([x for x, _ in per] or [np.nan]), np.array([y for _, y in per] or [np.nan])
    return dict(reproduced=float(noisy.mean()), by_the_network_from_clean_labels=float(clean.mean()), excess=float((noisy - clean).mean()), data_sets=len(per), data_sets_left_out=len(R.keys) - len(per))


def target_error(R):
    """signed deviation from the target in percent: A and B minus baselines, noisy minus clean. A data set without a usable deviation in one
    of the four groups is left out and counted; a failed tuning is never a deviation of zero."""
    out = {}
    for n in LEVELS:
        err = {}
        for c, rules in product((CLEAN, NOISY), (A_B, BASE)):
            notes = [[R.unit[u]["tuning"]["target%d|%s|%d" % (n, x, r)]["ratio"] for u in R.names((c,)) if u.startswith(k + "_") for x in rules for r in SEEDS] for k in R.keys]
            err[c, rules] = [mean(100 * (Fr(x) - 1) for x in v if x is not None) if any(x is not None for x in v) else None for v in notes]
        keep = [all(v[i] is not None for v in err.values()) for i in range(len(R.keys))]
        pick = lambda v: [x for x, ok in zip(v, keep) if ok]
        values = minus(minus(pick(err[NOISY, A_B]), pick(err[NOISY, BASE])), minus(pick(err[CLEAN, A_B]), pick(err[CLEAN, BASE])))
        out["level %d" % n] = dict(describe(values) if len(values) > 1 else dict(n=len(values)), data_sets_left_out=[k for k, ok in zip(R.keys, keep) if not ok])
    return out


ONE_CLASS = ", without data sets with a one-class network (result-dependent sensitivity analysis)"


def without_one_class(R, noisy=NOISY):
    """the same tests without the data sets in which a network of the joint or a target path predicts one class only, in the clean or the
    noisy condition. The choice of the data sets depends on the results, so this is a sensitivity analysis. An assignment that got a
    substitute and a score that was replaced by the class shares never cause an exclusion."""
    def one_class(k, s, c, role):
        u = R.unit["%s_s%d_%s" % (k, s, c)]
        rec = u["runs"][u["roles"][role]]
        return role not in u["substitutes"] and not rec["replaced"] and rec["test"]["top_share"] == 1
    flat = {k for k in R.keys for c in (CLEAN, noisy) for p in ("joint", "target1", "target3") for s in R.splits(k) for a, b in pairs(p, SIX) for r in SEEDS if one_class(k, s, c, "%s|%s|%d" % (a, b, r))}
    keep = [k not in flat for k in R.keys]
    return dict(left_out=sorted(flat), **({} if not flat or sum(keep) < 2 else judged_main(R, noisy=noisy, keep=keep)))


def judged_main(R, measure="acc", noisy=NOISY, keep=None, **more):
    """the rules of Sections 6 and 7 on the interactions of these data sets; in the main noise condition with the pairs of the constant arm"""
    return J.judge(**interactions(R, measure, noisy, keep), **(dict(pairs=matches(R, keep=keep)) if noisy == NOISY else {}), **more)


def repetitions(R, g):
    """the main tests again: other measures, settings, data sets and noise"""
    out = {"S7a balanced accuracy": judged_main(R, "bal")}
    e = {k: v for k, v in interactions(R, "ece").items()}                    # positive: the calibration error of A and B rises more under noise
    out["S7b calibration error"] = J.judge(**e, limit=Fr(0), unit="(error from 0 to 1)")       # EQUIV is described here, never tested
    out["main tests" + ONE_CLASS] = without_one_class(R)
    rob = {}
    for name in FURTHER_SETTINGS:
        if R.missing(MAIN, name):
            rob[name] = None
            continue
        v = {p: R.gamma(p, setting=name) for p in ("published", "target1", "target3")}
        rob[name] = J.only_target(v["published"], v["target1"], v["target3"])
    hs = J.holm([Fr(1) if x is None else x["p"] for x in rob.values()])
    out["S8 other learning rate and wider network"] = {n: "not complete" if x is None else dict(x["tests"], holm_p=float(h), verdict=J.verdict(x["parts"], h, J.LIMIT)) for (n, x), h in zip(rob.items(), hs)}
    out["S9a without data sets with related rows"] = judged_main(R, keep=[not x["related_rows"] for x in R.sets])
    one = []
    for j in range(len(R.keys)):
        q = {k: v[:j] + v[j + 1:] for k, v in g.items()}
        d = [minus(q["pub"], q["l1"]), minus(q["pub"], q["l3"])]
        one.append({n: (float(mean(v)), float(J.flip_p(v))) for n, v in (("published", q["pub"]), ("P1", minus(q["pub"], q["joint"])), ("P2 level 1", d[0]), ("P2 level 3", d[1]))})
        one[-1]["P2 together (smaller of the two means)"] = (float(min(mean(x) for x in d)), float(J.together(d)[0]))
    out["S9b one data set left out at a time"] = {n: dict(smallest_mean=min(x[n][0] for x in one), largest_mean=max(x[n][0] for x in one), largest_p=max(x[n][1] for x in one)) for n in one[0]}
    for k in CENSUS:
        if k in R.keys:
            out["S9c without " + k] = judged_main(R, keep=[x != k for x in R.keys])
    whole = {c: None if R.missing((c,)) else interactions(R, noisy=c) for c in OTHER_NOISE}
    p2 = {c: None if v is None else J.only_target(v["pub"], v["l1"], v["l3"]) for c, v in whole.items()}
    for (c, name), h in zip(OTHER_NOISE.items(), J.holm([Fr(1) if x is None else x["p"] for x in p2.values()])):           # P2 under the three further kinds of noise is one family
        out[name] = "not complete" if whole[c] is None else dict(J.judge(**whole[c]), P2_in_the_family_of_three=dict(p=float(p2[c]["p"]), holm_p=float(h), verdict=J.verdict(p2[c]["parts"], h, J.LIMIT)))
        if whole[c] is not None:
            out[name + ONE_CLASS] = without_one_class(R, c)
    return out


def noise_rates(R):
    """lead of A and B over the four baselines, and loss of every arm, by the rate of symmetric noise"""
    rates = [(n, c) for n, c in ((0, CLEAN), (10, "sym10"), (20, NOISY), (40, "sym40")) if not R.missing((c,))]
    out = {"A and B minus baselines, %s, %d%%" % (p, n): quiet(describe(R.lead(pairs(p, A_B), pairs(p, BASE), c))) for p in ("published", "joint", "target1", "target3") for n, c in rates}     # descriptive
    arms = [("none", "none")] + [(p, r) for p in ("published", "joint", "target1", "target3") for r in SEVEN]
    return dict(out, accuracy={"%s, %s, %d%%" % (a, r, n): float(mean(R.value("acc", a, r, c))) for a, r in arms for n, c in rates})


def exact_match(R, g):
    """A and B replayed with exactly the target decay"""
    out = {}
    for n in LEVELS:
        v, own = R.gamma("exact%d" % n), g["l%d" % n]
        d = minus(v, own)
        out["level %d" % n] = {"interaction": describe(v), "exact minus tuned": describe(d), "P2": describe(minus(g["pub"], v)), "half minus rest": describe([p_ / 2 - x for p_, x in zip(g["pub"], v)]),
                               "half plus rest": describe([p_ / 2 + x for p_, x in zip(g["pub"], v)]),
                               "exact_match_differs": J.exact_depends(d),        # version 7: the rule lives in judge.py; version 9.2: the key follows the sentence of protocol Section 7
                               "assignments_without_exact_match": sum(x.startswith("exact%d" % n) for u in R.names((CLEAN, NOISY)) for x in R.unit[u]["substitutes"]),
                               "exact_match_arm": exact_counts(R, n)}                  # version 8: reporting only
    return out


def exact_counts(R, n):
    """version 8: how the exact-match arm of level n was filled, in the two main conditions (reporting only; no
    decision and no clause uses it): assignments, actual replays (an assignment with a run of its own), substitutes (the closest tuned run
    or no run stands in, Section 4.8) with their reasons, and assignments whose score was replaced by the class shares"""
    out = dict(assignments=0, actual_replays=0, substitutes=0, substitutes_by_reason={}, replaced_scores=0)
    for u in R.names((CLEAN, NOISY)):
        unit = R.unit[u]
        for role in sorted(x for x in unit["roles"] if x.startswith("exact%d|" % n)):
            why = unit["substitutes"].get(role)
            out["assignments"] += 1
            out["actual_replays"] += why is None
            out["substitutes"] += why is not None
            if why is not None:
                out["substitutes_by_reason"][why] = out["substitutes_by_reason"].get(why, 0) + 1
            out["replaced_scores"] += bool(unit["runs"][unit["roles"][role]].get("replaced"))
    return out


def per_set(g, keys, limit=J.LIMIT):
    """version 8: the contrast of every data set behind the main tests and its spread (descriptive, no p value): P1, P2 at both
    levels, the four parts of P3, Loss, Levels and EQUIV (published minus matched constants). Version 9: first the published
    interaction Gamma_pub itself, the quantity of the start, and for every row its spread (largest minus smallest)"""
    pub = g["pub"]
    rows = {"Gamma_pub": list(pub), "P1": minus(pub, g["joint"]), "P2 level 1": minus(pub, g["l1"]), "P2 level 3": minus(pub, g["l3"]),
            **{"P3 " + k: v for k, v in J.p3_parts(pub, {1: g["l1"], 3: g["l3"]}).items()}, "Loss": minus(pub, g["gce"]), "Levels": minus(g["l1"], g["l3"]),
            "EQUIV": minus(pub, g["matched"])}
    return {k: dict(n=len(v), smallest=float(min(v)), largest=float(max(v)), spread=float(max(v) - min(v)), limit=float(limit), above_plus_limit=sum(x > limit for x in v), below_minus_limit=sum(x < -limit for x in v),
                    per_data_set=dict(zip(keys, (float(x) for x in v)))) for k, v in rows.items()}


# ---------------------------------------------------------------------------------------------- descriptions
def tuning_report(R, conditions, setting="main"):
    """protocol Section 9: how close the runs came to the target"""
    out = {}
    for c, n in product(conditions, LEVELS):
        t = [R.unit[u]["tuning"] for u in R.names((c,), setting)]
        note = lambda x, rule, r: x["target%d|%s|%d" % (n, rule, r)]
        rules = {}
        for rule in SIX:
            v = [note(x, rule, r) for x in t for r in SEEDS]
            off = [abs(x["ratio"] - 1) for x in v if x["ratio"] is not None]
            rules[rule] = dict(runs=len(v), hits=sum(x["hit"] for x in v) / len(v), more_than_25_percent_off=sum(x["far"] for x in v) / len(v), without_a_usable_run=sum(x["run"] is None for x in v), largest_deviation=max(off, default=None),
                               mean_trials=sum(x["trials"] for x in v) / len(v), mean_known_runs=sum(x["known_runs"] for x in v) / len(v), states={s: sum(x["state"] == s for x in v) for s in sorted({x["state"] for x in v})})
        hit = lambda x, r, which: all(note(x, rule, r)["hit"] for rule in which)
        out["%s, level %d" % (SHORT[c], n)] = dict(blocks=len(t) * 3, all_four_baselines_hit=sum(hit(x, r, BASE) for x in t for r in SEEDS) / len(t) / 3, all_six_rules_hit=sum(hit(x, r, SIX) for x in t for r in SEEDS) / len(t) / 3, rules=rules)
        if setting == "main":                                                # strength of seed 0 used unchanged for seeds 1 and 2
            goal = [T.target_dose(n, R.unit[u]["lr"], R.unit[u]["steps"]) for u in R.names((c,))]
            for rule in SIX:                                                 # a hit is within 10% of the target in exact fractions (Section 10); a run that is not usable is no hit
                recs = [R.unit[u]["runs"][R.unit[u]["roles"]["transfer%d|%s|%d" % (n, rule, r)]] for u in R.names((c,)) for r in SEEDS[1:]]
                dose = [x.get("dose") if x.get("usable") else None for x in recs]
                off = [None if d is None else abs(Fr(d) / Fr(g) - 1) for d, g in zip(dose, [g for g in goal for _ in SEEDS[1:]])]
                rules[rule]["transfer"] = dict(hits=sum(x is not None and x <= Fr(1, 10) for x in off) / len(off), median_deviation=float(np.median([float(x) for x in off if x is not None])) if any(x is not None for x in off) else None,
                                               accuracy_minus_tuned=float(mean(minus(R.value("acc", "transfer%d" % n, rule, c, seeds=SEEDS[1:]), R.value("acc", "target%d" % n, rule, c, seeds=SEEDS[1:])))))
    return out


def selection_report(R, conditions):
    """ties, list ends, zero decay, candidates that were not usable, and how often clean validation labels would have chosen something else"""
    out = {}
    for c in conditions:
        units, rows = [R.unit[u] for u in R.names((c,))], {}
        for u in units:
            for name, x in u["choices"].items():
                if "candidates" in x and x["run"]:
                    rows.setdefault(name, []).append(x)
        out[SHORT[c]] = {n: dict(selections=len(v), with_ties=sum(x["ties"] > 1 for x in v), zero_decay=sum(x["spec"]["rule"] == "none" for x in v), strength_at_low_end=sum(x["strength_end"] == "low" for x in v), strength_at_high_end=sum(x["strength_end"] == "high" for x in v),
                                 rate_at_low_end=sum(x["rate_end"] == "low" for x in v), rate_at_high_end=sum(x["rate_end"] == "high" for x in v), clean_labels_choose_other=sum(x["run"] != x["clean_labels_choose"] for x in v)) for n, v in rows.items()}
        out[SHORT[c] + ", all six rules chose zero decay"] = sum(all(u["choices"]["joint|" + r]["run"] and u["choices"]["joint|" + r]["spec"]["rule"] == "none" for r in SIX) for u in units)
        out[SHORT[c] + ", mean number of different runs among the six choices"] = float(np.mean([len({u["choices"]["joint|" + r]["run"] for r in SIX}) for u in units]))
        out[SHORT[c] + ", winner not usable at every learning rate"] = {r: sum(u["winner_not_usable_everywhere"].get(r, False) for u in units) for r in SEVEN + ("CPR",)}
        out[SHORT[c] + ", of these: winner lost only because a rate did not try it"] = {r: sum(u["winner_lost_only_because_not_tried"].get(r, False) for u in units) for r in SEVEN + ("CPR",)}     # version 6
        out[SHORT[c] + ", candidates"] = {n: dict(mean_usable=float(np.mean([u["candidates"][n]["usable"] for u in units])), **largest([u["candidates"][n]["largest"] for u in units])) for n in units[0]["candidates"]}
    return out


def largest(values):
    """median and smallest value of the largest usable decay over the cells; a cell without a usable candidate has no value and is counted,
    never read as zero"""
    ok = [x for x in values if x is not None]
    return dict(largest_decay_median=float(np.median(ok)) if ok else None, largest_decay_smallest_cell=min(ok) if ok else None, cells=len(values), cells_without_a_usable_candidate=len(values) - len(ok),
                reason=None if ok else "no cell has a usable candidate")


COUNTED = ("Denominators: trained_networks counts the evaluation networks that were trained (the record of the class shares, which is no "
           "network, is not one of them); training_attempts, repeated_once, replaced, replacement_reasons, factor_not_positive and "
           "training_counts_missing count these networks; assigned_scores counts the assignments of every arm, rule and seed, and its sources "
           "say whether a score came from the assignment's own network, from a substitute network (an assignment listed in substitutes whose "
           "score comes from another network, such as the closest tuned network for an exact replay that was not usable), each with or without "
           "test scores replaced by the class shares, or from the class shares without any network; substitute_records counts the assignments "
           "listed in substitutes and equals the last three sources together; class_share_records counts the cells that hold the record of the "
           "class shares. Every count is given for the main setting and for every robustness setting apart.")   # version 9, 9.1
SOURCES = ("own network", "own network, scores replaced by the class shares", "substitute network", "substitute network, scores replaced by the class shares",
           "class shares, no network")                                       # version 9.1: the sources of an assigned score


def score_source(unit, role):
    """version 9.1: which of SOURCES supplied the score of the assignment `role` of a cell"""
    x = unit["roles"][role]
    if x == "shares":
        return SOURCES[4]
    first = 2 if role in unit["substitutes"] else 0
    return SOURCES[first + bool(unit["runs"][x]["replaced"])]


def run_report(R):
    """runs that were replaced, repeated, or had a decay factor that was not positive; assignments that got a substitute; wrong labels in the
    inner parts. Version 9: trained networks, their training attempts, the assigned scores and the replacements by the class
    shares are counted apart, each with its denominator, for the main setting (keys "clean", "noisy", ...) and for every robustness setting
    (keys "<condition>, setting <name>"); the key "denominators" says once what each count counts"""
    out = {"denominators": COUNTED}
    for setting, c in product(V.SETTINGS, D.CONDITIONS):
        units = [R.unit[u] for u in R.names((c,), setting) if u in R.unit]
        if units:
            name = SHORT[c] if setting == "main" else "%s, setting %s" % (SHORT[c], setting)
            runs, why = [r for u in units for x, r in u["runs"].items() if x != "shares"], {}     # trained networks only
            source, lost = dict.fromkeys(SOURCES, 0), []
            for u in units:
                # version 9.1: a score that a substitute network supplies (an assignment listed in substitutes, e.g. an exact replay
                # that was not usable and falls back to the closest tuned network) is no score of the assignment's own network
                lost += [r for r in u["substitutes"] if r not in u["roles"]] + [r for r, x in u["roles"].items() if x == "shares" and r not in u["substitutes"]]
                for role, x in u["roles"].items():
                    source[score_source(u, role)] += 1
            records = sum(len(u["substitutes"]) for u in units)
            if lost or sum(source[k] for k in SOURCES[2:]) != records:       # the categories reconciled against the substitute records
                raise SystemExit("The results cannot be used: the sources of the scores of %s do not reconcile with the substitute records "
                                 "(%d substitute records, %d scores from substitutes or the class shares; without a counterpart: %s)" % (name, records, sum(source[k] for k in SOURCES[2:]), sorted(lost)[:5]))
            for u in units:
                for arm, reason in u["substitutes"].items():
                    why.setdefault(reason, {}).setdefault("|".join(arm.split("|")[:2]), 0)
                    why[reason]["|".join(arm.split("|")[:2])] += 1
            reasons = lambda field: {x: sum(r.get(field) == x for r in runs) for x in sorted({r[field] for r in runs if r.get(field)})}
            factor = [r["factor_min"] for r in runs if r.get("finite") and r.get("factor_min") is not None]
            usable = [r for r in runs if r.get("usable") and r["dose"] > 0]
            early = [r["dose_early"] / r["dose"] for r in usable if r.get("dose_early") is not None]
            layers = {}
            for r in usable:
                layers.setdefault(r["spec_rule"], []).append([x / r["dose"] for x in r["dose_layers"]])
            out[name] = dict(cells=len(units), trained_networks=len(runs), training_attempts=sum(r["attempts"] for r in runs), assigned_scores=sum(source.values()), assigned_scores_by_source=source,
                             substitute_records=records,
                             class_share_records=sum("shares" in u["runs"] for u in units),
                             replaced=sum(r["replaced"] for r in runs), replacement_reasons=reasons("replace_reason"), averaged_replacement_reasons=reasons("average_replace_reason"),
                             training_counts_missing=reasons("counts_reason"),
                             repeated_once=sum(r.get("attempts") == 2 for r in runs), factor_not_positive=sum(bool(r.get("nonpositive")) for r in runs),
                             smallest_decay_factor=dict(smallest=min(factor), median=float(np.median(factor))) if factor else None,
                             decay_share_before_window_16=dict(smallest=min(early), median=float(np.median(early)), largest=max(early)) if early else None,
                             decay_of_each_tensor_relative_to_the_total_median={rule: np.median(np.array(v), 0).round(4).tolist() for rule, v in sorted(layers.items())}, substitutes=why)
            rows = []
            for k in R.keys:
                for split in R.infos[k]["splits"]:
                    x = split["noise"][c]
                    rows.append((x["changed_inner"] / x["inner_rows"], (x["changed"] - x["changed_inner"]) / (split["train"] - x["inner_rows"])))
            for i, part in enumerate(("inner training", "validation")):
                out[name]["share of wrong labels, %s: smallest, mean, largest" % part] = [float(f([x[i] for x in rows])) for f in (min, np.mean, max)]
    return out


def decay_report(R, conditions):
    """total decay as the equivalent constant coefficient: median [smallest, largest] over all runs; share of the layers"""
    out = {}
    for c in conditions:
        arms = [(p, r) for p in ("published", "joint", "target1", "target3") for r in SEVEN] + ([("gce", r) for r in SEVEN] if c in MAIN else []) + [("joint", "CPR")]
        for a, b in arms:
            v = [r["equivalent"] for r in R.all_records(c, [(a, b)]) if r["equivalent"] is not None]
            out["%s, %s, %s" % (SHORT[c], a, b)] = dict(median=float(np.median(v)), smallest=min(v), largest=max(v), runs=len(v)) if v else None
    return out


def collapse_report(R, conditions):
    """do the rules still predict different classes, or does strong decay leave one class only? Version 8: for all six paths
    of Section 4.4, the rate-only and the strength-only path included, computed from the stored predictions; the exclusion rule of the
    one-class sensitivity analysis (without_one_class: joint and both targets) is unchanged"""
    out = {}
    for c, p in product(conditions, PATHS):
        if any(p not in R.unit[u]["agreement"] for u in R.names((c,))):     # a path without runs in this condition is not described
            continue
        rows = []
        for k in R.keys:
            for s in R.splits(k):
                recs = [R.record(k, s, c, p, x, r) for x in SIX for r in SEEDS]
                n, u = recs[0]["test"], R.unit["%s_s%d_%s" % (k, s, c)]
                # version 9: scores of the assignment's own network; version 9.1: an assignment listed in substitutes
                # is never counted as its own network (score_source)
                kind = [score_source(u, "%s|%s|%d" % (p, x, r)) for x in SIX for r in SEEDS]
                own = [x for x, q in zip(recs, kind) if q == SOURCES[0]]
                rows.append((u["steps"], R.infos[k]["index"], s, np.mean([x["test"]["top_share"] for x in recs]), np.mean([x["test"]["top_share"] == 1 for x in recs]),
                             np.mean([100 * (x["test"]["correct"] - max(n["class_n"])) / n["n"] for x in recs]), u["agreement"][p],
                             sum(x["test"]["top_share"] == 1 for x in own), len(own), sum(x["replaced"] for x in recs), kind.count(SOURCES[2])))
        rows.sort(key=lambda x: x[:3])                                       # length of the training, then data set and split; never an outcome
        third = max(1, len(rows) // 3)

        def part_of(part):
            d = dict(zip(("largest_predicted_share", "assignments_that_predict_one_class", "accuracy_minus_majority_share", "agreement_between_rules"), np.mean([r[3:7] for r in part], 0).round(4).tolist()))
            one, own, shares, other = (sum(r[i] for r in part) for i in (7, 8, 9, 10))
            # version 9: a score replaced by the class shares predicts one class without a network that does; genuine one-class
            # networks are counted among the assignments scored by their own network, the replacements apart (denominator: all assignments);
            # version 9.1: scores of a substitute network (not replaced) are counted apart as well
            total = own + shares + other
            return dict(d, networks_that_predict_one_class=round(one / own, 4) if own else None, networks_scored_by_their_own_network=own,
                        assignments_scored_by_the_class_shares=round(shares / total, 4), assignments_scored_by_a_substitute_network=round(other / total, 4), assignments=total)
        out["%s, %s" % (SHORT[c], p)] = {name: part_of(part) for name, part in (("all", rows), ("shortest third", rows[:third]), ("longest third", rows[-third:]))}
    return out


def frozen_report(R):
    """descriptive: every tuned rule replaced by one constant, frozen from the development
    sets before the new data and the same in clean and noisy training"""
    frozen, own, pub = R.gamma("frozen"), R.gamma("constant"), R.gamma("published")
    return {"interaction with the frozen constants": quiet(describe(frozen)), "own decay minus frozen constants": quiet(describe(minus(own, frozen))), "published minus frozen constants": quiet(describe(minus(pub, frozen))),
            "frozen constants": R.ramps["frozen_constants"]}


def noise_report(R):
    """realised class-dependent noise of every split: order of the classes and transition matrix (rows: true class, columns: observed)"""
    out = {}
    for k in R.keys:
        for split in R.infos[k]["splits"]:
            x = split["noise"]["cls20"]
            out["%s split %d" % (k, split["split"])] = dict(order=x.get("order"), transition=x.get("transition"), changed=x["changed"], training_rows=split["train"])
    return out


def add_exact_clause(main, exact):
    """protocol Section 7, last rule (version 7; a function of its own since version 9.2, so that a test pins it): the exact-match clause of judge.py is appended after every other clause of the main result and replaces none. exact: the
    result of exact_match(). Returns main."""
    clause = J.exact_clause({int(n.split()[-1]): x["exact_match_differs"] for n, x in exact.items()})
    if clause:
        main["clauses"].append(clause)
    return main


def beside(main, per, one_class, limit=J.LIMIT, unit="points"):
    """version 9.2: values that the analysis computes already, to be printed beside the main estimate of P1
    and its conditional guarantee, and the origin of the EQUIV margin beside the EQUIV result; no new statistic, test or margin. P1: the data
    sets with a positive difference and their number (main tests, P1), the smallest and largest per-set difference (per_set_contrasts, P1),
    the Holm p (the test of the main family), the sign test without zeros (raw), and the raw sign-flip p and the Holm p after leaving out the
    data sets with a one-class network (the result-dependent sensitivity analysis of repetitions(); not computed when no set is left out or
    fewer than two remain). EQUIV: the margin and the fixed sentence of its origin (judge.MARGIN_ORIGIN, rule (i) of the Amount clause)."""
    t, q = main["tests"]["P1"], one_class.get("tests", {}).get("P1")
    without = dict(left_out=list(one_class["left_out"]))
    if q is not None:
        without.update(data_sets=q["n"], p=q["p"], holm_p=q.get("holm_p"))
    else:
        without["reason"] = "no data set has a one-class network" if not one_class["left_out"] else "fewer than two data sets are left"
    return dict(P1=dict(data_sets=t["n"], positive=t["positive"], smallest=per["P1"]["smallest"], largest=per["P1"]["largest"], holm_p=t.get("holm_p"),
                        sign_test_p=t["sign_test_p"], without_one_class=without),
                EQUIV_margin=dict(margin=float(limit), origin=J.MARGIN_ORIGIN.format(limit="%.2f %s" % (float(limit), unit))))


def beside_lines(b):
    """version 9.2: the lines of beside(), printed in the main result directly after the table of estimates"""
    p, w = b["P1"], b["P1"]["without_one_class"]
    if "p" in w:
        rest = "without the data sets with a one-class network (left out: %s; a result-dependent sensitivity analysis): raw sign-flip p %s, Holm p %s, %d data sets" % (
            ", ".join(w["left_out"]), fmt(w["p"]), fmt(w["holm_p"]), w["data_sets"])
    else:
        rest = "without the data sets with a one-class network: not computed, because %s" % w["reason"]
    return ["P1 beside its main estimate (values of this analysis; the conditional guarantee stated below covers the Holm p only): positive in %d of %d "
            "data sets; per-set differences from %.4g to %.4g points; Holm p %s; sign test without zeros, raw p %s; %s." % (
                p["positive"], p["data_sets"], p["smallest"], p["largest"], fmt(p["holm_p"]), fmt(p["sign_test_p"]), rest),
            "EQUIV margin of %.2f points, fixed after the pilot (the development runs): %s" % (b["EQUIV_margin"]["margin"], b["EQUIV_margin"]["origin"]), ""]


def analyse(R):
    gone = R.missing((CLEAN, NOISY))
    if gone:
        raise SystemExit("The main tests need every cell. Missing: %d, for example %s" % (len(gone), gone[:5]))
    g, conditions = interactions(R), [c for c in D.CONDITIONS if not R.missing((c,))]
    peak = {SHORT[c]: {n: sum(R.unit[u]["peak"][n] for u in R.names((c,))) for n in ("runs", "condition_held", "before_the_last_update", "coefficient_fell", "events", "events_before_an_update", "events_with_a_lower_coefficient")}
            for c in (CLEAN, NOISY)}
    main, exact = J.judge(**g, pairs=matches(R)), exact_match(R, g)
    add_exact_clause(main, exact)                                            # protocol Section 7: added, never replacing a clause
    out = dict(role=R.role, identity=R.identity, data_sets=R.keys, excluded=R.excluded, absent=sorted(R.absent), main=main, qualification=J.QUALIFICATION,      # version 8
               per_set_contrasts=per_set(g, R.keys), exact_match=exact, frozen_constants=frozen_report(R),
               other_paths={p: quiet(describe(R.gamma(p))) for p in ("rate", "strength")}, noise_rates=noise_rates(R), repetitions=repetitions(R, g), secondary=secondary(R, main["verdicts"]["start"]),
               closeness=tuning_report(R, conditions), selection=selection_report(R, conditions), runs=run_report(R), decay=decay_report(R, conditions), collapse=collapse_report(R, conditions), peak_norm=peak,
               class_dependent_noise=noise_report(R))
    # version 9.2: values computed above, printed beside the main estimate of P1 and beside EQUIV (after `out`
    # is built, so that nothing is computed in another order)
    main["beside"] = beside(main, out["per_set_contrasts"], out["repetitions"]["main tests" + ONE_CLASS])
    return dict(out, closeness_other_settings={n: tuning_report(R, MAIN, n) for n in FURTHER_SETTINGS if not R.missing(MAIN, n)})


# ---------------------------------------------------------------------------------------------- files
def tidy(x):
    """JSON has no NaN: a value that does not exist becomes null"""
    if isinstance(x, dict):
        return {k: tidy(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [tidy(v) for v in x]
    return None if isinstance(x, float) and x != x else x


def table(R, path):
    """one row per data set, condition, arm and rule: the input of every later table and of the second, independent analysis"""
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["data_set", "condition", "setting", "arm", "rule"] + list(MEASURES) + ["train_accuracy", "train_accuracy_true_labels", "wrong_labels_reproduced", "marked_labels_predicted", "equivalent_constant",
                                                                                     "train_accuracy_correct_labels", "wrong_labels_repaired"])
        for setting, c in product(V.SETTINGS, D.CONDITIONS):
            if setting != "main" and c not in MAIN or R.missing((c,), setting):
                continue
            for k in R.keys:
                roles = R.unit[R.names((c,), setting)[0]]["roles"]
                arms = sorted({tuple(x.split("|")[:2]) for x in roles if not x.startswith("transfer")})
                for arm, rule in arms + ([(a + "+", r) for a, r in AVERAGED] if setting == "main" and c in MAIN else []):
                    recs = [R.record(k, s, c, arm.rstrip("+"), rule, r, setting) for s in R.splits(k) for r in SEEDS]
                    ok = [x for x in recs if x["finite"] and x.get("train_correct") is not None]           # counts that are missing with their reason are left out
                    extra = ([x["train_correct"] / x["train_n"] for x in ok], [(x["train_correct"] - x["wrong_reproduced"] + x["wrong_repaired"]) / x["train_n"] for x in ok], [x["wrong_reproduced"] / x["wrong_n"] for x in ok if x["wrong_n"]],
                             [x["marked_predicted"] / x["marked_n"] for x in ok if x.get("marked_n")], [x["equivalent"] for x in ok if x["equivalent"] is not None],
                             [(x["train_correct"] - x["wrong_reproduced"]) / (x["train_n"] - x["wrong_n"]) for x in ok if x["train_n"] > x["wrong_n"]], [x["wrong_repaired"] / x["wrong_n"] for x in ok if x["wrong_n"]])
                    i = R.keys.index(k)
                    w.writerow([k, c, setting, arm, rule] + ["%.12g" % float(R.value(m, arm, rule, c, setting)[i]) for m in MEASURES] + ["%.10g" % np.mean(v) if v and not arm.endswith("+") else "" for v in extra])


HEAD = ["| Quantity | Mean | 95% interval | Raw p | Holm p | Sign test, raw p | Positive |", "|---|---:|---:|---:|---:|---:|---:|"]
CALIBRATION = (" Calibration error, clean test labels, clean training: this arm | the other arm | difference [95% interval] | noisy training: this arm | the other arm | difference [95% interval] |",
               "---:|---:|---:|---:|---:|---:|")


def fmt(x, form="%.3g"):
    return "—" if x is None else form % x


def raw_p(v):
    """the p value of the entry's own test; its kind is named unless it is the two-sided sign-flip test. A dash: no p value is given."""
    for key, kind in (("p", ""), ("tost_p", " (equivalence, sign-flip)"), ("tost_t_p", " (equivalence, t)"), ("one_sided_t_p", " (one-sided t)"), ("p_in_holm", " (in Holm; not tested)")):
        if v.get(key) is not None:
            return "%.3g%s" % (v[key], kind)
    return "—"


def sign_cell(v):
    """the sign-test column: the two-sided sign test, or for EQUIV the exact p of the two shifted sign tests (descriptive)"""
    if v.get("sign_test_upper_p") is not None:
        return "%.3g and %.3g (shifted to -%g and +%g; conditional, sets at the bound left out)" % (v["sign_test_upper_p"], v["sign_test_lower_p"], v["margin"], v["margin"])   # version 9
    return fmt(v.get("sign_test_p"))


def lines(x):
    """any nested result as Markdown: tables for test results, lists for the rest. Entries without a p value are allowed."""
    if not isinstance(x, dict):
        return [str(x)]
    tests = {k: v for k, v in x.items() if isinstance(v, dict) and "positive" in v}
    cal = any("calibration" in v for v in tests.values())

    def row(k, v):
        text = "| %s | %.4g | [%.4g, %.4g] | %s | %s | %s | %d/%d |" % (k, v["mean"], *v["interval"], raw_p(v), fmt(v.get("holm_p")), sign_cell(v), v["positive"], v["n"])
        if "calibration" in v:
            for w in ("clean", "noisy"):
                c = v["calibration"][w]
                text += " %.4g | %.4g | %.4g [%.4g, %.4g] |" % (c["this"], c["other"], c["difference"], *c["interval"])
        elif cal:
            text += " | | | | | |"
        return text
    L = [HEAD[0] + (CALIBRATION[0] if cal else ""), HEAD[1] + (CALIBRATION[1] if cal else "")] + [row(k, v) for k, v in tests.items()] + [""] if tests else []
    L += ["- %s: 90%% t interval %.3g to %.3g, %s" % (k, *v["t_interval_90"], "condition met: %s" % v["met"] if "met" in v else "within ±%g: %s" % (v["margin"], v["equivalent"]) if "equivalent" in v
                                                     else "not tested (description)") for k, v in tests.items() if "t_interval_90" in v]
    L += ["- %s: 90%% interval from inverting the sign-flip test %s to %s (next to the 95%% bootstrap interval)" % (k, fmt(v["interval_90_sign_flip"][0], "%.4g"), fmt(v["interval_90_sign_flip"][1], "%.4g"))
          for k, v in tests.items() if "interval_90_sign_flip" in v]
    for k, v in x.items():
        if k not in tests:
            L += ["- %s: %s" % (k, json.dumps(v, ensure_ascii=False))]
    return L


def judged(x):
    """clauses, the table of all estimates, the threshold indicators and the combined tests of P2 and P3"""
    t, v = x["tests"], x["verdicts"]
    L = ["> " + c for c in x["clauses"]] + [""] + lines({k: e for k, e in t.items() if "mean" in e})
    if "beside" in x:                                                        # version 9.2: only the main result has it
        L += beside_lines(x["beside"])
    L += ["| Threshold of %g | Observed mean reaches it in size | Lower end of the 95%% interval above it | Upper end below its negative |" % next(e["threshold"]["limit"] for e in t.values() if "threshold" in e),
          "|---|---|---|---|"] + ["| %s | %s | %s | %s |" % (k, e["threshold"]["mean_size_at_least_limit"], e["threshold"]["lower_end_above_limit"], e["threshold"]["upper_end_below_minus_limit"])
                                  for k, e in t.items() if "threshold" in e] + [""]
    L += ["| Combined test | Raw p | Holm p | Note |", "|---|---:|---:|---|",
          "| P2: both levels together | %s | %s | smaller of the two means %.4g; the two directions agree: %s |" % (fmt(t["P2"].get("p")), fmt(t["P2"].get("holm_p")), t["P2"]["smallest_mean"], t["P2"]["directions_agree"]),
          "| P3: the four parts together | %s | %s | %s |" % (fmt(t["P3"].get("p")), fmt(t["P3"].get("holm_p")), "second family open" if x["second_family_open"] else "not tested: the second family is closed")]
    L += ["", "Verdicts: %s." % "; ".join("%s: %s" % (n, r) for n, r in v.items() if n != "reversed") + (" Reversal at level %s." % " and ".join(map(str, v["reversed"])) if v["reversed"] else ""),
          "Share left of the published interaction (given only if the start is established): %s" % (json.dumps(x["share_left"]) if x["share_left"] else "not given")]
    return L


def target_lines(closeness):
    """protocol Section 7: hit rates and the largest deviation from the target stand next to every target result"""
    L = []
    for k, v in closeness.items():
        worst = max(((x["largest_deviation"], r) for r, x in v["rules"].items() if x["largest_deviation"] is not None), default=(None, None))
        L.append("- %s: all six rules hit in %.1f%% of the blocks, all four baselines in %.1f%%; hits by rule: %s; largest deviation %s." % (
            k, 100 * v["all_six_rules_hit"], 100 * v["all_four_baselines_hit"], ", ".join("%s %.1f%%" % (r, 100 * x["hits"]) for r, x in v["rules"].items()), "none" if worst[0] is None else "%.0f%% (%s)" % (100 * worst[0], worst[1])))
    return L


def closeness_lines(closeness):
    """protocol Section 9 for every rule"""
    L = ["| Condition and level | Rule | Hits | More than 25% off | Without a usable run | Largest deviation | Mean trials | Mean known runs | States | Hits with the strength of seed 0 | Accuracy then, minus tuned |",
         "|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|"]
    for k, v in closeness.items():
        for r, x in v["rules"].items():
            tr = x.get("transfer")
            L.append("| %s | %s | %.1f%% | %.1f%% | %d | %s | %.2f | %.2f | %s | %s | %s |" % (k, r, 100 * x["hits"], 100 * x["more_than_25_percent_off"], x["without_a_usable_run"], "—" if x["largest_deviation"] is None else "%.0f%%" % (100 * x["largest_deviation"]),
                                                                                    x["mean_trials"], x["mean_known_runs"], ", ".join("%s %d" % y for y in x["states"].items()), "—" if tr is None else "%.1f%%" % (100 * tr["hits"]),
                                                                                    "—" if tr is None or tr["accuracy_minus_tuned"] is None else "%.2f" % tr["accuracy_minus_tuned"]))
    return L


def text_report(out):
    L = ["# F06-MC-010 results (%s data sets, n = %d)" % (out["role"], len(out["data_sets"])), ""]
    if out["role"] != "new":
        L += ["**Development results. They test the software and are not evidence for the paper's hypotheses.**", ""]
    ident, sec = out.get("identity") or {}, out["secondary"]
    L += ["Start record %s (first start %s); lock record %s, published digest %s; environment of every cell: %s." % (ident.get("start_sha256"), ident.get("first_started_at"), ident.get("lock_sha256") or "none",
                                                                                                                       ident.get("lock_published") or "none", json.dumps(ident.get("environment"), sort_keys=True)), ""]
    L += ["Excluded: %s. Absent cells: %d." % (out["excluded"] or "none", len(out["absent"])), "", "## Main result", ""] + judged(out["main"])
    L += ["", out["qualification"]]                                          # version 8: once, beside the main result table, for all contrasts
    L += ["", "Hits within 10% of the target, next to the target results (protocol Section 7):", ""] + target_lines({k: v for k, v in out["closeness"].items() if k.startswith(("clean", "noisy"))})
    L += ["", "### S18 constants with the decay of each rule (descriptive; its test is EQUIV above)", ""] + lines(sec["S18 constants with the decay of each rule"])
    L += ["", "### S19 split of the published interaction with the constants 1 and 3 (descriptive)", ""] + lines(sec["S19 split with constants 1 and 3"])
    L += ["", "### Frozen constants, one per rule (descriptive)", ""] + lines(out["frozen_constants"])
    L += ["", "## Other searched paths", ""] + lines(out["other_paths"]) + ["", "## By the rate of symmetric noise (data of the S22 figure: s22_noise_rates.csv)", ""] + lines({k: v for k, v in out["noise_rates"].items() if k != "accuracy"})
    for n, x in out["exact_match"].items():
        c = x["exact_match_arm"]                                             # version 8: printed counts, reporting only
        L += ["", "## Exact match, " + n, "", "Exact-match arm (A and B, clean and noisy training, all seeds): %d assignments, %d actual replays, %d substitutes (%s), %d scores replaced by the class shares." % (
            c["assignments"], c["actual_replays"], c["substitutes"], ", ".join("%s: %d" % y for y in sorted(c["substitutes_by_reason"].items())) or "none", c["replaced_scores"]), ""]
        L += lines({k: v for k, v in x.items() if k != "exact_match_arm"})
    lim = next(iter(out["per_set_contrasts"].values()))["limit"]             # version 8: per-set contrasts beside the sensitivity results
    L += ["", "## Per-set contrasts of the main tests and their spread (descriptive, no p value; next to the sensitivity analyses below)", "",
          "| Contrast | Data sets | Smallest | Largest | Spread | Above +%g | Below -%g |" % (lim, lim), "|---|---:|---:|---:|---:|---:|---:|"]
    L += ["| %s | %d | %.4g | %.4g | %.4g | %d | %d |" % (k, v["n"], v["smallest"], v["largest"], v["spread"], v["above_plus_limit"], v["below_minus_limit"]) for k, v in out["per_set_contrasts"].items()]
    L += ["", "Gamma_pub is the published interaction itself (the quantity of the start); the other rows are the contrasts of the main tests. "
          "Spread is the largest minus the smallest value over the data sets. No row carries a p value, and none is covered by the error guarantee."]   # version 9
    L += ["", "Per data set, in the order %s:" % ", ".join(out["data_sets"])] + ["- %s: %s" % (k, ", ".join("%.4g" % y for y in v["per_data_set"].values())) for k, v in out["per_set_contrasts"].items()]
    for n, x in out["repetitions"].items():
        L += ["", "## " + n, ""]
        if isinstance(x, dict) and "clauses" in x:
            L += judged(x) + (["", "Left out: %s" % x["left_out"]] if "left_out" in x else [])
            if "P2_in_the_family_of_three" in x:
                f = x["P2_in_the_family_of_three"]
                L += ["", "P2 in the family of the three further kinds of noise: raw p %s, Holm p over the three %s, verdict: %s." % (fmt(f["p"]), fmt(f["holm_p"]), f["verdict"])]
        elif n.startswith("S8"):
            for name, y in x.items():
                L += ["", "Setting " + name, ""] + lines(y)
        else:
            L += lines(x)
    for n, x in sec.items():
        if not n.startswith(("S18", "S19")):
            L += ["", "## " + n, ""] + lines(x)
    L += ["", "## How close the runs came to the target", "", "| Condition and level | All four baselines hit | All six rules hit |", "|---|---:|---:|"]
    L += ["| %s | %.1f%% | %.1f%% |" % (k, 100 * v["all_four_baselines_hit"], 100 * v["all_six_rules_hit"]) for k, v in out["closeness"].items()]
    L += [""] + closeness_lines(out["closeness"])
    for n, x in out.get("closeness_other_settings", {}).items():
        L += ["", "Setting " + n, ""] + closeness_lines(x)
    L += ["", "## Selections", "", "| Condition | Path and rule | Selections | Ties | Zero decay | Strength at low end | at high end | Rate at low end | at high end | Clean labels choose another |", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    L += ["| %s | %s | %s |" % (c, n.replace("|", " "), " | ".join(str(x[q]) for q in ("selections", "with_ties", "zero_decay", "strength_at_low_end", "strength_at_high_end", "rate_at_low_end", "rate_at_high_end", "clean_labels_choose_other")))
          for c, v in out["selection"].items() if isinstance(v, dict) for n, x in v.items() if isinstance(x, dict) and "selections" in x]
    L += [""] + ["- %s: %s" % (c, v) for c, v in out["selection"].items() if not c.endswith("candidates") and not (isinstance(v, dict) and any(isinstance(x, dict) for x in v.values()))]
    L += ["", "| Condition | Rule and learning rate | Usable candidates (mean) | Largest usable decay, median | in the smallest cell | Cells without a usable candidate |", "|---|---|---:|---:|---:|---:|"]
    L += ["| %s | %s | %.1f | %s | %s | %d of %d |" % (c.split(",")[0], n, x["mean_usable"], fmt(x["largest_decay_median"]), fmt(x["largest_decay_smallest_cell"]), x["cells_without_a_usable_candidate"], x["cells"])
          for c, v in out["selection"].items() if c.endswith("candidates") for n, x in v.items()]
    L += ["", "## Total decay as equivalent constant coefficient", "", "| Condition, path, rule | Median | Smallest | Largest |", "|---|---:|---:|---:|"] + ["| %s | %.3g | %.3g | %.3g |" % (k, v["median"], v["smallest"], v["largest"]) for k, v in out["decay"].items() if v]
    for n, x in (("Runs", out["runs"]), ("Predicted classes", out["collapse"]), ("Peak-norm condition", out["peak_norm"]),
                 ("Class-dependent noise: order of the classes and transition matrix of every split (rows: true class, columns: observed label)", out["class_dependent_noise"])):
        L += ["", "## " + n, ""] + lines(x)
    return "\n".join(L) + "\n"


def noise_csv(out, path):
    """the data of the S22 figure: lead of A and B over the baselines and accuracy of every arm, by the rate of symmetric noise"""
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["quantity", "path", "rule", "noise_percent", "mean", "interval_low", "interval_high"])
        for k, v in out["noise_rates"].items():
            if k == "accuracy":
                for name, m in v.items():
                    arm, rule, rate = name.split(", ")
                    w.writerow(["accuracy", arm, rule, rate.rstrip("%"), "%.10g" % m, "", ""])
            else:
                what, arm, rate = k.split(", ")
                w.writerow([what, arm, "", rate.rstrip("%"), "%.10g" % v["mean"], "%.10g" % v["interval"][0], "%.10g" % v["interval"][1]])


def main():
    a = argparse.ArgumentParser(description="analysis of F06-MC-010")
    for n in ("run", "data", "config", "ramps", "out"):
        a.add_argument("--" + n, required=True)
    a.add_argument("--role", choices=("development", "new"), required=True)
    a.add_argument("--freeze", help="lock record of the protocol; needed for the new data sets")
    a.add_argument("--lock-sha256", help="published digest of the lock record; needed for the new data sets")
    a.add_argument("--image-digest", help="file with the pinned sha256 of the containers (configs/container.sha256); needed for the new data sets")
    a = a.parse_args()
    R = Results(a.run, a.data, a.config, a.ramps, a.role, freeze=a.freeze, lock_sha256=a.lock_sha256, image_digest=a.image_digest)
    if a.role == "new" and len(R.keys) < 20:
        raise SystemExit("Fewer than 20 new data sets are usable; the protocol allows no main test.")
    out, folder = analyse(R), Path(a.out)
    out = tidy(dict(out, inputs=dict({p.name: D.sha(p) for p in sorted(V.SRC.glob("*.py"))}, config=D.sha(a.config), ramps=D.sha(a.ramps), data=D.sha(Path(a.data) / "MANIFEST.json"),
                                     lock=D.sha(a.freeze) if a.freeze else None, image_digest=D.sha(a.image_digest) if a.image_digest else None)))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "results.json").write_text(json.dumps(out, indent=1, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    (folder / "results.md").write_text(text_report(out), encoding="utf-8", newline="\n")
    table(R, folder / "data_set_values.csv")
    noise_csv(out, folder / "s22_noise_rates.csv")
    print(*out["main"]["clauses"], sep="\n")


if __name__ == "__main__":
    sys.exit(main())
