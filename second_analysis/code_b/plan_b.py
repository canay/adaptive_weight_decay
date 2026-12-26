"""F06-MC-010, Part B, second analysis: every choice of a run folder, made again from its run records (protocol Sections 4.6, 4.7, 4.8, 4.12, 10 and 15).

Input: the records of one condition and the learning rates of the evaluation runs. Output: the two searches, the stopping epoch, the target, every
trial of every tuning, the exact-match arm, and for every role (arm, rule, seed) the run that stands for it. Nothing is read from the choices that
the run folder made; analyze_b.py compares the two. Readings of unclear points: DEFINITIONS.md (U1 to U10)."""
import math
from fractions import Fraction

from measures_b import factor_for, total_decay

RULES = ("fixed", "A", "B", "AdaDecay", "AWD", "SWD", "CWD")
TUNED = RULES[1:]
PUBLISHED = {"fixed": 1.0, "A": 1.0, "B": 1.0, "AdaDecay": 1.0, "AWD": .022, "SWD": .0005, "CWD": 1.0}
LIMIT = {"A": 100.0, "B": 100.0, "CWD": 100.0, "AdaDecay": 30.0, "SWD": 1.0, "AWD": 10000.0}      # AWD: Section 15
CONSTANTS = (0, .01, .03, .1, .3, 1, 3)
SEEDS, SEARCH_SEED, TRIALS, Q, ALPHA = (0, 1, 2), 9, 3, .7, 4.0
NO_RESULT = dict(run=None, strength=None, decay=None, ratio=None, hit=False, far=None)
SAME = 1e-9                                      # a computed strength or path must match a stored run within this relative difference (Section 10)


# ------------------------------------------------------------------------------------------------ distances to the target, exact fractions
def off(decay, target):
    return abs(Fraction(decay) - Fraction(target)) / Fraction(target)


def side(decay, target):
    """-1: below the target; +1: above it, or a run that is not usable (Section 4.7, step 1)"""
    return 1 if decay is None or Fraction(decay) > Fraction(target) else -1


# ------------------------------------------------------------------------------------------------ searches
def best(table):
    """constant with the most correct held-out images among the usable runs (tie: smaller constant). table: {constant: number or None}"""
    counts = [(-n, c) for c, n in table.items() if n is not None]
    return min(counts)[1] if counts else None


def first_best(values):
    """epoch, counted from 1, with the most correct held-out images (tie: the earlier epoch)"""
    return values.index(max(values)) + 1


# ------------------------------------------------------------------------------------------------ tuning (Section 4.7)
def slope(run, known):
    """d log(decay) / d log(strength) between this run and the usable known run with the nearest strength, kept between .2 and 2; 1 without a
    second usable run (U4); None if one of the two delivers no decay (step 8)"""
    others = [(abs(math.log(s / run[0])), s, d) for s, d in known if s != run[0] and d is not None]
    if not others:
        return None if run[1] == 0 else 1.0
    _, s, d = min(others)
    return None if 0 in (d, run[1]) else min(2.0, max(.2, math.log(run[1] / d) / math.log(run[0] / s)))


def propose(known, target, limit, sides):
    """next strength after the known runs [(strength, decay or None if not usable)], and the step that gives it; or None and why the tuning ends.
    sides: on which side of the target the earlier enclosed trials ended"""
    below, above = [x for x in known if side(x[1], target) < 0], [x for x in known if side(x[1], target) > 0]
    if below and above:                                                     # step 3
        b, a = min(((b, a) for b in below for a in above), key=lambda p: (abs(math.log(p[1][0] / p[0][0])), p[0][0], p[1][0]))      # U2
        width = math.log(a[0] / b[0])
        if abs(width) < 1e-9:
            return None, "interval closed"
        if a[1] is None or b[1] == 0 or len(sides) > 1 and sides[-1] == sides[-2]:
            return math.sqrt(a[0]) * math.sqrt(b[0]), "middle"
        part = math.log(target / b[1]) / math.log(a[1] / b[1])
        return b[0] * math.exp(width * min(.9, max(.1, part))), "enclosed"
    if below:                                                               # step 4
        run = max(below)
        if run[0] >= limit:
            return None, "strength limit"
        k = slope(run, known)
        step = math.log(5) if k is None else math.log(target / run[1]) / k
        return min(limit, run[0] * math.exp(min(step, math.log(5)) if len(below) > 1 else step)), "only below"
    run = min(above, key=lambda x: x[0])                                    # step 5
    if run[1] is None:
        return run[0] / 5, "only above, not usable"
    return run[0] / math.exp(min(math.log(20), math.log(run[1] / target) / slope(run, known))), "only above"      # U1


def tune(rule, published, target, find, first=None):
    """the tuning of one rule and seed. published: (strength, decay or None, run); find(strength) -> (such a run or None, note); first: strength found
    for seed 0, tried first for the seeds 1 and 2 if it is not known (step 2)"""
    known, trials, sides, notes, state = [published], [], [], [], None
    while state is None:
        if published[1] == 0:                                               # step 7
            state = "stays at zero"
        elif any(d is not None and off(d, target) <= Fraction(1, 20) for _, d, _ in known):
            state = "reached"                                               # step 6; checked before every trial, also the first (U3)
        elif len(trials) == TRIALS:
            state = "trial limit"
        else:
            if first is not None and not trials and first not in [s for s, _, _ in known]:
                strength, step = first, "strength of seed 0"
            else:
                strength, step = propose([(s, d) for s, d, _ in known], target, LIMIT[rule], sides)
            if strength is None:
                state = step
                continue
            run, note = find(strength)
            notes += [note] if note else []
            if run is None:
                state = "a run is missing"
                continue
            if step in ("enclosed", "middle"):
                sides.append(side(run[1], target))
            known.append(run)
            trials.append(dict(step=step, proposed=strength, strength=run[0], decay=run[1], ratio=None if run[1] is None else run[1] / target, run=run[2]))
    usable = [(off(d, target), s, d, i) for s, d, i in known if d is not None]
    start = dict(strength=published[0], decay=published[1], ratio=None if published[1] is None else published[1] / target, run=published[2])
    out = dict(NO_RESULT, published=start, trials=trials, state=state)
    if usable:
        distance, s, d, i = min(usable)                                     # tie: the smaller strength
        out.update(run=i, strength=s, decay=d, ratio=d / target, hit=distance <= Fraction(1, 10), far=distance > Fraction(1, 4))
    return out, notes


# ------------------------------------------------------------------------------------------------ one condition
def decay_of(record):
    """total decay of a usable run; a run that is not usable has none"""
    return math.fsum(record["trace"]["dose"]) if usable(record) else None


def usable(record):
    return bool(record["finite"] and record["factor_min"] is not None and record["factor_min"] > 0)


class Condition:
    """the plan of one condition: searches, stopping epoch, target, tunings, exact-match arm, roles. missing: choices for which the folder holds no run"""

    def __init__(self, name, records, eta):
        self.name, self.records, self.eta = name, records, eta
        self.asked, self.missing, self.roles, self.purposes = set(), [], {}, {}
        self.search_all()
        self.published_and_none()
        self.gce()
        self.target()
        self.tunings, self.exact = {}, {}
        for rule in TUNED:
            for seed in SEEDS:
                self.tuning(rule, seed)
        for rule in ("A", "B"):
            for seed in SEEDS:
                self.exact_match(rule, seed)
        self.extra = sorted(set(records) - self.asked)

    # -------------------------------------------------------------------------------- finding runs by their settings
    def runs(self, part, seed, rule, gce=False):
        return [r for r in self.records.values()
                if (r["part"], r["seed"], r["spec"]["rule"], r["spec"].get("loss") == "gce") == (part, seed, rule, gce)]

    def find(self, what, part, seed, rule, strength=None, gce=False):
        """the one run with these settings, or None (then the choice is listed as missing)"""
        hits = [r for r in self.runs(part, seed, rule, gce) if strength is None or abs(r["spec"]["strength"] - strength) <= SAME * strength]
        if len(hits) != 1:
            self.missing.append("%s: %d runs in the folder for %s of %s, seed %d, strength %s" % (what, len(hits), part, rule, seed, strength))
            return None
        return hits[0]

    def ask(self, record, purpose):
        self.asked.add(record["id"])
        self.purposes.setdefault(record["id"], set()).add(purpose)
        return record["id"]

    def role(self, arm, rule, seed, run, reason=None):
        self.roles["%s|%s|%s|%d" % (self.name, arm, rule, seed)] = dict(run=run, reason=reason)

    # -------------------------------------------------------------------------------- searches, stopping epoch
    def search_all(self):
        self.searches, tables = {}, {}
        for loss in ("ce", "gce"):
            table = {}
            for c in CONSTANTS:
                r = self.find("search " + loss, "inner", SEARCH_SEED, "fixed" if c else "none", c or None, loss == "gce")
                table[c] = r["val_by_epoch"][-1] if r and usable(r) else None
                if r:
                    self.ask(r, "search" if loss == "ce" else "search GCE")
                if loss == "ce" and c == 0:
                    zero = r
            tables[loss] = table
        self.reference = best({c: n for c, n in tables["ce"].items() if c > 0})
        self.gce_constant = best(tables["gce"])
        for loss, chosen in (("ce", self.reference), ("gce", self.gce_constant)):
            table = {c: n for c, n in tables[loss].items() if c > 0 or loss == "gce"}      # the reference is the best positive constant; GCE may choose zero
            self.searches[loss] = dict(table=tables[loss], chosen=chosen, correct=None, ties=None, at_list_end=None)
            if chosen is not None:
                self.searches[loss].update(correct=table[chosen], ties=sum(n == table[chosen] for n in table.values()), at_list_end=chosen in (min(table), max(table)))      # U10
        self.early = dict(epoch=None, reason="the search run without decay is not usable")
        if zero is not None and usable(zero):
            v = zero["val_by_epoch"]
            self.early = dict(epoch=first_best(v), correct=max(v), at_the_end=v[-1])

    # -------------------------------------------------------------------------------- published settings, no decay, early stopping, GCE
    def published_and_none(self):
        for seed in SEEDS:
            for rule in RULES:
                r = self.find("published", "all", seed, rule, PUBLISHED[rule])
                self.role("published", rule, seed, self.ask(r, "published") if r else None, None if r else "no such run in the folder")
            r = self.find("none", "all", seed, "none")
            self.role("none", "none", seed, self.ask(r, "none") if r else None, None if r else "no such run in the folder")
            if self.early["epoch"] is None:
                self.role("early", "none", seed, None, self.early["reason"])
            elif r is None or r["stop"] != self.early["epoch"]:
                self.missing.append("early stopping, seed %d: the rules ask for epoch %s, the run has %s" % (seed, self.early["epoch"], r and r["stop"]))
                self.role("early", "none", seed, None, "no run with this stopping epoch in the folder")
            else:
                self.role("early", "none", seed, r["id"])

    def gce(self):
        c = self.gce_constant
        for seed in SEEDS:
            if c is None:
                self.role("gce", "fixed", seed, None, "no usable constant in the GCE search")
                continue
            r = self.find("GCE", "all", seed, "fixed" if c else "none", c or None, True)
            self.role("gce", "fixed", seed, self.ask(r, "GCE") if r else None, None if r else "no such run in the folder")

    # -------------------------------------------------------------------------------- target and tunings
    def target(self):
        self.goal = None if self.reference is None else total_decay(self.eta, self.reference)
        for seed in SEEDS:
            if self.reference is None:
                self.role("target", "fixed", seed, None, "no usable positive constant in the search")
                continue
            r = self.find("reference", "all", seed, "fixed", self.reference)
            self.role("target", "fixed", seed, self.ask(r, "reference") if r else None, None if r else "no such run in the folder")

    def tuning(self, rule, seed):
        key = "%s|%d" % (rule, seed)
        start = self.roles["%s|published|%s|%d" % (self.name, rule, seed)]["run"]
        if self.goal is None or start is None:
            self.tunings[key] = dict(NO_RESULT, published=None, trials=[], state="no reference constant" if self.goal is None else "no published run")
            self.role("target", rule, seed, None, "no usable positive constant in the search" if self.goal is None else "no published run in the folder")
            return
        as_known = lambda r: (r["spec"]["strength"], decay_of(r), r["id"])
        left = sorted((r for r in self.runs("all", seed, rule) if r["id"] != start), key=lambda r: r["finished"])

        def find(strength):
            hits = [r for r in left if abs(r["spec"]["strength"] - strength) <= SAME * strength]
            r = hits[0] if len(hits) == 1 else left[0] if left else None
            if r is None:
                return None, "the rules ask for strength %.17g; the folder holds no further trial" % strength
            left.remove(r)
            self.ask(r, "trial")
            return as_known(r), None if len(hits) == 1 else "the rules ask for strength %.17g; the folder's next trial has %.17g" % (strength, r["spec"]["strength"])
        first = None if seed == SEEDS[0] else self.tunings["%s|%d" % (rule, SEEDS[0])]["strength"]
        out, notes = tune(rule, as_known(self.records[start]), self.goal, find, first)
        self.missing += ["tuning of %s, seed %d: %s" % (rule, seed, n) for n in notes]
        self.tunings[key] = out
        if out["run"]:
            self.purposes[out["run"]].add("tuning result")
        self.role("target", rule, seed, out["run"], None if out["run"] else "no run of the tuning is usable")

    # -------------------------------------------------------------------------------- exact-match arm (Section 4.8)
    def exact_match(self, rule, seed):
        key, result = "%s|%d" % (rule, seed), self.tunings["%s|%d" % (rule, seed)]
        out = self.exact[key] = dict(factor=None, run=None, decay=None, ratio=None, path_difference=None, stands_in=None)
        if result["run"] is None:
            return self.role("exact", rule, seed, None, "no tuning result")
        r = self.records[result["run"]]
        path = [r["spec"]["strength"] * c for c in r["trace"]["internal"]]
        if not any(path):
            out["stands_in"] = "the path is zero everywhere; the tuning result stands in"
            return self.role("exact", rule, seed, result["run"], out["stands_in"])
        k = factor_for(self.eta * [[c] for c in path], self.goal)
        wanted = [k * c for c in path]
        gap = lambda x: max(abs(a - b) / max(abs(b), 1e-300) if a != b else 0.0 for a, b in zip(x["spec"]["path"], wanted))
        hits = sorted((gap(x), x["id"]) for x in self.runs("all", seed, "path") if len(x["spec"]["path"]) == len(wanted))
        out["factor"] = k
        if not hits or hits[0][0] > SAME:
            self.missing.append("exact-match arm of %s, seed %d: no run in the folder with the path of factor %.17g" % (rule, seed, k))
            return self.role("exact", rule, seed, None, "no such run in the folder")
        x = self.records[hits[0][1]]                                         # two rules with the same path share one run
        self.ask(x, "exact")
        d = decay_of(x)
        out.update(run=x["id"], decay=d, ratio=None if d is None else d / self.goal, path_difference=gap(x))
        if d is None:
            out["stands_in"] = "the exact-match run is not usable; the tuning result stands in"
        self.role("exact", rule, seed, result["run"] if d is None else x["id"], out["stands_in"])

    # -------------------------------------------------------------------------------- what every run was trained for
    def purpose(self, run):
        """one name per run; a run with two purposes names both. A trial that became the result of its tuning is a tuning result"""
        p = set(self.purposes.get(run, ())) or {"not asked for"}
        if "tuning result" in p:
            p.discard("trial")
        return "+".join(sorted("trial, not a result" if x == "trial" else x for x in p))
