"""F06-MC-010, Part B, second analysis: reading a finished run folder, its published scores and its labels, and the checks of every run record.

Read: start.json, runs/*/record.json, published/*.json, units/*.jsonl and the folder names of runs/ and work/ of the run folder; decisions.json,
decisions.sha256, scores.npz and two checksums of scores.json of the scores; labels.npz and the labels in test.npz of the data. The stored networks,
the images, the measures of the first program and its tables are not read."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np

import measures_b as M
import plan_b as P

FILES = ("decisions.json", "decisions.sha256", "scores.json", "scores.npz")
PROTOCOL = dict(lr=.001, batch=128, epochs=100, classes=10, width=64, blocks=[2, 2, 2, 2], amp=True)      # Section 15; asked of a run folder with a lock record
WRONG = {"clean": 0.0, "random1": .1723, "worst": .4021}                                                      # published shares, two decimals in percent


class Refused(Exception):
    """the folder is not ready for the analysis; nothing is written"""


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def close(a, b, rel=1e-9, least=1e-15):
    """equal, or two numbers within a relative 1e-9"""
    return a == b or a is not None and b is not None and math.isclose(a, b, rel_tol=rel, abs_tol=least)


# ------------------------------------------------------------------------------------------------ files
def published_scores(scores):
    """checksums of the published files of the scores. Refused if the folder is missing or incomplete, or if no publication record beside it
    (<scores>.attempts/publication_NN.json, written when the scoring had checked and published them) names exactly these files"""
    scores = Path(scores)
    lost = [n for n in FILES if not (scores / n).is_file()]
    if lost:
        raise Refused("the scores are not published: %s misses %s" % (scores, ", ".join(lost)))
    records = sorted(Path(str(scores) + ".attempts").glob("publication_*.json"))
    have = {p.name: sha(p) for p in sorted(scores.iterdir()) if p.is_file()}
    if not any(load(r).get("files") == have for r in records):
        raise Refused("the scores are not published: no publication record beside %s names exactly its files (%d records)" % (scores, len(records)))
    return have


def data_folder(roots, manifest):
    """the folder whose MANIFEST.json is the data record of the start of the run folder"""
    seen = [p.parent for root in roots for p in [Path(root) / "MANIFEST.json"] + sorted(Path(root).glob("*/MANIFEST.json")) if p.is_file()]
    hits = [d for d in seen if load(d / "MANIFEST.json") == manifest]
    if not hits:
        raise Refused("no data folder below %s belongs to the run folder" % ", ".join(map(str, roots)))
    return hits[0]


class Folder:
    """everything the analysis reads. faults: what is wrong with it (then no number is given); checks: number of checks made"""

    def __init__(self, run, scores, roots):
        self.run, self.scores, self.faults, self.checks, self.inputs = Path(run), Path(scores), [], 0, {}
        if not (self.run / "start.json").is_file():
            raise Refused("%s has no start.json" % self.run)
        have = published_scores(self.scores)
        self.inputs.update({"%s/%s" % (self.scores.name, n): h for n, h in have.items()})
        self.start, self.start_sha = load(self.run / "start.json"), sha(self.run / "start.json")
        self.inputs["%s/start.json" % self.run.name] = self.start_sha
        self.config, self.manifest, self.main = self.start["config"], self.start["data"], self.start["role"] == "main"
        self.decisions = load(self.scores / "decisions.json")
        self.conditions = list(self.decisions["conditions"])
        named = load(self.scores / "scores.json")
        self.want((self.scores / "decisions.sha256").read_text(encoding="utf-8").strip() == have["decisions.json"], "decisions.sha256 does not name decisions.json")
        self.want((named.get("decisions"), named.get("arrays")) == (have["decisions.json"], have["scores.npz"]), "scores.json does not name decisions.json and scores.npz")
        self.want(self.decisions["start"] == self.start_sha, "the decisions belong to another start of the run folder")
        self.want(self.conditions == list(self.start["conditions"]), "the decisions and the start of the run folder name other conditions")
        self.arrays = np.load(self.scores / "scores.npz")
        self.read_labels(data_folder(roots, self.manifest))
        self.read_records()
        self.read_log()

    def want(self, true, text):
        self.checks += 1
        if not true:
            self.faults.append(text)

    # -------------------------------------------------------------------------------- labels
    def read_labels(self, data):
        self.data, m = data, self.manifest
        for n in ("labels.npz", "test.npz"):
            h = self.inputs["%s/%s" % (data.name, n)] = sha(data / n)
            self.want(h == m["files"][n], "%s differs from the manifest of the data" % n)
        with np.load(data / "test.npz") as z:
            self.y = z["y"].astype(np.int64)
        with np.load(data / "labels.npz") as z:
            self.truth, self.labels, self.held = z["truth"], {c: z[c] for c in self.conditions}, {c: z["held_" + c] for c in self.conditions}
        k, n = m["classes"], len(self.truth)
        self.want(np.array_equal(self.arrays["y"], self.y) and np.array_equal(self.arrays["labels_truth"], self.truth)
                  and all(np.array_equal(self.arrays["labels_" + c], v) for c, v in self.labels.items()),
                  "the labels of the scores differ from those of the data folder")
        self.want(n == m["train_images"] and len(self.y) == m["test_images"], "the numbers of images differ from the manifest")
        for c, v in self.labels.items():
            share, held = float((v != self.truth).mean()), self.held[c]
            self.want(v.shape == self.truth.shape and v.min() >= 0 and v.max() < k and close(share, m["wrong_labels"][c]),
                      "%s: labels out of range or another share of wrong labels" % c)
            self.want(all(int(held[v == j].sum()) == round(.1 * int((v == j).sum())) for j in range(k)) and int(held.sum()) == m["held_out"][c],
                      "%s: the held-out part is not a tenth of every observed class" % c)
            if self.main:
                self.want(abs(share - WRONG[c]) <= 5e-5, "%s: %.5f of the labels are wrong, published %.4f" % (c, share, WRONG[c]))
        if self.main:
            self.want((n, len(self.y), k) == (50000, 10000, 10) and (np.bincount(self.truth) == 5000).all() and (np.bincount(self.y) == 1000).all(),
                      "the data are not CIFAR-10")
            self.want({n: self.config.get(n) for n in PROTOCOL} == PROTOCOL, "the settings of the run folder are not those of the protocol")

    # -------------------------------------------------------------------------------- run records
    def read_records(self):
        self.records, c = {}, self.config
        self.steps = {("all", k): math.ceil(len(self.truth) / c["batch"]) for k in self.conditions}
        self.steps.update({("inner", k): math.ceil(int((~self.held[k]).sum()) / c["batch"]) for k in self.conditions})
        self.eta = {n: M.rates(c["lr"], n, c["epochs"]) for n in set(self.steps.values())}
        for n, eta in self.eta.items():                                     # known sums: the cosines over t = 0 to T - 1 add up to 1, their squares to T / 2
            total, lr = n * c["epochs"], c["lr"]
            self.want(close(math.fsum(eta.ravel()), lr * (total + 1) / 2, 1e-12) and close(math.fsum((eta ** 2).ravel()), lr ** 2 * (1.5 * total + 2) / 4, 1e-12),
                      "the learning rates of %d steps do not have the known sums" % total)
        for folder in sorted((self.run / "runs").iterdir()):
            path, name = folder / "record.json", folder.name
            if not path.is_file():
                self.want(False, "%s: no record" % name)
                continue
            r, h = load(path), sha(path)
            self.inputs["%s/runs/%s/record.json" % (self.run.name, name)] = h
            digest = self.run / "published" / (name + ".json")
            self.want(digest.is_file() and load(digest)["files"].get("record.json") == h, "%s: the record differs from its publication digest" % name)
            self.want((self.decisions["runs"].get(name) or {}).get("record", h) == h, "%s: the record differs from the one that was scored" % name)
            self.records[name] = r
            self.check_record(name, r)
        self.want(set(self.decisions["runs"]) <= set(self.records), "a scored run has no record")
        settings = [json.dumps([r["condition"], r["part"], r["seed"], r["spec"]], sort_keys=True) for r in self.records.values()]
        self.want(len(set(settings)) == len(settings), "two runs have the same settings")

    def check_record(self, name, r):
        """the record against the protocol, its own trace and the closed formulas of the total decay"""
        s, t, c, before = r["spec"], r["trace"], self.config, len(self.faults)
        ok = lambda true, text: self.want(true, "%s: %s" % (name, text))
        ok(r["id"] == name and r["start"] == self.start_sha and r["condition"] in self.conditions, "another run, start or condition")
        ok((r["part"], r["seed"]) in [("all", x) for x in P.SEEDS] + [("inner", P.SEARCH_SEED)], "part %s with seed %s" % (r["part"], r["seed"]))
        ok(s["lr"] == c["lr"] and r["epochs"] == c["epochs"] and s["rule"] in P.RULES + ("none", "path"), "other settings than the run folder")
        ok(s.get("loss") is None or s["loss"] == "gce" and s.get("q") == P.Q and s["rule"] in ("fixed", "none"), "an unknown loss")
        ok(s["rule"] != "AdaDecay" or s.get("alpha") == P.ALPHA, "another slope of AdaDecay")
        first = r["first_attempt"]
        ok(first is None if r["attempts"] == 1 else r["attempts"] == 2 and first is not None and first["finite"] is False, "attempts and first attempt do not fit")
        if len(self.faults) > before:
            return
        eta, ran = self.eta[self.steps[r["part"], r["condition"]]], len(t["dose"])
        ok(r["steps"] == eta.shape[1] and 1 <= ran <= c["epochs"] and (ran == c["epochs"] or not r["finite"]), "number of steps or epochs")
        ok(r["usable"] == P.usable(r) and (r["dose"] is None) == (not r["usable"]), "usability does not follow from the record")
        ok(all(close(a, float(b)) for a, b in zip(t["rate_sum"], eta.sum(1))), "sums of the learning rates")
        if r["part"] == "inner":
            v = r["val_by_epoch"]
            ok(r["val_n"] == int(self.held[r["condition"]].sum()) and all(0 <= x <= r["val_n"] for x in v)
               and (len(v) == ran or not r["finite"] and len(v) == ran - 1), "held-out counts")
        if s["rule"] in ("A", "B"):
            path = M.internal_path(s["rule"], r["norm0"], t["norm"], t["loss"], t["rate_sum"], c["epochs"])
            ok(len(path) == ran and all(close(a, b, least=1e-9) for a, b in zip(path, t["internal"])),
               "the internal coefficient does not follow from norms and losses")
        if r["usable"]:
            ok(close(r["dose"], math.fsum(t["dose"])), "the total decay is not the sum of its epochs")
            path = {"none": 0.0, "fixed": s.get("strength"), "path": s.get("path"), "A": t["internal"], "B": t["internal"]}.get(s["rule"])
            if path is not None:                                            # second, closed formula
                path = np.broadcast_to(np.asarray(path, dtype=float) * (s["strength"] if s["rule"] in ("A", "B") else 1), (c["epochs"],))
                ok(close(r["dose"], M.total_decay(eta, path)) and close(r["factor_min"], 1 - float((eta * path[:, None]).max())),
                   "total decay or smallest factor differ from the closed formula")
            else:                                                           # no closed formula: AdaDecay, AWD, SWD, CWD
                ok(r["dose"] > 0 and (s["rule"] != "CWD" or r["dose"] <= M.total_decay(eta, s["strength"]) * (1 + 1e-9)),
                   "no decay, or more than the coefficient allows")

    # -------------------------------------------------------------------------------- log of the workers
    def read_log(self):
        """completions and repeats of every run in the log of the workers, and folders left in work/"""
        self.log, self.unreadable = {}, 0
        for path in sorted((self.run / "units").glob("*.jsonl")):
            for line in path.read_text(encoding="utf-8").splitlines():
                try:
                    row = json.loads(line)
                except ValueError:
                    self.unreadable += 1
                    continue
                if row.get("run") and row.get("state") in ("completed", "repeated once"):
                    self.log.setdefault(row["run"], []).append(row["state"])
        self.left = sorted(p.name for p in (self.run / "work").iterdir()) if (self.run / "work").is_dir() else []
