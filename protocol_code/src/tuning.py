"""F06-MC-010: candidate lists, selection, tuning toward a target decay, and open-loop programs (protocol Sections 4.4 to 4.10).

Nothing here trains a network or sees test data. The selection receives counts of correct validation rows and nothing else.
"""
import math
from fractions import Fraction as Fr

import numpy as np

WINDOWS = 30
RATES, COMMON = (.001, .003, .009), .003
RULES = ("fixed", "A", "B", "AdaDecay", "AWD", "SWD", "CWD")
CONTROLLERS, BASELINES = ("A", "B"), ("AdaDecay", "AWD", "SWD", "CWD")
TUNED = CONTROLLERS + BASELINES                                              # the constant is exact and needs no tuning
LEVELS = (1, 3)
PUBLISHED = {"fixed": 1.0, "A": 1.0, "B": 1.0, "Bpeak": 1.0, "AdaDecay": 1.0, "AWD": .022, "SWD": 5e-4, "CWD": 1.0}
CAP = {"A": 100.0, "B": 100.0, "AWD": 100.0, "CWD": 100.0, "AdaDecay": 30.0, "SWD": 1.0}
CONSTANTS = (0, .01, .1, .3, 1, 3, 5, 10, 30)
LISTS = {
    "fixed": CONSTANTS,
    "A": (0, .03, .1, 1 / 3, 1, 10, 20, 30, 50), "B": (0, .03, .1, 1 / 3, 1, 3, 10, 30, 100),
    "AWD": (0, .022, 3, 10, 30, 50, 70, 100, 150),
    "SWD": (0, .0005, .001, .003, .01, .02, .03, .05, .1),
    "CWD": (0, .1, .3, 1, 3, 10, 30, 100, 200),
}                                                                            # placed by the decay they deliver on the development sets (protocol Section 4.5)
RATE_LISTS = {("CWD", .009): (0, .1, .3, 1, 3, 10, 30, 60, 100)}             # 200 is impossible at this rate: 1 - .009 * 200 is negative
ADADECAY = ((0, 4), (.1, 1), (1, 1), (1, 4), (3, 1), (3, 4), (10, 1), (10, 4), (30, 1))
CPR_START = (1, 3 / 4, 1 / 2, 1 / 4, 1 / 8, 1 / 16, 1 / 32, 1 / 64, 1 / 128)
NEAR, HIT, FAR, MAX_TRIALS = Fr(1, 20), Fr(1, 10), Fr(1, 4), 8
SLOPE, UP, DOWN, DOWN_UNKNOWN, INSIDE = (.2, 2.0), 5.0, 20.0, 5.0, .1


def spec(rule, lr, strength=0.0, **more):
    """canonical description of a training run; zero strength is the run without decay, whatever the rule"""
    if rule == "CPR" and more["warm"] == 1 or rule not in ("CPR", "path") and (rule == "none" or strength == 0) or rule == "path" and not any(more["path"]):
        rule, strength = "none", 0.0
        for name in ("alpha", "warm", "path"):
            more.pop(name, None)
    out = dict(rule=rule, lr=float(lr))
    if rule not in ("none", "CPR", "path"):
        out["strength"] = float(strength)
    if rule == "AdaDecay":
        out["alpha"] = float(more.pop("alpha", 4))
    if rule == "CPR":
        out["warm"] = float(more.pop("warm"))
    if rule == "path":
        out["path"] = [float(x) for x in more.pop("path")]
    if more.get("loss", "ce") != "ce":
        out.update(loss=more.pop("loss"), q=float(more.pop("q")))
    more.pop("loss", None)
    if more:
        raise ValueError("unknown setting " + str(more))
    return out


# ---------------------------------------------------------------------------------------------- searched paths
def candidates(rule, rates=RATES):
    """the nine settings of a rule at every learning rate: list of (tie-break key, spec). Smaller key wins a tie."""
    out = []
    for lr in rates:
        if rule == "AdaDecay":
            out += [((s, a if s else 0, lr), spec(rule, lr, s, alpha=a)) for s, a in ADADECAY]
        elif rule == "CPR":
            out += [((-w, 0, lr), spec(rule, lr, warm=w)) for w in CPR_START]
        elif rule == "GCE":
            out += [((s, 0, lr), spec("fixed", lr, s, loss="gce", q=.7)) for s in CONSTANTS]
        else:
            out += [((s, 0, lr), spec(rule, lr, s)) for s in RATE_LISTS.get((rule, lr), LISTS[rule])]
    return out


def searched(further):
    """the rules whose candidates are trained in a cell"""
    return RULES + ("CPR",) + (("GCE",) if further else ())


def choose(rows):
    """rows: (tie-break key, usable, correct validation rows, anything). Returns the winner and how many usable rows share its count."""
    ok = [r for r in rows if r[1]]
    if not ok:
        return None, 0
    top = max(r[2] for r in ok)
    tied = [r for r in ok if r[2] == top]
    return min(tied, key=lambda r: r[0]), len(tied)


def on_path(path, rule, key):
    """does a candidate (by its key) belong to this searched path?"""
    s, a, lr = key
    if path == "joint":
        return True
    if path == "positive":                                                   # the joint list without the run that has no decay
        return s != (-1 if rule == "CPR" else 0)
    if path == "strength":
        return lr == COMMON
    return s == PUBLISHED[rule] and (rule != "AdaDecay" or a == 4)           # rate only


def end_of(value, values):
    """is the chosen value at an end of its list?"""
    if len(set(values)) == 1:
        return None
    return "low" if value == min(values) else "high" if value == max(values) else None


def decide(get, further):
    """All choices that use development runs. get(spec) returns the record of a development run; `further` adds the arms of Section 4.10.

    Returns {"path|rule": note}; `run` is None if no candidate was usable."""
    rows = {rule: [(key, r["usable"], r.get("val_correct"), r) for key, s in candidates(rule) for r in [get(s)]] for rule in searched(further)}
    out = {}
    for rule, all_rows in rows.items():
        for path in ("rate", "strength", "joint") + (("positive",) if further else ()):
            if rule == "CPR" and path == "rate" or rule == "GCE" and path != "joint":
                continue
            pool = [x for x in all_rows if on_path(path, rule, x[0])]
            best, ties = choose(pool)
            note = dict(candidates=len(pool), not_usable=sum(not x[1] for x in pool), ties=ties, run=None)
            if best is not None:
                clean = choose([(x[0], x[1], x[3].get("val_correct_true"), x[3]) for x in pool])[0]
                note.update(run=best[3]["id"], key=list(best[0]), spec=best[3]["spec"], correct=best[2], validation_rows=best[3]["val_n"], clean_labels_choose=clean[3]["id"],
                            strength_end=end_of(best[0][0], [x[0][0] for x in pool if x[0][2] == best[0][2]]), rate_end=end_of(best[0][2], [x[0][2] for x in pool]))
            out[path + "|" + rule] = note
    if further:
        best, ties = choose([(x[0], x[1], x[3].get("val_correct_average"), x[3]) for x in rows["fixed"]])
        out["average|fixed"] = dict(run=None) if best is None else dict(run=best[3]["id"], key=list(best[0]), spec=best[3]["spec"], correct=best[2], ties=ties)
        positive = [(x[0], x[1], x[3]["train_correct"] / x[3]["train_n"] if x[1] else None, x[3]["norm"], x[3].get("train_loss"), x[3]) for x in rows["fixed"] if x[0][0] > 0]
        best = twin(positive)
        out["twin|fixed"] = dict(run=None) if best is None else dict(run=best[5]["id"], key=list(best[0]), spec=best[5]["spec"], fitted=sum(bool(x[1] and x[2] > .99) for x in positive))
        free = [get(spec("none", lr)) for lr in RATES]
        stops = [(-n, w + 1, r["spec"]["lr"], r["id"]) for r in free if r["usable"] for w, n in enumerate(r["val_by_window"])]
        out["early|none"] = dict(run=None)
        if stops:
            n, w, lr, name = min(stops)
            out["early|none"] = dict(run=name, window=w, rate=lr, correct=-n, ties=sum(x[0] == n for x in stops))
    return out


def twin(rows):
    """rows: (tie-break key, usable, training accuracy, parameter norm, mean training loss, anything). Rule of arXiv 2403.05532."""
    ok = [r for r in rows if r[1]]
    fitted = [r for r in ok if r[2] > .99]
    return min(fitted, key=lambda r: (r[3], r[0])) if fitted else min(ok, key=lambda r: (r[4], r[0]), default=None)


# ---------------------------------------------------------------------------------------------- tuning toward a target
def target_dose(level, lr, steps):
    """total decay of the constant `level` in a whole run; steps = steps per window"""
    return -math.log1p(-lr * level) * steps * WINDOWS


def constant_for(dose, lr, steps):
    return -math.expm1(-dose / (steps * WINDOWS)) / lr


def within(dose, T, share):
    """|dose - T| <= share * T, exact for the two stored numbers"""
    return abs(Fr(dose) - Fr(T)) <= share * Fr(T)


def propose(known, T, cap, stalled=False):
    """Strength of the next trial, or None if there is none.

    known: (strength, total decay or None if the run is not usable). Runs without a usable decay count as above the target.
    Returns (strength or None, was the target enclosed by two runs). A known strength is never proposed again. A run with zero
    decay gives no slope: the next strength is then the middle of the interval or the largest step up; no logarithm of zero is taken.
    """
    L = math.log
    below = [p for p in known if p[1] is not None and p[1] < T]
    above = [p for p in known if p[1] is None or p[1] > T]
    if below and above:
        _, b, a = min(((abs(L(a[0]) - L(b[0])), b, a) for b in below for a in above), key=lambda t: (t[0], t[1][0], t[2][0]))
        gap = L(a[0]) - L(b[0])
        if abs(gap) < 1e-9:
            return None, True
        part = .5 if a[1] is None or b[1] <= 0 or stalled else (L(T) - L(b[1])) / (L(a[1]) - L(b[1]))
        return math.exp(L(b[0]) + min(1 - INSIDE, max(INSIDE, part)) * gap), True
    if below:
        p = max(below)
        if p[0] >= cap * (1 - 1e-12):
            return None, False
        step = L(UP) if p[1] <= 0 else (L(T) - L(p[1])) / slope(below, p)
        if len(below) > 1:
            step = min(step, L(UP))
        return min(cap, p[0] * math.exp(step)), False
    p = min(above, key=lambda t: t[0])
    if p[1] is None:
        return p[0] / DOWN_UNKNOWN, False
    step = (L(p[1]) - L(T)) / slope([q for q in above if q[1] is not None], p)
    return p[0] * math.exp(-min(step, L(DOWN))), False


def slope(points, p):
    """logarithmic slope between p and the run with the nearest strength, kept between .2 and 2; 1 if p is the only run with decay"""
    rest = [q for q in points if q[0] != p[0] and q[1] is not None and q[1] > 0]
    if not rest:
        return 1.0
    q = min(rest, key=lambda t: abs(math.log(t[0]) - math.log(p[0])))
    return min(SLOPE[1], max(SLOPE[0], (math.log(p[1]) - math.log(q[1])) / (math.log(p[0]) - math.log(q[0]))))


def tune(run, known, T, cap, first=None, stuck=False, limit=MAX_TRIALS):
    """Bring the total decay of a rule to T.

    run(strength) trains once and returns (total decay or None, run id, strength of the stored run). The third value may be left out; it
    differs from the first argument only in the last digits, if a cell is checked on another computer. known: list of [strength, decay or None, run id]; new trials
    are appended to it. first: strength of the first trial. stuck: no strength can change the run (a controller that never left zero).
    """
    trials, sides, state = [], [], "trial limit"
    while True:
        b = closest(known, T)
        if b is not None and within(known[b][1], T, NEAR):
            state = "reached"
            break
        if stuck:
            state = "stays at zero"
            break
        if len(trials) == limit:
            break
        if not trials and first is not None and all(p[0] != first for p in known):
            x, enclosed = first, False
        else:
            x, enclosed = propose([(p[0], p[1]) for p in known], T, cap, stalled=len(sides) > 1 and sides[-1] == sides[-2])
        if x is None:
            state = "interval closed" if enclosed else "strength limit"
            break
        dose, name, *stored = run(x)
        known.append([*(stored or [x]), dose, name])
        trials.append(name)
        if enclosed:
            sides.append(dose is None or dose > T)
    return record(known, T, trials, state)


def closest(known, T):
    """position of the run whose decay is nearest to T (tie: smaller strength); None if no run is usable"""
    ok = [(abs(Fr(p[1]) - Fr(T)), p[0], j) for j, p in enumerate(known) if p[1] is not None]
    return min(ok)[2] if ok else None


def record(known, T, trials, state):
    b = closest(known, T)
    out = dict(target=T, trials=len(trials), trial_runs=list(trials), known_runs=len(known), state=state, run=None, strength=None, ratio=None, hit=False, far=True)
    if b is None:
        return dict(out, state="no usable run")
    x, dose, name = known[b]
    return dict(out, run=name, strength=x, ratio=dose / T, hit=within(dose, T, HIT), far=not within(dose, T, FAR))


# ---------------------------------------------------------------------------------------------- open-loop programs
def path_dose(path, lr, steps):
    return steps * math.fsum(-math.log1p(-lr * c) for c in path)


def scale_path(path, dose, lr, steps):
    """c * path with exactly this total decay (relative error strictly below 1e-6), or None if the path is zero everywhere. The zero path is
    excluded first, also for a zero target; a zero target is met by the zero path."""
    path = [float(x) for x in path]
    if min(path) < 0:
        raise ValueError("a coefficient path cannot be negative")
    top = max(path)
    if top == 0:
        return None
    if dose == 0:
        return [0.0] * len(path)
    lo, hi = 0.0, 1 / (lr * top)
    for _ in range(200):
        mid = (lo + hi) / 2
        if mid * lr * top >= 1 or path_dose([mid * c for c in path], lr, steps) > dose:
            hi = mid
        else:
            lo = mid
    out = [lo * c for c in path]
    if abs(path_dose(out, lr, steps) / dose - 1) >= 1e-6:
        raise ArithmeticError("the scaled path misses its total decay")
    return out


def rise(height, tau):
    """coefficient of every window: straight line from 0 to the height, reached in window tau (counted from 0), then constant"""
    return [height * min(j / tau, 1.0) for j in range(WINDOWS)]


def ramp(mean_path):
    """h * min(w / tau, 1), least squares to a mean path, 0 <= h <= 30, tau = 1..29, tie: smaller tau"""
    y, w = np.asarray(mean_path, float), np.arange(WINDOWS)
    best = None
    for tau in range(1, WINDOWS):
        b = np.minimum(w / tau, 1.0)
        h = min(30.0, max(0.0, float(y @ b / (b @ b))))
        sse = float(((y - h * b) ** 2).sum())
        if best is None or sse < best[0]:
            best = (sse, h, tau)
    return rise(best[1], best[2]), dict(height=best[1], tau=best[2], sse=best[0])
