"""F06-MC-010, supplementary file: a second reading of the raw records of the main run, for the numbers that the second analysis does not print.

The second analysis (analysis3.json) leaves out the usable candidates of the searches, the agreement of the predictions, one-class networks under the three further kinds of label noise,
the accuracy without decay by noise rate, the decay with GCE relative to cross-entropy as a median of runs, the counts of the run report, the decay
of each tensor, and the further outcomes of protocol Section 5. This program computes them from runs.jsonl, selection.json, development.jsonl and
arrays.npz of the 756 cells, with its own formulas; it reads neither results.json nor data_set_values.csv and imports no code of the project.
Every printed number was compared with the locked analysis. No network is trained.

Usage: python -I -X utf8 second_reading.py        (about two minutes; writes second_reading.json beside this file)
"""
import hashlib
import json
import math
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
V4 = HERE.parents[1]
RUN = V4 / "main_run"
ORDER = ("d3 d23 d31 d32 d46 d1462 d1475 d1486 d1501 d4534 d23517 d40499 d40668 d40975 d40982 d40984 d41027 d44089 d44122 d44123 d44125 d44128 "
         "d45020 d45021 d45022 d45026 d45028 d45035").split()
SPLITS, SEEDS = (0, 1, 2), (0, 1, 2)
SIX = ("A", "B", "AdaDecay", "AWD", "SWD", "CWD")
SEVEN = ("fixed",) + SIX
KINDS = ("clean", "sym20", "cls20", "sym10", "sym40")
ROBUST = ("clean_lr001", "sym20_lr001", "clean_wide", "sym20_wide")
RATES = (0.001, 0.003, 0.009)
PATHS = ("published", "rate", "strength", "joint", "target1", "target3")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digits(x, y):
    return 100.0 * x / y


def outcome(r):
    """the outcomes of one evaluation network (protocol Section 5)"""
    t = r["test"]
    out = {"acc": digits(t["correct"], t["n"]), "bal": 100.0 * sum(a / b for a, b in zip(t["class_correct"], t["class_n"])) / len(t["class_n"]),
           "ece": t["ece"], "nll": t["nll"], "confidence": 100.0 * t["confidence"], "logit_scale": t["logit_scale"]}
    right = r["train_correct"] - r["wrong_reproduced"]                        # correct labels among the training rows that the network predicts
    out["train_correct_labels"] = digits(right, r["train_n"] - r["wrong_n"])
    if r["wrong_n"]:
        out["wrong_learned"] = digits(r["wrong_reproduced"], r["wrong_n"])
        out["true_label"] = digits(r["wrong_repaired"], r["wrong_n"])
    return out


def candidates(tried, sel):
    """the candidates of every searched rule (protocol Sections 4.5 and 4.6): usable ones and their largest decay at every rate, and whether the
    winner of the joint search was usable at all three rates. tried: records of development.jsonl; sel: selection.json"""
    lists = {}
    for r in tried:
        s = r["spec"]
        setting = (s.get("strength", s.get("warm")), s.get("alpha"))           # (None, None): the run without decay, a candidate of every list
        decay = -math.expm1(-r["dose"] / (30 * sel["steps"])) / s["lr"] if r["usable"] else None
        if s.get("loss") == "gce":
            owners = ("GCE",)
        else:
            owners = SEVEN + ("CPR",) if s["rule"] == "none" else (s["rule"],)
        for rule in owners:
            if lists.setdefault((rule, s["lr"]), {}).setdefault(setting, decay) is not decay:
                raise SystemExit("STOP: a candidate is stored twice: %s" % s)
    if any(len(x) != 9 for x in lists.values()) or len(lists) % 3:
        raise SystemExit("STOP: a list has not nine candidates at every rate: %s" % {k: len(v) for k, v in lists.items()})
    out = {"lists": {"%s %g" % k: [sum(x is not None for x in v.values()), max(x for x in v.values() if x is not None)] for k, v in lists.items()}, "lost": {}, "untried": {}}
    for rule in SEVEN + ("CPR",):
        s = sel["choices"]["joint|" + rule]["spec"]
        setting = (s.get("strength", s.get("warm")), s.get("alpha"))
        missing = [q for q in RATES if setting not in lists[rule, q]]
        failed = [q for q in RATES if setting in lists[rule, q] and lists[rule, q][setting] is None]
        out["lost"][rule], out["untried"][rule] = bool(missing or failed), bool(missing) and not failed
    six = [json.dumps(sel["choices"]["joint|" + r]["spec"], sort_keys=True) for r in SIX]
    out["different"], out["all_zero"] = len(set(six)), all('"none"' in x for x in six)
    return out


def cell(name):
    folder = RUN / "cells" / name
    done = json.loads((folder / "done.json").read_text(encoding="utf-8"))
    main = name.split("_", 2)[2] in KINDS
    for f in ("runs.jsonl", "selection.json") + (("arrays.npz", "development.jsonl") if main else ()):
        if sha(folder / f) != done["files"][f]:
            raise SystemExit("STOP: %s of %s is not the file of the run" % (f, name))
    sel = json.loads((folder / "selection.json").read_text(encoding="utf-8"))
    runs = {}
    for line in (folder / "runs.jsonl").read_text(encoding="utf-8").split("\n"):
        if line:
            r = json.loads(line)
            runs[r["id"]] = r
    roles, d, split, kind = sel["roles"], name.split("_")[0], int(name.split("_")[1][1:]), name.split("_", 2)[2]
    if "shares" in runs or sel["substitutes"]:
        raise SystemExit("STOP: %s holds a record of the class shares or a substitute; this program does not treat them" % name)
    finite = [r for r in runs.values() if r["finite"]]
    good = [r for r in runs.values() if r["usable"] and r["dose"] > 0]
    out = dict(name=name, set=d, split=split, kind=kind, start=done["start"], steps=sel["steps"], scores=len(roles),
               networks=len(runs), attempts=sum(r["attempts"] for r in runs.values()), twice=sum(r["attempts"] == 2 for r in runs.values()),
               replaced=sum(bool(r["replaced"]) for r in runs.values()), reasons=sorted({str(r["replace_reason"]) for r in runs.values() if r["replaced"]}),
               negative=sum(bool(r["nonpositive"]) for r in runs.values()), factor=[r["factor_min"] for r in finite if r["factor_min"] is not None],
               early=[r["dose_early"] / r["dose"] for r in good if r["dose_early"] is not None],
               layers=[(r["spec"]["rule"], [x / r["dose"] for x in r["dose_layers"]]) for r in good])
    outer = {(r["wrong_n"], r["train_n"]) for r in finite if r["part"] == "outer" and r.get("wrong_n") is not None}
    if len(outer) != 1:
        raise SystemExit("STOP: the runs of %s differ in the number of wrong labels" % name)
    out["outer"] = outer.pop()
    if not main:
        return out
    with (folder / "development.jsonl").open(encoding="utf-8") as f:
        tried = [json.loads(line) for line in f]
    inner = {(r["wrong_n"], r["train_n"]) for r in tried if r["finite"]}
    out["candidates"] = candidates(tried, sel)
    if len(inner) != 1:
        raise SystemExit("STOP: the candidates of %s differ in the number of wrong labels" % name)
    out["inner"] = inner.pop()
    get = lambda path, rule, seed: runs[roles["%s|%s|%d" % (path, rule, seed)]]
    z = np.load(folder / "arrays.npz", allow_pickle=False)
    logits = z["logits"]
    guess = (logits > 0).astype(np.int8) if logits.ndim == 2 else logits.argmax(2).astype(np.int8)
    place = {x: i for i, x in enumerate(z["ids"].tolist())}
    out["paths"] = {}
    for p in PATHS:
        rec = [get(p, r, q) for r in SIX for q in SEEDS]
        same = [float((guess[place[roles["%s|%s|%d" % (p, a, q)]]] == guess[place[roles["%s|%s|%d" % (p, b, q)]]]).mean()) for a, b in combinations(SIX, 2) for q in SEEDS]
        # the share of the most frequent prediction once more from the stored logits
        for r, q in ((r, q) for r in SIX for q in SEEDS):
            g = guess[place[roles["%s|%s|%d" % (p, r, q)]]]
            if abs(np.bincount(g).max() / len(g) - get(p, r, q)["test"]["top_share"]) > 1e-12:
                raise SystemExit("STOP: %s, %s|%s|%d: stored predictions and stored share differ" % (name, p, r, q))
        out["paths"][p] = [statistics.fmean(x["test"]["top_share"] for x in rec), sum(x["test"]["top_share"] == 1 for x in rec), len(rec),
                           statistics.fmean(100.0 * (x["test"]["correct"] - max(x["test"]["class_n"])) / x["test"]["n"] for x in rec), statistics.fmean(same)]
    arms = [("none", "none")] + [(p, r) for p in ("published", "joint", "target1", "target3") for r in SEVEN]
    if kind in ("clean", "sym20"):
        arms += [("gce", r) for r in ("none",) + SEVEN]
        out["dose"] = {"%s|%s|%d" % (p, r, q): get(p, r, q)["dose"] for p in ("published", "gce") for r in ("A", "B") for q in SEEDS}
        t, held = z["traces"], []
        for q in SEEDS:
            x = t[place[roles["published|Bpeak|%d" % q]]]
            hit = x[:, 6] > 0
            down = np.r_[x[1:, 0] < x[:-1, 0], False]                         # the internal coefficient of the next window is lower
            held.append([int(hit.sum()), int(hit[1:29].sum()), int((hit & down).sum())])
        out["release"] = held
    out["outcomes"] = {"%s|%s" % a: [outcome(get(*a, q)) for q in SEEDS] for a in arms}
    return out


def main():
    names = ["%s_s%d_%s" % (d, s, k) for d in ORDER for s in SPLITS for k in KINDS + ROBUST]
    if sorted(names) != sorted(p.name for p in (RUN / "cells").iterdir()):
        raise SystemExit("STOP: the cells of the run are not the 756 expected ones")
    start = sha(RUN / "start.json")
    with ProcessPoolExecutor(8) as pool:
        cells = {c["name"]: c for c in pool.map(cell, names, chunksize=6)}
    if {c["start"] for c in cells.values()} != {start}:
        raise SystemExit("STOP: a cell belongs to another start")
    of = lambda kind: [cells["%s_s%d_%s" % (d, s, kind)] for d in ORDER for s in SPLITS]
    result = dict(start_sha256=start, cells=len(cells), predictions={}, outcomes={}, runs={})
    for kind in KINDS:
        ordered = sorted(of(kind), key=lambda c: (c["steps"], ORDER.index(c["set"]), c["split"]))
        parts = {"all": ordered, "shortest third": ordered[:28], "longest third": ordered[-28:]}
        for p in PATHS:
            result["predictions"]["%s, %s" % (kind, p)] = {n: dict(
                largest_predicted_share=statistics.fmean(c["paths"][p][0] for c in v), one_class=sum(c["paths"][p][1] for c in v) / sum(c["paths"][p][2] for c in v),
                accuracy_minus_majority_share=statistics.fmean(c["paths"][p][3] for c in v), agreement=statistics.fmean(c["paths"][p][4] for c in v),
                assignments=sum(c["paths"][p][2] for c in v)) for n, v in parts.items()}
        for arm in cells["d3_s0_" + kind]["outcomes"]:
            per = {}
            for d in ORDER:
                nine = [x for s in SPLITS for x in cells["%s_s%d_%s" % (d, s, kind)]["outcomes"][arm]]
                for m in nine[0]:
                    per.setdefault(m, []).append(math.fsum(x[m] for x in nine) / 9)
            result["outcomes"]["%s|%s" % (kind, arm)] = {m: math.fsum(v) / len(v) for m, v in per.items()}
    for kind in KINDS + ROBUST:
        v = of(kind)
        base = of(kind.split("_")[0]) if kind in ROBUST else v                # the wrong labels of a robustness cell are those of the main cell
        if any(a["outer"] != b["outer"] for a, b in zip(v, base)):
            raise SystemExit("STOP: a robustness cell has other wrong labels")
        inner = [c["inner"][0] / c["inner"][1] for c in base]
        held_out = [(c["outer"][0] - c["inner"][0]) / (c["outer"][1] - c["inner"][1]) for c in base]
        layers = {}
        for c in v:
            for rule, x in c["layers"]:
                layers.setdefault(rule, []).append(x)
        early, factor = [x for c in v for x in c["early"]], [x for c in v for x in c["factor"]]
        three = lambda x: [min(x), statistics.fmean(x), max(x)]
        result["runs"][kind] = dict(networks=sum(c["networks"] for c in v), attempts=sum(c["attempts"] for c in v), twice=sum(c["twice"] for c in v), replaced=sum(c["replaced"] for c in v),
                                    reasons=sorted({x for c in v for x in c["reasons"]}), scores=sum(c["scores"] for c in v), negative=sum(c["negative"] for c in v),
                                    factor=[min(factor), statistics.median(factor)], early=[min(early), statistics.median(early), max(early)], inner=three(inner), validation=three(held_out),
                                    all_rows=three([c["outer"][0] / c["outer"][1] for c in v]), wrong_rows={c["name"]: c["outer"] for c in v} if kind == "cls20" else {},
                                    layers={r: np.median(np.array(x), 0).tolist() for r, x in sorted(layers.items())})
    result["candidates"] = {}
    for kind in KINDS:
        v = [c["candidates"] for c in of(kind)]
        result["candidates"][kind] = dict(
            lists={k: dict(mean_usable=statistics.fmean(x["lists"][k][0] for x in v), median=statistics.median(x["lists"][k][1] for x in v), smallest=min(x["lists"][k][1] for x in v), cells=len(v)) for k in v[0]["lists"]},
            lost={r: sum(x["lost"][r] for x in v) for r in v[0]["lost"]}, untried={r: sum(x["untried"][r] for x in v) for r in v[0]["untried"]},
            different=statistics.fmean(x["different"] for x in v), all_zero=sum(x["all_zero"] for x in v))
    result["decay_ratio"], result["release"] = {}, {}
    for kind, label in (("clean", "clean"), ("sym20", "noisy")):
        for r in ("A", "B"):
            pairs = [c["dose"]["gce|%s|%d" % (r, q)] / c["dose"]["published|%s|%d" % (r, q)] for c in of(kind) for q in SEEDS]
            result["decay_ratio"]["%s, %s" % (r, label)] = statistics.median(pairs)
        x = [h for c in of(kind) for h in c["release"]]
        result["release"][label] = dict(runs=len(x), condition_held=sum(h[0] > 0 for h in x), before_the_last_update=sum(h[1] > 0 for h in x), coefficient_fell=sum(h[2] > 0 for h in x),
                                        events=sum(h[0] for h in x), events_before_an_update=sum(h[1] for h in x), events_with_a_lower_coefficient=sum(h[2] for h in x))
    (HERE / "second_reading.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("second reading: %d cells, %d evaluation networks" % (len(cells), sum(x["networks"] for x in result["runs"].values())))


if __name__ == "__main__":
    sys.exit(main())
