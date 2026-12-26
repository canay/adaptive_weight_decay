"""F06-MC-010, Part B (CIFAR-10N, ResNet-18): second, independent analysis of one finished run folder. Descriptive only: no test, no p-value.

  python -B analyze_b.py --run <run folder> --scores <published scores> --data <data folder or a folder that holds it> --out <new folder>
  python -B analyze_b.py --selftest

It makes every choice again from the run records (plan_b.py), computes every measure again from the stored arrays and labels (measures_b.py), and
compares its choices with those of the run folder (decisions.json). Output: results_b.json (everything), results_b.md (tables, report_b.py),
inputs_b.sha256. If a check of the input or of the program fails, the output says TOOL FAULT and holds no number.
Exit codes: 0 done (also with differences to the choices of the run folder: they are listed), 1 TOOL FAULT, 4 refused (nothing is written).

Written before any result of Part B existed; definitions in DEFINITIONS.md."""
import argparse
import datetime
import json
import math
import os
import sys
import traceback
from fractions import Fraction
from pathlib import Path

import numpy as np

import measures_b as M
import plan_b as P
import read_b as R
import report_b
import selftest_b as S

ARMS = (("published", P.RULES), ("target", P.RULES), ("exact", ("A", "B")), ("none", ("none",)), ("early", ("none",)), ("gce", ("fixed",)))
MEASURES = ("accuracy", "balanced_accuracy", "ece", "nll", "confidence", "logit_scale", "top_share", "learned_share", "restored_share",
            "correct_labels_share", "train_truth_share", "train_observed_share", "marked_share", "excess", "strength", "decay", "ratio", "equivalent",
            "factor_min")
MAIN = ("accuracy", "ece", "nll", "learned_share")                          # measures with a range of the rules and a change between the two paths


# ------------------------------------------------------------------------------------------------ networks and roles
def networks(f):
    """measures of every network whose arrays the scoring stored (key: run, or run_stop for the network of the stopping epoch); None if a test logit
    is not finite. They do not depend on any choice"""
    out = {}
    for key in sorted(n[5:] for n in f.arrays.files if n.startswith("test_")):
        z, c = f.arrays["test_" + key], f.records[key.removesuffix("_stop")]["condition"]
        out[key] = None
        if np.isfinite(z).all():
            out[key] = dict(M.test_measures(z, f.y), **M.train_measures(f.arrays["train_" + key], f.labels[c], f.truth))
    return out


def role_result(f, cond, name, role, nets):
    """everything about one role: its run, usability, total decay, and the measures of its network. empty: why it has no result; note: why another
    run than the intended one stands for the role"""
    arm = name.split("|")[1]
    if role["run"] is None:
        return dict(run=None, note=None, empty=role["reason"])
    r, key = f.records[role["run"]], role["run"] + ("_stop" if arm == "early" else "")
    net, doses = (r["early"], r["trace"]["dose"][:r["stop"]]) if arm == "early" else (r, r["trace"]["dose"])
    good = bool(net["finite"] and net["factor_min"] is not None and net["factor_min"] > 0)
    decay = math.fsum(doses) if good else None
    out = dict(run=role["run"], note=role["reason"], empty=None, attempts=r["attempts"], finite=bool(net["finite"]), usable=good,
               strength=r["spec"].get("strength"), factor_min=net["factor_min"], decay=decay,
               ratio=None if decay is None or cond.goal is None else decay / cond.goal, equivalent=None if decay is None else M.factor_for(cond.eta, decay))
    if not net["finite"]:
        return dict(out, empty="the training was not finite" + (": %s" % net["reason"] if net.get("reason") else ""))
    if nets.get(key) is None:
        return dict(out, empty="the test logits are not finite" if key in nets else "this network was not scored, because the run folder made another choice")
    return dict(out, **nets[key])


def add_excess(f, roles):
    """wrong labels learned beyond the clean twin: on the images with a wrong label of a noisy condition, the share for which the network trained on
    clean labels (same arm, rule and seed) predicts exactly this wrong label (marked_share), and the difference (Section 5)"""
    for c in f.conditions:
        wrong = f.labels[c] != f.truth
        if c == "clean" or "clean" not in f.conditions or not wrong.any():
            continue
        for name, x in roles.items():
            twin = roles["clean|" + name.split("|", 1)[1]]
            if name.startswith(c + "|") and x.get("learned_share") is not None and twin.get("train_finite"):
                p = f.arrays["train_" + twin["run"] + ("_stop" if "|early|" in name else "")]
                x["marked_share"] = int((p[wrong] == f.labels[c][wrong]).sum()) / int(wrong.sum())
                x["excess"] = x["learned_share"] - x["marked_share"]


# ------------------------------------------------------------------------------------------------ summaries
def summary(values):
    """mean and standard deviation (divisor n - 1) over the seeds, only if every seed has a value; mean_of_available beside it"""
    have = [v for v in values if v is not None]
    n, full = len(have), len(have) == len(values) > 0
    mean = math.fsum(have) / n if n else None
    sd = math.sqrt(math.fsum((v - mean) ** 2 for v in have) / (n - 1)) if full and n > 1 else None
    return dict(values=values, n=n, mean=mean if full else None, sd=sd, low=min(have, default=None), high=max(have, default=None), mean_of_available=mean)


def minus(a, b):
    return None if a is None or b is None else a - b


def spread(table):
    """range over the rules, with the rules at both ends (tie: the first in the order of the protocol). table: {rule: number}"""
    top, low = max(table, key=lambda r: table[r]), min(table, key=lambda r: table[r])
    return dict(range=float(table[top] - table[low]), highest=top, lowest=low)


def ranges(c, roles, measure):
    """the range of the seven rules at the published settings and at the target, of the means over the seeds and seed by seed, and how much it shrinks
    (published minus target; as a share of the published range). Not available if a rule lacks a result; beside it the range over the rules that
    are complete with all seeds on both paths (at least two). Accuracy: exact fractions, in points"""
    def value(path, rule, s):
        x = roles["%s|%s|%s|%d" % (c, path, rule, s)]
        if measure == "accuracy":
            return None if x["empty"] else Fraction(100 * x["correct"], x["n"])
        return x.get(measure)

    def block(rules):
        def one(path, seeds):
            table = {r: [value(path, r, s) for s in seeds] for r in rules}
            if len(rules) < 2 or any(v is None for row in table.values() for v in row):
                return None
            return spread({r: sum(row) / len(row) for r, row in table.items()})
        out = {}
        for key, seeds in [("means", P.SEEDS)] + [(str(s), (s,)) for s in P.SEEDS]:
            a, b = one("published", seeds), one("target", seeds)
            shrinks = a["range"] - b["range"] if a and b else None
            out[key] = dict(published=a, target=b, shrinks_by=shrinks, shrinks_by_share=shrinks / a["range"] if a and b and a["range"] else None)
        return dict(out.pop("means"), by_seed=out)
    missing = {p: ["%s, seed %d" % (r, s) for r in P.RULES for s in P.SEEDS if value(p, r, s) is None] for p in ("published", "target")}
    complete = [r for r in P.RULES if not any(value(p, r, s) is None for p in missing for s in P.SEEDS)]
    return dict(seven_rules=block(P.RULES), missing=missing, complete_rules=complete, rules_complete_on_both_paths=block(complete))


def tuning_summary(cond):
    """hits and tunings, largest deviation from the target, why the tunings ended. The constant is exact and is not a tuning"""
    if cond.goal is None:
        return dict(tunings=0, hits=None, hit_rate="not available, because there is no target", largest_deviation=None, of=None,
                    more_than_25_percent_off=None, without_ratio=None, trials=0, states={}, hits_by_rule={})
    t = cond.tunings
    off = {k: abs(x["ratio"] - 1) for k, x in sorted(t.items()) if x["ratio"] is not None}
    worst, hits, states = max(off, key=lambda k: off[k], default=None), sum(x["hit"] for x in t.values()), [x["state"] for x in t.values()]
    return dict(tunings=len(t), hits=hits, hit_rate=hits / len(t), largest_deviation=off.get(worst), of=worst,
                more_than_25_percent_off=sorted(k for k, x in t.items() if x["far"]), without_ratio=sorted(k for k, x in t.items() if x["ratio"] is None),
                trials=sum(len(x["trials"]) for x in t.values()), states={s: states.count(s) for s in sorted(set(states))},
                hits_by_rule={r: sum(t["%s|%d" % (r, s)]["hit"] for s in P.SEEDS) for r in P.TUNED})


def trainings(f, cond, roles):
    """every physical training once, by purpose: planned runs, attempts, repeats; apart from them the roles, and the roles whose run was repeated. The
    log of the workers beside the records. The sums are checked"""
    users, out = {}, dict(runs=0, attempts=0, by_purpose={}, repeated=[], seconds=0.0)
    for name, x in roles.items():
        if x["run"]:
            users.setdefault(x["run"], []).append(name.split("|", 1)[1])
    for i, r in sorted(cond.records.items()):
        kind, n = cond.purpose(i), r["attempts"]
        p = out["by_purpose"].setdefault(kind, dict(runs=0, attempts=0, repeated=0))
        for d, k, v in ((out, "runs", 1), (out, "attempts", n), (out, "seconds", r["seconds"]), (p, "runs", 1), (p, "attempts", n), (p, "repeated", n - 1)):
            d[k] += v
        if n > 1:
            out["repeated"].append(dict(run=i, purpose=kind, reason=r["first_attempt"].get("reason"), finite_after_the_repeat=r["finite"], roles=sorted(users.get(i, []))))
    log = {i: (f.log.get(i, []).count("completed"), f.log.get(i, []).count("repeated once")) for i in cond.records}
    out.update(roles=len(roles), runs_with_a_role=len(users), roles_with_a_run=sum(map(len, users.values())),
               roles_without_a_run=[n for n, x in roles.items() if not x["run"]],
               roles_without_a_result={n: x["empty"] for n, x in roles.items() if x["empty"]},
               roles_where_another_run_stands_in={n: x["note"] for n, x in roles.items() if x["note"]},
               roles_of_repeated_runs=sorted(n for n, x in roles.items() if x["run"] and x["attempts"] > 1),
               finite_but_not_usable=[n for n, x in roles.items() if x["run"] and x["finite"] and not x["usable"]],
               log_differs=sorted(i for i, r in cond.records.items() if log[i] != (1, r["attempts"] - 1)))
    total = lambda k: sum(p[k] for p in out["by_purpose"].values())
    f.want(total("runs") == out["runs"] and total("attempts") == out["attempts"] == out["runs"] + len(out["repeated"]) and total("repeated") == len(out["repeated"])
           and out["roles_with_a_run"] + len(out["roles_without_a_run"]) == out["roles"], cond.name + ": runs, attempts and roles do not add up")
    return out


# ------------------------------------------------------------------------------------------------ choices of the run folder
def against_folder(f, conds):
    """every choice of this program against the choice of the run folder (roles and notes of decisions.json), and against the list of its runs"""
    count, differences, d = dict(roles=0, searches=0, tunings=0, runs=0), [], f.decisions

    def same(kind, what, mine, theirs, rel=0.0):
        count[kind] += 1
        if not (mine == theirs or rel and isinstance(mine, float) and isinstance(theirs, float) and R.close(mine, theirs, rel)):
            differences.append(dict(choice=what, second=mine, run_folder=theirs))
    mine = {n: x["run"] for c in conds.values() for n, x in c.roles.items()}
    for n in sorted(set(mine) | set(d["roles"])):
        same("roles", "role " + n, mine.get(n, "no such role"), d["roles"].get(n, {"run": "no such role"})["run"])
    for c, x in conds.items():
        for loss, s in x.searches.items():
            what, note = "%s, search %s: " % (c, loss), d["notes"].get("%s|search|%s" % (c, loss), {})
            for k, theirs in (("chosen", "chosen"), ("correct", "correct"), ("ties", "ties"), ("at_list_end", "at_end")):
                same("searches", what + k, s[k], note.get(theirs))
            for k, v in s["table"].items():
                same("searches", what + "correct held-out images of the constant %g" % k, v, note.get("table", {}).get("%g" % k, "missing"))
        for k in ("epoch", "correct", "at_the_end"):
            same("searches", "%s, stopping epoch: %s" % (c, k), x.early.get(k), d["notes"].get(c + "|early", {}).get(k))
        for key, t in x.tunings.items():
            what, note = "%s, tuning of %s, seed %s: " % (c, *key.split("|")), d["notes"].get("%s|tuning|%s" % (c, key), {})
            for k in ("state", "run", "strength", "hit", "far"):
                same("tunings", what + k, t[k], note.get(k))
            same("tunings", what + "trials", len(t["trials"]), note.get("trials"))
            same("tunings", what + "target", x.goal, note.get("target"), 1e-9)
            same("tunings", what + "ratio", t["ratio"], note.get("ratio"), 1e-9)
            if t["published"]:
                known = [[y["strength"], y["decay"], y["run"]] for y in [t["published"]] + t["trials"]]
                same("tunings", what + "the trials in their order", [y[2] for y in known[1:]], note.get("trial_runs"))
                same("tunings", what + "strength and total decay of every known run", known, note.get("known"))
    asked = set().union(*(c.asked for c in conds.values()))
    for i in sorted(asked | set(d["runs"]) | set(f.records)):
        same("runs", "run " + i, i in asked, i in d["runs"] and i in f.records)
    return dict(compared=sum(count.values()), by_kind=count, different=len(differences), differences=differences,
                choices_without_a_run_in_the_folder=[c + ", " + t for c, x in conds.items() for t in x.missing],
                runs_that_the_rules_do_not_ask_for=[i for x in conds.values() for i in x.extra])


# ------------------------------------------------------------------------------------------------ whole folder
def analyse(f):
    conds = {c: P.Condition(c, {i: r for i, r in f.records.items() if r["condition"] == c}, f.eta[f.steps["all", c]]) for c in f.conditions}
    nets, roles = networks(f), {}
    for c, x in conds.items():
        for n in ("%s|%s|%s|%d" % (c, arm, rule, s) for arm, rules in ARMS for rule in rules for s in P.SEEDS):
            roles[n] = role_result(f, x, n, x.roles[n], nets)
    add_excess(f, roles)
    out = dict(conditions={}, roles=roles, networks=nets)
    for c, x in conds.items():
        mine = {n: v for n, v in roles.items() if n.startswith(c + "|")}
        check_condition(f, c, x, mine)
        get = lambda arm, rule, s, m: roles["%s|%s|%s|%d" % (c, arm, rule, s)].get(m)
        out["conditions"][c] = dict(
            images=len(f.truth), test_images=len(f.y), wrong_labels=int((f.labels[c] != f.truth).sum()), held_out=int(f.held[c].sum()),
            steps_per_epoch=f.steps["all", c], steps_per_epoch_search=f.steps["inner", c],
            searches={k: dict(v, table={"%g" % a: b for a, b in v["table"].items()}) for k, v in x.searches.items()},
            reference=x.reference, gce_constant=x.gce_constant, early=x.early, target=x.goal, tunings=x.tunings, exact=x.exact, tuning_summary=tuning_summary(x),
            means={arm: {rule: {m: summary([get(arm, rule, s, m) for s in P.SEEDS]) for m in MEASURES} for rule in rules} for arm, rules in ARMS},
            change={rule: {m: summary([minus(get("target", rule, s, m), get("published", rule, s, m)) for s in P.SEEDS]) for m in MAIN} for rule in P.RULES},
            ranges={m: ranges(c, roles, m) for m in MAIN}, trainings=trainings(f, x, mine))
    out["against_the_run_folder"] = against_folder(f, conds)
    return out


def check_condition(f, c, x, mine):
    """counts and known totals of one condition"""
    f.want(len(x.records) <= 104 and len(mine) == 57, c + ": more than 104 runs, or not 57 roles")
    f.want(all(f.records[v["run"]]["part"] == "all" for v in mine.values() if v["run"]), c + ": a role with a run of the search")
    f.want(all(v["n"] == len(f.y) and v["correct"] <= v["n"] for v in mine.values() if not v["empty"]), c + ": test images do not add up")
    f.want(all(v["wrong_labels"] + v["correct_labels"] == len(f.truth) for v in mine.values() if v.get("train_finite")), c + ": training images do not add up")
    for key, e in x.exact.items():
        f.want(e["ratio"] is None or abs(e["ratio"] - 1) < 1e-6, "%s: the exact-match run of %s is not within 1e-6 of the target" % (c, key))
    for s in P.SEEDS:
        ratio = mine["%s|target|fixed|%d" % (c, s)].get("ratio")
        f.want(ratio is None or abs(ratio - 1) < 1e-9, "%s: the reference run of seed %d does not deliver the target" % (c, s))


# ------------------------------------------------------------------------------------------------ main
def plain(v):
    """numbers of numpy and exact fractions as plain numbers"""
    return float(v) if isinstance(v, (np.floating, Fraction)) else int(v) if isinstance(v, np.integer) else v.tolist()


def texts(result):
    """results_b.json and results_b.md; a number that is not finite is an error"""
    text = json.dumps(result, indent=1, sort_keys=True, default=plain, allow_nan=False)
    return text + "\n", report_b.report(json.loads(text), ARMS)


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--run")
    a.add_argument("--scores")
    a.add_argument("--data", action="append", help="data folder, or a folder that holds it; may be given more than once")
    a.add_argument("--out", help="new folder")
    a.add_argument("--selftest", action="store_true")
    a = a.parse_args()
    faults = S.run()
    if a.selftest:
        print("\n".join(["self-test: %d checks, %d faults" % (S.CHECKS[0], len(faults))] + faults))
        return 1 if faults else 0
    if not (a.run and a.scores and a.data and a.out) or Path(a.out).exists():
        print("REFUSED: --run, --scores, --data and a new --out are needed")
        return 4
    result, inputs = dict(status="TOOL FAULT", written=datetime.datetime.now().astimezone().isoformat(sep=" ", timespec="seconds"),
                          job=os.environ.get("SLURM_JOB_ID"), run_folder=Path(a.run).name), {}
    try:
        f = R.Folder(a.run, a.scores, a.data)
        inputs, faults = f.inputs, faults + f.faults
        if not faults:
            done = analyse(f)
            faults = f.faults
        if not faults:
            result.update(done, status="done", role=f.start["role"], checks=f.checks + S.CHECKS[0], start=f.start_sha, unreadable_log_lines=f.unreadable,
                          folders_left_in_work=f.left, decisions=R.sha(f.scores / "decisions.json"), scores_npz=R.sha(f.scores / "scores.npz"),
                          programs={p.name: R.sha(p) for p in sorted(Path(__file__).resolve().parent.glob("*.py"))})
            written = texts(result)
    except R.Refused as x:
        print("REFUSED: %s" % x)
        return 4
    except Exception as x:                                                   # a case that this program does not know: no number, never a partial result
        faults = faults + ["%s: %s" % (type(x).__name__, x)] + traceback.format_exc().splitlines()[-4:]
    if faults:
        written = texts(dict({k: result[k] for k in ("written", "job", "run_folder")}, status="TOOL FAULT", faults=faults))
    out = Path(a.out)
    out.mkdir(parents=True)
    for name, text in zip(("results_b.json", "results_b.md"), written):
        (out / name).write_text(text, encoding="utf-8", newline="\n")
    (out / "inputs_b.sha256").write_text("".join("%s  %s\n" % (h, n) for n, h in sorted(inputs.items())), encoding="utf-8", newline="\n")
    if faults:
        print("TOOL FAULT: %s" % "; ".join(faults[:20]))
        return 1
    print("done: %d roles, %d checks, %d choices compared with the run folder, %d different" % (
        len(result["roles"]), result["checks"], result["against_the_run_folder"]["compared"], result["against_the_run_folder"]["different"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
