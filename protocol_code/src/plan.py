"""F06-MC-010: every decision inside a cell (protocol Section 4), separated from the training itself.

Plan(fit, ...).run() asks fit(spec, part, seed, stop) for the record of a training run. cell.py passes a function that trains.
verify.py passes a function that looks up the stored records, and so repeats every decision of a finished cell.

Nothing here sees test data. Nothing here trains a network.

Roles: an assignment "arm|rule|seed" -> run id. "shares" stands for the class shares of the training part, used if there is no
network. An assignment that does not get the run it was meant for is listed in `substitutes` with the reason.
"""
import numpy as np

import tuning as T
from data import CONDITIONS

SEEDS, DEV = (0, 1, 2), 9
SETTINGS = {"main": (.003, (64, 32)), "lr001": (.001, (64, 32)), "wide": (.003, (256, 128))}
FURTHER = CONDITIONS[:2]                                                      # further arms, programs and robustness settings run in these two conditions only
GCE = dict(loss="gce", q=.7)
AVERAGED = (("none", "none"), ("published", "fixed"), ("published", "A"), ("published", "B"), ("joint", "fixed"), ("average", "fixed"), ("gce", "fixed"))
NO_CANDIDATE, NO_RUN, NO_SOURCE = "no usable candidate", "no usable run", "seed 0 has no usable run"
ZERO, REPLAY, ONLINE, DONOR = "the path is zero", "the replay is not usable", "the online run is not usable", "no usable other seed"


def parse(unit):
    """<data set>_s<split>_<condition>[_lr001|_wide]"""
    key, split, condition, *rest = unit.split("_")
    setting = rest[0] if rest else "main"
    if split[:1] != "s" or not split[1:].isdigit() or condition not in CONDITIONS or setting not in SETTINGS or len(rest) > 1 or rest == ["main"]:
        raise ValueError("unknown unit " + unit)
    return key, int(split[1:]), condition, setting


def expected(condition, setting):
    """all assignments of a complete cell"""
    arms = {("published", r) for r in T.RULES} | {("target%d" % n, r) for n in T.LEVELS for r in T.RULES}
    late = set()
    if setting == "main":
        arms |= {("none", "none")} | {(p, r) for p in ("rate", "strength", "joint") for r in T.RULES} | {("strength", "CPR"), ("joint", "CPR")}
        arms |= {("exact%d" % n, r) for n in T.LEVELS for r in T.CONTROLLERS}
        late = {("transfer%d" % n, r) for n in T.LEVELS for r in T.TUNED}
        if condition in FURTHER:
            arms |= {("published", "Bpeak"), ("gce", "none"), ("gce3", "fixed"), ("joint", "GCE"), ("twin", "fixed"), ("early", "none"), ("average", "fixed")}
            arms |= {("gce", r) for r in T.RULES} | {("positive", r) for r in T.RULES + ("CPR",)} | {(p, r) for p in ("constant", "frozen") for r in T.TUNED}
            arms |= {(p, r) for p in ("other", "reversed", "ramp", "schedule") for r in T.CONTROLLERS}
    return {"%s|%s|%d" % (a, r, s) for a, r in arms for s in SEEDS} | {"%s|%s|%d" % (a, r, s) for a, r in late for s in SEEDS[1:]}


class Plan:
    def __init__(self, fit, steps, condition, setting, ramps=None, say=None):
        self.ask, self.steps, self.setting, self.ramps, self.say = fit, steps, setting, ramps, say or (lambda *a: None)
        self.lr = SETTINGS[setting][0]
        self.further = setting == "main" and condition in FURTHER
        self.choice, self.tuning, self.roles, self.substitutes, self.notes, self.seen = {}, {}, {}, {}, {}, {}

    def fit(self, spec, part, r, stop=None):
        rec = self.ask(spec, part, r, stop)
        self.seen[rec["id"]] = rec
        return rec

    # ------------------------------------------------------------------------------------------ assignments
    def role(self, arm, rule, r, rec, reason=None):
        key = "%s|%s|%d" % (arm, rule, r)
        if key in self.roles:
            raise ValueError("assigned twice: " + key)
        self.roles[key] = "shares" if rec is None else rec["id"]
        if reason is not None:
            self.substitutes[key] = reason

    def evaluate(self, arm, rule, spec, stop=None):
        for r in SEEDS:
            self.role(arm, rule, r, self.fit(spec, "outer", r, stop))

    def chosen(self, path, rule):
        note = self.choice[path + "|" + rule]
        for r in SEEDS:
            if note["run"] is None:
                self.role(path, rule, r, None, NO_CANDIDATE)
            else:
                self.role(path, rule, r, self.fit(note["spec"], "outer", r))

    def online(self, rule, r):
        return self.seen[self.roles["published|%s|%d" % (rule, r)]]

    # ------------------------------------------------------------------------------------------ the whole cell
    def run(self):
        if self.setting != "main":
            self.published()
            self.match(False)
            return self
        self.say("development", 0)
        self.choice = T.decide(lambda s: self.fit(s, "inner", DEV), self.further)
        self.say("published")
        self.published()
        self.evaluate("none", "none", T.spec("none", self.lr))
        self.say("searched")
        for path in ("rate", "strength", "joint"):
            for rule in T.RULES + (("CPR",) if path != "rate" else ()):
                self.chosen(path, rule)
        self.match(True)
        if self.further:
            self.further_arms()
            self.programs()
        return self

    def published(self):
        for rule in T.RULES:
            self.evaluate("published", rule, T.spec(rule, self.lr, T.PUBLISHED[rule]))
        for level in T.LEVELS:                                               # the constant delivers the target exactly
            self.evaluate("target%d" % level, "fixed", T.spec("fixed", self.lr, level))

    def further_arms(self):
        self.say("further arms")
        self.evaluate("published", "Bpeak", T.spec("Bpeak", self.lr, T.PUBLISHED["Bpeak"]))
        for rule in T.RULES + ("CPR",):
            self.chosen("positive", rule)
        self.evaluate("gce", "none", T.spec("none", self.lr, **GCE))
        for rule in T.RULES:
            self.evaluate("gce", rule, T.spec(rule, self.lr, T.PUBLISHED[rule], **GCE))
        self.evaluate("gce3", "fixed", T.spec("fixed", self.lr, 3, **GCE))
        for path, rule in (("joint", "GCE"), ("average", "fixed"), ("twin", "fixed")):
            self.chosen(path, rule)
        note = self.choice["early|none"]
        for r in SEEDS:
            if note["run"] is None:
                self.role("early", "none", r, None, NO_CANDIDATE)
            else:
                self.role("early", "none", r, self.fit(T.spec("none", note["rate"]), "outer", r, note["window"]))

    # ------------------------------------------------------------------------------------------ target decay, protocol Sections 4.7 and 4.8
    def trial(self, rule, r):
        def run(x):
            rec = self.fit(T.spec(rule, self.lr, x), "outer", r)
            return rec["dose"] if rec["usable"] else None, rec["id"], rec["spec"]["strength"]
        return run

    def match(self, extra):
        """tune all rules except the constant; extra: also the exact-match arm and the transfer of the setting of seed 0"""
        self.say("target decay")
        for rule in T.TUNED:
            first = {r: self.online(rule, r) for r in SEEDS}
            known = {r: [[T.PUBLISHED[rule], x["dose"] if x["usable"] else None, x["id"]]] for r, x in first.items()}
            stuck = {r: x["usable"] and x["dose"] == 0 for r, x in first.items()}   # every tuned rule is multiplicative in its strength
            for level in T.LEVELS:
                goal, start = T.target_dose(level, self.lr, self.steps), None
                for r in SEEDS:
                    note = T.tune(self.trial(rule, r), known[r], goal, T.CAP[rule], first=start, stuck=stuck[r])
                    if r == 0:
                        start = note["strength"]
                    self.tuning["target%d|%s|%d" % (level, rule, r)] = note
                    self.role("target%d" % level, rule, r, None if note["run"] is None else self.seen[note["run"]], NO_RUN if note["run"] is None else None)
                    if extra and rule in T.CONTROLLERS:
                        self.exact(note, level, rule, r, goal)
                    if extra and r:
                        if start is None:
                            self.role("transfer%d" % level, rule, r, None, NO_SOURCE)
                        else:
                            self.role("transfer%d" % level, rule, r, self.fit(T.spec(rule, self.lr, start), "outer", r))

    def exact(self, note, level, rule, r, goal):
        """replay of the path of the closest run, scaled to exactly the target"""
        arm = "exact%d" % level
        if note["run"] is None:
            return self.role(arm, rule, r, None, NO_RUN)
        closest = self.seen[note["run"]]
        path = T.scale_path(closest["trace"][:, 1], goal, self.lr, self.steps)
        if path is None:
            return self.role(arm, rule, r, closest, ZERO)
        rec = self.fit(T.spec("path", self.lr, path=path), "outer", r)
        if not rec["usable"]:
            return self.role(arm, rule, r, closest, REPLAY)
        self.role(arm, rule, r, self.same_decay(rec, goal))

    def same_decay(self, rec, dose):
        """a realised match must lie strictly within a relative 1e-6 of a positive target; a zero target must be met exactly"""
        if rec["usable"] and (rec["dose"] != 0 if dose == 0 else abs(rec["dose"] - dose) >= 1e-6 * dose):
            raise ArithmeticError("a replay misses its total decay: %r instead of %r" % (rec["dose"], dose))
        return rec

    # ------------------------------------------------------------------------------------------ programs without feedback, protocol Section 4.9
    def programs(self):
        self.say("programs")
        for rule in T.TUNED:                                                 # program 3: a constant with the total decay of the rule itself
            for r in SEEDS:
                o = self.online(rule, r)
                if o["usable"]:
                    self.role("constant", rule, r, self.same_decay(self.fit(T.spec("fixed", self.lr, T.constant_for(o["dose"], self.lr, self.steps)), "outer", r), o["dose"]))
                else:
                    self.role("constant", rule, r, o, ONLINE)
        for rule in T.CONTROLLERS:
            for r in SEEDS:
                o, others = self.online(rule, r), [(q, self.online(rule, q)) for q in ((r + 1) % 3, (r + 2) % 3)]
                others = [(q, x["trace"][:, 1]) for q, x in others if x["usable"]]
                key = "%s|%d" % (rule, r)
                self.notes["ramp|" + key] = self.notes["other|" + key] = None
                if not o["usable"] or not others:
                    for arm in ("other", "reversed", "ramp"):
                        self.role(arm, rule, r, o, DONOR if o["usable"] else ONLINE)
                    continue
                scaled = [(q, T.scale_path(path, o["dose"], self.lr, self.steps)) for q, path in others]
                donor, path = next(((q, p) for q, p in scaled if p is not None), (None, None))
                self.notes["other|" + key] = donor
                if path is None:
                    self.role("other", rule, r, o, ZERO)
                    self.role("reversed", rule, r, o, ZERO)
                else:                                                        # programs 1 and 2: path of another seed, forwards and reversed in time
                    self.role("other", rule, r, self.same_decay(self.fit(T.spec("path", self.lr, path=path), "outer", r), o["dose"]))
                    self.role("reversed", rule, r, self.same_decay(self.fit(T.spec("path", self.lr, path=path[::-1]), "outer", r), o["dose"]))
                path, note = T.ramp(np.mean([p for _, p in others], 0))      # program 4: simple ramp fitted to the other seeds
                self.notes["ramp|" + key] = note
                self.role("ramp", rule, r, self.fit(T.spec("path", self.lr, path=path), "outer", r))
            h, tau = self.ramps[rule]["height"], self.ramps[rule]["tau"]     # program 5: the same ramp for every data set, frozen before the new data
            self.evaluate("schedule", rule, T.spec("path", self.lr, path=T.rise(h, tau)))
        for rule in T.TUNED:                                                 # one constant per rule, frozen from the development sets, the same in clean and noisy training
            self.evaluate("frozen", rule, T.spec("fixed", self.lr, self.ramps["frozen_constants"][rule]))

    # ------------------------------------------------------------------------------------------ what is written before the test file is opened
    def decisions(self):
        return dict(choices=self.choice, tuning=self.tuning, roles=self.roles, substitutes=self.substitutes, notes=self.notes, ramps=self.ramps if self.further else None)

    def averaged_runs(self):
        """ids of the runs whose averaged weights are scored too"""
        ids = [self.roles.get("%s|%s|%d" % (a, b, r)) for a, b in AVERAGED for r in SEEDS] if self.further else []
        return sorted({x for x in ids if x not in (None, "shares")})
