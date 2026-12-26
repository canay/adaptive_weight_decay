"""Second, independent count for the Electricity stream: raw ARFF file only, no archived program, no scikit-learn.

  python repeats/stream_check2.py <electricity.arff.gz>
"""
import csv
import gzip
import sys

with gzip.open(sys.argv[1], "rt", encoding="utf-8") as f:
    lines = [x.strip() for x in f]
start = next(i for i, x in enumerate(lines) if x.lower() == "@data") + 1
names = [x.split()[1].strip("'\"") for x in lines[:start] if x.lower().startswith("@attribute")]
rows = list(csv.reader(x for x in lines[start:] if x))
print(len(rows), "rows;", names)
number = [n for n in names if n not in ("class", "day", "date")]
first, reached = rows[:1000], set()
for n in number:
    j = names.index(n)
    values = {float(r[j]) for r in first}
    hit = [i for i, r in enumerate(rows) if abs(float(r[j]) - float(rows[0][j])) > 1e-5]           # 1e-5 / 1e-8 = 1000
    print("%-10s different values in the first 1000 rows: %4d" % (n, len(values)), "" if len(values) > 1 else "constant %s; later rows with another value: %d, first at row %d" % (values, len(hit), hit[0]))
    if len(values) == 1:
        reached |= set(hit)
print("rows with at least one such value: %d of %d = %.1f%%" % (len(reached), len(rows), 100 * len(reached) / len(rows)))
