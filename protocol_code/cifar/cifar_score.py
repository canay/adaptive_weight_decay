"""F06-MC-010 Part B: scores on the test images, after the last decision (protocol Section 15).

  python cifar/cifar_score.py --run <run folder> --data <folder of cifar_data.py> --config <cifar.json> --out <new folder> [--conditions clean,random1] [--cpu]
                              [--freeze LOCK.json --lock-sha256 <published digest> --image-digest configs/container.sha256]   (needed if the run was started with a lock record)
                              [--minutes m]   (version 9: stop with exit code 75 after m minutes; jobs/cifar5.slurm passes it)

Version 9: an interrupted scoring is repeated by the same command. Every call works in the next numbered attempt
folder <out>.attempts/NN (cifar_analyze.new_attempt; earlier attempts stay and are named), checks what it wrote and only then publishes it as
<out> by one rename. If <out> exists already and holds the scores of exactly the decisions of this run folder, the call says so and ends with
exit code 0 (so the job can go on with the tables); other scores in <out> are refused (exit code 4). With --minutes the scoring stops in time
(exit code 75, the attempt stays, the same command starts a new one). Version 9: every record must carry the binding of its last
attempt (cifar_run.binding). Version 9: scores.json holds the reconciliation of the attempts with the log of all workers
(history()). Version 9: attempt.json, scores.json and the events name the Slurm job.
Version 9.1: scores.npz also holds the label vectors of the measures (labels_<condition>, labels_truth). Before publication every
stored value is recomputed from the written files (value_faults: each role from its decision, the record of its run and the saved arrays,
with the role-to-run mapping; the trainings from the records; the execution history from the run folder); publication writes a manifest
beside the attempts (cifar_analyze.publish). Before reuse the published folder is checked against that manifest, recomputed in the same way
and its labels compared with the data folder; any discrepancy is refused with exit code 4.
Version 9.3: before decisions.json is written, every finished run of the plan is reconciled with its kept attempt and its
publication digest (cifar_run.published_faults: training fields, binding, Slurm jobs, exact network inventory, sha256 of the record and the
kept files); a discrepancy is refused with exit code 4 (a changed network, which version 9 refused with exit code 1 when decisions.json was
written, is now refused with exit code 4 before any file).

The program refuses to start while a run of the plan is missing, if its programs, settings, data, versions, processor, graphics
processor, pinned containers or lock record differ from start.json of the run folder, if the container (F06_IMAGE) is not the pinned
graphics container of a main run, and if a run record names another start. It first writes decisions.json (every role, every tuning, every
selection, checksums of all records and stored networks) and decisions.sha256, and only then opens test.npz. It computes the logits in
single precision without augmentation, for the test images and for the training images. The early network of a run is scored with its own
usability and total decay. Output: scores.npz (test logits, predictions on the training images), scores.json (all measures of every role).
"""
import argparse
import json
import os
import socket
import sys
import time
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
import numpy as np
import torch

import data as D
import tuning as T
import verify as V
import cifar_analyze as CA
import cifar_plan as P
import cifar_run as C
import cifar_train as R


def decisions(plan, run, start=None):
    """all roles and notes of the finished plan, with the checksum of every record and stored network; start: digest of start.json, which
    every record must name"""
    used = {r["run"] for r in plan.roles.values() if r["run"]}
    files = {}
    for name in sorted(plan.asked):
        folder = Path(run) / "runs" / name
        record = V.read_json(folder / "record.json")
        wrong = [n for n, h in record["states"].items() if D.sha(folder / n) != h]
        if wrong:
            raise SystemExit("changed or missing in %s: %s" % (name, ", ".join(wrong)))
        if record.get("start") != start:
            raise SystemExit("run %s belongs to another start of the run folder" % name)
        # version 9: the record is bound to its run, settings, start and attempts (as cifar_run.train_with_repeat bound it)
        if record.get("bind") != C.binding(plan.asked[name], start, record.get("attempts", 1), (record.get("first_attempt") or {}).get("record_sha256")):
            raise SystemExit("run %s is not bound to its settings, this start and its attempts" % name)
        if record.get("attempts", 1) > 1:                                    # version 8: the kept first attempt is bound to the record by checksum
            one = record.get("first_attempt") or {}
            kept = folder / "first_attempt"
            if not (kept / "record.json").is_file() or D.sha(kept / "record.json") != one.get("record_sha256") or any(
                    not (kept / n).is_file() or D.sha(kept / n) != h for n, h in (one.get("states") or {}).items()):
                raise SystemExit("the first attempt of %s is missing or does not belong to its record" % name)
        files[name] = dict(record=D.sha(folder / "record.json"), states=record["states"])
    return dict(conditions=list(plan.conditions), roles=plan.roles, notes=plan.notes, runs=files, scored=sorted(used), start=start)


def used(record, arm):
    """usability, total decay and finiteness of the network that a role scores: the early network of a run has its own"""
    x = record["early"] if arm == "early" else record
    return x["usable"], x["dose"], x.get("finite", x["usable"])


# version 9.1: learned() and memorised() moved unchanged to cifar_analyze.py, so that the scoring and the analysis recompute the
# stored measures with one implementation (cifar_analyze.measured)
learned, memorised = CA.learned, CA.memorised


def predictions(seen):
    """version 8: classes on the training images, read only from finite logits; if a logit is not finite, every prediction is
    stored as 255 (no class) and the second value is False"""
    ok = bool(torch.isfinite(seen).all())
    return (seen.argmax(1).cpu().numpy().astype(np.uint8) if ok else np.full(len(seen), 255, dtype=np.uint8)), ok


def role_score(role, x, record, z, pred, y, labels, k):
    """version 9.1: the stored values of one scoring role, from its decision x, the record of its run and the arrays of its network
    (test logits z, predictions on the training images pred, test labels y, the training labels of the conditions and the truth, k classes).
    The scoring writes every role with this function and checks every stored role with it again, from the saved arrays and the records, before
    publication and before reuse (value_faults); the values are those of version 9"""
    if x["run"] is None:
        return dict(run=None, reason=x["reason"])
    condition, arm = role.split("|")[:2]
    usable, dose, finite = used(record, arm)
    # version 6: a network whose training was not finite, or whose test logits are not finite, gets
    # an empty result with its reason; a finite network with a decay factor that was not positive is scored as it is
    why = None if finite else ("the training was not finite (%s)" % (record.get("reason") or "no reason recorded")) if arm != "early" else record["early"].get("reason") or "the early network was not finite"
    why = why or (None if np.isfinite(z).all() else "the test logits are not finite")
    common = dict(run=x["run"], usable=usable, dose=dose, strength=record["spec"].get("strength"), attempts=record.get("attempts", 1))   # version 7: a repeated run names it
    if why:
        return dict(common, reason=(x["reason"] + "; " if x["reason"] else "") + why, empty=why, finite=False)
    return dict(CA.measured(z, pred, y, labels[condition], labels["truth"], k), **common, reason=x["reason"], finite=True)   # version 8: one tested function


# version 8: what a physical training of the plan was trained for, read from the fields of its job (part, rule, loss,
# strength) and, for the two kinds that a role decides, from the roles that use it
def purpose(x, roles):
    """x: a job of plan.asked; roles: names of the roles that use it ("condition|arm|rule|seed"). One of search, search GCE, GCE, exact, none,
    published, reference, trial that is not a result, tuning result; a training that serves two of them (a published run that a tuning keeps,
    a reference constant equal to the published one) names both, joined with '+'"""
    s, arms = x["spec"], {tuple(r.split("|")[1:3]) for r in roles}
    if x["part"] == "inner":
        return "search GCE" if s.get("loss") == "gce" else "search"
    if s.get("loss") == "gce":                                                # before "none": the GCE constant 0 is stored as the rule none
        return "GCE"
    if s["rule"] in ("path", "none"):
        return "exact" if s["rule"] == "path" else "none"
    out = {"published"} if s.get("strength") == T.PUBLISHED.get(s["rule"]) else set()
    if ("target", "fixed") in arms or s["rule"] == "fixed" and not out:
        out.add("reference")
    if any(arm == "target" and rule != "fixed" for arm, rule in arms):
        out.add("tuning result")
    elif s["rule"] in T.TUNED and not out:
        out.add("trial, not a result")
    return "+".join(sorted(out)) or "other"


def trainings_of(plan, record_of):
    """every physical training of the plan once, by condition and purpose (record_of: run id -> its record): planned runs, attempts, the runs
    repeated once with purpose, reason and roles, and the scoring roles apart; adds_up reconciles runs, attempts, repeats and roles"""
    users = {}
    for name, r in sorted(plan.roles.items()):
        if r["run"]:
            users.setdefault(r["run"], []).append(name)
    out = {}
    for c in plan.conditions:
        out[c] = dict(planned_runs=0, attempts=0, by_purpose={}, repeated_once=[], roles=sum(k.startswith(c + "|") for k in plan.roles),
                      roles_without_run=sum(k.startswith(c + "|") and not r["run"] for k, r in plan.roles.items()), roles_with_run=0, runs_with_role=0, roles_of_repeated_runs=[])
    for x in sorted(plan.asked.values(), key=lambda j: j["id"]):
        rec, mine = record_of(x["id"]), users.get(x["id"], [])
        n, kind, t = rec.get("attempts", 1), purpose(x, mine), out[x["condition"]]
        p = t["by_purpose"].setdefault(kind, dict(runs=0, attempts=0, repeated=0))
        t["planned_runs"], t["attempts"], p["runs"], p["attempts"], p["repeated"] = t["planned_runs"] + 1, t["attempts"] + n, p["runs"] + 1, p["attempts"] + n, p["repeated"] + (n > 1)
        t["roles_with_run"], t["runs_with_role"] = t["roles_with_run"] + len(mine), t["runs_with_role"] + bool(mine)
        if n > 1:
            short = [r[len(x["condition"]) + 1:] for r in mine]
            t["repeated_once"].append(dict(run=x["id"], purpose=kind, reason=(rec.get("first_attempt") or {}).get("reason"), finite_after_the_repeat=rec.get("finite"), roles=short))
            t["roles_of_repeated_runs"] += short
    for t in out.values():
        t["repeats"] = len(t["repeated_once"])
        t["adds_up"] = (t["attempts"] == t["planned_runs"] + t["repeats"] and sum(p["runs"] for p in t["by_purpose"].values()) == t["planned_runs"]
                        and t["roles_with_run"] + t["roles_without_run"] == t["roles"])
    return out


def reconcile(records, rows, published, left, unreadable=0):
    """version 9: the attempts of the records against the execution history. records: run id -> record of every run of the plan;
    rows: the lines of the log of all workers (cifar_run.note); published: the folders in runs/; left: the folders in work/. Per run: the
    completions and repeats in the log, the attempts of the record, the Slurm jobs that worked on it. Faults: not exactly one logged completion,
    attempts other than 1 + logged repeats, a published run that the plan did not ask for, a run in the log that is neither asked nor published,
    a folder left in work/, unreadable log lines. Reported in scores.json and in the tables; it changes no score"""
    by = {}
    for r in rows:
        if isinstance(r, dict) and r.get("run"):
            by.setdefault(r["run"], []).append(r)
    faults, runs = [], {}
    for name, rec in sorted(records.items()):
        ev, n = by.get(name, []), rec.get("attempts", 1)
        done, rep = sum(e.get("state") == "completed" for e in ev), sum(e.get("state") == "repeated once" for e in ev)
        runs[name] = dict(attempts=n, completions_logged=done, repeats_logged=rep, jobs=sorted({str(e.get("job")) for e in ev}))
        if done != 1:
            faults.append("%s: %d completions in the log" % (name, done))
        if rep != n - 1:
            faults.append("%s: %d attempts in the record, %d repeats in the log" % (name, n, rep))
    faults += ["%s: published, but the plan did not ask for it" % n for n in sorted(published) if n not in records]
    faults += ["%s: in the log, but neither asked by the plan nor published" % n for n in sorted(set(by) - set(records) - set(published))]
    faults += ["%s: left in work/" % n for n in sorted(left)]
    faults += ["%d lines of the log cannot be read" % unreadable] if unreadable else []
    return dict(runs=len(runs), attempts=sum(v["attempts"] for v in runs.values()), completions_logged=sum(v["completions_logged"] for v in runs.values()),
                repeats_logged=sum(v["repeats_logged"] for v in runs.values()), jobs=sorted({j for v in runs.values() for j in v["jobs"]}), faults=faults,
                adds_up=not faults, by_run=runs)


def history(run, plan):
    """version 9: reconcile() for a run folder: the log units/*.jsonl of all workers (a line that cannot be read is counted, not
    fatal), the record of every run of the plan, the folders in runs/ and work/"""
    run, rows, bad = Path(run), [], 0
    for p in sorted((run / "units").glob("*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                bad += 1
    records = {name: V.read_json(run / "runs" / name / "record.json") for name in sorted(plan.asked)}
    folders = lambda d: sorted(p.name for p in (run / d).iterdir()) if (run / d).is_dir() else []
    return reconcile(records, rows, folders("runs"), folders("work"), bad)


def scores_faults(folder, d):
    """version 9: what a folder of scores must hold before it is published, or to count as the published scores of the
    decisions d: decisions.json equal to d, its checksum file, scores.json naming both files, every role of d, and scores.npz with exactly the
    arrays of the scored networks"""
    folder, faults = Path(folder), []
    try:
        if not CA.same_json(V.read_json(folder / "decisions.json"), d):
            faults.append("decisions.json differs from the decisions of this run folder")
        if (folder / "decisions.sha256").read_text(encoding="utf-8") != D.sha(folder / "decisions.json") + "\n":
            faults.append("decisions.sha256 does not name decisions.json")
        s = V.read_json(folder / "scores.json")
        if s.get("decisions") != D.sha(folder / "decisions.json") or s.get("arrays") != D.sha(folder / "scores.npz"):
            faults.append("scores.json does not name decisions.json and scores.npz")
        if sorted(s.get("scores") or {}) != sorted(d["roles"]):
            faults.append("scores.json does not hold every role of the decisions")
        keys = {x["run"] + ("_stop" if role.split("|")[1] == "early" else "") for role, x in d["roles"].items() if x["run"]}
        labels = {"labels_truth"} | {"labels_" + c for c in d["conditions"]}           # version 9.1: the label vectors of the measures
        with np.load(folder / "scores.npz") as z:
            if set(z.files) != {"y"} | labels | {"test_" + k for k in keys} | {"train_" + k for k in keys}:
                faults.append("scores.npz does not hold exactly the arrays of the scored networks")
    except (OSError, ValueError, KeyError, AttributeError) as x:
        faults.append("the scores cannot be read: %s" % x)
    return faults


def value_faults(folder, d, plan, run):
    """version 9.1: every stored value of scores.json recomputed and compared (cifar_analyze.close): each role from the decisions,
    the record of its run and the saved arrays (role_score; the role-to-run mapping included), the trainings from the records, the execution
    history from the run folder. Called before publication (on the written files, not on values in memory) and before reuse"""
    faults = []
    try:
        folder, run = Path(folder), Path(run)
        s = V.read_json(folder / "scores.json")
        faults += CA.array_faults(folder, s, d)
        with np.load(folder / "scores.npz") as z:
            arrays = {n: z[n] for n in z.files}
        labels = dict({c: arrays["labels_" + c] for c in d["conditions"]}, truth=arrays["labels_truth"])
        records = {}
        record_of = lambda name: records.setdefault(name, V.read_json(run / "runs" / name / "record.json"))
        for role, x in sorted(d["roles"].items()):
            key = None if x["run"] is None else x["run"] + ("_stop" if role.split("|")[1] == "early" else "")
            z, pred = (None, None) if key is None else (arrays["test_" + key], arrays["train_" + key])
            want = role_score(role, x, None if key is None else record_of(x["run"]), z, pred, arrays["y"], labels, None if z is None else z.shape[1])
            if not CA.close((s.get("scores") or {}).get(role), want):
                faults.append("the stored values of role %s differ from those recomputed from the arrays and the record of its run" % role)
        if not CA.close(s.get("trainings"), trainings_of(plan, record_of)):
            faults.append("the stored trainings differ from those counted from the records")
        if not CA.close(s.get("history"), history(run, plan)):
            faults.append("the stored execution history differs from the run folder")
    except (OSError, ValueError, KeyError, AttributeError, TypeError, IndexError) as x:
        faults.append("the scores cannot be recomputed: %s: %s" % (type(x).__name__, x))
    return faults


def data_faults(folder, data, conditions):
    """version 9.1: the label vectors in scores.npz are those of the data folder (labels.npz, and the labels of test.npz)"""
    try:
        with np.load(Path(folder) / "scores.npz") as z, np.load(Path(data) / "labels.npz") as l, np.load(Path(data) / "test.npz") as t:
            same = all(np.array_equal(z["labels_" + c], l[c]) for c in conditions) and np.array_equal(z["labels_truth"], l["truth"]) and np.array_equal(z["y"], t["y"])
    except (OSError, ValueError, KeyError) as x:
        return ["the labels of the scores cannot be compared with the data: %s: %s" % (type(x).__name__, x)]
    return [] if same else ["the labels in scores.npz differ from those of the data folder"]


def published_already(out, d, root, plan, run, data):
    """version 9: <out> exists; exit code 0 if it holds the scores of exactly these decisions, otherwise 4. Version 9.1: the
    published folder is checked against its publication manifest, every stored value is recomputed (value_faults) and the labels are
    compared with the data folder before the scores count as published"""
    faults = CA.publication_faults(out) + scores_faults(out, d)
    faults += value_faults(out, d, plan, run) + data_faults(out, data, d["conditions"]) if not faults else []
    CA.event(root, state="published already" if not faults else "refused", out=str(out), faults=faults)
    if faults:
        print("refused: %s holds other scores:\n  %s" % (out, "\n  ".join(faults)))
        return 4
    print("the scores of this run folder are published already in %s; nothing is computed again" % out)
    return 0


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    for n in ("run", "data", "config", "out"):
        a.add_argument("--" + n, required=True)
    a.add_argument("--conditions", default=",".join(P.CONDITIONS))
    a.add_argument("--cpu", action="store_true")
    a.add_argument("--freeze")
    a.add_argument("--lock-sha256")
    a.add_argument("--image-digest", help="file with the pinned sha256 of the containers (configs/container.sha256); needed for a main run")
    a.add_argument("--minutes", type=float, help="version 9: stop in time (exit code 75) after these minutes; the attempt stays")
    a = a.parse_args()
    a.conditions = tuple(a.conditions.split(","))
    run, data, config, manifest = Path(a.run), Path(a.data), V.read_json(a.config), V.read_json(Path(a.data) / "MANIFEST.json")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type == "cpu" and not a.cpu:
        print("no graphics processor (use --cpu for tests)")
        return 4
    try:                                                                     # the scores belong to exactly the start of this run folder
        start = V.read_json(run / "start.json")
    except (OSError, ValueError):
        print("refused: the run folder has no readable start.json")
        return 4
    a.trial, a.device_name = start.get("role") == "trial", torch.cuda.get_device_name(device) if device.type == "cuda" else "cpu"
    faults = [] if a.trial or (a.freeze and a.lock_sha256) else ["the run was started with a lock record: give --freeze and --lock-sha256"]
    faults += C.image_check(a)
    faults += (V.frozen(a.freeze, [a.config] + [C.HERE / n for n in C.PROGRAMS] + ([a.image_digest] if a.image_digest else []), a.lock_sha256) if a.freeze else [])
    faults += C.differences(C.start_record(a, config, manifest), start)
    if faults:
        print("refused:\n  " + "\n  ".join(faults))
        return 4
    # version 9.3: the plan is built only after the start record was checked, and from reconciled records: every finished run
    # is reconciled with its kept attempt and its publication digest (cifar_run.published_faults) before the plan reads any value of it; a
    # discrepancy, or a run of the plan that is still open, is refused with exit code 4 before any file is written
    plan = C.plan_of(run, config, manifest, a.conditions, start=D.sha(run / "start.json"))
    try:
        missing = plan.open_runs()
    except C.Refused as x:
        print("refused: a published run differs from its kept attempt or its publication digest:\n  " + "\n  ".join(x.args[0]))
        return 4
    if missing:
        print("refused: %d runs of the plan are open, for example %s" % (len(missing), missing[0]["id"]))
        return 4
    torch.use_deterministic_algorithms(bool(config["deterministic"]))
    began, final = time.time(), Path(a.out)
    d = decisions(plan, run, D.sha(run / "start.json"))                      # checks every record and network before any folder is made
    if final.exists():                                                       # version 9: published already, or other scores
        return published_already(final, d, Path(str(final) + ".attempts"), plan, run, data)
    root, out, n = CA.new_attempt(final, "cifar_score.py")                   # version 9: the numbered attempt; published only after the checks
    stop_at = None if a.minutes is None else began + 60 * a.minutes
    D.write_json(out / "decisions.json", d)
    (out / "decisions.sha256").write_text(D.sha(out / "decisions.json") + "\n", encoding="utf-8")

    if any(D.sha(data / n) != h for n, h in manifest["files"].items()):
        print("refused: a data file is missing or changed")
        CA.event(root, attempt=n, state="refused: a data file is missing or changed")
        return 4
    with np.load(data / "test.npz") as z:                                    # opened here for the first time
        xt, yt = torch.from_numpy(z["x"]), z["y"]
    train, test = R.Images(data, manifest, device), R.Images.__new__(R.Images).load(xt, manifest, device)
    k, rows_t, rows, arrays, scores = manifest["classes"], torch.arange(len(yt), device=device), torch.arange(train.n, device=device), {}, {}
    labels = dict({c: train.labels[c] for c in d["conditions"]}, truth=train.labels["truth"])   # version 9.1: also stored in scores.npz
    for role, x in sorted(d["roles"].items()):
        if x["run"] is None:
            scores[role] = role_score(role, x, None, None, None, yt, labels, k)
            continue
        condition, arm, rule, seed = role.split("|")
        file = "state_stop.pt" if arm == "early" else "state.pt"
        key = x["run"] + ("_stop" if arm == "early" else "")
        if key not in arrays:
            if stop_at is not None and time.time() > stop_at:                    # version 9: the minutes guard
                CA.event(root, attempt=n, state="stopped in time", networks=len(arrays))
                print("stopped in time after %d networks (--minutes %g); attempt %02d stays in %s; the same command starts a new attempt" % (len(arrays), a.minutes, n, out), flush=True)
                return 75
            net = R.restore(config, torch.load(run / "runs" / x["run"] / file, map_location="cpu", weights_only=True), device)
            seen = R.evaluate(net.eval(), train, rows)                           # version 7: finiteness is checked before the predictions are read
            # version 8: predictions from logits that are not finite are never stored as classes; they are masked with 255
            pred_seen, ok_seen = predictions(seen)
            arrays[key] = R.evaluate(net, test, rows_t).cpu().numpy(), pred_seen, ok_seen
        z, pred, seen_finite = arrays[key]                                   # seen_finite: pred is 255 everywhere exactly when it is False
        # version 9.1: one function writes the role and checks it again from the saved arrays (value_faults)
        scores[role] = role_score(role, x, V.read_json(run / "runs" / x["run"] / "record.json"), z, pred, yt, labels, k)
    # version 8: repeats are counted once per physical training (every run of the plan has one record), by condition
    # and purpose, apart from the scoring roles that use the run
    trainings = trainings_of(plan, lambda name: V.read_json(run / "runs" / name / "record.json"))
    np.savez_compressed(out / "scores.npz", y=yt, **{"test_" + k: z for k, (z, _, _) in arrays.items()}, **{"train_" + k: p for k, (_, p, _) in arrays.items()},
                        **{"labels_" + c: v for c, v in labels.items()})          # version 9.1: labels_<condition>, labels_truth
    # version 9: the reconciliation with the execution history and the attempt with its Slurm job
    D.write_json(out / "scores.json", dict(decisions=D.sha(out / "decisions.json"), arrays=D.sha(out / "scores.npz"), scores=scores, trainings=trainings,
                                           history=history(run, plan), attempt=n, job=os.environ.get("SLURM_JOB_ID"), host=socket.gethostname()))
    faults = scores_faults(out, d)                                           # version 9: checked before publication
    faults += value_faults(out, d, plan, run) if not faults else []          # version 9.1: every value recomputed from the written files
    if faults:
        CA.event(root, attempt=n, state="not published", faults=faults)
        print("not published; attempt %02d stays in %s:\n  %s" % (n, out, "\n  ".join(faults)))
        return 4
    print("%d roles, %d networks scored" % (len(scores), len(arrays)))
    if CA.publish(out, final) == "exists":
        CA.event(root, attempt=n, state="not published: another attempt was faster", out=str(final))
        print("another attempt published %s first; attempt %02d stays in %s" % (final, n, out))
        return published_already(final, d, root, plan, run, data)
    CA.event(root, attempt=n, state="published", out=str(final), roles=len(scores), networks=len(arrays))
    print("published: %s (attempt %02d)" % (final, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
