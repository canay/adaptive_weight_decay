"""Which total decay does every candidate deliver?   python list_decay.py <folder of finished cells> <output folder>

The decay of a development run is written as the constant coefficient that delivers the same total decay at the same learning rate.
A list is wide enough if its strongest candidate reaches constant 30 (protocol Section 4.5)."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import tuning as T

CELLS, OUT = Path(sys.argv[1]), Path(sys.argv[2])
got, runs, bad = {}, 0, {}
cells = sorted(p for p in CELLS.iterdir() if (p / "development.jsonl").exists() and json.loads((p / "selection.json").read_text(encoding="utf-8"))["development_runs"])
for c in cells:
    steps = json.loads((c / "selection.json").read_text(encoding="utf-8"))["steps"]
    by_spec = {json.dumps(r["spec"], sort_keys=True): r for r in map(json.loads, (c / "development.jsonl").read_text(encoding="utf-8").splitlines())}
    for rule in T.RULES + ("CPR",):
        for key, spec in T.candidates(rule):
            r = by_spec[json.dumps(spec, sort_keys=True)]
            runs += 1
            if not r["usable"]:
                bad[rule, key[2]] = bad.get((rule, key[2]), 0) + 1
                continue
            got.setdefault((rule, key[2], key[0], key[1]), []).append(T.constant_for(r["dose"], key[2], steps))
out, L = {}, ["# Total decay delivered by the candidate lists", "", "%d cells of the development data sets. Unit: constant coefficient with the same total decay at the same learning rate." % len(cells), ""]
for lr in T.RATES:
    L += ["## Learning rate %g" % lr, "", "| Rule | Candidate (strength; α) | Smallest | Median | Largest |", "|---|---|---:|---:|---:|"]
    for rule in T.RULES + ("CPR",):
        for key, _ in T.candidates(rule, (lr,)):
            v = got.get((rule, lr, key[0], key[1]), [])
            name = ("start after %.4g" % -key[0]) if rule == "CPR" else "%.4g" % key[0] + ("; %g" % key[1] if rule == "AdaDecay" and key[0] else "")
            L.append("| %s | %s | %s |" % (rule, name, " | ".join("%.3g" % f(v) for f in (np.min, np.median, np.max)) if v else "not usable | | "))
            out["%s|%g|%s" % (rule, lr, name)] = dict(n=len(v), minimum=float(np.min(v)), median=float(np.median(v)), maximum=float(np.max(v))) if v else dict(n=0)
    L.append("")
top = {}
for rule in T.RULES + ("CPR",):
    best = [max(v["median"] for k, v in out.items() if k.split("|")[0] == rule and k.split("|")[1] == "%g" % lr and v["n"]) for lr in T.RATES]
    low = [max(v["minimum"] for k, v in out.items() if k.split("|")[0] == rule and k.split("|")[1] == "%g" % lr and v["n"]) for lr in T.RATES]
    top[rule] = dict(largest_median=best, largest_minimum=low)
L += ["## Strongest candidate of every list", "", "| Rule | Median at .001 | at .003 | at .009 | Smallest data set at .003 | Reaches constant 30 at .003 |", "|---|---:|---:|---:|---:|---|"]
L += ["| %s | %.3g | %.3g | %.3g | %.3g | %s |" % (r, *v["largest_median"], v["largest_minimum"][1], "yes" if v["largest_minimum"][1] >= 30 * (1 - 1e-9) else "median only" if v["largest_median"][1] >= 30 * (1 - 1e-9) else "no") for r, v in top.items()]
L += ["", "Development runs that were not usable (factor not positive or not finite), by rule and learning rate: %s of %d." % ({"%s %g" % k: v for k, v in sorted(bad.items())}, runs), ""]
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "list_decay.json").write_text(json.dumps(dict(candidates=out, strongest=top, not_usable={"%s|%g" % k: v for k, v in bad.items()}), indent=1) + "\n", encoding="utf-8", newline="\n")
(OUT / "list_decay.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
print("\n".join(L[-14:]))
