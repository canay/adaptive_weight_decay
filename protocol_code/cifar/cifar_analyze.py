"""F06-MC-010 Part B: descriptive tables (protocol Section 15). One benchmark, no p-values.

  python cifar/cifar_analyze.py --scores <folder of cifar_score.py> --out <new folder>

Main quantity: the range (largest minus smallest) of the seven rules on the published path and on the target path, from means over three seeds,
and how much it shrinks. Output: results.json, results.md, analysis.json (version 9: the digests of the scores, the attempt and the Slurm job).

Version 9: an interrupted analysis is repeated by the same command. Every call works in the next numbered attempt
folder <out>.attempts/NN (made exclusively; earlier attempts stay and are named in the log and in attempt.json), checks what it wrote, and only
then publishes it as <out> by one rename. If <out> exists already and holds the tables of exactly these scores, the call says so and ends with
exit code 0 without computing anything again; tables of other scores are refused (exit code 4). Events (start, publication, refusal) are written,
with the Slurm job and the host, to <out>.attempts/events. new_attempt(), event() and publish() serve cifar_score.py in the same way.

Version 9.1: publish() writes a publication manifest beside the attempts (<out>.attempts/publication_NN.json, the sha256 of every
published file). Before it reads any score, the analysis checks the scores folder against its manifest (publication_faults) and recomputes
every array-derived value of every role from scores.npz (array_faults: test measures, learned labels, the role-to-run mapping); a
discrepancy is refused with exit code 4.
"""
import argparse
import datetime
import json
import os
import socket
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
import numpy as np

import data as D
import tuning as T
import verify as V

SEEDS = (0, 1, 2)
OTHERS = (("exact", "A"), ("exact", "B"), ("none", "none"), ("early", "none"), ("gce", "fixed"))
MEASURES = ("accuracy", "ece", "nll", "confidence", "train_correct_labels", "train_wrong_labels")
NAMES = {"fixed": "Constant", "none": "No decay"}


# ---------------------------------------------------------------------------------------------- numbered attempts (version 9)
def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def event(root, **row):
    """version 9: one line in the log of this process beside the numbered attempts (<out>.attempts/events), with
    the time, the Slurm job (SLURM_JOB_ID, null outside Slurm) and the host"""
    path = Path(root) / "events" / ("%s_%d.jsonl" % (socket.gethostname(), os.getpid()))
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dict(dict(timestamp=now(), job=os.environ.get("SLURM_JOB_ID"), host=socket.gethostname()), **row), sort_keys=True) + "\n")


def new_attempt(out, program):
    """version 9: the next numbered attempt folder <out>.attempts/NN, made exclusively, so that two jobs never share
    one; every earlier attempt stays as it is and is named in the log. The folder starts with attempt.json (number, program, Slurm job, host,
    time, command, earlier attempts). Returns (root, folder, number)"""
    root = Path(str(out) + ".attempts")
    root.mkdir(parents=True, exist_ok=True)
    taken = [int(p.name) for p in root.iterdir() if p.is_dir() and p.name.isdigit()]
    try:                                                                     # the number of a published attempt is never used again
        taken.append(int(V.read_json(Path(out) / "attempt.json")["attempt"]))
    except (OSError, ValueError, KeyError, TypeError):
        pass
    n = 1 + max(taken or [0])
    while True:
        folder = root / ("%02d" % n)
        try:
            folder.mkdir()
            break
        except FileExistsError:
            n += 1
    earlier = sorted(p.name for p in root.iterdir() if p.is_dir() and p.name.isdigit() and p.name != folder.name)
    D.write_json(folder / "attempt.json", dict(attempt=n, program=program, job=os.environ.get("SLURM_JOB_ID"), host=socket.gethostname(), started=now(), command=sys.argv, earlier=earlier))
    event(root, attempt=n, program=program, state="started", folder=str(folder), earlier=earlier)
    print("%s: attempt %02d in %s; earlier attempts, kept as they are: %s" % (program, n, folder, ", ".join(earlier) or "none"), flush=True)
    return root, folder, n


def manifest_path(out, n):
    """version 9.1: the publication manifest of attempt n, kept beside the attempts and outside the published folder"""
    return Path(str(out) + ".attempts") / ("publication_%02d.json" % n)


def inventory(folder):
    """the sha256 of every file of a folder, by its path relative to the folder"""
    folder = Path(folder)
    return {p.relative_to(folder).as_posix(): D.sha(p) for p in sorted(folder.rglob("*")) if p.is_file()}


def publish(folder, out):
    """version 9: the checked attempt folder becomes <out> by one rename, so a reader finds either no result or a complete one. "exists" if
    <out> exists already (another attempt was faster; this attempt stays where it is), else "published". Version 9.1: right
    before the rename the publication manifest <out>.attempts/publication_NN.json is written (attempt, Slurm job, host, time and the sha256
    of every file of the folder); every later reader checks the published folder against it (publication_faults)
    """
    folder, out = Path(folder), Path(out)
    if out.exists():
        return "exists"
    n = V.read_json(folder / "attempt.json")["attempt"]
    D.write_json(manifest_path(out, n), dict(attempt=n, out=str(out), job=os.environ.get("SLURM_JOB_ID"), host=socket.gethostname(), published=now(), files=inventory(folder)))
    try:
        os.rename(folder, out)
    except OSError:
        if out.exists():
            return "exists"
        raise
    return "published"


def publication_faults(out):
    """version 9.1: a published folder against its separately kept publication manifest: the manifest of the attempt that
    attempt.json names must exist, name that attempt and list exactly the files of the folder with their sha256"""
    out = Path(out)
    try:
        n = V.read_json(out / "attempt.json")["attempt"]
        m = V.read_json(manifest_path(out, n))
        files = dict(m["files"])
    except (OSError, ValueError, KeyError, TypeError) as x:
        return ["no publication manifest of %s can be read (%s: %s)" % (out, type(x).__name__, x)]
    faults = [] if m.get("attempt") == n else ["the publication manifest names another attempt"]
    have = inventory(out)
    changed = sorted(k for k in set(have) | set(files) if have.get(k) != files.get(k))
    return faults + (["the published files differ from their publication manifest: %s" % ", ".join(changed)] if changed else [])


def same_json(a, b):
    return json.loads(json.dumps(a, sort_keys=True)) == json.loads(json.dumps(b, sort_keys=True))


def close(a, b, rel=1e-9):
    """version 9.1: two stored values agree: equal keys, lengths, integers, strings and None exactly; floating values within a
    relative 1e-9 (a recomputation on another processor may differ in the last bits of a sum; any changed count differs by far more)"""
    if isinstance(a, dict) or isinstance(b, dict):
        return isinstance(a, dict) and isinstance(b, dict) and sorted(a) == sorted(b) and all(close(a[k], b[k], rel) for k in a)
    if isinstance(a, (list, tuple)) or isinstance(b, (list, tuple)):
        return isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)) and len(a) == len(b) and all(close(u, v, rel) for u, v in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        return (isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool)
                and abs(a - b) <= rel * max(1.0, abs(a), abs(b)))
    return type(a) is type(b) and a == b


# ---------------------------------------------------------------------------------------------- measures of a scored network
def learned(pred, y, truth):
    """training images: agreement with correct and with wrong labels, and how often a wrong label is predicted exactly"""
    bad = y != truth
    return dict(train_correct_labels=float((pred[~bad] == y[~bad]).mean()), train_wrong_labels=float((pred[bad] == y[bad]).mean()) if bad.any() else None, train_truth=float((pred == truth).mean()), wrong_labels=int(bad.sum()))


def memorised(pred, ok, y, truth):
    """version 8: the counts of learned labels, or empty with the reason if the logits on the training images were not finite"""
    return learned(pred, y, truth) if ok else dict(train_correct_labels=None, train_wrong_labels=None, train_reason="the logits on the training images are not finite")


def measured(z, pred, y, observed, truth, k):
    """version 9.1: every measure of a finite scored network that is computed from arrays: the test measures from its test logits
    z and the test labels y (verify.metrics), and the learned labels from its predictions on the training images (255 everywhere when those
    logits were not finite, cifar_score.predictions) and the observed and true training labels. cifar_score.py writes the scores with it and
    checks them with it again before publication and before reuse; the analysis checks them with it before it reads them"""
    ok = bool(len(pred)) and bool((np.asarray(pred) != 255).all())
    return dict(V.metrics(z, y, k), **memorised(np.asarray(pred), ok, observed, truth))


def array_faults(folder, s, d):
    """version 9.1: the scores s of a folder against its saved arrays and the decisions d: every role maps to the run of the
    decisions, and every value of a scored network that is computed from arrays equals its recomputation from scores.npz (test logits, test
    labels, training predictions and the stored label vectors). The values read from the run records are checked by cifar_score.py against
    the records (value_faults)"""
    faults = []
    try:
        with np.load(Path(folder) / "scores.npz") as z:
            arrays = {n: z[n] for n in z.files}
        for role, x in sorted(d["roles"].items()):
            got = (s.get("scores") or {}).get(role)
            if not isinstance(got, dict) or got.get("run") != x["run"]:
                faults.append("role %s maps to run %s, the decisions to %s" % (role, (got or {}).get("run") if isinstance(got, dict) else None, x["run"]))
                continue
            if x["run"] is None or "empty" in got:
                continue
            condition, arm = role.split("|")[:2]
            key = x["run"] + ("_stop" if arm == "early" else "")
            want = measured(arrays["test_" + key], arrays["train_" + key], arrays["y"], arrays["labels_" + condition], arrays["labels_truth"], arrays["test_" + key].shape[1])
            if not close({k: got.get(k) for k in want}, want):
                faults.append("the stored values of role %s differ from those recomputed from the saved arrays" % role)
    except (OSError, ValueError, KeyError, AttributeError, TypeError, IndexError) as x:
        faults.append("the scores cannot be checked against their arrays: %s: %s" % (type(x).__name__, x))
    return faults


def tables_faults(folder, res, digests):
    """version 9: what a folder of tables must hold before it is published, or to count as the published tables of these scores"""
    folder, faults = Path(folder), []
    try:
        if not same_json(V.read_json(folder / "results.json"), res):
            faults.append("results.json differs from the analysis of these scores")
        if (folder / "results.md").read_bytes() != (report(res) + "\n").encode("utf-8"):
            faults.append("results.md differs from the analysis of these scores")
        info = V.read_json(folder / "analysis.json")
        faults += ["analysis.json names other %s" % k for k, v in digests.items() if info.get(k) != v]
    except (OSError, ValueError, AttributeError) as x:
        faults.append("the tables cannot be read: %s" % x)
    return faults


def value(x, measure):
    """version 6: a role without a network or with an empty result (training or test logits not finite) has no value; a finite
    network with a decay factor that was not positive counts as it is"""
    return None if x["run"] is None or "empty" in x or not x.get("finite", x["usable"]) else 100 * x["correct"] / x["n"] if measure == "accuracy" else x[measure]


def complete_range(table):
    """version 6: the range over the rules whose accuracy is complete (three seeds) on both paths, if there are at least two such rules"""
    rules = [r for r in T.RULES if table["published|" + r]["accuracy"]["mean"] is not None and table["target|" + r]["accuracy"]["mean"] is not None]
    if len(rules) < 2:
        return dict(rules=rules, published=None, target=None, shrinks=None, reason="fewer than two rules are complete on both paths")
    p, g = ([table[arm + "|" + r]["accuracy"]["mean"] for r in rules] for arm in ("published", "target"))
    return dict(rules=rules, published=max(p) - min(p), target=max(g) - min(g), shrinks=(max(p) - min(p)) - (max(g) - min(g)))


def cell(scores, condition, arm, rule, measure):
    v = [value(scores["%s|%s|%s|%d" % (condition, arm, rule, r)], measure) for r in SEEDS]
    ok = [x for x in v if x is not None]
    return dict(seeds=v, mean=float(np.mean(ok)) if len(ok) == len(v) else None, sd=float(np.std(ok, ddof=1)) if len(ok) == len(v) else None)


def spread(table, arm):
    """range of the seven rules from the seed means; None if one rule has no complete mean"""
    m = [table[arm + "|" + rule]["accuracy"]["mean"] for rule in T.RULES]
    return None if None in m else max(m) - min(m)


def analyse(scores, notes, conditions, trainings=None, history=None):
    """history (version 9): the reconciliation of the attempts with the execution history (cifar_score.history), the same for
    every condition of the run folder; it is reported and changes no value"""
    out = {}
    for c in conditions:
        arms = [("published", r) for r in T.RULES] + [("target", r) for r in T.RULES] + list(OTHERS)
        t = {arm + "|" + rule: {m: cell(scores, c, arm, rule, m) for m in MEASURES} for arm, rule in arms}
        for arm, rule in arms:
            d = [scores["%s|%s|%s|%d" % (c, arm, rule, r)] for r in SEEDS]
            t[arm + "|" + rule]["dose"] = [x.get("dose") for x in d]
        tuned = {rule: [notes["%s|tuning|%s|%d" % (c, rule, r)] for r in SEEDS] for rule in T.TUNED}
        goal = tuned["A"][0]["goal"]
        seed_range = {arm: [None if None in v else max(v) - min(v) for v in ([t[arm + "|" + rule]["accuracy"]["seeds"][r] for rule in T.RULES] for r in SEEDS)] for arm in ("published", "target")}
        p, g = spread(t, "published"), spread(t, "target")
        lacking = ["%s|%s|%d" % (arm, rule, r) for arm in ("published", "target") for rule in T.RULES for r in SEEDS if t[arm + "|" + rule]["accuracy"]["seeds"][r] is None]
        out[c] = dict(table=t, goal=goal, range_published=p, range_target=g, shrinks=None if None in (p, g) else p - g, range_by_seed=seed_range, reference=notes[c + "|search|ce"], gce=notes[c + "|search|gce"], early=notes[c + "|early"],
                      range_not_available_because=lacking, range_complete_rules=complete_range(t),
                      # version 7: finite runs scored with a factor that was not positive, and runs repeated once, by role
                      factor_not_positive=sorted(k[len(c) + 1:] for k, x in scores.items() if k.startswith(c + "|") and x.get("run") and x.get("finite") and not x.get("usable")),
                      repeated_once=sorted(k[len(c) + 1:] for k, x in scores.items() if k.startswith(c + "|") and x.get("run") and x.get("attempts", 1) > 1),
                      trainings=(trainings or {}).get(c), history=history,
                      tuning={rule: [dict(ratio=x["ratio"], hit=x["hit"], trials=x["trials"], state=x["state"], strength=x["strength"]) for x in v] for rule, v in tuned.items()},
                      hits=sum(x["hit"] for v in tuned.values() for x in v), tunings=sum(len(v) for v in tuned.values()),
                      hit_rate_available=goal is not None)                   # version 8: no target, no hit rate
    return out


def show(x, form="%.2f"):
    return "–" if x is None else form % x


def trainings_line(tr):
    """version 8: planned runs and attempts by purpose, every run repeated once listed once with its purpose, reason and
    roles, and the reconciliation with the scoring roles"""
    if not tr:
        return "Trainings of the plan: not available (the scores do not count them)."
    kinds = "; ".join("%s %d runs, %d attempts, %d repeated" % (k, p["runs"], p["attempts"], p["repeated"]) for k, p in sorted(tr["by_purpose"].items()))
    rep = "; ".join("%s (%s; %s; finite after the repeat: %s; roles: %s)" % (x["run"], x["purpose"], x["reason"], x["finite_after_the_repeat"], ", ".join(x["roles"]) or "none")
                    for x in tr["repeated_once"]) or "none"
    return ("Trainings of the plan, each counted once: %d planned runs, %d attempts, %d runs repeated once (a repeat is not a planned run). By purpose: %s. "
            "Repeated once: %s. Scoring roles: %d, of them %d with a run (on %d runs) and %d without; roles whose run was repeated: %s. Runs, attempts and roles add up: %s." % (
                tr["planned_runs"], tr["attempts"], tr["repeats"], kinds, rep, tr["roles"], tr["roles_with_run"], tr["runs_with_role"], tr["roles_without_run"],
                ", ".join(tr["roles_of_repeated_runs"]) or "none", "yes" if tr["adds_up"] else "NO"))


def history_line(h):
    """version 9: the attempts of the records against the log of all workers and the folders of the run folder"""
    return ("Execution history of the run folder: %d runs of the plan, %d attempts in their records, %d completions and %d repeats in the log of the "
            "workers, Slurm jobs: %s. Records, log and folders agree: %s." % (h["runs"], h["attempts"], h["completions_logged"], h["repeats_logged"],
                                                                            ", ".join(h["jobs"]) or "none", "yes" if h["adds_up"] else "NO (%s)" % "; ".join(h["faults"])))


def report(res):
    lines = ["# CIFAR-10N, ResNet-18 (Part B, descriptive)", ""]
    h = next((r["history"] for r in res.values() if r.get("history")), None)
    if h:
        lines += [history_line(h), ""]
    for c, r in res.items():
        q = r["range_complete_rules"]
        tr = r.get("trainings") or {}
        lines += ["## %s" % c, "", "Reference constant %s, its total decay %s. Constant for GCE %s. Epoch of early stopping: %s. %s" % (
            show(r["reference"]["chosen"], "%g") if r["reference"].get("chosen") is not None else "none (%s; the results that depend on it are empty)" % r["reference"].get("reason", "no usable candidate"),
            show(r["goal"], "%.4g"), show(r["gce"].get("chosen"), "%g"), show(r["early"]["epoch"], "%d") if r["early"]["epoch"] is not None else "none (%s)" % r["early"]["reason"],
            # version 8: without a target there is no hit rate, instead of "0 of 18"
            "Hits within 10%%: %d of %d." % (r["hits"], r["tunings"]) if r["goal"] is not None else "Hit rate: not available, because there is no target."), "",
            # version 8: physical trainings, each counted once by condition and purpose, apart from the scoring roles below
            trainings_line(tr), "",
            ("Range of the seven rules (accuracy points): published %s, target %s, difference %s." % (show(r["range_published"]), show(r["range_target"]), show(r["shrinks"])) if not r["range_not_available_because"]
             else "Range of the seven rules: not available, because these roles have no value: %s. Over the %d rules complete on both paths (%s): published %s, target %s, difference %s%s." % (
                 ", ".join(r["range_not_available_because"]), len(q["rules"]), ", ".join(q["rules"]) or "none", show(q["published"]), show(q["target"]), show(q["shrinks"]), "" if "reason" not in q else " (%s)" % q["reason"])), "",
            "Finite networks scored with a decay factor that was not positive: %d (%s). Scoring roles whose run was repeated once: %d (%s)." % (
                len(r["factor_not_positive"]), ", ".join(r["factor_not_positive"]) or "none", len(r["repeated_once"]), ", ".join(r["repeated_once"]) or "none"), "",
            "| Path | Rule | Accuracy (%) | SD | ECE | Wrong labels learned | Total decay / target |", "|---|---|---:|---:|---:|---:|---|"]
        for name, t in r["table"].items():
            arm, rule = name.split("|")
            lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (arm, NAMES.get(rule, rule), show(t["accuracy"]["mean"]), show(t["accuracy"]["sd"]), show(t["ece"]["mean"], "%.4f"), show(t["train_wrong_labels"]["mean"], "%.3f"),
                                                                  ", ".join(show(None if d is None or r["goal"] is None else d / r["goal"], "%.3f") for d in t["dose"])))   # version 7: no target, no ratio
        lines.append("")
    return "\n".join(lines)


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--scores", required=True)
    a.add_argument("--out", required=True)
    a = a.parse_args()
    folder, out = Path(a.scores), Path(a.out)
    s, d = V.read_json(folder / "scores.json"), V.read_json(folder / "decisions.json")
    if s["decisions"] != D.sha(folder / "decisions.json") or s["arrays"] != D.sha(folder / "scores.npz"):
        print("refused: the files of the scores do not belong together")
        return 4
    faults = publication_faults(folder) + array_faults(folder, s, d)        # version 9.1: before any value is read
    if faults:
        print("refused: the scores in %s cannot be trusted:\n  %s" % (folder, "\n  ".join(faults)))
        return 4
    res = analyse(s["scores"], d["notes"], d["conditions"], s.get("trainings"), s.get("history"))
    digests = dict(scores=D.sha(folder / "scores.json"), decisions=s["decisions"], arrays=s["arrays"])
    root = Path(str(out) + ".attempts")
    if out.exists():                                                         # version 9: published already, or tables of other scores
        faults = publication_faults(out) + tables_faults(out, res, digests)   # version 9.1: also against the publication manifest
        event(root, state="published already" if not faults else "refused", out=str(out), faults=faults)
        if faults:
            print("refused: %s holds other tables:\n  %s" % (out, "\n  ".join(faults)))
            return 4
        print("the tables of these scores are published already in %s; nothing is computed again" % out)
        return 0
    root, work, n = new_attempt(out, "cifar_analyze.py")
    D.write_json(work / "results.json", res)
    (work / "results.md").write_text(report(res) + "\n", encoding="utf-8", newline="\n")
    D.write_json(work / "analysis.json", dict(digests, attempt=n, job=os.environ.get("SLURM_JOB_ID"), host=socket.gethostname(), finished=now()))
    faults = tables_faults(work, res, digests)                               # checked before publication
    if faults:
        event(root, attempt=n, state="not published", faults=faults)
        print("not published; attempt %02d stays in %s:\n  %s" % (n, work, "\n  ".join(faults)))
        return 4
    if publish(work, out) == "exists":
        event(root, attempt=n, state="not published: another attempt was faster", out=str(out))
        print("another attempt published %s first; attempt %02d stays in %s" % (out, n, work))
        return 0 if not tables_faults(out, res, digests) else 4
    event(root, attempt=n, state="published", out=str(out))
    print(report(res))
    print("published: %s (attempt %02d)" % (out, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
