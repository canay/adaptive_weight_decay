"""F06-MC-010, Part C, second analysis: reads the units of the repeats and the archived runs, checks them and measures every run.

The format of a unit was read from the program that writes it (protocol_code/repeats/repeat.py). A failed check raises an AssertionError.
"""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

import calib_c as C

SETS = ("adult", "bank", "digits", "phoneme", "spambase", "qsar", "waveform", "mfeat", "satimage")
ONLINE = ("none", "fixed1", "ctrlA", "ctrlB", "adadecay", "awd", "swd", "cwd")
SEARCHED = ("fixed1", "ctrlA", "ctrlB", "adadecay", "awd", "swd", "cwd", "cpr_native", "cpr_all", "none")
GRID = (0., .01, .1, 1., 3., 10., 30.)

FACTORIAL_CELLS = "experiments/2026-09-04_equal_update_budget_factorial/verified_main/outputs/main/cells"
SEARCH_CELLS = "experiments/2026-09-04_method_specific_search/outputs/main/cells"
SELECTION = "experiments/2026-09-04_method_specific_search/outputs/main/SELECTION.json"
TABLE_RUNS = "results/audit_rerun_20260623/runs"
BREADTH_TABLE = "results/q1_suite_20260625/q1_raw.csv"
STRONG_RUNS = "experiments/2026-08-26_locked_confirmatory_matrix/outputs/main/runs"
FASHION_RUNS = "experiments/2026-08-26_fashion_mnist_layer/outputs/main/runs"
STREAM_RUNS = "results/streaming_drift_20260623/runs"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def expected_units():
    names = ["factorial__%s__%s__n%d" % (d, s, n) for d in SETS for s in ("full", "half") for n in (0, 20)] + ["search__%s__n%d" % (d, n) for d in SETS for n in (0, 20)]
    names += ["table__" + t for t in ("adult_full", "bank_full", "digits_full", "bank_n20", "digits_n20")] + ["fashion__fashion_full", "fashion__fashion_n20"]
    return names + ["adult__safe", "adult__old", "stream__safe", "stream__old"]


# ---------------------------------------------------------------------------------------------------------------------- repeated runs

def share_ok(x):
    return x is None or 0. <= x <= 1.


def stored_values(r):
    """test accuracy, calibration error and training accuracy as the archived program returned them (single precision, written as a double)"""
    q = r["result"]
    first = lambda *names: next((q[n] for n in names if n in q), None)
    return dict(stored_acc=first("test_acc", "accuracy", "prequential_acc"), stored_ece=first("test_ece", "ece"), stored_train_acc=first("train_acc", "train_accuracy"),
                stored_gap=first("gap"), stored_nll=first("test_loss", "nll"))


def describe(r, unit):
    """the names that identify a run, from its own settings"""
    s, src = r["setting"], r["source"]
    if src == "factorial":
        return dict(set=s["dataset"], size=s["size"], noise=round(100 * s["noise"]), arm=s["arm"], control=s["control"], seed=s["seed"])
    if src in ("development", "archived_choice", "own_choice"):
        return dict(set=s["dataset"], noise=round(100 * s["noise"]), arm=s["arm"], phase=s["phase"], hp=s["hp"], hp_index=s["hp"]["index"], seed=s["seed"])
    if src == "stream":
        return dict(task=s["stream"], arm=s["method"], lam0=s["lam0"], seed=r["seed"])
    return dict(task=s["task"], arm=s["method"], lam0=s.get("lam0"), lr=s.get("lr"), seed=r["seed"], scaling=unit.split("__")[1] if unit.startswith("adult__") else None)


def parts_expected(r, usable):
    if not usable or r["source"] == "stream":
        return set()
    if r["source"] == "development":
        return {"held"}
    if r["source"] == "breadth" and r["arm"] == "valtuned":
        return {"test"} | {"held_%g" % g for g in GRID}
    return {"test", "train"}


def measure_unit(folder):
    """every run of a unit with its identity, its stored values and the measures computed here from its logits"""
    folder = Path(folder)
    unit, raw = folder.name, {n: (folder / n).read_bytes() for n in ("runs.jsonl", "info.json", "done.json")}
    done, info = json.loads(raw["done.json"]), json.loads(raw["info.json"])
    files = {n: digest(b) for n, b in raw.items()}
    files["arrays.npz"] = digest((folder / "arrays.npz").read_bytes())
    assert set(done) == {"runs.jsonl", "arrays.npz", "info.json"} and all(files[n] == h for n, h in done.items()), unit + ": a file differs from done.json"
    rows = [json.loads(x) for x in raw["runs.jsonl"].decode("utf-8").splitlines()]
    assert info["unit"] == unit and info["complete"] is True and info["runs"] == len(rows), unit + ": name, completeness or number of runs"
    assert len({r["id"] for r in rows}) == len(rows) and len({(r["source"], r["key"]) for r in rows}) == len(rows), unit + ": a run appears twice"
    out, held_of, single_precision_equal = [], {}, 0
    with np.load(folder / "arrays.npz") as z:
        labels = {n: z[n] for n in z.files if not (n[0] == "r" and n[1:5].isdigit())}
        used = set()
        for r in rows:
            q = r["result"]
            usable = q is not None and not q.get("diverged") and r.get("status", "COMPLETE") == "COMPLETE"
            assert set(r["logits"]) == parts_expected(r, usable), "%s %s: parts of the logits" % (unit, r["id"])
            x = dict(unit=unit, id=r["id"], key=r["key"], source=r["source"], usable=usable, **describe(r, unit))
            assert x["arm"] == r["arm"] and x["seed"] == r["seed"], "%s %s: setting and record differ" % (unit, r["id"])
            if "hashes" in r:
                x.update(final_hash=r["hashes"]["parameter_sha256"], start_hash=r["hashes"]["initial_parameters_sha256"], batch_hash=r["hashes"]["minibatches_sha256"])
            if usable:
                x.update(stored_values(r))
                assert all(isinstance(x[n], float) and np.isfinite(x[n]) for n in ("stored_acc",)) and share_ok(x["stored_acc"]) and share_ok(x["stored_ece"]) and share_ok(x["stored_train_acc"])
            a = {}
            for part, p in r["logits"].items():
                used.add(p["array"])
                a[part] = z[p["array"]]
                y = labels[p["observed"]]
                assert a[part].dtype == np.float32 and a[part].ndim == 2 and len(a[part]) == len(y) and np.isfinite(a[part]).all(), "%s %s %s: form of the logits" % (unit, r["id"], part)
                assert y.min() >= 0 and y.max() < a[part].shape[1], "%s %s %s: labels" % (unit, r["id"], part)
            if "test" in a:
                p = r["logits"]["test"]
                x.update(C.test_measures(a["test"], labels[p["observed"]]))
                assert abs(x["acc"] - x["stored_acc"]) < 1e-6, "%s %s: stored accuracy and logits differ" % (unit, r["id"])
                single_precision_equal += x["stored_acc"] == float(np.float32(x["acc"]))
                if "reached" in p:
                    reached = labels[p["reached"]]
                    x["reached_rows"] = int(reached.sum())
                    x["correct_not_reached"] = int((a["test"].argmax(axis=1) == labels[p["observed"]])[~reached].sum())
            if "train" in a:
                p = r["logits"]["train"]
                x.update(C.training_measures(a["train"], labels[p["observed"]], labels[p["clean"]], x["acc"]))
                assert abs(x["train_agree"] - x["stored_train_acc"]) < 1e-6, "%s %s: stored training accuracy and logits differ" % (unit, r["id"])
            if r["source"] == "development" and usable:
                p = r["logits"]["held"]
                y, clean = labels[p["observed"]], labels[p["clean"]]
                guess = a["held"].argmax(axis=1)
                x.update(held_n=len(y), held_correct=int((guess == y).sum()), held_correct_clean=int((guess == clean).sum()), held_wrong_share=float((y != clean).mean()))
                assert abs(x["held_correct"] / len(y) - x["stored_acc"]) < 1e-6, "%s %s: stored held-out accuracy and logits differ" % (unit, r["id"])
                single_precision_equal += x["stored_acc"] == float(np.float32(x["held_correct"] / len(y)))
                held_of[x["arm"], x["hp_index"]] = (a["held"], y, clean)
            for n in ("acc", "conf", "ece", "ece_cross", "ece_all", "conf_cross", "wrong_share", "train_agree", "train_agree_correct_rows", "train_agree_wrong_rows", "train_true_wrong_rows"):
                assert share_ok(x.get(n)), "%s %s: %s is not a share" % (unit, r["id"], n)
            out.append(x)
        for r, x in zip(rows, out):                                           # temperatures fitted on the held-out rows of the development run with the same arm and settings
            if r["source"] in ("archived_choice", "own_choice") and x["usable"]:
                key = (x["arm"], x["hp_index"])
                twin = [d for d in out if d["source"] == "development" and (d["arm"], d["hp_index"]) == key]
                assert len(twin) == 1 and twin[0]["hp"] == x["hp"], "%s %s: development run" % (unit, r["id"])
                x["held_missing"] = key not in held_of
                if key in held_of:
                    held, y, clean = held_of[key]
                    test, p = z[r["logits"]["test"]["array"]], r["logits"]["test"]
                    for name, target in (("held_observed", y), ("held_clean", clean)):
                        beta = C.best_beta(*C.shifted(held, target))
                        e, l = C.with_temperature(test, labels[p["observed"]], beta)
                        x.update({"t_" + name: C.temperature(beta), "ece_" + name: e, "nll_" + name: l})
        assert used == set(z.files) - set(labels), unit + ": an array belongs to no run"
    return dict(unit=unit, info=info, files=files, runs=out, single_precision_equal=single_precision_equal)


# ---------------------------------------------------------------------------------------------------------------------- archived runs

class Archive:
    """reads files below the archive and compares each with the list of checksums (partc/FILES.sha256, paths P/...)"""

    def __init__(self, root, checksums):
        self.root, self.read = Path(root), 0
        self.known = {}
        for line in Path(checksums).read_text(encoding="utf-8").splitlines():
            h, name = line.split(None, 1)
            self.known[name.lstrip("*")] = h

    def bytes(self, name):
        data = (self.root / name).read_bytes()
        assert digest(data) == self.known["P/" + name], "archived file differs from its checksum: " + name
        self.read += 1
        return data

    def json(self, name):
        return json.loads(self.bytes(name).decode("utf-8-sig"))

    def names(self, folder, start=""):
        return sorted(n[len("P/" + folder) + 1:] for n in self.known if n.startswith("P/" + folder + "/" + start) and n.endswith(".json") and "/" not in n[len("P/" + folder) + 1:])


def archived_cell(job):
    """one archived run of the factorial or the search experiment"""
    root, name, known = job
    data = (Path(root) / name).read_bytes()
    assert digest(data) == known, "archived file differs from its checksum: " + name
    p = json.loads(data.decode("utf-8-sig"))
    c, key = p["cell"], Path(name).stem
    x = dict(key=key, status=p["status"], set=c["dataset"], noise=round(100 * c["noise"]), arm=c["arm"], seed=c["seed"], final_hash=p["parameter_sha256"], start_hash=p["initial_parameters_sha256"], batch_hash=p["minibatches_sha256"])
    if "metrics" in p:
        x.update(phase=c["phase"], hp=c["hp"], hp_index=c["hp"]["index"], n=p["data"]["n_evaluation"])
        q = p["metrics"]
        assert key == "%s__n%d__%s__%s__i%d__s%d" % (x["set"], x["noise"], x["phase"], x["arm"], x["hp_index"], x["seed"])
        if p["status"] == "COMPLETE":
            x.update(stored_acc=q["accuracy"], stored_ece=q["ece"], stored_nll=q["nll"], stored_train_acc=q["train_accuracy"])
    else:
        x.update(size=c["size"], control=c["control"], n=p["data"]["n_test"])
        q = p["row"]
        assert key == "%s__%s__n%d__%s__%s__s%d" % (x["set"], x["size"], x["noise"], x["arm"], x["control"], x["seed"])
        assert p["status"] == "COMPLETE" and not q.get("diverged")
        x.update(stored_acc=q["test_acc"], stored_ece=q["test_ece"], stored_nll=q["test_loss"], stored_train_acc=q["train_acc"])
    if "stored_acc" in x:
        x["correct"] = round(x["stored_acc"] * x["n"])
        assert abs(x["correct"] / x["n"] - x["stored_acc"]) < 1e-6 and share_ok(x["stored_acc"]) and share_ok(x["stored_ece"])
    return x


def number(text):
    return None if text == "" else float(text)


def archived_tables(archive):
    """the archived runs of D5 and D6: key (source, key of the repeat) -> stored values"""
    out = {}

    def add(source, key, row):
        assert (source, key) not in out, "archived run appears twice: %s %s" % (source, key)
        assert not row.get("diverged"), "an archived run diverged: %s %s" % (source, key)
        out[source, key] = dict(stored_acc=row["test_acc"], stored_ece=row["test_ece"], stored_train_acc=row.get("train_acc"), stored_gap=row.get("gap"), seed=int(row["seed"]))

    for n in archive.names(TABLE_RUNS):
        add("table", n[:-5], archive.json(TABLE_RUNS + "/" + n)["row"])
    names = {}
    for row in csv.DictReader(archive.bytes(BREADTH_TABLE).decode("utf-8-sig").splitlines()):
        assert row["diverged"] == "False"
        lam0, seed = float(row["lam0"]), int(row["seed"])
        x = dict(test_acc=number(row["test_acc"]), test_ece=number(row["test_ece"]), train_acc=number(row["train_acc"]), gap=number(row["gap"]), seed=seed)
        key = ("%s__%s__l%s__s%d" % (row["name"], row["method"], lam0, seed)).replace(".", "p").replace("-", "m")
        add("breadth", key, x)
        if row["name"].startswith("fashion") and row["method"] == "fixed":    # the repeat names these runs <task>__fixed_<constant>__s<seed>
            names["%s__fixed_%g__s%d" % (row["name"], lam0, seed)] = key
    out["fashion_names"] = names
    for n in archive.names(STRONG_RUNS):
        add("strong", n[:-5], archive.json(STRONG_RUNS + "/" + n)["row"])
    for n in archive.names(FASHION_RUNS):
        add("fashion", n[:-5], archive.json(FASHION_RUNS + "/" + n)["row"])
    for n in archive.names(STREAM_RUNS, "electricity__"):
        row = archive.json(STREAM_RUNS + "/" + n)["row"]
        out["stream", n[:-5]] = dict(stored_acc=row["prequential_acc"], seed=row["seed"], arm=row["method"], lam0=row["lam0"], task=row["stream"], windows=row["n_windows"])
    return out
