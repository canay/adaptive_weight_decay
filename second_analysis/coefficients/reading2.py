"""F06-MC-010 Part A, second reading of the same raw records, written without the first one: standard library only, no shared function.

It takes another way to every number:
  run          found by its settings (rule, strength, rate, loss, seed) in runs.jsonl, not through the assignments of selection.json
  coefficient  computed back from the decay d that the trace stores for the window: the S steps of a window add -S*log(1 - eta*c), so
               c = (1 - exp(-d/S))/eta; the column "coefficient" is not read
  simple ramp  drawn from the fitted height h and the window tau in the notes of selection.json: h*min(w/tau, 1)
  total decay  sum of the 30 windows of the trace, not the field "dose"
  counts       lengths of the lists in selection.json and the totals in done.json; repeated trainings from the text of the lines
  numbers      the .npy members of arrays.npz are unpacked by hand; means with math.fsum, quartiles by hand (linear interpolation)
Writes <out>/reading2.json with the same names as reading1.json.
Usage: python -B reading2.py --run <run> --out <folder> [--only d3,d1462]
"""
import ast
import json
import math
import os
import re
import statistics
import struct
import sys
import zipfile

DECAY_COLUMN = 2                                                                    # third column of the trace: decay of the window


def fail(text):
    sys.exit("STOP (reading 2): " + text)


def member(archive, name):
    """shape, element type and bytes of one array in the npz file"""
    b = archive.read(name + ".npy")
    if b[:6] != b"\x93NUMPY":
        fail("not an array: " + name)
    size, at = (struct.unpack("<H", b[8:10])[0], 10) if b[6] == 1 else (struct.unpack("<I", b[8:12])[0], 12)
    head = ast.literal_eval(b[at:at + size].decode("latin1"))
    if head["fortran_order"]:
        fail("unexpected order of " + name)
    return head["shape"], head["descr"], b[at + size:]


def window_decays(path):
    """run id -> the decay of each of its 30 windows"""
    with zipfile.ZipFile(path) as z:
        (n,), kind, text = member(z, "ids")
        width = int(kind[2:]) * 4
        ids = [text[i * width:(i + 1) * width].decode("utf-32-le").rstrip("\0") for i in range(n)]
        (runs, windows, columns), kind, data = member(z, "traces")
        if kind != "<f8" or runs != n or windows != 30:
            fail("unexpected traces in " + path)
        out = {}
        for i, name in enumerate(ids):
            row = struct.unpack_from("<%dd" % (windows * columns), data, i * windows * columns * 8)
            out[name] = row[DECAY_COLUMN::columns]
        return out


def middle(values):
    """mean, quartiles and range of a list"""
    v, n = sorted(values), len(values)

    def at(p):
        place = (n - 1) * p
        k = math.floor(place)
        return v[k] if k + 1 == n else v[k] + (place - k) * (v[k + 1] - v[k])
    return math.fsum(v) / n, at(.25), at(.75), v[0], v[-1]


def table(sets):
    """data set -> list of nine paths, to the same fields as in the first reading"""
    own = {d: [math.fsum(p[w] for p in paths) / len(paths) for w in range(30)] for d, paths in sets.items()}
    if any(len(p) != 9 for p in sets.values()):
        fail("a data set without nine runs")
    columns = list(zip(*(middle([own[d][w] for d in own]) for w in range(30))))
    return dict(zip(("mean", "q25", "q75", "smallest", "largest"), map(list, columns)), data_sets=len(own), per_data_set=own)


def arguments():
    given = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    return given["--run"], given["--out"], [x for x in given.get("--only", "").split(",") if x]


run, target, only = arguments()
online, ramp, fixed, ratios, dropped, tally, twice = {}, {}, {}, {}, {}, {}, []
units = sorted(u for u in os.listdir(os.path.join(run, "cells")) if not only or u[:u.index("_")] in only)
for unit in units:
    data_set, split, kind = unit.split("_", 2)
    here = os.path.join(run, "cells", unit)
    with open(os.path.join(here, "done.json"), encoding="utf-8") as f:
        done = json.load(f)
    with open(os.path.join(here, "selection.json"), encoding="utf-8") as f:
        chosen = json.load(f)
    with open(os.path.join(here, "runs.jsonl"), encoding="utf-8") as f:
        lines = f.read().split("\n")[:-1]
    # counts: no line of runs.jsonl is parsed for them
    evaluated, tried = [i for i in chosen["evaluation_runs"] if i != "shares"], chosen["development_runs"]
    if len(set(evaluated)) != len(evaluated) or len(tried) != done["runs"] - done["evaluation_runs"] or len(lines) - len(evaluated) != sum('"id": "shares"' in x for x in lines):
        fail("the counts of %s do not agree with each other" % unit)
    tries = [(re.search(r'"id": "([0-9a-f]{16})"', x).group(1), int(re.search(r'"attempts": (\d+)', x).group(1)), '"finite": true' in x) for x in lines if '"id": "shares"' not in x]
    bad = {i: ok for i, n, ok in tries if n > 1}
    used = list(chosen["roles"].values())
    t = tally.setdefault(kind, [0] * 9)
    for k, v in enumerate((1, len(evaluated), sum(n for _, n, _ in tries), len(tried), len(bad), sum(bad.values()), len(used), sum(used.count(i) for i in bad), sum(i in chosen["averaged_runs"] for i in bad))):
        t[k] += v
    twice += [(unit, i) for i in sorted(bad)]
    if kind not in ("clean", "sym20"):
        continue
    label, steps, decays = {"clean": "clean", "sym20": "noisy"}[kind], chosen["steps"], window_decays(os.path.join(here, "arrays.npz"))
    index = {}
    for x in lines:
        rec = json.loads(x)
        if rec["spec"] and rec["part"] == "outer":
            index.setdefault((json.dumps(rec["spec"], sort_keys=True), rec["seed"]), []).append(rec)
    for rule in ("A", "B"):
        shape = chosen["ramps"][rule]
        line = [shape["height"] * min(w / shape["tau"], 1.0) for w in range(30)]
        if fixed.setdefault(rule, line) != line:
            fail("the fixed ramp changes")
        for seed in range(3):
            plain = index.get((json.dumps({"lr": 0.003, "rule": rule, "strength": 1.0}, sort_keys=True), seed), [])
            other = index.get((json.dumps({"loss": "gce", "lr": 0.003, "q": 0.7, "rule": rule, "strength": 1.0}, sort_keys=True), seed), [])
            if len(plain) != 1 or len(other) != 1:
                fail("%s: %d and %d runs for %s, seed %d" % (unit, len(plain), len(other), rule, seed))
            plain, other = plain[0], other[0]
            d = decays[plain["id"]]
            online.setdefault((rule, label), {}).setdefault(data_set, []).append([-math.expm1(-x / steps) / 0.003 for x in d])
            note = chosen["notes"]["ramp|%s|%d" % (rule, seed)]
            ramp.setdefault((rule, label), {}).setdefault(data_set, []).append([note["height"] * min(w / note["tau"], 1.0) for w in range(30)])
            a, b = math.fsum(d), math.fsum(decays[other["id"]]) if other["usable"] else None
            if plain["usable"] and b is not None and a > 0:
                ratios.setdefault((rule, label), []).append(b / a)
            else:
                dropped[rule, label] = dropped.get((rule, label), 0) + 1

fields = ("cells", "evaluation_networks", "training_attempts", "search_candidates", "repeated", "repeated_and_finite_then", "scores", "scores_from_a_repeated_training", "averaged_scores_from_a_repeated_training")
answer = {"schema": "f06-mc010-coefficients/1", "reading": 2, "program": {"file": "reading2.py", "python": sys.version.split()[0]}, "input": {"run": run, "cells": len(units)},
          "data_sets": sorted({u[:u.index("_")] for u in units}),
          "coefficients": {"%s, %s" % k: table(v) for k, v in online.items()}, "simple_ramps": {"%s, %s" % k: table(v) for k, v in ramp.items()}, "fixed_ramps": fixed,
          "gce_ratio": {"%s, %s" % k: {"median": statistics.median(v), "pairs": len(v), "left_out": dropped.get(k, 0)} for k, v in ratios.items()},
          "counts": {k: dict(zip(fields, v)) for k, v in tally.items()}, "repeated": twice}
os.makedirs(target, exist_ok=True)
with open(os.path.join(target, "reading2.json"), "w", encoding="utf-8") as f:
    json.dump(answer, f, indent=1, sort_keys=True)
print("reading 2: %d cells, %d data sets" % (len(units), len(answer["data_sets"])))
