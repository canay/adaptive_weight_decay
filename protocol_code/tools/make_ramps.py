"""The two numbers of program 5 for each controller, from the development run (protocol Section 4.9).

  python make_ramps.py <cells folder of the development run> <ramps.json> [--compare]

For A and B: mean coefficient path of the published setting over the nine development sets, both conditions and three seeds, then the
least-squares ramp of tuning.ramp. The height is rounded to two decimals, so that the paper can state the values that were used.
Writes <ramps.json> and <ramps_source.json>. --compare writes nothing and fails if the result differs from the existing file.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))       # the tool lies in tools/ of a code version, beside src/
import data as D
import tuning as T
from plan import SETTINGS

cells, out, compare = Path(sys.argv[1]), Path(sys.argv[2]), "--compare" in sys.argv
units = sorted(p.name for p in cells.iterdir() if p.name.split("_")[-1] in ("clean", "sym20"))
paths = {rule: [] for rule in T.CONTROLLERS}
for u in units:
    roles = json.loads((cells / u / "selection.json").read_text(encoding="utf-8"))["roles"]
    with np.load(cells / u / "arrays.npz") as z:
        ids, traces = [str(x) for x in z["ids"]], z["traces"]
    for rule in paths:
        paths[rule] += [traces[ids.index(roles["published|%s|%d" % (rule, r)])][:, 1].astype(float) for r in range(3)]
sets = {u.rsplit("_", 2)[0] for u in units}
assert len(units) == 18 and len(sets) == 9 and all(np.isfinite(v).all() and len(v) == 54 for v in paths.values()), (len(units), len(sets))
ramps, source = {}, dict(run=cells.resolve().parent.name, cells={u: D.sha(cells / u / "done.json") for u in units}, fit={}, frozen={})
for rule, v in paths.items():
    mean = np.mean(v, 0)
    _, note = T.ramp(mean)
    ramps[rule] = dict(height=round(note["height"], 2), tau=note["tau"])
    source["fit"][rule] = dict(note, mean_path=[float(x) for x in mean], total_path_sum=float(mean.sum()), ramp_sum=float(sum(T.rise(**ramps[rule]))))
    print("%s: height %.4f -> %.2f, tau %d, root mean square distance %.3f; sum of the path %.2f, of the ramp %.2f" % (rule, note["height"], ramps[rule]["height"], note["tau"], (note["sse"] / T.WINDOWS) ** .5, mean.sum(), source["fit"][rule]["ramp_sum"]))
# frozen constants: for every tuned rule the constant with the total decay of its published run, mean over the usable seeds of a cell,
# median over the 18 cells, three significant digits; the same number is used in clean and noisy training on every new data set
values = {rule: {} for rule in T.TUNED}
for u in units:
    sel = json.loads((cells / u / "selection.json").read_text(encoding="utf-8"))
    runs = {r["id"]: r for r in map(json.loads, (cells / u / "runs.jsonl").read_text(encoding="utf-8").splitlines())}
    for rule in T.TUNED:
        own = [runs[sel["roles"]["published|%s|%d" % (rule, r)]] for r in range(3)]
        c = [T.constant_for(x["dose"], SETTINGS["main"][0], sel["steps"]) for x in own if x["usable"]]
        values[rule][u] = float(np.mean(c)) if c else None
ramps["frozen_constants"] = {}
for rule, v in values.items():
    ok = [x for x in v.values() if x is not None]
    assert len(ok) >= 9, (rule, len(ok))
    ramps["frozen_constants"][rule] = float("%.3g" % np.median(ok))
    source["frozen"][rule] = dict(cells=v, usable_cells=len(ok), median=float(np.median(ok)))
    print("%s: frozen constant %.6g -> %g (%d cells, range %.3g to %.3g)" % (rule, np.median(ok), ramps["frozen_constants"][rule], len(ok), min(ok), max(ok)))
if compare:
    old = json.loads(out.read_text(encoding="utf-8"))
    print("equal to the existing file:", old == ramps)
    sys.exit(old != ramps)
D.write_json(out, ramps)
D.write_json(out.with_name(out.stem + "_source.json"), source)
