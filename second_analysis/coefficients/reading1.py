"""F06-MC-010 Part A, first reading of the raw records of the main run: applied coefficients of A and B, three counts, decay with GCE.

Reads   <run>/start.json and <run>/cells/*/{done.json, selection.json, runs.jsonl, development.jsonl, arrays.npz}; opens no result of an analysis.
Writes  <out>/reading1.json.
How     a run is found through the assignment that selection.json gives it (published|A|0, ramp|A|0, schedule|A|0, gce|A|0); the coefficient of a
        window is the column "coefficient" of the stored trace (core.py, TRACE); every file is checked against the sha256 in done.json.
A data set has nine runs per rule and label condition (three splits, three seeds); its value in a window is their mean. The mean, the quartiles
(linear interpolation), and the range are then taken over the data sets.
Usage: python -B reading1.py --run <run> --out <folder> [--only d3,d1462]
"""
import argparse
import hashlib
import io
import json
import re
import sys
from pathlib import Path

import numpy as np

WINDOWS, SEEDS, RULES = 30, (0, 1, 2), ("A", "B")
TRACE = ("lambda_internal", "coefficient", "dose", "train_loss", "weight_norm", "mask_share", "release")
CONDITION = {"clean": "clean", "sym20": "noisy"}
UNIT = re.compile(r"(d\d+)_s([012])_(clean|sym20|cls20|sym10|sym40|clean_lr001|sym20_lr001|clean_wide|sym20_wide)$")


def stop(text):
    raise SystemExit("STOP (reading 1): " + text)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def cell(folder, start):
    """the records of one cell, each file equal to the sha256 of done.json"""
    done = json.loads((folder / "done.json").read_text(encoding="utf-8"))
    if done["unit"] != folder.name or done["start"] != start:
        stop("%s does not belong to this run" % folder.name)
    raw = {}
    for name in ("selection.json", "runs.jsonl", "development.jsonl", "arrays.npz"):
        raw[name] = (folder / name).read_bytes()
        if digest(raw[name]) != done["files"][name]:
            stop("%s/%s is not the file of done.json" % (folder.name, name))
    selection = json.loads(raw["selection.json"])
    runs = [json.loads(x) for x in raw["runs.jsonl"].decode("utf-8").splitlines()]
    development = [json.loads(x) for x in raw["development.jsonl"].decode("utf-8").splitlines()]
    return selection, runs, development, raw["arrays.npz"]


def summary(per_set):
    x = np.array([per_set[k] for k in sorted(per_set)])
    low, high = np.quantile(x, [.25, .75], axis=0)
    return dict(data_sets=len(x), mean=x.mean(0).tolist(), q25=low.tolist(), q75=high.tolist(), smallest=x.min(0).tolist(), largest=x.max(0).tolist(), per_data_set={k: list(map(float, per_set[k])) for k in sorted(per_set)})


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--run", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--only", default="")
    a = a.parse_args()
    run, out = Path(a.run), Path(a.out)
    start = digest((run / "start.json").read_bytes())
    only = set(filter(None, a.only.split(",")))
    folders = sorted(f for f in (run / "cells").iterdir() if not only or f.name.split("_")[0] in only)
    sets = sorted({UNIT.match(f.name).group(1) for f in folders})
    if len(folders) != 27 * len(sets):
        stop("%d cells for %d data sets" % (len(folders), len(sets)))
    paths, ramps, fixed, ratio, left_out, counts, repeated = {}, {}, {}, {}, {}, {}, []
    for folder in folders:
        key, split, kind = UNIT.match(folder.name).groups()
        selection, runs, development, arrays = cell(folder, start)
        roles, networks = selection["roles"], [r for r in runs if r["id"] != "shares"]
        by_id = {r["id"]: r for r in runs}
        c = counts.setdefault(kind, dict(cells=0, evaluation_networks=0, training_attempts=0, search_candidates=0, repeated=0, repeated_and_finite_then=0, scores=0, scores_from_a_repeated_training=0,
                                         averaged_scores_from_a_repeated_training=0))
        again = {r["id"] for r in networks if r["attempts"] != 1}
        c["cells"] += 1
        c["evaluation_networks"] += len(networks)
        c["training_attempts"] += sum(r["attempts"] for r in networks)
        c["search_candidates"] += len(development)
        c["repeated"] += len(again)
        c["repeated_and_finite_then"] += sum(by_id[i]["finite"] for i in again)
        c["scores"] += len(roles)
        c["scores_from_a_repeated_training"] += sum(i in again for i in roles.values())
        c["averaged_scores_from_a_repeated_training"] += len(again & set(selection["averaged_runs"]))
        for i in sorted(again):
            r = by_id[i]
            repeated.append(dict(unit=folder.name, run=i, rule=r["spec"]["rule"], strength=r["spec"].get("strength"), learning_rate=r["spec"]["lr"], seed=r["seed"], finite=r["finite"], reason=r["replace_reason"],
                                 trial_of=sorted(k for k, t in selection["tuning"].items() if i in t["trial_runs"]), result_of=sorted(k for k, v in roles.items() if v == i)))
        if kind not in CONDITION:
            continue
        with np.load(io.BytesIO(arrays), allow_pickle=False) as z:
            ids, traces = z["ids"].tolist(), z["traces"]
        if traces.shape[1:] != (WINDOWS, len(TRACE)) or ids != [r["id"] for r in runs]:
            stop("the traces of %s do not fit its runs" % folder.name)
        column, condition = TRACE.index("coefficient"), CONDITION[kind]
        for rule in RULES:
            for r in SEEDS:
                found = {}
                for arm in ("published", "ramp", "schedule"):
                    role = "%s|%s|%d" % (arm, rule, r)
                    rec = by_id[roles[role]]
                    if role in selection["substitutes"] or not rec["usable"] or rec["seed"] != r or rec["part"] != "outer" or rec["spec"]["lr"] != .003 or rec["hidden"] != [64, 32]:
                        stop("%s %s is not an ordinary run" % (folder.name, role))
                    found[arm] = traces[ids.index(rec["id"]), :, column]
                    if arm != "published" and not np.array_equal(found[arm], np.array(rec["spec"]["path"])):
                        stop("%s %s did not apply its path" % (folder.name, role))
                if by_id[roles["published|%s|%d" % (rule, r)]]["spec"] != {"lr": .003, "rule": rule, "strength": 1.0}:
                    stop("%s: the preset run of %s has other settings" % (folder.name, rule))
                paths.setdefault((rule, condition), {}).setdefault(key, []).append(found["published"])
                ramps.setdefault((rule, condition), {}).setdefault(key, []).append(found["ramp"])
                if fixed.setdefault(rule, found["schedule"].tolist()) != found["schedule"].tolist():
                    stop("the fixed ramp of %s differs between the cells" % rule)
                ce, gce = by_id[roles["published|%s|%d" % (rule, r)]], by_id[roles["gce|%s|%d" % (rule, r)]]
                if ce["usable"] and gce["usable"] and ce["dose"] > 0:
                    ratio.setdefault((rule, condition), []).append(gce["dose"] / ce["dose"])
                else:
                    left_out[rule, condition] = left_out.get((rule, condition), 0) + 1
    for group in (paths, ramps):
        for v in group.values():
            if sorted(v) != sets or any(len(x) != 9 for x in v.values()):
                stop("a data set does not have nine runs")
    name = lambda k: "%s, %s" % k
    result = dict(schema="f06-mc010-coefficients/1", reading=1, program=dict(file="reading1.py", sha256=digest(Path(__file__).read_bytes()), python=sys.version.split()[0], numpy=np.__version__),
                  input=dict(run=str(run), start_sha256=start, cells=len(folders)), data_sets=sets,
                  coefficients={name(k): summary({d: np.mean(x, axis=0) for d, x in v.items()}) for k, v in sorted(paths.items())},
                  simple_ramps={name(k): summary({d: np.mean(x, axis=0) for d, x in v.items()}) for k, v in sorted(ramps.items())}, fixed_ramps=fixed,
                  gce_ratio={name(k): dict(median=float(np.median(v)), pairs=len(v), left_out=left_out.get(k, 0)) for k, v in sorted(ratio.items())}, counts=counts, repeated=repeated)
    out.mkdir(parents=True, exist_ok=True)
    (out / "reading1.json").write_text(json.dumps(result, indent=1, sort_keys=True), encoding="utf-8")
    print("reading 1: %d cells, %d data sets" % (len(folders), len(sets)))


if __name__ == "__main__":
    main()
