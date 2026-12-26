"""F06-MC-010 Part B: check and store CIFAR-10 and the CIFAR-10N labels (protocol Section 15).

  python cifar/cifar_data.py --images <cifar-10-python.tar.gz> --labels <CIFAR-10_human.pt> --out <new folder> --freeze <LOCK.json> --lock-sha256 <digest>
  python cifar/cifar_data.py ... --trial      (without a lock record, for tests; such a folder never holds the data of the main run)

Sources: https://www.cs.toronto.edu/~kriz/cifar-10-python.tar.gz (the page of the data set gives the MD5 checksum used here) and the file
data/CIFAR-10_human.pt of the repository UCSC-REAL/cifar-10-100n (labels under CC BY-NC 4.0; they are not redistributed).

The main run needs the lock record and its published digest; both are checked before either file is read, and MANIFEST.json names the
digest and the time of the preparation.

Files: train.npz (images), labels.npz (label vectors of the conditions, marks of the held-out images), test.npz (opened only by
cifar_score.py), MANIFEST.json (checksums and checks). Nothing is written if a check fails.
"""
import argparse
import codecs
import datetime
import hashlib
import io
import pickle
import sys
import tarfile
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
import data as D

MD5 = "c58f30108f718f92721af3b95e74349a"
PROGRAMS = ("cifar_data.py", "cifar_train.py", "cifar_plan.py", "cifar_run.py", "cifar_score.py", "cifar_analyze.py")      # as in cifar_run.py: they must be in the lock record
CONDITIONS = {"clean": "clean_label", "random1": "random_label1", "worst": "worse_label"}
WRONG = {"clean": 0.0, "random1": .1723, "worst": .4021}                      # published shares of wrong labels
HELD_SEED, HELD = 565000, .1


class Careful(pickle.Unpickler):
    """reads arrays, numbers and lists only"""
    def find_class(self, module, name):
        if module in ("numpy.core.multiarray", "numpy._core.multiarray") and name == "_reconstruct":
            return np.empty(0).__reduce__()[0]
        if (module, name) in (("numpy", "ndarray"), ("numpy", "dtype")):
            return getattr(np, name)
        if (module, name) == ("_codecs", "encode"):                           # text to bytes, used by newer versions of Python
            return codecs.encode
        raise pickle.UnpicklingError("not allowed in a data file: %s.%s" % (module, name))


def read_images(path, md5=MD5):
    raw = Path(path).read_bytes()
    if hashlib.md5(raw).hexdigest() != md5:
        raise SystemExit("the image archive does not have the published checksum")
    parts = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as t:
        for m in t.getmembers():
            name = m.name.split("/")[-1]
            if m.isfile() and (name.startswith("data_batch_") or name == "test_batch"):
                x = Careful(io.BytesIO(t.extractfile(m).read()), encoding="bytes").load()
                parts[name] = np.asarray(x[b"data"], dtype=np.uint8).reshape(-1, 3, 32, 32), np.asarray(x[b"labels"], dtype=np.int64)
    train = [parts["data_batch_%d" % i] for i in range(1, 6)]
    return np.concatenate([x for x, _ in train]), np.concatenate([y for _, y in train]), *parts["test_batch"]


def read_labels(path):
    make = np.empty(0).__reduce__()[0]                                       # the file may come from a version of numpy with other module names
    allowed = [make, (make, "numpy.core.multiarray._reconstruct"), np.ndarray, np.dtype] + [type(np.dtype(t)) for t in (np.int64, np.int32, np.uint8, np.int8, np.float64)]
    with torch.serialization.safe_globals(allowed):
        x = torch.load(path, map_location="cpu", weights_only=True)
    return {c: np.asarray(x[name]).astype(np.int64).ravel() for c, name in CONDITIONS.items()}


def held_out(y, k):
    """marks of the held-out images: the same share of every observed class"""
    mark, rng = np.zeros(len(y), dtype=bool), np.random.default_rng(HELD_SEED)
    for c in range(k):
        rows = np.flatnonzero(y == c)
        mark[rng.permutation(rows)[:round(HELD * len(rows))]] = True
    return mark


def check(y, labels, wrong=WRONG, tolerance=5e-5):
    """the clean labels of CIFAR-10N must equal the labels of the images exactly; the shares of wrong labels of the other conditions must
    equal the published ones, which have two decimals in percent (tolerance: half a unit of the last digit, .00005 as a share).

    version 8: the tolerance is the one the protocol names, .00005 (version 7 had .000051). On the 50,000 images both accept
    the same counts: a share is a multiple of .00002 and the published shares (.1723 = 8,615 images, .4021 = 20,105) lie on that grid, so a
    difference is 0, .00002, .00004 (accepted by both) or at least .00006 (refused by both); .00005 itself cannot occur."""
    faults = []
    for c, v in labels.items():
        if v.shape != y.shape or v.min() < 0 or v.max() > y.max():
            faults.append("%s: wrong length or label" % c)
        elif c == "clean" and not np.array_equal(v, y):
            faults.append("clean: %d labels differ from the labels of the images" % int((v != y).sum()))
        elif abs(float((v != y).mean()) - wrong[c]) > tolerance:
            faults.append("%s: %.4f of the labels differ from the labels of the images, expected %.4f" % (c, (v != y).mean(), wrong[c]))
    return faults


def store(out, x, y, xt, yt, labels, sources, lock=None):
    """lock: published digest of the lock record of the main run; MANIFEST.json then names it and the time of the preparation"""
    out = Path(out)
    out.mkdir(parents=True)
    k = int(y.max()) + 1
    np.savez(out / "train.npz", x=x)
    np.savez(out / "labels.npz", truth=y, **labels, **{"held_" + c: held_out(v, k) for c, v in labels.items()})
    np.savez(out / "test.npz", x=xt, y=yt)
    v = x.reshape(len(x), x.shape[1], -1).astype(np.float64) / 255
    locked = {} if lock is None else dict(lock_sha256=lock, prepared_at=datetime.datetime.now().astimezone().isoformat(timespec="seconds"))
    D.write_json(out / "MANIFEST.json", dict(files={n: D.sha(out / n) for n in ("train.npz", "labels.npz", "test.npz")}, sources=sources, train_images=len(x), test_images=len(xt), classes=k,
                                             wrong_labels={c: float((v != y).mean()) for c, v in labels.items()}, held_out={c: int(held_out(v, k).sum()) for c, v in labels.items()},
                                             mean=v.mean((0, 2)).tolist(), sd=np.sqrt((v ** 2).mean((0, 2)) - v.mean((0, 2)) ** 2).tolist(), **locked))


def lock_faults(freeze, lock_sha256):
    """version 9: the complete check of the lock record before any CIFAR input is read or hashed: its published digest, its
    change ID, the locked protocol inside it, every listed file unchanged, and every program of Part A (src/*.py) and of this preparation
    listed (verify.frozen, the reader that every program of the version uses). jobs/cifarprep7.slurm calls this function in its container
    before it hashes the two input files, and main() calls it before it opens them. [] if the record is accepted"""
    import verify as V
    if not freeze or not lock_sha256:
        return ["the lock record and its published digest are needed (--freeze, --lock-sha256)"]
    return V.frozen(freeze, [HERE / n for n in PROGRAMS], lock_sha256)


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    for n in ("images", "labels", "out"):
        a.add_argument("--" + n, required=True)
    a.add_argument("--freeze", help="lock record of the protocol; needed for the main run")
    a.add_argument("--lock-sha256", help="published digest of the lock record; needed with --freeze")
    a.add_argument("--trial", action="store_true", help="without a lock record, for tests")
    a = a.parse_args()
    if bool(a.freeze) == a.trial:
        print("give either --freeze with --lock-sha256 (main run) or --trial")
        return 4
    if a.freeze:                                                             # before either file of the data is read
        faults = ["the published digest of the lock record was not given"] if not a.lock_sha256 else lock_faults(a.freeze, a.lock_sha256)
        if faults:
            print("The protocol is not locked; the data are not opened:\n  " + "\n  ".join(faults))
            return 4
    x, y, xt, yt = read_images(a.images)
    labels = read_labels(a.labels)
    faults = check(y, labels)
    if x.shape != (50000, 3, 32, 32) or xt.shape != (10000, 3, 32, 32) or (np.bincount(y) != 5000).any() or (np.bincount(yt) != 1000).any():
        faults.append("the images do not have the expected number and size")
    if faults:
        print("The data are not used:\n  " + "\n  ".join(faults))
        return 4
    store(a.out, x, y, xt, yt, labels, {Path(p).name: D.sha(p) for p in (a.images, a.labels)}, a.lock_sha256 if a.freeze else None)
    print((Path(a.out) / "MANIFEST.json").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
