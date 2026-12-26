#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F06-MC-010, Part A: independent second analysis, pass 2 -- the families of protocol Section 8, Section 9 and S21.

Every family is written from the sentence of the protocol that defines it. The names of the rows are those
of row_names.md; a name says what a row is called, its definition is the protocol's. Nothing here reads a file: the records come
from core3.read_run, the exact statistics from pass 1.
"""
import math
from fractions import Fraction

import core3 as C
from core3 import (A2, ALPHA, BASELINES, CENSUS, CONDS, CONTROLLERS, FURTHER, HALF, LEVELS, LIMIT, MAIN_SETTING, RELATED, RULES7, SEEDS, SIX, SPLITS,
                   SUFFIXES, WINDOWS, Refuse, Rows, avg, estimate, family, lin, mean_of, need, num, one_class_sets, pairs, section6, sub,
                   t_interval, t_p_above, t_p_below, tuning_note, usable_dose)

H_MAIN = "Section 6 main tests, accuracy, all data sets (computed again as the reference of the repetitions)"
H_S19 = "S19 split of the published interaction with the constants 1 and 3 (descriptive)"
H_FROZEN = "Frozen constants, one per rule (descriptive)"
H_PATHS = "Other searched paths"
H_S22 = "By the rate of symmetric noise (data of the S22 figure: s22_noise_rates.csv)"
H_EXACT = "Exact match, level %d"
H_S7A, H_S7B = "S7a balanced accuracy", "S7b calibration error"
H_S8 = (("S8 learning rate .001", "lr001"), ("S8 network [256, 128]", "wide"))
H_S9A, H_S9B, H_S9C = "S9a without data sets with related rows", "S9b one data set left out at a time", "S9c without %s"
H_ONE = "Main tests without data sets with a one-class network (result-dependent sensitivity analysis)"
H_S10 = (("S10a class-dependent noise, 20%", "cls20"), ("S10b symmetric noise, 10%", "sym10"), ("S10c symmetric noise, 40%", "sym40"))
ONE_CLASS_TAIL = ", without data sets with a one-class network (result-dependent sensitivity analysis)"
H_S1, H_S2, H_S3, H_S4 = "S1 pairs of rules", "S2 which side moves", "S3 baselines at the target", "S4 A and B against constants"
H_S5, H_S6, H_S11A, H_S11B = "S5 spread of the seven rules", "S6 loss: parts of the contrast", "S11a simple ramp", "S11b other programs"
H_S12, H_S13, H_S14, H_S15 = "S12 robust references", "S13 peak-norm variant", "S14 constants", "S15 CPR"
H_S16, H_S17, H_S20 = "S16 search without zero decay", "S17 reference without validation", "S20 error of the target decay"
DESCRIPTIVE = "descriptive: estimates and intervals, no p-value (Section 8)"


# ---------------------------------------------------------------------------------------------- values on a path
def on_path(D, metric, suffix, path, rule):
    """the value of a rule on a path; "Target" is the mean of the two levels (Section 8)"""
    if path == "target":
        return avg(D.value(metric, suffix, "target1", rule), D.value(metric, suffix, "target3", rule))
    return D.value(metric, suffix, path, rule)


def group(D, metric, suffix, path, rules):
    return avg(*[on_path(D, metric, suffix, path, r) for r in rules])


def ab_minus_base(D, metric, suffix, ab_path, base_path=None):
    """A and B minus the four baselines: the mean over the eight pairs of the difference of their values"""
    return sub(group(D, metric, suffix, ab_path, CONTROLLERS), group(D, metric, suffix, ab_path if base_path is None else base_path, BASELINES))


def gamma(D, metric, ab_path, base_path=None, noisy="sym20", clean="clean"):
    """the interaction of Section 5: mean over the eight pairs of [difference under noise - difference on clean labels]"""
    return sub(ab_minus_base(D, metric, noisy, ab_path, base_path), ab_minus_base(D, metric, clean, ab_path, base_path))


def interactions(D, metric, noisy="sym20", clean="clean", further=True):
    g = {name: gamma(D, metric, arm, noisy=noisy, clean=clean)
         for name, arm in (("published", "published"), ("joint", "joint"), ("level1", "target1"), ("level3", "target3"))}
    if further:                                                               # arms of the two main conditions only (Sections 4.9 and 4.10)
        g.update(gce=gamma(D, metric, "gce"), matched=gamma(D, metric, "constant"), frozen=gamma(D, metric, "frozen"))
    return g


def holm_family(R, notes=()):
    size = R.holm()
    return family(R, size, R.shown(), notes=["all tests: exact two-sided sign-flip tests over data sets, Holm over the %d rows" % size] + list(notes))


def calibration(D, boot, this, other):
    """the calibration error of both arms on the clean test labels and their difference, after clean and after noisy training;
    this, other: functions of the kind of cell"""
    out = {}
    for label, suffix in CONDS:
        a, b = this(suffix), other(suffix)
        difference = estimate(sub(a, b), D.order, boot)
        out[label] = {"this": num(mean_of([a[d] for d in D.order])), "other": num(mean_of([b[d] for d in D.order])),
                      "difference": difference["mean"], "bootstrap_95": difference["bootstrap_95"]}
    return out


# ---------------------------------------------------------------------------------------------- S1 to S5
def s1(D, boot):
    R = Rows(D.order, boot)
    for path in ("published", "joint", "target"):
        for c in CONTROLLERS:
            for b in BASELINES:
                pair = {suffix: sub(on_path(D, "acc", suffix, path, c), on_path(D, "acc", suffix, path, b)) for suffix in FURTHER}
                R.add("%s: %s against %s" % (path, c, b), sub(pair["sym20"], pair["clean"]), test=True)
    return holm_family(R, ["interaction of one pair: [rule minus baseline] under symmetric noise minus the same on clean labels"])


def s2(D, boot):
    R = Rows(D.order, boot)
    for who, rules in (("baselines", BASELINES), ("A and B", CONTROLLERS)):
        for path in ("joint", "target"):
            for label, suffix in CONDS:
                R.add("%s: %s minus published, %s" % (who, path, label), sub(group(D, "acc", suffix, path, rules), group(D, "acc", suffix, "published", rules)), test=True)
    for path in ("joint", "target"):
        R.add("interaction if only the baselines are tuned (%s)" % path, gamma(D, "acc", "published", path), test=True)
        R.add("interaction if only A and B are tuned (%s)" % path, gamma(D, "acc", path, "published"), test=True)
    for path in ("published", "joint", "target"):
        for label, suffix in CONDS:
            R.add("A and B minus baselines, %s, %s" % (path, label), ab_minus_base(D, "acc", suffix, path), test=True)
    return holm_family(R)


def s3(D, boot):
    R = Rows(D.order, boot)
    for b in BASELINES:
        for other in ("published", "strength"):
            for label, suffix in CONDS:
                R.add("%s: target minus %s, %s" % (b, other, label), sub(on_path(D, "acc", suffix, "target", b), D.value("acc", suffix, other, b)), test=True)
    return holm_family(R)


def s4(D, boot):
    R = Rows(D.order, boot)
    for c in CONTROLLERS:
        for constant, arm in ((1, "published"), (3, "target3")):              # the constant 1 is the published constant; the constant 3 is level 3
            for label, suffix in CONDS:
                R.add("%s minus constant %d, %s" % (c, constant, label), sub(D.value("acc", suffix, "published", c), D.value("acc", suffix, arm, "fixed")), test=True)
    return holm_family(R)


def spread(D, suffix, arm):
    """range (largest - smallest) of the values of the seven rules inside a data set"""
    values = [D.value("acc", suffix, arm, r) for r in RULES7]
    return {d: max(v[d] for v in values) - min(v[d] for v in values) for d in D.order}


def s5(D, boot):
    R = Rows(D.order, boot)
    for level in LEVELS:
        for label, suffix in CONDS:
            R.add("level %d minus published, %s" % (level, label), sub(spread(D, suffix, "target%d" % level), spread(D, suffix, "published")), test=True)
    return holm_family(R)


# ---------------------------------------------------------------------------------------------- S6 (descriptive)
def marked_share(f, where):
    """percent of the marked training rows for which a network predicts exactly the wrong label of the symmetric condition (Section 5);
    None if the run is not finite or stores no count"""
    if type(f["finite"]) is not bool:
        raise Refuse("%s: the field 'finite' is missing or not true or false (%r)" % (where, f["finite"]))
    if not f["finite"]:
        return None
    if not f["marked"]:
        raise Refuse("%s: a finite run of a main condition without the fields marked_n and marked_predicted" % where)
    if f["marked_predicted"] is None:                                         # a finite run whose logits were not finite has no counts (Section 4.6)
        return None
    if not (A2.is_count(f["marked_n"]) and A2.is_count(f["marked_predicted"]) and 0 <= f["marked_predicted"] <= f["marked_n"] and f["marked_n"] > 0):
        raise Refuse("%s: marked_predicted and marked_n are not counts (%r, %r)" % (where, f["marked_predicted"], f["marked_n"]))
    return Fraction(100 * f["marked_predicted"], f["marked_n"])


def wrong_labels(D, boot):
    """learned wrong labels and their excess for every rule: "only pairs of runs of the same set, split and seed in which both runs are
    finite; a set without such a pair is left out and counted"; the excess is the share in the noisy run minus the share in the clean run"""
    out = {}
    for loss, arm_of in (("cross-entropy", lambda r: "none" if r == "none" else "published"), ("GCE", lambda r: "gce")):
        out[loss] = {}
        for rule in ("none",) + RULES7:
            noisy, clean, used, left, no_count = {}, {}, 0, 0, 0
            for d in D.order:
                a, b = [], []
                for split in SPLITS:
                    for seed in SEEDS:
                        role = "%s|%s|%d" % (arm_of(rule), rule, seed)
                        x, y = D.facts(d, "sym20", split, role), D.facts(d, "clean", split, role)
                        sx, sy = marked_share(x, "%s_s%d_sym20, %s" % (d, split, role)), marked_share(y, "%s_s%d_clean, %s" % (d, split, role))
                        if sx is None or sy is None:
                            left += 1
                            no_count += bool(x["finite"] and y["finite"])      # finite, but a count is missing (Section 4.6)
                            continue
                        used += 1
                        a.append(sx)
                        b.append(sy)
                if a:
                    noisy[d], clean[d] = mean_of(a), mean_of(b)
            keep = [d for d in D.order if d in noisy]
            entry = {"data_sets": len(keep), "data_sets_left_out": [d for d in D.order if d not in noisy], "pairs": used, "pairs_left_out": left,
                     "pairs_left_out_finite_without_counts": no_count, "share_noisy": None, "share_clean": None, "excess": None}
            if keep:
                entry.update(share_noisy=estimate(noisy, keep, boot), share_clean=estimate(clean, keep, boot), excess=estimate(sub(noisy, clean), keep, boot))
            out[loss][rule] = entry
    return out


def summary(xs):
    """median, smallest and largest of a list of doubles; None if the list is empty"""
    if not xs:
        return None
    s, k = sorted(xs), len(xs) // 2
    return {"median": s[k] if len(s) % 2 else (s[k - 1] + s[k]) / 2, "min": s[0], "max": s[-1]}


def decay_ratio(D):
    """total decay of A and B with GCE relative to cross-entropy, usable pairs only (same set, split, seed and condition)"""
    out = {}
    for c in CONTROLLERS:
        out[c] = {}
        for label, suffix in CONDS:
            per_set, used, left, zero, total_gce, total_ce = [], 0, 0, 0, Fraction(0), Fraction(0)
            for d in D.order:
                ratios = []
                for split in SPLITS:
                    for seed in SEEDS:
                        where = "%s_s%d_%s, %s, seed %d" % (d, split, suffix, c, seed)
                        ce = usable_dose(D.facts(d, suffix, split, "published|%s|%d" % (c, seed)), where + ", published")
                        gce = usable_dose(D.facts(d, suffix, split, "gce|%s|%d" % (c, seed)), where + ", gce")
                        if ce is None or gce is None:
                            left += 1
                            continue
                        used += 1
                        total_ce, total_gce = total_ce + ce, total_gce + gce
                        if ce == 0:
                            zero += 1
                        else:
                            ratios.append(gce / ce)
                if ratios:
                    per_set.append(mean_of(ratios))
            out[c][label] = {"usable_pairs": used, "pairs_left_out": left, "pairs_with_zero_decay_under_cross_entropy": zero, "data_sets": len(per_set),
                             "mean_of_data_set_ratios": num(mean_of(per_set)) if per_set else None, "data_set_ratios": summary([float(x) for x in per_set]),
                             "ratio_of_totals": num(total_gce / total_ce) if total_ce != 0 else None}
    return out


def s6(D, boot):
    R = Rows(D.order, boot)
    for label, suffix in CONDS:
        ce, gce = ab_minus_base(D, "acc", suffix, "published"), ab_minus_base(D, "acc", suffix, "gce")
        R.add("A and B minus baselines, cross-entropy, %s" % label, ce)
        R.add("A and B minus baselines, GCE, %s" % label, gce)
        R.add("cross-entropy minus GCE, %s" % label, sub(ce, gce))
    loss = {"cross-entropy": sub(D.value("acc", "clean", "none", "none"), D.value("acc", "sym20", "none", "none")),
            "GCE": sub(D.value("acc", "clean", "gce", "none"), D.value("acc", "sym20", "gce", "none"))}
    for name in loss:
        R.add("noise loss without decay, %s" % name, loss[name])
    for rule in ("none",) + RULES7:
        for label, suffix in CONDS:
            ce = D.value("ece", suffix, "none" if rule == "none" else "published", rule)
            R.add("calibration error, GCE minus cross-entropy: %s, %s" % (rule, label), sub(D.value("ece", suffix, "gce", rule), ce))
    shares = {}
    for name, path in (("cross-entropy", "published"), ("GCE", "gce")):       # Γ as a share of the noise loss of the network without decay
        g = gamma(D, "acc", path)
        top, bottom = [g[d] for d in D.order], [loss[name][d] for d in D.order]
        interval = boot.ratio_interval(top, bottom) if mean_of(bottom) != 0 else None
        shares[name] = {"interaction": num(mean_of(top)), "noise_loss": num(mean_of(bottom)),
                        "share": None if mean_of(bottom) == 0 else num(mean_of(top) / mean_of(bottom)),
                        "bootstrap_95": None if interval is None else {"low": interval[0], "high": interval[1]}}
    notes = [DESCRIPTIVE, "noise loss without decay: accuracy on clean labels minus accuracy under symmetric noise of the network without decay",
             "interaction_as_share_of_noise_loss: mean interaction divided by the mean noise loss, with the paired bootstrap interval of this ratio",
             "learned_wrong_labels: percent of the marked training rows; decay_of_a_and_b_with_gce_relative_to_cross_entropy: total decay with GCE divided "
             "by total decay with cross-entropy"]
    return family(R, None, {}, notes=notes, interaction_as_share_of_noise_loss=shares, learned_wrong_labels=wrong_labels(D, boot),
                  decay_of_a_and_b_with_gce_relative_to_cross_entropy=decay_ratio(D))


# ---------------------------------------------------------------------------------------------- S11 to S17, S19, S20, S22, frozen, paths
def s11a(D, boot, count):
    """equivalence with the simple ramp (program 4): two one-sided tests at .05 each, as the 90% t interval between -0.5 and 0.5; tested
    only if every assignment of program 4 is a real match and both scores of every pair come from their own networks"""
    tested = count["without_match"] == 0
    keep = [d for d in D.order if d not in count["affected_data_sets"]]
    R, within = Rows(D.order, boot), {}
    for c in CONTROLLERS:
        for label, suffix in CONDS:
            name = "%s minus simple ramp, %s" % (c, label)
            values = sub(D.value("acc", suffix, "published", c), D.value("acc", suffix, "ramp", c))
            row = R.add(name, values)
            row.update(t_interval_90=None, p_t_above_minus_limit=None, p_t_below_plus_limit=None, within=None, without_affected_sets=None)
            if tested:
                low, high, m, se, df = t_interval([values[d] for d in D.order])
                within[name] = bool(low > -0.5 and high < 0.5)                # "an end exactly at the bound fails" (Section 10)
                row.update(t_interval_90={"low": low, "high": high}, p_t_above_minus_limit=t_p_above(m, se, df, -0.5),
                           p_t_below_plus_limit=t_p_below(m, se, df, 0.5), within=within[name])
            elif keep:
                row["without_affected_sets"] = estimate(values, keep, boot)
    if tested:
        code = "within" if all(within.values()) else "not all four intervals within"
    else:
        code = "not tested: %d of %d pairs without a match" % (count["without_match"], count["pairs"])
    verdicts = {"tested": tested, "code": code, "rows_within": within, "every_set_affected": bool(not tested and not keep),
                "sentence": "mean accuracy stayed within 0.5 points of this ramp" if tested and all(within.values()) else None}
    return family(R, None, verdicts, excluded=[] if tested else count["affected_data_sets"],
                  notes=["one claim, four 90% t intervals; no sign-flip p-value (Appendix A.8)", "t distribution: " + C.T_SOURCE], pairs=count)


PROGRAMS = (("other", "path of another seed"), ("reversed", "that path reversed"), ("constant", "constant with the same total decay"),
            ("schedule", "fixed ramp from other data sets"))


def s11b(D, boot):
    R = Rows(D.order, boot)
    for c in CONTROLLERS:
        for arm, text in PROGRAMS:
            for label, suffix in CONDS:
                R.add("%s minus %s, %s" % (c, text, label), sub(D.value("acc", suffix, "published", c), D.value("acc", suffix, arm, c)), test=True)
    return holm_family(R)


def s12(D, boot):
    R = Rows(D.order, boot)
    for text, arm, rule in (("searched GCE", "joint", "GCE"), ("GCE with constant 1, no search", "gce", "fixed"),
                            ("GCE with constant 3, no search", "gce3", "fixed"), ("early stopping", "early", "none")):
        for label, suffix in CONDS:
            row = R.add("%s minus jointly searched constant, %s" % (text, label), sub(D.value("acc", suffix, arm, rule), D.value("acc", suffix, "joint", "fixed")), test=True)
            row["calibration"] = calibration(D, boot, lambda s, a=arm, r=rule: D.value("ece", s, a, r), lambda s: D.value("ece", s, "joint", "fixed"))
    return holm_family(R, ["calibration: this = the reference of the row, other = the jointly searched constant"])


def s13(D, boot):
    R = Rows(D.order, boot)
    for metric in ("acc", "ece"):
        for label, suffix in CONDS:
            R.add("variant minus B, %s, %s" % (metric, label), sub(D.value(metric, suffix, "published", "Bpeak"), D.value(metric, suffix, "published", "B")), test=True)
    return holm_family(R)


def s14(D, boot):
    R = Rows(D.order, boot)
    twin, joint, one, three = ("twin", "fixed"), ("joint", "fixed"), ("published", "fixed"), ("target3", "fixed")
    for text, a, b in (("Twin constant minus jointly searched constant", twin, joint), ("Twin constant minus constant 1", twin, one),
                       ("constant 1 minus jointly searched constant", one, joint), ("constant 3 minus jointly searched constant", three, joint)):
        for label, suffix in CONDS:
            R.add("%s, %s" % (text, label), sub(D.value("acc", suffix, a[0], a[1]), D.value("acc", suffix, b[0], b[1])), test=True)
    return holm_family(R)


def s15(D, boot):
    R = Rows(D.order, boot)
    for c in CONTROLLERS:
        diff = {label: sub(D.value("acc", suffix, "joint", c), D.value("acc", suffix, "joint", "CPR")) for label, suffix in CONDS}
        R.add("%s minus CPR, joint search, clean" % c, diff["clean"], test=True)
        R.add("%s minus CPR, joint search, noisy" % c, diff["noisy"], test=True)
        R.add("%s minus CPR, joint search, noisy minus clean" % c, sub(diff["noisy"], diff["clean"]), test=True)
    return holm_family(R)


def s16(D, boot):
    R = Rows(D.order, boot)
    R.add("interaction", gamma(D, "acc", "positive"))
    R.add("published minus this (P1)", sub(gamma(D, "acc", "published"), gamma(D, "acc", "positive")))
    for name, suffix in (("accuracy of the searched rules: without zero minus with zero, clean", "clean"), ("the same, noisy", "sym20")):
        R.add(name, sub(group(D, "acc", suffix, "positive", SIX), group(D, "acc", suffix, "joint", SIX)))
    return family(R, None, {}, notes=[DESCRIPTIVE, "the searched rules are the six rules of the interaction; mean over the six"])


def s17(D, boot):
    """R is the network with GCE, the constant 1, the rate .003 and averaged weights (assignment gce|fixed, averaged weights)"""
    R, keys, holds = Rows(D.order, boot), D.order, {}
    ref = {suffix: D.value("acc_avg", suffix, "gce", "fixed") for _, suffix in CONDS}

    def cal(metric, arm, rule):
        return calibration(D, boot, lambda s: D.value("ece_avg", s, "gce", "fixed"), lambda s: D.value(metric, s, arm, rule))

    for name, suffix, metric, arm, rule, bound in (
            ("averaging helps: averaged minus last weights, noisy", "sym20", "acc", "gce", "fixed", 0.0),
            ("the loss helps: GCE minus cross-entropy, constant 1, both averaged, noisy", "sym20", "acc_avg", "published", "fixed", 0.0),
            ("not worse than the searched and averaged constant, clean", "clean", "acc_avg", "average", "fixed", -0.5),
            ("not worse than the searched and averaged constant, noisy", "sym20", "acc_avg", "average", "fixed", -0.5)):
        values = sub(ref[suffix], D.value(metric, suffix, arm, rule))
        row = R.add(name, values)
        low, high, m, se, df = t_interval([values[d] for d in keys])
        holds[name] = bool(low > bound)                                       # lower end of the 90% t interval; an end at the bound fails
        row.update(t_interval_90={"low": low, "high": high}, t_bound=bound, p_t=t_p_above(m, se, df, bound), holds=holds[name],
                   calibration=cal("ece" if metric == "acc" else "ece_avg", arm, rule))
    for text, arm, rule in (("searched constant", "joint", "fixed"), ("A", "published", "A"), ("B", "published", "B")):
        for label, suffix in CONDS:
            values = sub(ref[suffix], D.value("acc", suffix, arm, rule))
            row = R.add("reference minus %s (last weights), %s" % (text, label), values, test=True)
            low, high = t_interval([values[d] for d in keys])[:2]
            row.update(t_interval_90={"low": low, "high": high}, calibration=cal("ece", arm, rule))
    for text, arm, rule in (("no decay", "none", "none"), ("constant 1", "published", "fixed"), ("A", "published", "A"), ("B", "published", "B"),
                            ("searched constant", "joint", "fixed")):
        for label, suffix in CONDS:
            R.add("averaged minus last weights: %s, %s" % (text, label), sub(D.value("acc_avg", suffix, arm, rule), D.value("acc", suffix, arm, rule)))
    for text, metric, arm, rule in (("constant 1 (last weights)", "ece", "published", "fixed"), ("searched constant (last weights)", "ece", "joint", "fixed"),
                                    ("searched and averaged constant", "ece_avg", "average", "fixed")):
        for label, suffix in CONDS:
            R.add("calibration error, reference minus %s, %s" % (text, label), sub(D.value("ece_avg", suffix, "gce", "fixed"), D.value(metric, suffix, arm, rule)))
    verdicts = {"conditions": holds, "recommended_as_a_simple_reference": all(holds.values())}
    notes = ["one claim, four one-sided t tests: the first four rows carry the 90% t interval, its bound and the one-sided t p-value, no sign-flip p",
             "the six rows \"reference minus ... (last weights)\" carry the raw two-sided sign-flip p, uncorrected and without a claim",
             "the ten rows \"averaged minus last weights\" and the six rows of calibration differences are descriptive, without p-values",
             "calibration: this = the reference R, other = the other arm of the row", "t distribution: " + C.T_SOURCE]
    return family(R, None, verdicts, notes=notes)


def did(D, x, y):
    """[mean of the arms x - mean of the arms y] under symmetric noise minus the same on clean labels; x, y: lists of (arm, rule)"""
    part = {suffix: sub(avg(*[D.value("acc", suffix, a, r) for a, r in x]), avg(*[D.value("acc", suffix, a, r) for a, r in y])) for suffix in FURTHER}
    return sub(part["sym20"], part["clean"])


def s19(D, boot):
    R = Rows(D.order, boot)
    ab, base = [("published", c) for c in CONTROLLERS], [("published", b) for b in BASELINES]
    one, three = [("published", "fixed")], [("target3", "fixed")]
    R.add("A and B against the two constants", did(D, ab, one + three))
    R.add("the two constants against the baselines", did(D, one + three, base))
    R.add("constant 1 against the baselines", did(D, one, base))
    R.add("constant 3 against the baselines", did(D, three, base))
    R.add("A and B against constant 1", did(D, ab, one))
    R.add("A and B against constant 3", did(D, ab, three))
    return family(R, None, {}, notes=[DESCRIPTIVE, "the two parts of a split add up to the published interaction"])


def frozen(D, boot):
    R = Rows(D.order, boot)
    R.add("interaction with the frozen constants", gamma(D, "acc", "frozen"))
    R.add("own decay minus frozen constants", sub(gamma(D, "acc", "constant"), gamma(D, "acc", "frozen")))
    R.add("published minus frozen constants", sub(gamma(D, "acc", "published"), gamma(D, "acc", "frozen")))
    return family(R, None, {}, notes=[DESCRIPTIVE])


def other_paths(D, boot):
    R = Rows(D.order, boot)
    R.add("rate", gamma(D, "acc", "rate"))
    R.add("strength", gamma(D, "acc", "strength"))
    return family(R, None, {}, notes=[DESCRIPTIVE, "the interaction after the rate-only and after the strength-only search"])


RATES = (("0%", "clean"), ("10%", "sym10"), ("20%", "sym20"), ("40%", "sym40"))


def s22(D, boot):
    R, every = Rows(D.order, boot), {}
    for path in ("published", "joint", "target1", "target3"):
        every[path] = {}
        for rate, suffix in RATES:
            R.add("A and B minus baselines, %s, %s" % (path, rate), ab_minus_base(D, "acc", suffix, path))
            every[path][rate] = {rule: estimate(D.value("acc", suffix, path, rule), D.order, boot) for rule in RULES7}
    return family(R, None, {}, notes=[DESCRIPTIVE, "accuracy_of_every_rule: mean accuracy of the seven rules per path and rate"], accuracy_of_every_rule=every)


def exact_counts(D, level):
    """assignments, actual replays, substitutes with their reasons and replaced scores of the exact-match arm (Section 7), two main conditions"""
    count = {"assignments": 0, "substitutes": 0, "replaced_scores": 0, "substitute_reasons": {}}
    for d in D.order:
        for suffix in FURTHER:
            for split in SPLITS:
                cell = D.cells[d][(suffix, split)]
                for c in CONTROLLERS:
                    for seed in SEEDS:
                        role = "exact%d|%s|%d" % (level, c, seed)
                        count["assignments"] += 1
                        count["replaced_scores"] += cell["roles"][role]["replaced"]
                        if role in cell["subs"]:
                            reason = str(cell["subs"][role])
                            count["substitutes"] += 1
                            count["substitute_reasons"][reason] = count["substitute_reasons"].get(reason, 0) + 1
    count["actual_replays"] = count["assignments"] - count["substitutes"]
    return count


def exact_match(D, boot, level, count):
    """the exact-match arm (Section 4.8): A and B replayed, the four baselines on the target path of the level; uncorrected p-values"""
    R = Rows(D.order, boot)
    pub, tuned = gamma(D, "acc", "published"), gamma(D, "acc", "target%d" % level)
    exact = gamma(D, "acc", "exact%d" % level, "target%d" % level)
    R.add("interaction", exact, test=True)
    R.add("exact minus tuned", sub(exact, tuned), test=True)
    R.add("P2", sub(pub, exact), test=True)
    R.add("half minus rest", lin((HALF, pub), (-1, exact)), test=True)
    R.add("half plus rest", lin((HALF, pub), (1, exact)), test=True)
    differs = bool(abs(R.mean["exact minus tuned"]) >= LIMIT and R.raw["exact minus tuned"] < ALPHA)
    return family(R, None, {"exact_match_differs": differs}, counts=count,
                  notes=["raw two-sided sign-flip p-values, uncorrected, without claims (Section 8)", "exact minus tuned: exact-match arm minus main path",
                         "half minus rest, half plus rest: half of the published interaction minus and plus the interaction of the exact-match arm"])


def s20(D, boot):
    """signed deviation from the target in percent, 100 * (total decay / target - 1): A and B minus baselines, noisy minus clean, per level"""
    rows, left_any, verdicts = {}, [], {}
    for level in LEVELS:
        values, left = {}, []
        for d in D.order:
            means = {}
            for label, suffix in CONDS:
                for who, rules in (("A and B", CONTROLLERS), ("baselines", BASELINES)):
                    deviations = []
                    for split in SPLITS:
                        cell = D.cells[d][(suffix, split)]
                        for rule in rules:
                            for seed in SEEDS:
                                ratio = tuning_note(cell, level, rule, seed)["ratio"]
                                if ratio is not None:                         # "a failed tuning is never a deviation of zero"
                                    deviations.append(100 * (Fraction(ratio) - 1))
                    means[(label, who)] = mean_of(deviations) if deviations else None
            if any(v is None for v in means.values()):
                left.append(d)                                                # "A set without a usable deviation in one of the four groups is left out"
            else:
                values[d] = (means[("noisy", "A and B")] - means[("noisy", "baselines")]) - (means[("clean", "A and B")] - means[("clean", "baselines")])
        keep, name = [d for d in D.order if d in values], "level %d" % level
        if keep:
            R = Rows(keep, boot)
            row = R.add(name, values, test=True)
            verdicts[name] = bool(R.raw[name] < ALPHA)
        else:
            row = {"n": 0, "mean": None, "bootstrap_95": None, "p_raw": None, "p_holm": None, "sign_test_p": None, "positive": None}
            verdicts[name] = None
        row.update(data_sets=keep, left_out=left)
        rows[name] = row
        left_any += [d for d in left if d not in left_any]
    notes = ["two tests, not corrected (Section 8); the verdict is raw p < .05",
             "value of a data set: [mean deviation of A and B - mean deviation of the baselines] under symmetric noise minus the same on clean labels; "
             "each mean is taken over the usable deviations of the group (rules, splits and seeds)"]
    return {"rows": rows, "holm_over": None, "verdicts": verdicts, "excluded_data_sets": left_any, "notes": notes, "data_sets": list(D.order)}


# ---------------------------------------------------------------------------------------------- S8, S9, S10
def s8(D, boot):
    made, raw = {}, {}
    for heading, tag in H_S8:
        g = {name: gamma(D, "acc", arm, noisy="sym20_" + tag, clean="clean_" + tag) for name, arm in (("published", "published"), ("level1", "target1"), ("level3", "target3"))}
        R = Rows(D.order, boot)
        for name in ("published", "level1", "level3"):
            R.add(name, g[name], test=True)
        for level in LEVELS:
            R.add("P2_level%d" % level, sub(g["published"], g["level%d" % level]), test=True)
        different = R.mean["P2_level1"] * R.mean["P2_level3"] < 0
        raw[heading] = Fraction(1) if different else max(R.raw["P2_level1"], R.raw["P2_level3"])
        made[heading] = (R, different)
    adjusted = dict(zip(raw, A2.holm(list(raw.values()))))                     # "2, Holm over two": P2 of the two settings
    out = {}
    for heading, (R, different) in made.items():
        means = [R.mean["P2_level1"], R.mean["P2_level3"]]
        code = C.direction_code(means, adjusted[heading], LIMIT)
        R.rows["P2: both levels together"] = C.claim_row(len(R.keys), means, raw[heading], adjusted[heading], code, different_signs=different)
        out[heading] = family(R, 2, {"P2": code}, notes=["P2 as in Section 6 (the larger of the two p-values; 1 if the two observed means have different "
                                                         "signs), Holm over the two robustness settings",
                                                         "the raw p-values of the three interactions against zero carry no claim"])
    return out


def subset(D, boot, g, keep, excluded, notes):
    """Sections 6 and 7 for the data sets `keep`; the pairs of program 3 are counted in these data sets only"""
    if not keep:
        return {"rows": {}, "holm_over": None, "verdicts": {"reason_not_computed": "no data set is left"}, "excluded_data_sets": list(excluded),
                "notes": list(notes), "data_sets": []}
    count = pairs(D, keep, "constant", SIX)
    return section6(g, keep, boot, unmatched=(count["without_match"], count["pairs"]), excluded=excluded, notes=notes)[0]


def s9b(D, g):
    """smallest and largest mean and largest p of Γ_pub, P1, P2 at each level and P2 with both levels together, when each set is left out once"""
    keys = D.order
    c = {"published": g["published"], "P1": sub(g["published"], g["joint"]), "P2_level1": sub(g["published"], g["level1"]),
         "P2_level3": sub(g["published"], g["level3"])}
    means, tests, together = {name: [] for name in c}, {name: [] for name in c}, []
    for out in keys:
        rest = [d for d in keys if d != out]
        for name, values in c.items():
            xs = [values[d] for d in rest]
            means[name].append((mean_of(xs), out))
            tests[name].append((A2.flip_two_sided(xs), out))
        m1, m3, t1, t3 = means["P2_level1"][-1][0], means["P2_level3"][-1][0], tests["P2_level1"][-1][0], tests["P2_level3"][-1][0]
        together.append((Fraction(1) if m1 * m3 < 0 else max(t1["p"], t3["p"]), out))
    rows = {}
    for name in c:
        low, high = min(means[name], key=lambda t: t[0]), max(means[name], key=lambda t: t[0])
        worst = max(tests[name], key=lambda t: t[0]["p"])
        rows[name] = {"n": len(keys) - 1, "smallest_mean": num(low[0]), "left_out_at_smallest_mean": low[1], "largest_mean": num(high[0]),
                      "left_out_at_largest_mean": high[1], "largest_p": C.pvalue(worst[0]), "left_out_at_largest_p": worst[1]}
    worst = max(together, key=lambda t: t[0])
    rows["P2: both levels together"] = {"n": len(keys) - 1, "largest_p": num(worst[0]), "left_out_at_largest_p": worst[1]}
    return {"rows": rows, "holm_over": None, "verdicts": {}, "excluded_data_sets": [], "data_sets": list(keys),
            "notes": [DESCRIPTIVE + "; the p-values are raw sign-flip p-values of %d data sets and carry no claim" % (len(keys) - 1),
                      "row_names.md names no rows under this heading; the row names here are those of the other repetitions"]}


def triggers(leave):
    return {d: {"assignments": len(found), "first": found[:5]} for d, found in leave.items()}


def s10(D, boot, counts):
    """Sections 6 and 7 with another condition instead of symmetric noise at 20%, without the loss clause: second family of two (P3 and
    Levels); P2 of the three conditions with Holm over three; each also without the data sets with a one-class network"""
    keys, out, raw, raw_reduced = D.order, {}, {}, {}
    for heading, suffix in H_S10:
        g = interactions(D, "acc", noisy=suffix, further=False)
        out[heading], extra = section6(g, keys, boot, members=("P3", "LEVELS"), notes=["noise condition: %s instead of sym20; second family of two" % suffix])
        raw[suffix] = extra["p2_raw"]
        leave = one_class_sets(D, suffix)
        counts["one_class"][suffix] = triggers(leave)
        keep = [d for d in keys if d not in leave]
        notes = ["a data set leaves if any evaluation run of the six rules after joint search or at a target level predicts one class only, in its "
                 "cells clean or %s; substitutes and replaced scores never cause an exclusion" % suffix]
        if keep:
            out[heading + ONE_CLASS_TAIL], extra = section6(g, keep, boot, members=("P3", "LEVELS"), excluded=list(leave), notes=notes)
            raw_reduced[suffix] = extra["p2_raw"]
        else:
            out[heading + ONE_CLASS_TAIL] = subset(D, boot, g, keep, list(leave), notes)

    def of_three(ps):
        adjusted = A2.holm([ps.get(suffix, Fraction(1)) for _, suffix in H_S10])   # "Holm over three, also if one is incomplete"
        return {"holm_over": 3, "conditions": {suffix: {"p_raw": num(ps[suffix]) if suffix in ps else None, "p_holm": num(adjusted[i])}
                                                for i, (_, suffix) in enumerate(H_S10)}}
    for heading, _ in H_S10:
        out[heading]["p2_of_the_three_conditions"] = of_three(raw)
        out[heading + ONE_CLASS_TAIL]["p2_of_the_three_conditions"] = of_three(raw_reduced)
    return out


# ---------------------------------------------------------------------------------------------- Section 9 and S21
def transfer(D, boot, suffix, level):
    """the transfer runs (Section 4.7): the strength found for seed 0, evaluated on the seeds 1 and 2. A hit lies within 10% of the target,
    compared as exact fractions of the stored doubles; accuracy minus the tuned run of the same seed"""
    out, diffs, tenth = {}, {}, Fraction(1, 10)
    pooled = {"assigned": 0, "hits": 0, "class_shares": 0, "not_usable": 0}
    for rule in SIX:
        c, diffs[rule] = dict.fromkeys(pooled, 0), {}
        for d in D.order:
            total = Fraction(0)
            for split in SPLITS:
                cell = D.cells[d][(suffix, split)]
                for seed in SEEDS[1:]:
                    role = "transfer%d|%s|%d" % (level, rule, seed)
                    f, tuned = cell["roles"][role], cell["roles"]["target%d|%s|%d" % (level, rule, seed)]
                    target, dose = Fraction(tuning_note(cell, level, rule, seed)["target"]), usable_dose(f, "%s, %s" % (cell["unit"], role))
                    c["assigned"] += 1
                    c["class_shares"] += f["shares"]
                    if dose is None:
                        c["not_usable"] += 1
                    elif abs(dose - target) <= tenth * target:
                        c["hits"] += 1
                    total += f["acc"] - tuned["acc"]
            diffs[rule][d] = total / (len(SPLITS) * len(SEEDS[1:]))
        for name in pooled:
            pooled[name] += c[name]
        out[rule] = dict(c, hit_share=num(Fraction(c["hits"], c["assigned"])), accuracy_minus_tuned=estimate(diffs[rule], D.order, boot))
    out["all six rules"] = dict(pooled, hit_share=num(Fraction(pooled["hits"], pooled["assigned"])),
                                accuracy_minus_tuned=estimate(avg(*[diffs[r] for r in SIX]), D.order, boot))
    return out


def closeness(D, boot):
    """Section 9, for every kind of cell and level: hits of every rule (denominator: all assigned runs), blocks in which all four baselines
    hit and in which all six tuned rules hit (block: same set, split, seed, condition and level), runs more than 25% off (a tuning without a
    usable run counts), the largest deviation, the mean number of trials and of known runs, and why the tuning ended"""
    out = {}
    for suffix in SUFFIXES:
        out[suffix] = {}
        for level in LEVELS:
            blocks = base_hit = all_hit = 0
            per = {rule: {"assigned": 0, "hits": 0, "far": 0, "none": 0, "largest": None, "trials": 0, "known": 0, "states": {}} for rule in SIX}
            for d in D.order:
                for split in SPLITS:
                    cell = D.cells[d][(suffix, split)]
                    for seed in SEEDS:
                        hit = {}
                        for rule in SIX:
                            note, p = tuning_note(cell, level, rule, seed), per[rule]
                            hit[rule] = note["hit"]
                            p["assigned"] += 1
                            p["hits"] += note["hit"]
                            p["far"] += note["far"]
                            p["trials"] += note["trials"]
                            p["known"] += note["known_runs"]
                            p["states"][note["state"]] = p["states"].get(note["state"], 0) + 1
                            if note["ratio"] is None:
                                p["none"] += 1
                            else:
                                deviation = abs(Fraction(note["ratio"]) - 1)
                                p["largest"] = deviation if p["largest"] is None else max(p["largest"], deviation)
                        blocks += 1
                        base_hit += all(hit[b] for b in BASELINES)
                        all_hit += all(hit[r] for r in SIX)
            rules = {}
            for rule, p in per.items():
                rules[rule] = {"assigned": p["assigned"], "hits": p["hits"], "hit_share": num(Fraction(p["hits"], p["assigned"])),
                               "more_than_25_percent_off": p["far"], "no_usable_run": p["none"],
                               "largest_deviation_percent": None if p["largest"] is None else float(100 * p["largest"]),
                               "mean_trials": num(Fraction(p["trials"], p["assigned"])), "mean_known_runs": num(Fraction(p["known"], p["assigned"])),
                               "ended_because": dict(sorted(p["states"].items()))}
            entry = {"blocks": blocks, "blocks_all_four_baselines_hit": base_hit, "blocks_all_six_rules_hit": all_hit,
                     "share_all_four_baselines_hit": num(Fraction(base_hit, blocks)), "share_all_six_rules_hit": num(Fraction(all_hit, blocks)), "rules": rules}
            if suffix in MAIN_SETTING:                                        # no transfer in the robustness settings (Section 4.11)
                entry["transfer"] = transfer(D, boot, suffix, level)
            out[suffix][str(level)] = entry
    return out


def delivered_decay(D):
    """S21: the equivalent constant (1 - exp(-D / (30 S))) / eta of every rule per kind of cell and path; usable runs only. The protocol
    does not say whether median, smallest and largest are taken over runs or over data sets, so both are written."""
    out = {}
    for suffix in SUFFIXES:
        out[suffix] = {}
        arms = ("published", "target1", "target3") + (("rate", "strength", "joint") if suffix in MAIN_SETTING else ()) + (("gce",) if suffix in FURTHER else ())
        for arm in arms:
            out[suffix][arm] = {}
            for rule in RULES7 + (("CPR",) if arm in ("strength", "joint") else ()):
                runs, set_means, assigned = [], [], 0
                for d in D.order:
                    mine = []
                    for split in SPLITS:
                        cell = D.cells[d][(suffix, split)]
                        for seed in SEEDS:
                            role = "%s|%s|%d" % (arm, rule, seed)
                            f, where = cell["roles"][role], "%s, %s" % (cell["unit"], role)
                            assigned += 1
                            if usable_dose(f, where) is None:
                                continue
                            if not (A2.is_number(f["lr"]) and f["lr"] > 0):
                                raise Refuse("%s: a usable run without a learning rate (%r)" % (where, f["lr"]))
                            mine.append(-math.expm1(-f["dose"] / (WINDOWS * cell["steps"])) / f["lr"])
                    runs += mine
                    if mine:
                        set_means.append(math.fsum(mine) / len(mine))
                out[suffix][arm][rule] = {"assignments": assigned, "usable_runs": len(runs), "over_runs": summary(runs),
                                          "data_sets_with_a_usable_run": len(set_means), "over_data_set_means": summary(set_means)}
    return out


# ---------------------------------------------------------------------------------------------- Tier 2, the parts that need no arrays
def selection_counts(D):
    """Section 4.6: ties, choices at a list end, choices of zero decay, and how often the clean validation labels would have chosen
    another candidate; counted over the cells (data set and split) of every label condition, per searched path and rule"""
    out = {}
    for suffix in MAIN_SETTING:
        out[suffix] = {}
        for path in ("rate", "strength", "joint") + (("positive",) if suffix in FURTHER else ()):
            for rule in RULES7 + ("CPR",) + (("GCE",) if suffix in FURTHER else ()):
                if rule == "CPR" and path == "rate" or rule == "GCE" and path != "joint":
                    continue
                c = dict.fromkeys(("cells", "no_usable_candidate", "ties", "strength_end_low", "strength_end_high", "rate_end_low", "rate_end_high",
                                   "zero_decay_chosen", "clean_labels_choose_another"), 0)
                for d in D.order:
                    for split in SPLITS:
                        cell = D.cells[d][(suffix, split)]
                        where = "%s/selection.json, choices, %s|%s" % (cell["unit"], path, rule)
                        note = need(cell["choices"], "%s|%s" % (path, rule), cell["unit"] + "/selection.json, choices", dict)
                        c["cells"] += 1
                        if need(note, "run", where) is None:
                            c["no_usable_candidate"] += 1
                            continue
                        c["ties"] += need(note, "ties", where) > 1
                        for end in ("strength_end", "rate_end"):
                            if need(note, end, where) in ("low", "high"):
                                c["%s_%s" % (end, note[end])] += 1
                        c["zero_decay_chosen"] += need(need(note, "spec", where, dict), "rule", where + ", spec") == "none"
                        c["clean_labels_choose_another"] += need(note, "clean_labels_choose", where) != note["run"]
                out[suffix]["%s|%s" % (path, rule)] = c
    return out


def one_class_description(D):
    """Section 8, "Networks that predict one class", without the agreement between the predictions of the six rules (it needs the logits):
    per main condition and path, for all cells and for the thirds with the shortest and the longest training"""
    out = {}
    for suffix in FURTHER:
        cells = sorted((D.cells[d][(suffix, split)]["steps"], i, split, d) for i, d in enumerate(D.order) for split in SPLITS)
        third = len(cells) // 3                                               # "in the order of the number of steps, then the data set index, then the split"
        parts = (("all cells", cells), ("third with the shortest training", cells[:third]), ("third with the longest training", cells[len(cells) - third:]))
        out[suffix] = {}
        for path in ("published", "rate", "strength", "joint", "target1", "target3"):
            out[suffix][path] = {}
            for name, chosen in parts:
                n = one = own = own_one = by_shares = 0
                top, margin = [], Fraction(0)
                for _, _, split, d in chosen:
                    cell = D.cells[d][(suffix, split)]
                    for rule in SIX:
                        for seed in SEEDS:
                            role = "%s|%s|%d" % (path, rule, seed)
                            f = cell["roles"][role]
                            n += 1
                            one += f["one_class"]
                            top.append(f["top"])
                            margin += f["acc"] - f["largest_class"]
                            if f["replaced"]:
                                by_shares += 1
                            elif role not in cell["subs"]:
                                own += 1
                                own_one += f["one_class"]
                if n:
                    out[suffix][path][name] = {
                        "cells": len(chosen), "assignments": n, "mean_share_of_the_most_frequent_prediction_percent": 100 * math.fsum(top) / n,
                        "share_of_assignments_that_predict_one_class": num(Fraction(one, n)), "assignments_scored_by_their_own_network": own,
                        "share_of_one_class_networks_among_them": num(Fraction(own_one, own)) if own else None,
                        "share_of_assignments_scored_by_the_class_shares": num(Fraction(by_shares, n)),
                        "mean_accuracy_minus_share_of_the_largest_class": num(margin / n)}
    return out


def peak_norm_counts(D):
    """the peak-norm variant of B (published|Bpeak): networks and windows in which the condition held, from the stored counter `releases`"""
    out = {}
    for label, suffix in CONDS:
        networks = held = windows = 0
        for d in D.order:
            for split in SPLITS:
                for seed in SEEDS:
                    f = D.facts(d, suffix, split, "published|Bpeak|%d" % seed)
                    if f["shares"]:
                        continue
                    if not (A2.is_count(f["releases"]) and 0 <= f["releases"] <= WINDOWS):
                        raise Refuse("%s_s%d_%s, published|Bpeak|%d: releases is not a count of windows (%r)" % (d, split, suffix, seed, f["releases"]))
                    networks += 1
                    held += f["releases"] > 0
                    windows += f["releases"]
        out[label] = {"networks": networks, "networks_in_which_the_condition_held": held, "windows_in_which_the_condition_held": windows}
    return out


# ---------------------------------------------------------------------------------------------- everything
def build(D, boot, say=None):
    """every family of this pass. Returns (families, closeness, delivered decay, counts, tier 2)."""
    say = say or (lambda text: None)
    keys, F = D.order, {}
    counts = {"program3": pairs(D, keys, "constant", SIX), "program4": pairs(D, keys, "ramp", CONTROLLERS),
              "exact_match": {str(level): exact_counts(D, level) for level in LEVELS}, "one_class": {}}
    p3 = (counts["program3"]["without_match"], counts["program3"]["pairs"])
    g = interactions(D, "acc")
    F[H_MAIN] = section6(g, keys, boot, unmatched=p3, notes=["the main tests of pass 1, computed again by this program; outcome: accuracy"])[0]
    say("main tests")
    F[H_S19], F[H_FROZEN], F[H_PATHS], F[H_S22] = s19(D, boot), frozen(D, boot), other_paths(D, boot), s22(D, boot)
    for level in LEVELS:
        F[H_EXACT % level] = exact_match(D, boot, level, counts["exact_match"][str(level)])
    F[H_S7A] = section6(interactions(D, "bacc"), keys, boot, unmatched=p3, notes=["outcome: balanced accuracy (mean recall of the classes), in points; "
                                                                                  "EQUIV is repeated as part of Section 6, without a claim of its own"])[0]
    F[H_S7B] = section6(interactions(D, "ece"), keys, boot, limit=None, members=("P3", "LOSS", "LEVELS"), equiv_row="published minus matched constants",
                        notes=["outcome: calibration error (%s x test.ece), as the rational number that each stored double represents" % C.UNIT["ece"],
                               "no limit of 0.5: the direction and the Holm p decide; second family: Holm over three, EQUIV is not tested",
                               "a positive value means that the calibration error of A and B rises more under noise than that of the baselines"])[0]
    say("S7")
    F.update(s8(D, boot))
    related = [d for d in RELATED if d in keys]
    F[H_S9A] = subset(D, boot, g, [d for d in keys if d not in related], related, ["without the seven data sets with related rows (Section 3.2)"])
    F[H_S9B] = s9b(D, g)
    for d in CENSUS:
        F[H_S9C % d] = subset(D, boot, g, [k for k in keys if k != d], [k for k in keys if k == d], ["without one of the two census data sets (Section 3.2)"])
    leave = one_class_sets(D, "sym20")
    counts["one_class"]["sym20"] = triggers(leave)
    F[H_ONE] = subset(D, boot, g, [d for d in keys if d not in leave], list(leave),
                      ["a data set leaves if any evaluation run of the six rules after joint search or at a target level predicts one class only (two "
                       "main conditions); substitutes and replaced scores never cause an exclusion", "row_names.md has no heading for this repetition"])
    say("S8 and S9")
    F.update(s10(D, boot, counts))
    say("S10")
    F[H_S1], F[H_S2], F[H_S3], F[H_S4], F[H_S5] = s1(D, boot), s2(D, boot), s3(D, boot), s4(D, boot), s5(D, boot)
    F[H_S6] = s6(D, boot)
    F[H_S11A], F[H_S11B] = s11a(D, boot, counts["program4"]), s11b(D, boot)
    F[H_S12], F[H_S13], F[H_S14], F[H_S15], F[H_S16] = s12(D, boot), s13(D, boot), s14(D, boot), s15(D, boot), s16(D, boot)
    F[H_S17], F[H_S20] = s17(D, boot), s20(D, boot)
    say("S1 to S20")
    close, decay = closeness(D, boot), delivered_decay(D)
    tier2 = {"selection_counts_section_4_6": selection_counts(D), "networks_that_predict_one_class": one_class_description(D),
             "peak_norm_condition": peak_norm_counts(D)}
    say("Section 9, S21 and the counts of tier 2")
    return F, close, decay, counts, tier2
