"""compare reading1.json with reading2.json: counts and names equal, measured values within 1e-9. Exit code 1 if anything differs.
Usage: python -B compare_readings.py <folder with both files>"""
import json
import sys
from pathlib import Path

folder = Path(sys.argv[1])
one, two = (json.loads((folder / ("reading%d.json" % n)).read_text(encoding="utf-8")) for n in (1, 2))
compared, largest, wrong = 0, 0.0, []


def walk(where, a, b):
    global compared, largest
    if isinstance(a, dict) and isinstance(b, dict):
        if sorted(a) != sorted(b):
            wrong.append("%s: %s against %s" % (where, sorted(a), sorted(b)))
            return
        for k in a:
            walk("%s.%s" % (where, k), a[k], b[k])
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            wrong.append("%s: %d against %d entries" % (where, len(a), len(b)))
            return
        for i, (x, y) in enumerate(zip(a, b)):
            walk("%s[%d]" % (where, i), x, y)
    else:
        compared += 1
        if isinstance(a, float) or isinstance(b, float):
            largest = max(largest, abs(a - b))
            if abs(a - b) > 1e-9:
                wrong.append("%s: %r against %r" % (where, a, b))
        elif a != b:
            wrong.append("%s: %r against %r" % (where, a, b))


for block in ("data_sets", "coefficients", "simple_ramps", "fixed_ramps", "gce_ratio", "counts"):
    walk(block, one[block], two[block])
walk("repeated", sorted([x["unit"], x["run"]] for x in one["repeated"]), sorted(map(list, two["repeated"])))
print("%d values compared, %d differ, largest difference %.3g" % (compared, len(wrong), largest))
print("\n".join(wrong[:20]))
sys.exit(bool(wrong))
