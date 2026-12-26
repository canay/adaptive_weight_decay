"""F06-MC-010 data preparation (protocol Section 3).

official OpenML file -> checked raw arrays -> at most 15,000 rows -> groups of identical rows -> outer splits -> label noise
-> inner splits -> two separate files per split, one for training and one for testing.

Encoding is not done here. It is learned later, only from the rows on which a network is trained (fit_encoder, encode).
The functions for encoding and noise need NumPy only. Loading needs scikit-learn and pandas.

A data set that fails a check gets an info.json with the reason and no split is used. A network error stops the program: it is
not a property of the data set. MANIFEST.json closes the folder with the checksums of all files.

The new data sets are opened only with the lock record and its published digest (--freeze, --lock-sha256), checked before any download
or file read; MANIFEST.json then names the digest and the time of the preparation.
"""
import argparse
import datetime
import gzip
import hashlib
import json
import os
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

CONDITIONS = ("clean", "sym20", "cls20", "sym10", "sym40")                    # the first two are the main conditions
ROW_LIMIT, LIMIT = 15000, 10.0
SEED = dict(init=510000, batch=520000, noise=530000, outer=540000, sample=550000, inner=560000)


def seed(kind, i, s=0, r=0, cls=False):
    """protocol Section 3.5"""
    if kind in ("init", "batch"):
        return SEED[kind] + 100 * i + 10 * s + r
    if kind == "sample":
        return SEED[kind] + i
    return SEED[kind] + 10 * i + s + (5 if cls else 0)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def write_npz(path, **arrays):
    """temporary file, flush, atomic rename"""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp-%d" % os.getpid())
    with open(tmp, "wb") as f:
        np.savez_compressed(f, **arrays)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def write_json(path, value):
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp-%d" % os.getpid())
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, indent=1, sort_keys=True, allow_nan=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


# ---------------------------------------------------------------------------------------------- loading
class Unusable(Exception):
    """a property of the data set itself that excludes it; the text goes into info.json"""


def load_raw(entry, home):
    """numeric columns as float64, nominal columns as integer codes (-1 = missing), labels as class indices"""
    if entry["openml_id"] is None:
        from sklearn.datasets import load_digits
        b = load_digits()
        return dict(num=b.data.astype(np.float64), cat=np.zeros((len(b.target), 0), np.int32), y=b.target.astype(np.int64), classes=[str(c) for c in range(10)],
                    columns=["pixel_%d" % j for j in range(64)], nominal=[], names=["pixel_%d" % j for j in range(64)], md5=None)
    from sklearn.datasets import fetch_openml
    try:
        b = fetch_openml(data_id=entry["openml_id"], as_frame=True, parser="liac-arff", data_home=home)
    except ValueError as x:                                                  # scikit-learn has already fetched the file a second time
        if "md5" in str(x).lower():
            raise Unusable("the checksum of the downloaded file differs from the official description, also after a second download") from x
        raise
    X, y = b.data, b.target
    X = X.drop(columns=[c for c in entry["drop"] if c in X.columns])
    nominal = [c for c in X.columns if str(X[c].dtype) in ("category", "object", "bool")]
    numeric = [c for c in X.columns if c not in nominal]
    y = y.astype("category")
    cat = np.stack([X[c].astype("category").cat.codes.to_numpy(np.int32) for c in nominal], 1) if nominal else np.zeros((len(X), 0), np.int32)
    num = X[numeric].to_numpy(np.float64) if numeric else np.zeros((len(X), 0))
    codes = y.cat.codes.to_numpy(np.int64)
    used = np.unique(codes)                                                  # categories that are declared but never occur get no index
    if used[0] < 0:
        raise Unusable("missing label")
    return dict(num=num, cat=cat, y=np.searchsorted(used, codes), classes=[str(y.cat.categories[j]) for j in used], columns=numeric, nominal=nominal, names=[str(c) for c in X.columns],
                target=str(y.name), version=int(b.details["version"]), md5=b.details["md5_checksum"])


def cached_file_md5(entry, home):
    """MD5 of the downloaded ARFF file itself, independent of scikit-learn's own check; the file is found by its checksum"""
    hits = []
    for f in (Path(home) / "openml").rglob("*.arff*.gz"):
        h = hashlib.md5()
        with gzip.open(f, "rb") as g:
            for part in iter(lambda: g.read(1 << 20), b""):
                h.update(part)
        hits.append((h.hexdigest(), str(f)))
    return dict(hits)


# ---------------------------------------------------------------------------------------------- groups, splits, noise
def row_groups(num, cat):
    """rows with identical feature values get the same number"""
    a = np.ascontiguousarray(np.concatenate([np.where(num == 0, 0.0, num).view(np.int64), cat.astype(np.int64)], 1))
    return np.unique(a, axis=0, return_inverse=True)[1].reshape(-1)


def group_strata(group, label, k):
    """most frequent label of every group (tie: lower class index) and the size of every group"""
    count = np.zeros((group.max() + 1, k), np.int64)
    np.add.at(count, (group, label), 1)
    return count.argmax(1), count.sum(1)


def grouped_split(group, label, k, share, rng):
    """True = first part. Groups of a stratum enter in random order until the first part holds at least `share` of its rows."""
    stratum, size = group_strata(group, label, k)
    first = np.zeros(len(size), bool)
    for c in range(k):
        g = rng.permutation(np.flatnonzero(stratum == c))
        if len(g):
            before = np.concatenate([[0], np.cumsum(size[g])[:-1]])
            first[g[before * share.denominator < size[g].sum() * share.numerator]] = True
    return first[group]


def nearest_fifth(n):
    """integer nearest to n / 5"""
    return (2 * n + 5) // 10


def symmetric_noise(y, k, rng):
    """{condition: (labels, note)} for 10, 20 and 40 percent. The corrupted rows of a lower rate are part of those of a higher rate and have the same wrong label."""
    n, out = len(y), {}
    size = {s: (2 * s * n + 100) // 200 for s in (10, 20, 40)}               # integer nearest to this share of the rows
    rows = rng.choice(n, size[20], replace=False)                            # in random order
    shift = rng.integers(1, k, size[20])
    more = rng.permutation(np.setdiff1d(np.arange(n), rows))[:size[40] - size[20]]
    rows, shift = np.concatenate([rows, more]), np.concatenate([shift, rng.integers(1, k, len(more))])
    for s, m in size.items():
        z = y.copy()
        z[rows[:m]] = (y[rows[:m]] + shift[:m]) % k
        out["sym%d" % s] = z, dict(kind="symmetric", corrupted=int(m))
    return out


def class_counts(count, order):
    """number of corrupted rows per class for class-dependent noise; count = rows per class, order = random order of the classes"""
    k, n = len(count), int(sum(count))
    one = set(order[:k // 2])
    h = sum(int(count[c]) for c in one)
    swapped = 6 * h < n
    if swapped:
        one = set(order[k // 2:])
        h = n - h
    target = [Fraction(int(count[c]) * n * (3 if c in one else 1), 5 * (n + 2 * h)) for c in range(k)]
    limit = [int(count[c]) * 45 // 100 for c in range(k)]
    got = [int(t) for t in target]                                           # whole part
    left, bound = nearest_fifth(n) - sum(got), False
    for _ in range(left):
        free = [c for c in range(k) if got[c] < limit[c]]
        best = max(free, key=lambda c: (target[c] - got[c], -c))
        bound = bound or best != max(range(k), key=lambda c: (target[c] - got[c], -c))
        got[best] += 1
    if left < 0 or sum(got) != nearest_fifth(n) or any(a > b for a, b in zip(got, limit)):
        raise AssertionError("class-dependent counts do not add up")
    return got, sorted(one), swapped, bound, [float(t) for t in target]


def class_noise(y, k, rng):
    order = [int(c) for c in rng.permutation(k)]
    count = np.bincount(y, minlength=k)
    got, one, swapped, bound, target = class_counts(count, order)
    out = y.copy()
    for c in range(k):
        rows = rng.choice(np.flatnonzero(y == c), got[c], replace=False)
        out[rows] = order[(order.index(c) + 1) % k]
    matrix = np.zeros((k, k), int)
    np.add.at(matrix, (y, out), 1)
    return out, dict(kind="class-dependent", corrupted=int(sum(got)), order=order, high_rate_classes=one, groups_swapped=swapped, limit_active=bound,
                     target=target, transition=matrix.tolist())


# ---------------------------------------------------------------------------------------------- encoding
def fit_encoder(num, cat):
    """learned from the rows on which a network is trained"""
    lo, hi = (num.min(0), num.max(0)) if num.shape[1] else (np.zeros(0), np.zeros(0))
    keep = np.flatnonzero(hi > lo)
    mean, sd = num[:, keep].mean(0), num[:, keep].std(0)
    cats = [np.unique(cat[:, j]) for j in range(cat.shape[1])]
    return dict(keep=keep, mean=mean, sd=sd, cats=[c if len(c) > 1 else c[:0] for c in cats])


def encode(enc, num, cat):
    """single-precision matrix and the number of values that were limited to the interval [-10, 10]"""
    z = (num[:, enc["keep"]] - enc["mean"]) / enc["sd"]
    limited = int((np.abs(z) > LIMIT).sum())
    parts = [np.clip(z, -LIMIT, LIMIT).astype(np.float32)]
    parts += [(cat[:, j][:, None] == c[None, :]).astype(np.float32) for j, c in enumerate(enc["cats"]) if len(c)]
    return np.ascontiguousarray(np.concatenate(parts, 1)), limited


# ---------------------------------------------------------------------------------------------- one data set
def same_as_listed(entry, raw):
    """differences between the loaded file and the frozen list of data sets"""
    found = (len(raw["y"]), len(raw["names"]), len(raw["classes"]))
    wrong = [] if found == (entry["rows"], entry["features"], entry["classes"]) else ["rows, features, classes %s instead of %s" % (found, (entry["rows"], entry["features"], entry["classes"]))]
    if "columns_sha256" in entry and hashlib.sha256("\n".join(raw["names"]).encode()).hexdigest() != entry["columns_sha256"]:
        wrong.append("other columns: %s" % raw["names"])
    for name, field in (("default_target", "target"), ("version", "version"), ("md5", "md5")):
        if name in entry and entry[name] != raw[field]:
            wrong.append("%s %r instead of %r" % (name, raw[field], entry[name]))
    return wrong


def excluded(entry, out, reason):
    """the record of a data set that cannot be used at all"""
    folder = Path(out) / entry["key"]
    folder.mkdir(parents=True, exist_ok=True)
    info = dict(index=entry["index"], key=entry["key"], name=entry["name"], openml_id=entry["openml_id"], role=entry["role"], related_rows=entry["related_rows"], splits=[], problems=[reason])
    write_json(folder / "info.json", info)
    return info


def prepare(entry, raw, out, splits):
    """write <out>/<key>/split<s>_{train,test}.npz and <out>/<key>/info.json"""
    i, k = entry["index"], len(raw["classes"])
    n_all = len(raw["y"])
    problems = same_as_listed(entry, raw)
    finite, nan = np.isfinite(raw["num"]), np.isnan(raw["num"])                # every numeric input, before the sample is drawn
    missing, infinite = int(nan.sum() + (raw["cat"] < 0).sum()), int((~finite & ~nan).sum())
    if missing and entry["role"] == "new" or nan.any():                       # a missing nominal value is allowed in a development set (Adult)
        problems.append("%d missing values" % missing)
    if infinite:
        problems.append("%d infinite values" % infinite)
    keep = np.arange(n_all)
    if n_all > ROW_LIMIT:
        keep = np.sort(np.random.default_rng(seed("sample", i)).choice(n_all, ROW_LIMIT, replace=False))
    num, cat, y = raw["num"][keep], raw["cat"][keep], raw["y"][keep]
    group = row_groups(num, cat)
    size = np.bincount(group)
    mixed = group_strata(group, y, k)
    purity = np.zeros(len(size), np.int64)
    np.maximum.at(purity, group, np.bincount(group * k + y, minlength=len(size) * k)[group * k + y])
    folder = Path(out) / entry["key"]
    folder.mkdir(parents=True, exist_ok=True)
    info = dict(index=i, key=entry["key"], name=entry["name"], openml_id=entry["openml_id"], role=entry["role"], related_rows=entry["related_rows"], classes=raw["classes"], columns=raw["names"],
                rows_source=n_all, rows=len(y), numeric=raw["num"].shape[1], nominal=raw["cat"].shape[1], missing=missing, class_rows=np.bincount(y, minlength=k).tolist(),
                groups=len(size), rows_in_repeated_groups=int(size[size > 1].sum()), largest_group=int(size.max()), groups_with_two_labels=int((purity < mixed[1]).sum()), splits=[])
    for s in range(splits):
        tr = grouped_split(group, y, k, Fraction(7, 10), np.random.default_rng(seed("outer", i, s)))
        ytr, gtr = y[tr], np.unique(group[tr], return_inverse=True)[1].reshape(-1)
        arrays, noise = dict(num=num[tr], cat=cat[tr], y=ytr, row=keep[tr], group=group[tr]), {}
        symmetric = symmetric_noise(ytr, k, np.random.default_rng(seed("noise", i, s)))
        for c in CONDITIONS:
            if c == "clean":
                yo, note = ytr.copy(), dict(kind="none", corrupted=0)
            elif c in symmetric:
                yo, note = symmetric[c]
            else:
                yo, note = class_noise(ytr, k, np.random.default_rng(seed("noise", i, s, cls=True)))
            inner = grouped_split(gtr, yo, k, Fraction(4, 5), np.random.default_rng(seed("inner", i, s)))
            arrays["y_" + c], arrays["inner_" + c] = yo, inner
            width = encode(fit_encoder(num[tr][inner], cat[tr][inner]), num[tr][:2], cat[tr][:2])[0].shape[1]
            if width < 2:
                problems.append("split %d %s: fewer than two usable columns in the inner training part" % (s, c))
            note.update(inner_rows=int(inner.sum()), changed=int((yo != ytr).sum()), changed_inner=int((yo != ytr)[inner].sum()), inner_inputs=width)
            noise[c] = note
            for part, lab in (("inner training", yo[inner]), ("validation", yo[~inner])):
                if len(np.unique(lab)) < k:
                    problems.append("split %d %s: a class is missing in the %s part" % (s, c, part))
        if len(np.unique(y[~tr])) < k or len(np.unique(ytr)) < k:
            problems.append("split %d: a class is missing in the training or test part" % s)
        if set(group[tr]) & set(group[~tr]):
            raise AssertionError("a group is in both parts")
        write_npz(folder / ("split%d_train.npz" % s), **arrays)
        write_npz(folder / ("split%d_test.npz" % s), num=num[~tr], cat=cat[~tr], y=y[~tr], row=keep[~tr])
        enc = fit_encoder(num[tr], cat[tr])
        width = encode(enc, num[tr][:2], cat[tr][:2])[0].shape[1]
        if width < 2:
            problems.append("split %d: fewer than two usable columns" % s)
        limited = [encode(enc, num[m], cat[m])[1] for m in (tr, ~tr)]
        info["splits"].append(dict(split=s, train=int(tr.sum()), test=int((~tr).sum()), steps=-(-int(tr.sum()) // 128), inputs=width, limited_train=limited[0], limited_test=limited[1], noise=noise,
                                   train_sha256=sha(folder / ("split%d_train.npz" % s)), test_sha256=sha(folder / ("split%d_test.npz" % s))))
    info["problems"] = problems
    write_json(folder / "info.json", info)
    return info


def main():
    a = argparse.ArgumentParser(description="prepare the data sets of F06-MC-010")
    a.add_argument("--config", required=True)
    a.add_argument("--out", required=True, help="new folder")
    a.add_argument("--role", choices=("development", "new"), required=True)
    a.add_argument("--home", default=None, help="scikit-learn data folder")
    a.add_argument("--freeze", help="lock record of the protocol; needed for the new data sets")
    a.add_argument("--lock-sha256", help="published digest of the lock record; needed for the new data sets")
    a = a.parse_args()
    if a.role == "new":                                                      # before any download or file read of the new data
        import verify
        faults = (["no lock record was given"] if not a.freeze else ["the published digest of the lock record was not given"] if not a.lock_sha256
                  else verify.frozen(a.freeze, [a.config], a.lock_sha256))
        if faults:
            sys.exit("The protocol is not locked: %s. The new data sets must not be opened." % "; ".join(faults))
    from sklearn.datasets import get_data_home
    home, out, md5, bad = a.home or get_data_home(), Path(a.out), {}, 0
    if (out / "MANIFEST.json").exists():
        sys.exit("this folder is already closed")
    for e in json.loads(Path(a.config).read_text(encoding="utf-8")):
        if e["role"] != a.role:
            continue
        try:
            raw = load_raw(e, home)
            if raw["md5"]:
                md5 = md5 if raw["md5"] in md5 else cached_file_md5(e, home)
                if raw["md5"] not in md5:
                    raise Unusable("no downloaded file has the checksum of the official description")
            info = prepare(e, raw, out, 3 if a.role == "new" else 1)
        except Unusable as x:
            info = excluded(e, out, str(x))
        bad += bool(info["problems"])
        if not info["splits"]:
            print("%-9s EXCLUDED  %s" % (e["key"], "; ".join(info["problems"])), flush=True)
            continue
        f = info["splits"][0]
        print("%-9s rows %6d -> %5d  num %3d nominal %3d inputs %3d classes %2d  train %5d test %4d steps %3d  repeated %5d largest %4d  limited %d/%d  %s"
              % (e["key"], info["rows_source"], info["rows"], info["numeric"], info["nominal"], f["inputs"], len(info["classes"]), f["train"], f["test"], f["steps"],
                 info["rows_in_repeated_groups"], info["largest_group"], f["limited_train"], f["limited_test"], "; ".join(info["problems"])), flush=True)
    files = {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob("*")) if p.is_file()}
    locked = dict(lock_sha256=a.lock_sha256, prepared_at=datetime.datetime.now().astimezone().isoformat(timespec="seconds")) if a.role == "new" else {}
    write_json(out / "MANIFEST.json", dict(role=a.role, config_sha256=sha(a.config), files=files, **locked))
    print("%d files, %d data sets with a recorded exclusion" % (len(files), bad))
    sys.exit(0)


if __name__ == "__main__":
    main()
