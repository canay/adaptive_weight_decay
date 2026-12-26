"""F06-MC-010: compare a prepared data folder made on the cluster with the folder data/dev3 made on the laptop.

python -B compare_prep.py <folder made on the cluster> <data/dev3> <report.json>

For every data set key found in either folder: the same files; every array of every .npz file equal in name, dtype, shape and
value (NaN equal to NaN); info.json equal after removing the fields that hold a file checksum (*_sha256), because a compressed
.npz file carries the time at which it was written and is therefore not equal byte for byte. MANIFEST.json: same role and same
configuration checksum. Exit code 0 only if everything is equal; 1 if anything differs; 2 if a folder is missing.
Positive control: the program first compares the laptop folder with itself and stops with exit code 3 if that is not equal.
"""
import json
import sys
from pathlib import Path

import numpy as np


def strip(v):
    if isinstance(v, dict):
        return {k: strip(x) for k, x in v.items() if not k.endswith("_sha256")}
    if isinstance(v, list):
        return [strip(x) for x in v]
    return v


def compare(a, b):
    diffs, counts = [], dict(sets=0, npz=0, arrays=0, info=0)
    keys = sorted({p.name for p in a.iterdir() if p.is_dir()} | {p.name for p in b.iterdir() if p.is_dir()})
    for k in keys:
        counts["sets"] += 1
        fa = sorted(p.name for p in (a / k).glob("*")) if (a / k).is_dir() else None
        fb = sorted(p.name for p in (b / k).glob("*")) if (b / k).is_dir() else None
        if fa != fb:
            diffs.append(dict(set=k, what="file list", a=fa, b=fb))
            continue
        for name in fa:
            if name.endswith(".npz"):
                counts["npz"] += 1
                with np.load(a / k / name, allow_pickle=False) as x, np.load(b / k / name, allow_pickle=False) as y:
                    if sorted(x.files) != sorted(y.files):
                        diffs.append(dict(set=k, file=name, what="array names", a=sorted(x.files), b=sorted(y.files)))
                        continue
                    for arr in sorted(x.files):
                        counts["arrays"] += 1
                        u, v = x[arr], y[arr]
                        if u.dtype != v.dtype or u.shape != v.shape:
                            diffs.append(dict(set=k, file=name, array=arr, what="dtype or shape", a=[str(u.dtype), list(u.shape)], b=[str(v.dtype), list(v.shape)]))
                        elif not np.array_equal(u, v, equal_nan=u.dtype.kind == "f"):
                            diffs.append(dict(set=k, file=name, array=arr, what="values", unequal=int((u != v).sum())))
            elif name == "info.json":
                counts["info"] += 1
                ia = strip(json.loads((a / k / name).read_text(encoding="utf-8")))
                ib = strip(json.loads((b / k / name).read_text(encoding="utf-8")))
                if ia != ib:
                    diffs.append(dict(set=k, file=name, what="info.json without checksums", fields=sorted(f for f in set(ia) | set(ib) if ia.get(f) != ib.get(f))))
            else:
                diffs.append(dict(set=k, file=name, what="unexpected file"))
    ma, mb = (json.loads((p / "MANIFEST.json").read_text(encoding="utf-8")) for p in (a, b))
    for f in ("role", "config_sha256"):
        if ma.get(f) != mb.get(f):
            diffs.append(dict(what="MANIFEST " + f, a=ma.get(f), b=mb.get(f)))
    return diffs, counts


def main():
    a, b, report = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    if not (a / "MANIFEST.json").is_file() or not (b / "MANIFEST.json").is_file():
        print("MISSING: a folder has no MANIFEST.json"); sys.exit(2)
    self_diffs, self_counts = compare(b, b)
    if self_diffs or self_counts["sets"] != 9 or self_counts["arrays"] == 0:
        print("POSITIVE CONTROL FAILED: %s %s" % (self_counts, self_diffs[:3])); sys.exit(3)
    diffs, counts = compare(a, b)
    out = dict(cluster=str(a), laptop=str(b), positive_control=self_counts, counts=counts, differences=diffs, equal=not diffs)
    report.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print("positive control (laptop folder against itself): %s" % self_counts)
    print("cluster against laptop: %s; %d differences" % (counts, len(diffs)))
    for d in diffs[:20]:
        print("  ", d)
    print("RESULT %s" % ("EQUAL" if not diffs else "DIFFERENT"))
    sys.exit(0 if not diffs else 1)


if __name__ == "__main__":
    main()
