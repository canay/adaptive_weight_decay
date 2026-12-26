"""Version 6: compare the power simulations of three variants on the same samples.

  python power_compare.py <v5.json> <v6.json> <exact json files, one per case or one with every case> --out <report.json>

second rounding (truncation at 1,000,000): v5 against v6, sample by sample; first rounding (values to a multiple of 1e-6): v6 against exact.
For every case and claim: the share in each variant, the number of samples whose result differs, and whether the share given to two
decimals moves. The program asserts that the variants were run on the same number of samples and that the shares follow from the stored
results (an inner consistency check).
"""
import json
import sys
from pathlib import Path

args = sys.argv[1:]
out_path = Path(args[args.index("--out") + 1])
files = [Path(x) for x in args[:args.index("--out")]]
v5, v6 = (json.loads(p.read_text(encoding="utf-8")) for p in files[:2])
exact = {"share": {}, "samples": {}}
for p in files[2:]:
    x = json.loads(p.read_text(encoding="utf-8"))
    assert x["variant"] == "exact"
    exact["share"].update(x["share"])
    exact["samples"].update(x["samples"])
assert v5["variant"] == "v5" and v6["variant"] == "v6" and v5["repetitions"] == v6["repetitions"]
report = {}
for case in v6["share"]:
    report[case] = {}
    for claim, flags in v6["samples"][case].items():
        assert round(sum(map(int, flags)) / len(flags), 3) == v6["share"][case][claim]                  # the share follows from the stored results
        row = dict(v6=v6["share"][case][claim], v5=v5["share"][case][claim])
        a = v5["samples"][case][claim]
        row["second_rounding_samples_changed"] = sum(x != y for x, y in zip(a, flags))
        row["second_rounding_moves_two_decimals"] = round(row["v5"], 2) != round(row["v6"], 2)
        if case in exact["samples"]:
            b = exact["samples"][case][claim]
            assert len(b) == len(flags)
            row["exact"] = exact["share"][case][claim]
            row["first_rounding_samples_changed"] = sum(x != y for x, y in zip(flags, b))
            row["first_rounding_moves_two_decimals"] = round(row["v6"], 2) != round(row["exact"], 2)
        report[case][claim] = row
summary = dict(second_rounding_samples_changed=sum(r["second_rounding_samples_changed"] for c in report.values() for r in c.values()),
               first_rounding_samples_changed=sum(r.get("first_rounding_samples_changed", 0) for c in report.values() for r in c.values()),
               any_two_decimal_share_moves=any(r["second_rounding_moves_two_decimals"] or r.get("first_rounding_moves_two_decimals", False) for c in report.values() for r in c.values()),
               cases_with_exact=sorted(exact["samples"]))
out_path.write_text(json.dumps(dict(summary=summary, cases=report), indent=1) + "\n", encoding="utf-8", newline="\n")
print(json.dumps(summary))
