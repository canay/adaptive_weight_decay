"""F06-MC-010 Part B: which runs are needed, in which order, and every decision that depends on earlier runs (protocol Section 15).

Nothing here trains a network or opens a file. The plan is a set of independent strands. A strand asks for runs one after the other; if a
run is not finished yet, the strand stops there (exception Wait) and names this run. The first missing runs of all strands can be computed
at the same time on several processors. When every strand reaches its end, the same code gives the decisions and the table of results.

Roles of the result: arm|rule|seed -> run
  published|<rule>   seven rules at their published strength
  target|<rule>      tuned toward the total decay of the reference constant; the constant itself is exact
  exact|A, exact|B   path of the tuned run without feedback, scaled to exactly the target
  none|none          no decay; early|none is the same run at the epoch that the held-out images chose in the search run
  gce|fixed          generalised cross-entropy with its own searched constant
"""
import hashlib
import json
import math

import numpy as np

import tuning as T
from cifar_train import rates, steps_per_epoch

CONSTANTS, SEEDS, SEARCH_SEED, TRIALS = (0, .01, .03, .1, .3, 1, 3), (0, 1, 2), 9, 3
CONDITIONS = ("clean", "random1", "worst")
GCE = dict(loss="gce", q=.7)
CAP = dict(T.CAP, AWD=10000.0)                                                # the unit of AWD depends on the size of the gradients, which are much smaller here


class Wait(Exception):
    def __init__(self, job):
        super().__init__(job["id"])
        self.job = job


class NoReference(Exception):
    """version 6: a search of the constant without a usable candidate; the results that depend on it are empty with this reason"""


def job(condition, part, seed, spec, stop=None):
    x = dict(condition=condition, part=part, seed=seed, spec=spec, stop=stop)
    return dict(x, id="%s_%s_s%d_%s" % (condition, "full" if part == "all" else "search", seed, hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()[:12]))


def dose_of(constant, eta):
    """total decay of a constant under the learning rates eta"""
    return math.fsum(-np.log1p(-eta.ravel() * constant)) if constant else 0.0


def equivalent(dose, eta):
    """constant with this total decay under the learning rates eta"""
    if not 0 < dose < math.inf:
        return 0.0 if dose == 0 else math.nan
    lo, hi = 0.0, 1 / float(eta.max())
    for _ in range(200):
        mid = (lo + hi) / 2
        if mid * float(eta.max()) >= 1 or dose_of(mid, eta) > dose:
            hi = mid
        else:
            lo = mid
    return lo


def path_dose(path, eta):
    return math.fsum(math.fsum(-np.log1p(-row * c)) for c, row in zip(path, eta))


def scale_path(path, dose, eta):
    """k * path with exactly this total decay (relative error strictly below 1e-6), or None if the path is zero everywhere. The zero path is
    excluded first, also for a zero target; a zero target is met by the zero path (as in Part A)."""
    top = max(c * float(row.max()) for c, row in zip(path, eta))
    if min(path) < 0:
        raise ValueError("a coefficient path cannot be negative")
    if top == 0:
        return None
    if dose == 0:
        return [0.0] * len(path)
    lo, hi = 0.0, 1 / top
    for _ in range(200):
        mid = (lo + hi) / 2
        if mid * top >= 1 or path_dose([mid * c for c in path], eta) > dose:
            hi = mid
        else:
            lo = mid
    out = [lo * c for c in path]
    if abs(path_dose(out, eta) / dose - 1) >= 1e-6:
        raise ArithmeticError("the scaled path misses its total decay")
    return out


class Plan:
    """get(job) returns the record of a finished run, or None"""
    def __init__(self, get, config, images, conditions=CONDITIONS):
        self.get, self.lr, self.conditions = get, config["lr"], conditions
        self.eta = {part: rates(self.lr, steps_per_epoch(n, config["batch"]), config["epochs"]) for part, n in images.items()}
        self.roles, self.notes, self.asked = {}, {}, {}

    # ------------------------------------------------------------------------------------------ runs
    def fit(self, condition, spec, part="all", seed=0, stop=None):
        x = job(condition, part, seed, spec, stop)
        self.asked[x["id"]] = x
        record = self.get(x)
        if record is None:
            raise Wait(x)
        return record

    def role(self, condition, arm, rule, seed, record, reason=None):
        self.roles["%s|%s|%s|%d" % (condition, arm, rule, seed)] = dict(run=None if record is None else record["id"], reason=reason)

    def note(self, name, value):
        self.notes[name] = value

    # ------------------------------------------------------------------------------------------ strands
    def strands(self):
        """list of functions, the most urgent first: searches, then the runs that others wait for"""
        out = [lambda c=c, s=s, more=more: self.search(c, s, more) for c in self.conditions for more in ({}, GCE) for s in CONSTANTS]
        out += [lambda c=c, rule=rule, r=r: self.published(c, rule, r) for c in self.conditions for r in SEEDS for rule in T.RULES]
        out += [lambda c=c, r=r: self.none(c, r) for c in self.conditions for r in SEEDS]
        out += [lambda c=c, r=r: self.reference(c, r) for c in self.conditions for r in SEEDS]
        out += [lambda c=c, rule=rule, r=r: self.target(c, rule, r) for r in SEEDS for c in self.conditions for rule in T.TUNED]
        return out + [lambda c=c, r=r: self.gce(c, r) for c in self.conditions for r in SEEDS]

    def open_runs(self):
        """first missing run of every strand, without repetition; empty if everything is finished"""
        self.roles, self.notes, self.asked, out = {}, {}, {}, {}
        for strand in self.strands():
            try:
                strand()
            except Wait as w:
                out.setdefault(w.job["id"], w.job)
        return list(out.values())

    # ------------------------------------------------------------------------------------------ searches on the inner images
    def search(self, c, s, more):
        return self.fit(c, T.spec("fixed", self.lr, s, **more), "inner", SEARCH_SEED)

    def choose(self, c, more, positive):
        """constant with the most correct held-out images (observed labels) after the last epoch; tie: smaller constant. Version 6:
        without a usable candidate the search has no result; it is noted with its reason, and the results that depend on it are empty"""
        rows = [(s, self.search(c, s, more)) for s in CONSTANTS]
        pool = [(-x["val_by_epoch"][-1], s) for s, x in rows if x["usable"] and (s or not positive)]
        if not pool:
            why = "no usable %sconstant in the search of %s" % ("positive " if positive else "", c)
            self.note("%s|search|%s" % (c, "gce" if more else "ce"), dict(chosen=None, reason=why, table={"%g" % s: x["val_by_epoch"][-1] if x["usable"] else None for s, x in rows}))
            raise NoReference(why)
        best = min(pool)
        self.note("%s|search|%s" % (c, "gce" if more else "ce"), dict(chosen=best[1], correct=-best[0], ties=sum(x[0] == best[0] for x in pool), at_end=best[1] in (min(p[1] for p in pool), max(p[1] for p in pool)),
                                                                     table={"%g" % s: x["val_by_epoch"][-1] if x["usable"] else None for s, x in rows}, held_out_images=rows[0][1]["val_n"]))
        return best[1]

    def goal(self, c):
        """total decay of the reference constant in a run on all training images"""
        return dose_of(self.choose(c, {}, True), self.eta["all"])

    # ------------------------------------------------------------------------------------------ evaluation runs
    def published(self, c, rule, r):
        x = self.fit(c, T.spec(rule, self.lr, T.PUBLISHED[rule]), "all", r)
        self.role(c, "published", rule, r, x)
        return x

    def none(self, c, r):
        s = self.search(c, 0, {})
        v = s["val_by_epoch"] if s["usable"] else []
        if not v:                                                             # the search run without decay failed: no stopping epoch and no early-stopping network
            self.note(c + "|early", dict(epoch=None, reason="the search run without decay is not usable"))
            self.role(c, "none", "none", r, self.fit(c, T.spec("none", self.lr), "all", r))
            return self.role(c, "early", "none", r, None, "the search run without decay is not usable")
        stop = v.index(max(v)) + 1                                            # tie: earlier epoch
        self.note(c + "|early", dict(epoch=stop, correct=max(v), at_the_end=v[-1]))
        x = self.fit(c, T.spec("none", self.lr), "all", r, stop)
        self.role(c, "none", "none", r, x)
        early = x.get("early") or dict(finite=False, reason="the run has no record of its early network")
        if not early["finite"]:                                               # the early network was never stored: an empty result with its reason
            return self.role(c, "early", "none", r, None, early["reason"])
        self.role(c, "early", "none", r, x)

    def reference(self, c, r):
        try:
            s = self.choose(c, {}, True)
        except NoReference as x:
            return self.role(c, "target", "fixed", r, None, str(x))
        self.role(c, "target", "fixed", r, self.fit(c, T.spec("fixed", self.lr, s), "all", r))

    def gce(self, c, r):
        try:
            s = self.choose(c, GCE, False)
        except NoReference as x:
            return self.role(c, "gce", "fixed", r, None, str(x))
        self.role(c, "gce", "fixed", r, self.fit(c, T.spec("fixed", self.lr, s, **GCE), "all", r))

    def tune(self, c, rule, r):
        goal, first = self.goal(c), self.published(c, rule, r)
        start = self.tune(c, rule, 0)["strength"] if r else None

        def run(x):
            q = self.fit(c, T.spec(rule, self.lr, x), "all", r)
            return q["dose"] if q["usable"] else None, q["id"]
        known = [[T.PUBLISHED[rule], first["dose"] if first["usable"] else None, first["id"]]]
        stuck = first["usable"] and first["dose"] == 0                       # every tuned rule is multiplicative in its strength (decision 10, as in Part A)
        note = T.tune(run, known, goal, CAP[rule], first=start, stuck=stuck, limit=TRIALS)
        self.note("%s|tuning|%s|%d" % (c, rule, r), dict(note, goal=goal, known=known))
        return note

    def target(self, c, rule, r):
        try:
            note = self.tune(c, rule, r)
        except NoReference as x:                                              # version 6: no target without a reference constant
            self.note("%s|tuning|%s|%d" % (c, rule, r), dict(goal=None, target=None, ratio=None, hit=False, trials=0, state="no reference constant", strength=None, run=None, reason=str(x)))
            self.role(c, "target", rule, r, None, str(x))
            return self.role(c, "exact", rule, r, None, str(x)) if rule in T.CONTROLLERS else None
        x = None if note["run"] is None else self.get(self.asked[note["run"]])
        self.role(c, "target", rule, r, x, "no usable run" if x is None else None)
        if rule not in T.CONTROLLERS:
            return
        if x is None:
            return self.role(c, "exact", rule, r, None, "no usable run")
        path = scale_path([x["spec"]["strength"] * v for v in x["trace"]["internal"]], note["target"], self.eta["all"])
        if path is None:
            return self.role(c, "exact", rule, r, x, "path is zero everywhere")
        y = self.fit(c, T.spec("path", self.lr, path=path), "all", r)
        if not y["usable"]:
            return self.role(c, "exact", rule, r, x, "replay not usable")
        if y["dose"] != 0 if note["target"] == 0 else abs(y["dose"] / note["target"] - 1) >= 1e-6:     # strictly within a relative 1e-6, as in Part A
            raise ArithmeticError("a replay misses its total decay")
        self.role(c, "exact", rule, r, y)

    # ------------------------------------------------------------------------------------------ counts
    def largest(self):
        """number of runs if every tuning used all its trials"""
        n = len(self.conditions)
        return n * (2 * len(CONSTANTS) + len(T.RULES) * 3 + 3 + 3 + len(T.TUNED) * 3 * TRIALS + len(T.CONTROLLERS) * 3 + 3)
