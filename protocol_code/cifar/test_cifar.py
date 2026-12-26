"""Tests of Part B on small artificial data, on the processor.

  python cifar/test_cifar.py <empty work folder>
"""
import hashlib
import io
import json
import math
import os
import pickle
import shutil
import subprocess
import sys
import tarfile
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
import numpy as np
import torch
import torch.nn.functional as F

import core
import data as D
import tuning as T
import verify as V
import cifar_data as CD
import cifar_plan as P
import cifar_run as C
import cifar_score as CS
import cifar_train as R

WORK = Path(sys.argv[1]).resolve()
WORK.mkdir(parents=True)
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)
CONFIG = dict(lr=.001, batch=32, epochs=4, classes=4, width=4, blocks=[1, 1], amp=False, channels_last=False, checkpoint=2, deterministic=True)
CPU_PIN, GPU_PIN = "c" * 64, "9" * 64                                         # version 5: pinned containers of the tests
PIN = WORK / "container.sha256"
PIN.write_text("%s  f06_cpu.sif\n%s  f06_gpu.sif\n" % (CPU_PIN, GPU_PIN), encoding="ascii", newline="\n")
os.environ["F06_IMAGE"] = GPU_PIN                                             # what the job of Part B measured; the workers inherit it
good = bad = 0


def check(name, ok, more=""):
    global good, bad
    good, bad = good + bool(ok), bad + (not ok)
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, "  (%s)" % (more,) if more != "" else ""), flush=True)


def attempt(name, test):
    """an exception counts as a failure, so that every check of version 5 is reported also on older code"""
    try:
        ok, more = test()
    except Exception as e:                                                     # noqa: BLE001
        ok, more = False, "%s: %s" % (type(e).__name__, e)
    check(name, ok, more)


def artificial(n, nt, k=4, seed=3):
    g = np.random.default_rng(seed)
    y, yt = np.repeat(np.arange(k), n // k), np.repeat(np.arange(k), nt // k)
    g.shuffle(y)
    base = g.integers(60, 190, (k, 3, 4, 4)).repeat(8, 2).repeat(8, 3)
    image = lambda c: np.clip(base[c] + g.normal(0, 45, (len(c), 3, 32, 32)), 0, 255).astype(np.uint8)
    labels = {"clean": y.copy()}
    for name, share in (("random1", .2), ("worst", .4)):
        v = y.copy()
        rows = g.permutation(n)[:round(share * n)]
        v[rows] = (v[rows] + g.integers(1, k, len(rows))) % k
        labels[name] = v
    return image(y), y, image(yt), yt, labels


# ---------------------------------------------------------------------------------------------- data
x, y, xt, yt, labels = artificial(240, 80)
CD.store(WORK / "data", x, y, xt, yt, labels, {"artificial": "0"})
manifest = V.read_json(WORK / "data" / "MANIFEST.json")
device = torch.device("cpu")
images = R.Images(WORK / "data", manifest, device)
share = {c: [labels[c][images.rows(c, "held")].tolist().count(v) for v in range(4)] for c in labels}
check("held-out part: one tenth of every observed class, the same marks in a second call", all(share[c] == [round(.1 * (labels[c] == v).sum()) for v in range(4)] for c in labels)
      and all((CD.held_out(labels[c], 4) == images.labels["held_" + c]).all() for c in labels), share)
check("labels that do not fit the images are found", CD.check(y, labels, dict(clean=0, random1=.2, worst=.4)) == [] and CD.check(y, dict(clean=np.roll(y, 1)), dict(clean=0)) and CD.check(y, dict(random1=labels["worst"]), dict(random1=.2)))
big = np.arange(50000) % 10
one_off = big.copy()
one_off[7] = (one_off[7] + 1) % 10                                              # 1 of 50,000: inside the tolerance of the other conditions
check("a single clean label that differs from the images is found", CD.check(big, dict(clean=one_off)) == ["clean: 1 labels differ from the labels of the images"] and CD.check(big, dict(clean=big.copy())) == [],
      CD.check(big, dict(clean=one_off)))


def archive(path, batches):
    with tarfile.open(path, "w:gz") as t:
        for name, body in batches.items():
            m = tarfile.TarInfo("cifar-10-batches-py/" + name)
            m.size = len(body)
            t.addfile(m, io.BytesIO(body))
    return hashlib.md5(Path(path).read_bytes()).hexdigest()


flat = lambda a, b: pickle.dumps({b"data": a.reshape(len(a), -1), b"labels": b.tolist()}, protocol=2)
old_name = lambda body: body.replace(b"numpy._core.multiarray", b"numpy.core.multiarray")
parts = {"data_batch_%d" % (i + 1): old_name(flat(x[48 * i:48 * i + 48], y[48 * i:48 * i + 48])) for i in range(5)}
md5 = archive(WORK / "images.tar.gz", dict(parts, test_batch=flat(xt, yt)))
a = CD.read_images(WORK / "images.tar.gz", md5)
check("image archive: five parts in order, test part apart", all((u == v).all() for u, v in zip(a, (x, y, xt, yt))))
try:
    CD.read_images(WORK / "images.tar.gz")
    refused = False
except SystemExit:
    refused = True
check("an archive with another checksum is refused", refused)


class Evil:
    def __reduce__(self):
        return os.system, ("echo evil",)


md5 = archive(WORK / "evil.tar.gz", dict(parts, test_batch=pickle.dumps({b"data": Evil()}, protocol=2)))
try:
    CD.read_images(WORK / "evil.tar.gz", md5)
    refused = False
except pickle.UnpicklingError:
    refused = True
check("an archive that calls a program is refused", refused)
torch.save({v: labels[k] for k, v in CD.CONDITIONS.items()} | {"aggre_label": y}, WORK / "human_new.pt")
with zipfile.ZipFile(WORK / "human_new.pt") as a, zipfile.ZipFile(WORK / "human_old.pt", "w") as b:
    for m in a.namelist():
        b.writestr(m, old_name(a.read(m)))
check("label file: written by a new and by an old version of numpy", all((CD.read_labels(WORK / f)[c] == labels[c]).all() for f in ("human_new.pt", "human_old.pt") for c in labels))

# ---------------------------------------------------------------------------------------------- rules against Part A
g = torch.Generator().manual_seed(1)
X, Y = torch.randn(160, 10, generator=g), torch.randint(3, (160,), generator=g)
J, steps, lr = core.batches(160, 5 * core.WINDOWS, 7), 5, .003


def flat_run(spec):
    """the loop of Part A, built from the pieces of Part B; the decay acts on all parameters and the rate is constant"""
    net = core.make_net(10, 3, (16, 8), 11)
    S, stats = R.Stepper(net, spec, everything=True), R.Statistics(net)
    lam, gbar, before, prev, dose, state = 0.0, 0.0, S.norm(), None, 0.0, dict(scale=1.0, good=0, retries=0)
    for w in range(core.WINDOWS):
        losses = []
        c = S.s if spec["rule"] in ("fixed", "CWD") else S.s * lam if spec["rule"] in ("A", "B") else spec["path"][w] if spec["rule"] == "path" else 0.0
        for i in range(steps):
            j = J[w * steps + i]
            losses.append(float(R.gradient(net, S, stats, X[j], Y[j], spec.get("q"), state, False)))
            S.step(lr, c)
        dose += S.close_window()[0]
        norm, loss = S.norm(), float(np.mean(losses))
        lam, gbar = R.controller(spec["rule"], lam, gbar, before, prev, norm, loss, lr * steps, w, core.WINDOWS)
        before, prev = norm, loss
    return S.theta, dose, S.factor_min()


worst, equal = 0.0, []
specs = [T.spec(r, lr, s) for r, s in (("fixed", 3), ("A", 5), ("B", 5), ("AdaDecay", 3), ("AWD", 1), ("SWD", .01), ("CWD", 10))] + [T.spec("none", lr), T.spec("path", lr, path=[.1 * i for i in range(30)]), T.spec("B", lr, 5, loss="gce", q=.7)]
for s in specs:
    a, (theta, dose, low) = core.train(X, Y, 3, s, J, 11, steps, (16, 8)), flat_run(s)
    equal.append(torch.equal(a["theta"], theta))
    worst = max(worst, abs(dose - a["dose"]) / max(a["dose"], 1e-9), abs(low - a["factor_min"]))
check("all rules give the network of Part A bit by bit (constant rate, decay on all parameters)", all(equal), [s["rule"] for s, e in zip(specs, equal) if not e])
check("and its total decay and smallest factor", worst < 1e-9, "%.1e" % worst)

# ---------------------------------------------------------------------------------------------- whole run against a separate loop with PyTorch AdamW
job = P.job("random1", "all", 0, T.spec("fixed", .001, 3.0))


def separate(job, config):
    """written without the pieces of cifar_train: PyTorch AdamW, crops and mirroring image by image"""
    net = R.make_net(config, 515000 + job["seed"])
    decay, rest = [p for p in net.parameters() if p.dim() > 1], [p for p in net.parameters() if p.dim() == 1]
    opt = torch.optim.AdamW([dict(params=decay, weight_decay=job["spec"]["strength"]), dict(params=rest, weight_decay=0.0)], lr=1.0, betas=(.9, .999), eps=1e-8, foreach=False)
    g, n, t, total = torch.Generator().manual_seed(525000 + job["seed"]), len(x), 0, config["epochs"] * math.ceil(len(x) / config["batch"])
    mean, sd = (x / 255).mean((0, 2, 3)), (x / 255).std((0, 2, 3))
    dose = 0.0
    for _ in range(config["epochs"]):
        perm, shift, mirror = torch.randperm(n, generator=g).numpy(), torch.randint(9, (n, 2), generator=g).numpy(), torch.randint(2, (n,), generator=g).numpy()
        for i in range(0, n, config["batch"]):
            batch = []
            for j in range(i, min(n, i + config["batch"])):
                big = np.zeros((3, 40, 40))
                big[:, 4:36, 4:36] = x[perm[j]]
                crop = big[:, shift[j, 0]:shift[j, 0] + 32, shift[j, 1]:shift[j, 1] + 32]
                crop = crop[:, :, ::-1] if mirror[j] else crop
                batch.append((crop / 255 - mean[:, None, None]) / sd[:, None, None])
            rate = .5 * job["spec"]["lr"] * (1 + math.cos(math.pi * t / total))
            for group in opt.param_groups:
                group["lr"] = rate
            opt.zero_grad()
            F.cross_entropy(net(torch.tensor(np.array(batch), dtype=torch.float32)), torch.from_numpy(labels[job["condition"]][perm[i:i + config["batch"]]])).backward()
            opt.step()
            dose -= math.log1p(-rate * job["spec"]["strength"])
            t += 1
    return net.eval(), dose


(WORK / "one").mkdir()
r = R.train(job, images, CONFIG, WORK / "one")
net, dose = separate(job, CONFIG)
mine = R.restore(CONFIG, torch.load(WORK / "one" / "state.pt", weights_only=True), device)
probe = images.take(torch.arange(60))
with torch.no_grad():
    gap = float((net(probe) - mine(probe)).abs().max())
    size = float(net(probe).abs().max())
check("a whole run equals a separate loop with PyTorch AdamW, its own crops and its own rate", gap < 2e-3 * size, "largest difference of a logit %.1e of %.1f" % (gap, size))
check("total decay of a constant equals the sum over the steps", abs(r["dose"] / dose - 1) < 1e-12 and abs(P.dose_of(3.0, R.rates(.001, r["steps"], 4)) / dose - 1) < 1e-12, "%.6f" % dose)
check("only weight matrices decay", r["decay_weights"] == sum(p.numel() for p in net.parameters() if p.dim() > 1) < r["parameters"], "%d of %d" % (r["decay_weights"], r["parameters"]))
check("equivalent constant finds the constant again", abs(P.equivalent(dose, R.rates(.001, r["steps"], 4)) - 3) < 1e-9)

# ---------------------------------------------------------------------------------------------- interruption, repeated attempts, broken runs
same = lambda a, b: all(torch.equal(u[n], v[n]) for u, v in [(torch.load(a, weights_only=True), torch.load(b, weights_only=True))] for n in u)
plain = lambda r: {k: ({n: c for n, c in v.items() if n not in ("seconds", "retries")} if k == "trace" else v) for k, v in r.items() if k != "seconds"}
faults = []
for i, (s, part, stop) in enumerate([(T.spec("A", .001, 400.0), "all", None), (T.spec("B", .001, 400.0), "inner", None), (T.spec("AWD", .001, 5.0), "all", None), (T.spec("AdaDecay", .001, 3.0), "all", None), (T.spec("none", .001), "all", 3), (T.spec("CWD", .001, 5.0, loss="gce", q=.7), "all", None)]):
    job = P.job("random1", part, 1, s, stop)
    a, b = WORK / ("whole%d" % i), WORK / ("broken%d" % i)
    a.mkdir(), b.mkdir()
    ra, rb, n = R.train(job, images, CONFIG, a), None, 0
    while rb is None:
        rb, n = R.train(job, images, CONFIG, b, stop_at=0), n + 1
    if not (n == 4 and plain(ra) == plain(rb) and all(same(p, b / p.name) for p in a.glob("state*.pt")) and sorted(p.name for p in b.iterdir()) == (["state.pt", "state_stop.pt"] if stop else ["state.pt"])):
        faults.append(s["rule"])
check("a run that is interrupted after every epoch ends with the same network and record", not faults, faults)
moved = []
for rule in ("A", "B"):                                                        # the coefficient again from norms, losses and rates, with separate code
    r = R.train(P.job("random1", "all", 1, T.spec(rule, .001, 400.0)), images, CONFIG, WORK / "one")
    t, smooth, value, want, last = r["trace"], 0.0, 0.0, [0.0], r["norm0"]
    for w in range(3):
        smooth, last = (smooth + t["norm"][w] / last - 1) / 2, t["norm"][w]
        if w > 0:
            move = smooth / t["rate_sum"][w] if rule == "A" else 10 * (1 - t["loss"][w] / t["loss"][w - 1])
            value = min(30, max(0, value + max(-1, min(1, move))))
        want.append(value)
    moved.append(max(abs(a - b) for a, b in zip(t["internal"], want)) < 1e-6 and t["internal"][:2] == [0, 0] and t["internal"][2] > 0)
check("the coefficients of A and B equal a separate calculation, start at zero and move from the third epoch on", all(moved), moved)
job = P.job("random1", "all", 1, T.spec("fixed", .001, 1.0))
a, b = R.train(job, images, CONFIG, WORK / "one"), None
keep = torch.load(WORK / "one" / "state.pt", weights_only=True)
b = R.train(job, images, dict(CONFIG, scale=2.0 ** 131), WORK / "one")
back = torch.load(WORK / "one" / "state.pt", weights_only=True)
check("too large a loss scale: the mini-batch is repeated, the network and the total decay stay the same", sum(b["trace"]["retries"]) > 0 and a["dose"] == b["dose"] and torch.equal(keep["statistics"], back["statistics"]) and float((keep["theta"] - back["theta"]).abs().max()) < 1e-6,
      "%d repeated attempts" % sum(b["trace"]["retries"]))
broken = R.Images(WORK / "data", dict(manifest, sd=[0.0, 0.0, 0.0]), device)
r = R.train(job, broken, dict(CONFIG, scale=8.0), WORK / "one")
check("a run without finite loss ends as not usable", not r["finite"] and not r["usable"] and r["dose"] is None and r["epochs"] == 4)
r = R.train(P.job("random1", "all", 1, T.spec("fixed", .001, 1500.0)), images, CONFIG, WORK / "one")
check("a run with a factor below zero is not usable", r["finite"] in (True, False) and not r["usable"])


def repeated_once():
    """version 7: a training that is not finite is repeated once with the same settings and seed;
    both attempts are kept and named; a finite training is not repeated; the reason of a failure is in the record"""
    rows, folder, good = [], WORK / "repeat_broken", WORK / "repeat_good"
    folder.mkdir(), good.mkdir()
    r = C.train_with_repeat(job, broken, dict(CONFIG, scale=8.0), folder, lambda **_: None, None, None, lambda **row: rows.append(row))
    g = C.train_with_repeat(job, images, CONFIG, good, lambda **_: None, None, None)
    # version 8: an interruption after the second attempt, before the first attempt was moved, neither trains again nor loses
    # the count; the record names the first attempt by checksum
    os.rename(folder / "first_attempt", WORK / "repeat_broken__first")
    calls = []
    keep_train = R.train
    R.train = lambda *a, **k: calls.append(1) or keep_train(*a, **k)
    try:
        again = C.train_with_repeat(job, broken, dict(CONFIG, scale=8.0), folder, lambda **_: None, None, None)
    finally:
        R.train = keep_train
    resumed = not calls and again["attempts"] == 2 and again["first_attempt"]["record_sha256"] == r["first_attempt"]["record_sha256"] and (folder / "first_attempt" / "record.json").exists() and r["first_attempt"]["record_sha256"] == D.sha(folder / "first_attempt" / "record.json")
    return (resumed and r["attempts"] == 2 and not r["finite"] and r["first_attempt"]["finite"] is False and r["first_attempt"]["reason"] and r["first_attempt"]["epochs"] >= 1 and r["reason"]
            and (folder / "first_attempt" / "record.json").exists() and not (WORK / "repeat_broken__first").exists() and [x["state"] for x in rows] == ["repeated once"]
            and g["attempts"] == 1 and g["first_attempt"] is None and g["finite"] and g["reason"] is None and not (good / "first_attempt").exists()), (r.get("attempts"), r.get("reason"), g.get("attempts"))


attempt("v7: Part B repeats a training that is not finite once, keeps both attempts and names them; a finite training is not repeated", repeated_once)


def early_lost():
    """v5 (decision 9): the early network is stored and judged apart from the last one; a training that ends before the stopping epoch has none"""
    out = []
    for stop, reason in ((3, "the training ended before the stopping epoch"), (1, "the training was not finite at the stopping epoch")):
        folder = WORK / ("early_lost%d" % stop)
        folder.mkdir()
        r = R.train(P.job("random1", "all", 1, T.spec("none", .001), stop), broken, dict(CONFIG, scale=8.0), folder)
        out.append(r["early"] == dict(epoch=stop, finite=False, usable=False, dose=None, factor_min=None, reason=reason) and not (folder / "state_stop.pt").exists())
    folder = WORK / "early_kept"
    folder.mkdir()
    r = R.train(P.job("random1", "all", 1, T.spec("none", .001), 2), images, CONFIG, folder)
    out.append(r["early"] == dict(epoch=2, finite=True, usable=True, dose=0.0, factor_min=1.0, reason=None) and (folder / "state_stop.pt").exists())
    return all(out), out


attempt("v5: the early network has its own record; a training that ends before or fails at the stopping epoch stores none, with the reason", early_lost)


def bound_checkpoint():
    """v5: every checkpoint names the start of its run folder; a checkpoint of another start is refused"""
    folder = WORK / "bound"
    folder.mkdir()
    job = P.job("random1", "all", 1, T.spec("fixed", .001, 1.0))
    first = R.train(job, images, CONFIG, folder, stop_at=0, start="a" * 64)
    try:
        R.train(job, images, CONFIG, folder, start="b" * 64)
        refused = False
    except ValueError as e:
        refused = "another start" in str(e)
    done = R.train(job, images, CONFIG, folder, start="a" * 64)
    return first is None and refused and done is not None and done["finite"], (first is None, refused)


attempt("v5: a checkpoint of another start of the run folder is refused, the same start goes on", bound_checkpoint)
attempt("v5: the score of an early network uses its own usability and total decay (v6: and its finiteness)",
        lambda: (CS.used(dict(usable=False, dose=None, finite=False, early=dict(usable=True, dose=0.0, finite=True)), "early") == (True, 0.0, True)
                 and CS.used(dict(usable=False, dose=None, finite=False, early=dict(usable=True, dose=0.0, finite=True)), "none") == (False, None, False), ""))


def failure_policy():
    """version 6: a finite network with a factor that was not positive is counted as it is; an empty result (training or test logits
    not finite) has no value; a missing rule makes the range of the seven rules not available, named, beside the range over the complete rules"""
    import cifar_analyze as CA
    ok = CA.value(dict(run="r1", usable=False, finite=True, correct=80, n=100), "accuracy") == 80.0
    ok &= CA.value(dict(run="r1", usable=False, finite=False, empty="the test logits are not finite"), "accuracy") is None and CA.value(dict(run=None, usable=False), "accuracy") is None
    table = {"%s|%s" % (arm, rule): dict(accuracy=dict(mean=None if (arm, rule) == ("target", "SWD") else 50.0 + i + (0 if arm == "published" else -i / 2)))
             for arm in ("published", "target") for i, rule in enumerate(T.RULES)}
    q = CA.complete_range(table)
    ok &= "SWD" not in q["rules"] and len(q["rules"]) == len(T.RULES) - 1 and q["published"] is not None and q["shrinks"] is not None
    ok &= CA.complete_range({k: dict(accuracy=dict(mean=None)) for k in table})["reason"] == "fewer than two rules are complete on both paths"
    return ok, q


attempt("v6: Part B failure policy: a finite network with a non-positive factor counts, an empty result does not, and the range over the complete rules stands beside a range that is not available", failure_policy)

# ---------------------------------------------------------------------------------------------- plan with invented runs
config = dict(CONFIG, epochs=20, batch=128)
eta = R.rates(.001, R.steps_per_epoch(50000, 128), 20)
trained = {}


def invented(x, broken_rule=None, broken_zero=False, zero_rule=None, replay_error=0.0, early_lost=False):
    s = x["spec"]
    rng = np.random.default_rng(int(x["id"][-12:], 16) % 2 ** 32)
    k, path = s.get("strength", 0.0), [0.0] * 20
    if s["rule"] in ("A", "B"):
        path = [0, 0] + [min(30.0, .1 * j / (1 + (.01 if s["rule"] == "A" else .03) * k)) for j in range(18)]
        dose = P.path_dose([k * c for c in path], eta) if k * max(path) * .001 < 1 else None
    elif s["rule"] == "path":
        dose = P.path_dose(s["path"], eta) * (1 + replay_error)
    else:
        unit = {"fixed": 1, "AdaDecay": .9, "AWD": .004, "SWD": 60, "CWD": .4, "none": 0}[s["rule"]]
        e = unit * k * (1 if s["rule"] == "fixed" else math.exp(rng.normal(0, .02)))
        dose = P.dose_of(e, eta) if e < 900 else None
    if s["rule"] == zero_rule:                                                # a rule whose published run delivers no decay at all
        dose = 0.0
    if s["rule"] == broken_rule or broken_zero and x["part"] == "inner" and s["rule"] == "none" and "loss" not in s and x["condition"] == "clean":    # tuning.spec stores the constant 0 as "none"
        dose = None
    best = {"clean": .1, "random1": .3, "worst": 1}[x["condition"]]
    v = [3000 + 60 * j - (abs(math.log((s.get("strength", 0) + .003) / best)) * 100) - (100 * max(0, j - 11) if s["rule"] == "none" else 0) for j in range(20)]
    out = dict(x, usable=dose is not None, dose=dose, val_by_epoch=[int(q) for q in v] if x["part"] == "inner" else [], val_n=5000, trace=dict(internal=path))
    if x["stop"] is not None:                                                 # the early network, as cifar_train.py records it
        out["early"] = (dict(epoch=x["stop"], finite=False, usable=False, dose=None, factor_min=None, reason="the training ended before the stopping epoch") if early_lost
                        else dict(epoch=x["stop"], finite=True, usable=True, dose=0.0, factor_min=1.0, reason=None))
    return out


def play(broken_rule=None, broken_zero=False, **more):
    done, rounds = {}, []
    plan = P.Plan(lambda j: done.get(j["id"]), config, {"all": 50000})
    while True:
        jobs = plan.open_runs()
        if not jobs:
            return plan, done, rounds
        rounds.append(len(jobs))
        for j in jobs:
            assert j["id"] not in done
            done[j["id"]] = invented(j, broken_rule, broken_zero, **more)


plan, done, rounds = play()
check("plan: every role has a run, the number of runs stays within the limit", len(plan.roles) == 3 * 3 * 19 and all(r["run"] for r in plan.roles.values()) and len(done) <= plan.largest() == 312, "%d runs in %d rounds %s" % (len(done), len(rounds), rounds))
chosen = {c: plan.notes[c + "|search|ce"]["chosen"] for c in P.CONDITIONS}
check("plan: the search finds the best constant, the stopping epoch is read from the search run", chosen == {"clean": .1, "random1": .3, "worst": 1} and all(plan.notes[c + "|early"]["epoch"] == 12 for c in P.CONDITIONS) and all(done[plan.roles["clean|none|none|%d" % r]["run"]]["stop"] == 12 for r in range(3)), chosen)
goal = {c: P.dose_of(chosen[c], eta) for c in chosen}
check("plan: the target is the total decay of the reference constant in a run on all images", all(n["goal"] == goal[k.split("|")[0]] for k, n in plan.notes.items() if "|tuning|" in k))
exact = [abs(done[r["run"]]["dose"] / goal[k.split("|")[0]] - 1) for k, r in plan.roles.items() if "|exact|" in k]
check("plan: the runs without feedback have exactly the target", max(exact) < 2e-6, "%.1e" % max(exact))
tuned = {k: n for k, n in plan.notes.items() if "|tuning|" in k}
check("plan: hits and trials", all(n["trials"] <= 3 for n in tuned.values()) and all(n["hit"] == (abs(Nr - 1) <= .1) for n in tuned.values() for Nr in [n["ratio"]]), "%d of %d hits" % (sum(n["hit"] for n in tuned.values()), len(tuned)))
check("plan: seeds 1 and 2 begin with the strength of seed 0", all(tuned[k[:-1] + str(r)]["known"][1][0] == n["strength"] for k, n in tuned.items() if k.endswith("|0") for r in (1, 2) if len(tuned[k[:-1] + str(r)]["known"]) > 1))
check("plan: searches use the inner images and seed 9, all others all images", all((j["part"] == "inner") == (j["seed"] == 9) for j in done.values()))
def no_reference():
    """version 6: without a usable constant in the searches, every result that depends on them is empty with the reason, and the
    plan ends (it stopped with an error)"""
    plan, done, rounds = play("fixed")
    lost = {k: r["reason"] for k, r in plan.roles.items() if r["run"] is None}
    # the reference search allows only positive constants, so it has no result in any condition; the GCE search also allows zero, which is
    # stored as the rule "none" and stays usable, so whether it has a result is read from its own note
    want = {"%s|%s|%s|%d" % (c, arm, rule, r) for c in P.CONDITIONS for r in range(3) for arm, rule in [("target", x) for x in T.RULES] + [("exact", "A"), ("exact", "B")]}
    want |= {"%s|gce|fixed|%d" % (c, r) for c in P.CONDITIONS for r in range(3) if plan.notes[c + "|search|gce"]["chosen"] is None}
    return (set(lost) == want and all(v.startswith("no usable") for v in lost.values()) and all(plan.notes[c + "|search|ce"]["chosen"] is None for c in P.CONDITIONS)
            and all("reason" in plan.notes[c + "|search|gce"] for c in P.CONDITIONS if plan.notes[c + "|search|gce"]["chosen"] is None)
            and all(plan.notes["%s|tuning|A|0" % c]["state"] == "no reference constant" for c in P.CONDITIONS)), sorted(set(lost) ^ want)[:3]


attempt("v6: without a usable reference constant the results that depend on it are empty with the reason, and the plan ends", no_reference)


def no_reference_tables():
    """version 7: the tables of a plan without a reference constant are written to the end: every ratio to the target is
    missing, nothing fails. The scores are made from the records of the invented runs (accuracy from the validation curve)."""
    import cifar_analyze as CA
    plan, done, rounds = play("fixed")
    scores = {}
    for role, x in plan.roles.items():
        if x["run"] is None:
            scores[role] = dict(run=None, reason=x["reason"])
            continue
        rec = done[x["run"]]
        scores[role] = dict(run=x["run"], reason=x["reason"], usable=rec["usable"], finite=True, dose=rec["dose"], correct=60, n=100, ece=.05, nll=1.0, confidence=.6,
                            train_correct_labels=.7, train_wrong_labels=.1)
    res = CA.analyse(scores, plan.notes, P.CONDITIONS)
    text = CA.report(res)
    return (all(res[c]["goal"] is None for c in P.CONDITIONS) and "none (" in text and "Total decay / target" in text and res["clean"]["range_published"] is not None
            and res["clean"]["range_target"] is None), sorted(res)


attempt("v7: without a usable reference constant the tables of Part B are written to the end, with no ratio to the target", no_reference_tables)
plan, done, rounds = play("SWD")
lost = [k for k, r in plan.roles.items() if r["run"] is None]
check("plan: a rule without a usable run loses its place on the target path and nothing else", sorted(lost) == sorted("%s|target|SWD|%d" % (c, r) for c in P.CONDITIONS for r in range(3)), len(lost))
plan, done, rounds = play(broken_zero=True)
lost = sorted(k for k, r in plan.roles.items() if r["run"] is None)
check("plan: a failed search run without decay leaves only early stopping without a network, and the plan ends", lost == ["clean|early|none|%d" % r for r in range(3)] and plan.notes["clean|early"]["epoch"] is None
      and all(plan.roles["clean|none|none|%d" % r]["run"] for r in range(3)) and plan.notes["random1|early"]["epoch"] == 12, lost)


def early_role():
    plan, done, rounds = play(early_lost=True)
    lost = sorted(k for k, r in plan.roles.items() if r["run"] is None)
    return (lost == sorted("%s|early|none|%d" % (c, r) for c in P.CONDITIONS for r in range(3)) and all(plan.roles[k]["reason"] == "the training ended before the stopping epoch" for k in lost)
            and all(plan.roles["%s|none|none|%d" % (c, r)]["run"] for c in P.CONDITIONS for r in range(3))), lost[:2]


attempt("v5 plan: a run without decay whose early network was never stored leaves the early-stopping role empty with its reason", early_role)


def zero_baseline():
    plan, done, rounds = play(zero_rule="CWD")
    notes = [n for k, n in plan.notes.items() if "|tuning|CWD|" in k]
    return len(notes) == 9 and all(n["state"] == "stays at zero" and n["trials"] == 0 for n in notes), sorted({(n["state"], n["trials"]) for n in notes})


attempt("v5 plan: the stop at zero holds for every tuned rule in Part B, here CWD (it held for A and B only)", zero_baseline)


def replay_bound():
    try:
        play(replay_error=1.5e-6)
    except ArithmeticError:
        refused = True
    else:
        refused = False
    plan, done, rounds = play(replay_error=.5e-6)
    return refused and len(plan.roles) == 3 * 3 * 19, refused


attempt("v5 plan: a replay must meet the target strictly within a relative 1e-6, as in Part A (2e-6 was accepted)", replay_bound)
attempt("v5: a zero path is excluded before a zero target, and a zero target gives the zero path",
        lambda: (P.scale_path([0.0] * 20, 0.0, eta) is None and P.scale_path([1.0] * 20, 0.0, eta) == [0.0] * 20, ""))

# ---------------------------------------------------------------------------------------------- workers, scores, tables
config_path, run, log = WORK / "cifar.json", WORK / "run", []
D.write_json(config_path, CONFIG)
env = dict(os.environ, OMP_NUM_THREADS="1", PYTHONUTF8="1")


def call(script, *more, wait=True, env_more=None):
    p = subprocess.Popen([sys.executable, str(HERE / script), *map(str, more)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=dict(env, **(env_more or {})), text=True, encoding="utf-8")
    if not wait:
        return p
    out = p.communicate()[0]
    return p.returncode, out


base = ("--run", run, "--data", WORK / "data", "--config", config_path, "--cpu", "--conditions", "clean,random1")
tic = time.time()
code, out = call("cifar_run.py", *base, "--trial", "--max-runs", 3)
first = len(list((run / "runs").iterdir()))
check("a worker stops after the wanted number of runs", code == 75 and first == 3, out[-200:] if code != 75 else "")
code, out = call("cifar_score.py", "--run", run, "--data", WORK / "data", "--config", config_path, "--cpu", "--conditions", "clean,random1", "--out", WORK / "early")
check("scores are refused while runs are missing; the test file stays closed", code == 4 and not (WORK / "early").exists())
D.write_json(WORK / "other.json", dict(CONFIG, lr=.002))
check("a changed setting is refused", call("cifar_run.py", "--run", run, "--data", WORK / "data", "--config", WORK / "other.json", "--cpu", "--trial", "--conditions", "clean,random1")[0] == 4)
check("without lock record or trial mark the program does not start", call("cifar_run.py", *base)[0] == 4)
plan = C.plan_of(run, CONFIG, manifest, ("clean", "random1"))
jobs = plan.open_runs()
old, fresh = run / "claims" / (jobs[0]["id"] + ".json"), run / "claims" / (jobs[1]["id"] + ".json")
for p, age in ((old, 3600), (fresh, 0)):
    D.write_json(p, dict(token="somebody"))
    os.utime(p, (time.time() - age,) * 2)
a, b = C.Claim(run, jobs[0]["id"]), C.Claim(run, jobs[1]["id"])
check("an old claim is taken over once, a fresh one is respected", a.take() and not C.Claim(run, jobs[0]["id"]).take() and not b.take() and a.mine())
a.free(), fresh.unlink()
workers = [call("cifar_run.py", *base, "--trial", wait=False) for _ in range(2)]
outs = [p.communicate()[0] for p in workers]
rows = C.read_log(run)                                                          # one log file per worker process, merged
check("every worker wrote its own log file", len(list((run / "units").glob("*.jsonl"))) >= 2 and not (run / "units.jsonl").exists(), [p.name for p in (run / "units").glob("*.jsonl")])
completed = [q["run"] for q in rows if q["state"] == "completed"]
plan = C.plan_of(run, CONFIG, manifest, ("clean", "random1"))
left = plan.open_runs()
check("two workers finish the plan together, every run is trained once, no claim stays", [p.returncode for p in workers] == [0, 0] and not left and len(completed) == len(set(completed)) == len(list((run / "runs").iterdir())) and not [p for p in (run / "claims").iterdir() if "stale" not in p.name],
      "%d runs, %.0f s%s" % (len(completed), time.time() - tic, "" if [p.returncode for p in workers] == [0, 0] else outs))
check("both workers had a share", min(sum("epoch 4 of 4" in q for q in o.splitlines()) for o in outs) > 5)
code, out = call("cifar_score.py", "--run", run, "--data", WORK / "data", "--config", config_path, "--cpu", "--conditions", "clean,random1", "--out", WORK / "scores")
s = V.read_json(WORK / "scores" / "scores.json")["scores"]
name = "random1|target|A|2"
record = V.read_json(run / "runs" / s[name]["run"] / "record.json")
net = R.restore(CONFIG, torch.load(run / "runs" / s[name]["run"] / "state.pt", weights_only=True), device)
with torch.no_grad():
    z = np.concatenate([net(torch.tensor((xt[i:i + 7] / 255 - np.array(manifest["mean"])[:, None, None]) / np.array(manifest["sd"])[:, None, None], dtype=torch.float32)).numpy() for i in range(0, 80, 7)])
prob = np.exp(z - z.max(1, keepdims=True))
prob /= prob.sum(1, keepdims=True)
conf, right, ece = prob.max(1), z.argmax(1) == yt, 0.0
for j in range(15):
    m = (conf > j / 15) & (conf <= (j + 1) / 15)
    if m.any():
        ece += abs(conf[m].sum() - right[m].sum()) / 80
check("scores: accuracy and calibration error equal a separate calculation", code == 0 and s[name]["correct"] == right.sum() and abs(s[name]["ece"] - ece) < 1e-6, "%d of 80, ECE %.4f" % (right.sum(), ece))
stop = s["clean|early|none|0"], s["clean|none|none|0"]
check("scores: early stopping uses the second stored network of the run without decay", stop[0]["run"] == stop[1]["run"])
first_record = (run / "start.json").read_bytes()
D.write_json(run / "start.json", dict(json.loads(first_record), environment=dict(json.loads(first_record)["environment"], numpy="0.0")))
code, out = call("cifar_score.py", "--run", run, "--data", WORK / "data", "--config", config_path, "--cpu", "--conditions", "clean,random1", "--out", WORK / "other_start")
(run / "start.json").write_bytes(first_record)
check("scores are refused for a run folder whose start record differs; the test file stays closed", code == 4 and "environment differs from the first start" in out and not (WORK / "other_start").exists(), out[-200:])
code, out = call("cifar_analyze.py", "--scores", WORK / "scores", "--out", WORK / "tables")
t = V.read_json(WORK / "tables" / "results.json")
m = {p: [np.mean([100 * s["random1|%s|%s|%d" % (p, rule, r)]["correct"] / 80 for r in range(3)]) for rule in T.RULES] for p in ("published", "target")}
check("tables: range of the seven rules on both paths", code == 0 and all(abs(t["random1"]["range_" + p] - (max(v) - min(v))) < 1e-9 for p, v in m.items()), "published %.2f, target %.2f" % (t["random1"]["range_published"], t["random1"]["range_target"]))
score = lambda *more, **kw: call("cifar_score.py", "--run", run, "--data", WORK / "data", "--config", config_path, "--cpu", "--conditions", "clean,random1", *more, **kw)


def record_start():
    """v5: every run record names the start of its run folder; the scores refuse a record of another start"""
    rec = run / "runs" / s[name]["run"] / "record.json"
    raw = rec.read_bytes()
    D.write_json(rec, dict(json.loads(raw), start="0" * 64))
    code, out = score("--out", WORK / "scores_other_start")
    rec.write_bytes(raw)
    return code != 0 and "belongs to another start" in out and not (WORK / "scores_other_start" / "scores.npz").exists() and json.loads(raw)["start"] == D.sha(run / "start.json"), out[-160:]


attempt("v5: scores are refused if a run record names another start of the run folder", record_start)


def score_container():
    code, out = score("--image-digest", PIN, "--out", WORK / "scores_container", env_more=dict(F06_IMAGE=CPU_PIN))
    return code == 4 and "not the pinned one" in out and not (WORK / "scores_container").exists(), out[-160:]


attempt("v5: scores with a container that is not the pinned graphics container are refused", score_container)


# ---------------------------------------------------------------------------------------------- version 9: scoring and tables in numbered attempts
def test_scoring_repeated_by_the_same_command():
    """version 9 (minutes guard): a scoring stopped by its minutes guard (exit code 75) keeps its numbered
    attempt; the same command starts a new attempt (v8c: FileExistsError on the existing --out), publishes only a checked result, and a further
    call finds it published (exit code 0, nothing computed again, no new attempt). Other scores in --out are refused (exit code 4). Every
    event, attempt.json and scores.json name the Slurm job. Negative control: the scores equal those of the first scoring of the same folder"""
    out9, root, env9 = WORK / "scores9", WORK / "scores9.attempts", dict(SLURM_JOB_ID="9909")
    a1 = score("--out", out9, "--minutes", "0.00001", env_more=env9)
    a2 = score("--out", out9, "--minutes", "0.00001", env_more=env9)
    stopped = sorted(p.name for p in root.iterdir() if p.name.isdigit()) if root.is_dir() else []
    unpublished = not out9.exists()
    b = score("--out", out9, env_more=env9)
    c = score("--out", out9, env_more=env9)
    kept = sorted(p.name for p in root.iterdir() if p.name.isdigit())
    s9 = V.read_json(out9 / "scores.json")
    events = [json.loads(line) for p in (root / "events").glob("*.jsonl") for line in p.read_text(encoding="utf-8").splitlines()]
    other = WORK / "scores9_other"
    shutil.copytree(out9, other)
    D.write_json(other / "decisions.json", dict(V.read_json(other / "decisions.json"), start="0" * 64))
    e = score("--out", other)
    outs = [a1[1], a2[1], b[1], c[1], e[1]]
    ok = ((a1[0], a2[0], b[0], c[0], e[0]) == (75, 75, 0, 0, 4) and stopped == ["01", "02"] and unpublished and kept == ["01", "02"] and "published: " in b[1]
          and "published already" in c[1] and "holds other scores" in e[1] and not any("Traceback" in o for o in outs)
          and s9["attempt"] == 3 and s9["job"] == "9909" and V.read_json(out9 / "attempt.json")["job"] == "9909" and events and all(x["job"] == "9909" for x in events)
          and {"started", "stopped in time", "published", "published already"} <= {x["state"] for x in events}
          and s9["scores"] == V.read_json(WORK / "scores" / "scores.json")["scores"] and s9["history"]["adds_up"])
    return ok, ((a1[0], a2[0], b[0], c[0], e[0]), stopped, kept, [o[-160:] for o in outs if "Traceback" in o])


attempt("test_scoring_repeated_by_the_same_command: v9: an interrupted or stopped scoring is repeated by the same command in a new numbered attempt and published once", test_scoring_repeated_by_the_same_command)


def test_analysis_repeated_by_the_same_command():
    """version 9: an analysis killed while writing leaves attempt 01; the same command publishes attempt 02 after its
    checks, a further call finds it published (exit code 0); the tables of other scores in --out are refused (exit code 4; v8c: FileExistsError).
    Negative control: the range of the seven rules equals that of the first tables; the tables print the reconciled execution history"""
    t9, partial = WORK / "tables9", WORK / "tables9.attempts" / "01"
    partial.mkdir(parents=True)
    (partial / "results.json").write_text("{", encoding="utf-8")
    a = call("cifar_analyze.py", "--scores", WORK / "scores9", "--out", t9, env_more=dict(SLURM_JOB_ID="9910"))
    b = call("cifar_analyze.py", "--scores", WORK / "scores9", "--out", t9, env_more=dict(SLURM_JOB_ID="9910"))
    c = call("cifar_analyze.py", "--scores", WORK / "scores", "--out", t9)
    res9 = V.read_json(t9 / "results.json")
    ok = (a[0] == 0 and "published: " in a[1] and "(attempt 02)" in a[1] and partial.is_dir() and b[0] == 0 and "published already" in b[1] and c[0] == 4
          and "holds other tables" in c[1] and V.read_json(t9 / "analysis.json")["job"] == "9910" and res9["random1"]["range_published"] == t["random1"]["range_published"]
          and res9["random1"]["range_target"] == t["random1"]["range_target"] and "Records, log and folders agree: yes." in (t9 / "results.md").read_text(encoding="utf-8"))
    return ok, (a[0], b[0], c[0], a[1][-200:])


attempt("test_analysis_repeated_by_the_same_command: v9: an interrupted analysis is repeated by the same command and restarts from the completed scores", test_analysis_repeated_by_the_same_command)


def test_changed_score_refused():
    """version 9.1, a counterexample: one stored correct count changed to 95 with unchanged arrays (v9b accepted it
    at reuse and the analysis read it). Now the reuse of the scoring and the analysis refuse it with exit code 4, through the publication
    manifest and, with the manifest made to match as well, through the recomputation from the saved arrays; a changed role-to-run mapping is
    refused by the recomputation too. Negative control: the restored files count as published (exit code 0) for the scoring and the tables"""
    import cifar_analyze as CA
    out9, s_path = WORK / "scores9", WORK / "scores9" / "scores.json"
    raw, d9 = s_path.read_bytes(), V.read_json(WORK / "scores9" / "decisions.json")
    s0 = json.loads(raw)
    role = sorted(r for r, v in s0["scores"].items() if "correct" in v)[0]
    changed = json.loads(raw)
    changed["scores"][role]["correct"] = 95 if s0["scores"][role]["correct"] != 95 else 94
    D.write_json(s_path, changed)
    a = score("--out", out9)
    b = call("cifar_analyze.py", "--scores", out9, "--out", WORK / "tables9_changed")
    m_path = CA.manifest_path(out9, V.read_json(out9 / "attempt.json")["attempt"])
    m_raw = m_path.read_bytes()
    D.write_json(m_path, dict(json.loads(m_raw), files=CA.inventory(out9)))     # the manifest made to match the changed file
    c = score("--out", out9)
    e = call("cifar_analyze.py", "--scores", out9, "--out", WORK / "tables9_changed")
    s_path.write_bytes(raw), m_path.write_bytes(m_raw)
    moved = json.loads(raw)
    runs = sorted({v["run"] for v in moved["scores"].values() if v.get("run")})
    r0 = sorted(r for r, v in moved["scores"].items() if v.get("run") and "empty" not in v)[0]
    moved["scores"][r0]["run"] = next(x for x in runs if x != moved["scores"][r0]["run"])
    mapping, clean = CA.array_faults(out9, moved, d9), CA.array_faults(out9, s0, d9)
    f = score("--out", out9)
    g = call("cifar_analyze.py", "--scores", out9, "--out", WORK / "tables9")
    ok = ((a[0], b[0], c[0], e[0], f[0], g[0]) == (4, 4, 4, 4, 0, 0) and "publication manifest" in a[1] and "publication manifest" in b[1]
          and "recomputed" in c[1] and "recomputed" in e[1] and "published already" in f[1] and "published already" in g[1]
          and not (WORK / "tables9_changed").exists() and any("maps to run" in x for x in mapping) and clean == [] and s_path.read_bytes() == raw)
    return ok, ((a[0], b[0], c[0], e[0], f[0], g[0]), mapping[:1], clean[:1], c[1][-200:])


attempt("test_changed_score_refused: v9.1: a stored score that differs from its arrays or its publication manifest is refused at reuse and by the analysis", test_changed_score_refused)


def test_changed_record_refused():
    """version 9.3, a counterexample: a finished record whose final validation count was changed, with
    unchanged settings, bindings and kept counts, changes the accepted reference constant (v9.2 planned and scored with it). Before the next
    job: after the seven searches of a condition, the count of another positive constant is raised above the best one; an unchecked plan
    chooses that constant (the change matters), the next worker job is refused with exit code 4 before any work (also with the publication
    digest made to match, through the kept attempt; also with record and kept result changed alike, through the digest), and after the
    restoration it goes on (negative control). Before the first scoring: a changed count in a search record of the finished folder is refused
    with exit code 4 before any file; restored, the scores count as published (exit code 0)"""
    r10, env10 = WORK / "run10", dict(SLURM_JOB_ID="1010")
    arg = ("--run", r10, "--data", WORK / "data", "--config", config_path, "--cpu", "--conditions", "clean", "--trial")
    first = call("cifar_run.py", *arg, "--max-runs", 7, env_more=env10)

    def chosen(checked=False):
        p = C.plan_of(r10, CONFIG, manifest, ("clean",), start=D.sha(r10 / "start.json") if checked else None)
        p.open_runs()
        return p, p.notes["clean|search|ce"]
    p0, note0 = chosen()
    search = {x["spec"].get("strength", 0.0): x for x in p0.asked.values() if x["part"] == "inner" and x["spec"].get("loss") != "gce"}   # constant 0: rule none
    usable = {s: v for s, v in ((s, note0["table"]["%g" % s]) for s in search) if s > 0 and v is not None}
    s1 = max(s for s in usable if s != note0["chosen"])
    x1 = search[s1]
    rec_p, kept_p, dig_p = r10 / "runs" / x1["id"] / "record.json", r10 / "runs" / x1["id"] / C.KEPT, C.digest_path(r10, x1["id"])
    raws = {p: p.read_bytes() for p in (rec_p, kept_p, dig_p)}
    clean_faults = C.published_faults(r10, x1, D.sha(r10 / "start.json"))
    rec = json.loads(raws[rec_p])
    rec["val_by_epoch"][-1] = max(usable.values()) + 1                          # 4200 -> 4202 against 4201 in the first form of this example, here on 24 images
    D.write_json(rec_p, rec)
    _, note1 = chosen()
    try:
        chosen(checked=True)
        unit = False
    except C.Refused as e:
        unit = any("differs from its kept attempt" in f for f in e.args[0])
    a = call("cifar_run.py", *arg, "--max-runs", 1, env_more=env10)
    D.write_json(dig_p, dict(json.loads(raws[dig_p]), files=C.kept_files(r10 / "runs" / x1["id"])))   # the digest made to match
    b = call("cifar_run.py", *arg, "--max-runs", 1, env_more=env10)
    dig_p.write_bytes(raws[dig_p])
    kept = json.loads(raws[kept_p])
    kept["record"]["val_by_epoch"][-1] = rec["val_by_epoch"][-1]                # record and kept result changed alike: only the digest sees it
    kept_p.write_text(json.dumps(kept, sort_keys=True), encoding="utf-8")
    c = call("cifar_run.py", *arg, "--max-runs", 1, env_more=env10)
    held = len(list((r10 / "runs").iterdir())) == 7 and not list((r10 / "work").iterdir())
    for p, raw in raws.items():
        p.write_bytes(raw)
    e = call("cifar_run.py", *arg, "--max-runs", 1, env_more=env10)
    before_job = (first[0] == 75 and clean_faults == [] and note1["chosen"] == s1 != note0["chosen"] and unit
                  and (a[0], b[0], c[0], e[0]) == (4, 4, 4, 75) and "the published record differs from its kept attempt" in a[1]
                  and "the published record differs from its kept attempt" in b[1] and "digest kept at publication" not in b[1]
                  and "digest kept at publication" in c[1] and "the published record differs" not in c[1] and held and len(list((r10 / "runs").iterdir())) == 8)
    ps = C.plan_of(run, CONFIG, manifest, ("clean", "random1"))
    ps.open_runs()
    sid = next(x["id"] for x in sorted(ps.asked.values(), key=lambda j: j["id"]) if x["part"] == "inner" and x["condition"] == "random1" and x["spec"].get("loss") != "gce"
               and V.read_json(run / "runs" / x["id"] / "record.json")["val_by_epoch"])
    sp = run / "runs" / sid / "record.json"
    sraw = sp.read_bytes()
    srec = json.loads(sraw)
    srec["val_by_epoch"][-1] += 1
    D.write_json(sp, srec)
    f = score("--out", WORK / "scores10")                                       # the first scoring of the folder
    sp.write_bytes(sraw)
    g = score("--out", WORK / "scores9")                                        # negative control: reconciled, published already
    before_scoring = (f[0] == 4 and "differs from its kept attempt" in f[1] and not (WORK / "scores10").exists() and not (WORK / "scores10.attempts").exists()
                      and g[0] == 0 and "published already" in g[1])
    return before_job and before_scoring, ((first[0], a[0], b[0], c[0], e[0], f[0], g[0]), note0["chosen"], note1["chosen"], s1, unit, held, clean_faults[:1], f[1][-200:])


attempt("test_changed_record_refused: v9.3: a changed validation count in a finished record is refused before the next job and before the first scoring", test_changed_record_refused)
q = run / "runs" / s[name]["run"] / "state.pt"
q.write_bytes(q.read_bytes()[:-1] + b"x")
# version 9.3: the changed network is found when the record is reconciled with its kept attempt, before any file: exit code 4
# (version 9.2 found it when decisions.json was written and ended with exit code 1)
check("a changed network is refused", call("cifar_score.py", "--run", run, "--data", WORK / "data", "--config", config_path, "--cpu", "--conditions", "clean,random1", "--out", WORK / "again")[0] == 4 and not (WORK / "again" / "scores.npz").exists())

# ---------------------------------------------------------------------------------------------- version 8
job8 = P.job("random1", "all", 1, T.spec("fixed", .001, 1.0))
manifest8 = V.read_json(WORK / "data" / "MANIFEST.json")
images8, broken8 = R.Images(WORK / "data", manifest8, torch.device("cpu")), R.Images(WORK / "data", dict(manifest8, sd=[0.0, 0.0, 0.0]), torch.device("cpu"))
tr8 = V.read_json(WORK / "scores" / "scores.json")["trainings"]
check("v8: scores.json of the worker run counts every training of the plan once, by condition and purpose, and it adds up",
      sorted(tr8) == ["clean", "random1"] and sum(v["planned_runs"] for v in tr8.values()) == len(list((run / "runs").iterdir())) and all(v["adds_up"] and v["attempts"] == v["planned_runs"] and v["repeats"] == 0 for v in tr8.values()),
      {k: v["by_purpose"] for k, v in tr8.items()})


def interrupted_before_second_record():
    """version 8: an interruption after the second attempt has ended, before record_attempt2.json is written (the first attempt
    still as <folder>__first), trains nothing again: the next call reads the kept result of the second attempt, writes its record and moves the
    first attempt; a third call returns the same record. Positive control: without the kept result the same folder trains again."""
    folder, sibling, control = WORK / "repeat_cut", WORK / "repeat_cut__first", WORK / "repeat_cut_control"
    folder.mkdir()
    keep_train, calls = R.train, []

    class Cut(Exception):
        pass

    def cut(*a, **k):
        out = keep_train(*a, **k)
        calls.append(1)
        if len(calls) == 2:
            raise Cut("interrupted after the second attempt, before its record")
        return out
    R.train = cut
    try:
        C.train_with_repeat(job8, broken8, dict(CONFIG, scale=8.0), folder, lambda **_: None, None, None)
        stopped = False
    except Cut:
        stopped = True
    finally:
        R.train = keep_train
    between = stopped and (sibling / "record.json").exists() and (folder / "attempt_result.json").exists() and not (folder / "record_attempt2.json").exists() and not (folder / "first_attempt").exists()
    shutil.copytree(folder, control)
    (control / "attempt_result.json").unlink()
    epochs, control_epochs = [], []
    r = C.train_with_repeat(job8, broken8, dict(CONFIG, scale=8.0), folder, lambda **row: epochs.append(row["epoch"]), None, None)
    again = C.train_with_repeat(job8, broken8, dict(CONFIG, scale=8.0), folder, lambda **row: epochs.append(row["epoch"]), None, None)
    R.train(job8, broken8, dict(CONFIG, scale=8.0), control, lambda **row: control_epochs.append(row["epoch"]), None, None, result=control / "attempt_result.json")
    return (between and not epochs and r["attempts"] == 2 and again == r and not sibling.exists() and (folder / "first_attempt" / "record.json").exists()
            and r["first_attempt"]["record_sha256"] == D.sha(folder / "first_attempt" / "record.json") and len(control_epochs) >= 1), (between, epochs, r.get("attempts"), control_epochs)


attempt("v8: an interruption before record_attempt2.json trains no third time; the record and the first attempt stay bound", interrupted_before_second_record)


def moment_not_finite():
    """version 8: all parameters, both Adam moments and the batch statistics are checked after every epoch, as in Part A. A second
    moment set to infinity after the first step (the update of that weight is then zero, so loss, weights and norm stay finite) ends the run as
    not finite with its reason. Positive control: the same run without the change is finite."""
    keep_step, hit = R.Stepper.step, []

    def step(self, eta, c):
        keep_step(self, eta, c)
        if not hit:
            hit.append(1)
            self.v[0] = math.inf
    folder, plain = WORK / "moment_inf", WORK / "moment_plain"
    folder.mkdir(), plain.mkdir()
    R.Stepper.step = step
    try:
        r = R.train(job8, images8, CONFIG, folder)
    finally:
        R.Stepper.step = keep_step
    p = R.train(job8, images8, CONFIG, plain)
    return (bool(hit) and not r["finite"] and not r["usable"] and r["reason"] == "a parameter, an Adam moment or a batch statistic was not finite after epoch 1"
            and None not in r["trace"]["loss"] and None not in r["trace"]["norm"] and p["finite"] and p["reason"] is None), (r.get("reason"), r["trace"]["loss"], p.get("finite"))


attempt("v8: an Adam moment that is not finite ends the run as not finite, with its reason", moment_not_finite)


def predictions_masked():
    """version 8: logits on the training images that are not finite give the prediction 255 everywhere (never a class) and empty
    counts of learned labels with the reason; finite logits give their classes and the counts (positive control)"""
    fine = torch.tensor([[2.0, 1.0, 0.0, 0.0], [0.0, 0.0, 3.0, 1.0], [0.0, 5.0, 0.0, 0.0]])
    bad = fine.clone()
    bad[1, 2], bad[2, 0] = math.inf, math.nan                                   # the infinite logit would be read as class 2
    observed, truth = np.array([0, 1, 1]), np.array([0, 2, 1])
    (p, ok), (q, q_ok) = CS.predictions(fine), CS.predictions(bad)
    good_counts, bad_counts = CS.memorised(p, ok, observed, truth), CS.memorised(q, q_ok, observed, truth)
    return (ok and p.tolist() == [0, 2, 1] and good_counts["train_correct_labels"] == 1.0 and good_counts["train_wrong_labels"] == 0.0
            and not q_ok and q.dtype == np.uint8 and q.tolist() == [255, 255, 255] and bad_counts["train_correct_labels"] is None and bad_counts["train_wrong_labels"] is None
            and bad_counts["train_reason"] == "the logits on the training images are not finite"), (p.tolist(), q.tolist(), bad_counts)


attempt("v8: predictions from logits that are not finite are stored as 255 and the counts of learned wrong labels are empty with the reason", predictions_masked)


def trainings_counted_once():
    """version 8: a repeated run without a scoring role (a search run, a trial that is not a result) is counted once;
    a run with two roles (none and early; the tuned run of B that exact|B falls back to) is one training and two roles; the purpose comes from
    the job. Positive control: the count by scoring role of version 7 gives 2 here instead of 3 repeats. Then the whole invented plan."""
    from types import SimpleNamespace
    lr, c = .001, "random1"
    search, search_gce = P.job(c, "inner", 9, T.spec("fixed", lr, .1)), P.job(c, "inner", 9, T.spec("fixed", lr, .1, loss="gce", q=.7))
    published, trial, result = (P.job(c, "all", 0, T.spec("A", lr, k)) for k in (T.PUBLISHED["A"], 7.0, 5.0))
    tuned_b, replay, none = P.job(c, "all", 0, T.spec("B", lr, 3.0)), P.job(c, "all", 0, T.spec("path", lr, path=[.1] * 20)), P.job(c, "all", 0, T.spec("none", lr), 12)
    reference, gce = P.job(c, "all", 0, T.spec("fixed", lr, .3)), P.job(c, "all", 0, T.spec("fixed", lr, .1, loss="gce", q=.7))
    jobs = [search, search_gce, published, trial, result, tuned_b, replay, none, reference, gce]
    roles = {"%s|%s" % (c, k): dict(run=v["id"], reason=None) for k, v in (("published|A|0", published), ("target|A|0", result), ("target|B|0", tuned_b), ("exact|B|0", tuned_b),
                                                                            ("none|none|0", none), ("early|none|0", none), ("target|fixed|0", reference), ("gce|fixed|0", gce))}
    roles[c + "|exact|A|0"] = dict(run=None, reason="no usable run")
    plan = SimpleNamespace(conditions=(c,), asked={j["id"]: j for j in jobs}, roles=roles)
    repeated = {search["id"], trial["id"], none["id"]}
    t = CS.trainings_of(plan, lambda i: dict(attempts=2, finite=True, first_attempt=dict(reason="the loss was not finite")) if i in repeated else dict(finite=True))[c]
    purposes = {j["id"]: CS.purpose(j, [k for k, r in roles.items() if r["run"] == j["id"]]) for j in jobs}
    want = dict(zip([j["id"] for j in jobs], ["search", "search GCE", "published", "trial, not a result", "tuning result", "tuning result", "exact", "none", "reference", "GCE"]))
    by_role = sum(r["run"] in repeated for r in roles.values())                # version 7 counted these
    ok = (purposes == want and t["planned_runs"] == 10 and t["attempts"] == 13 and t["repeats"] == 3 and by_role == 2
          and {x["run"]: x["purpose"] for x in t["repeated_once"]} == {search["id"]: "search", trial["id"]: "trial, not a result", none["id"]: "none"}
          and sorted(t["roles_of_repeated_runs"]) == ["early|none|0", "none|none|0"] and (t["roles"], t["roles_with_run"], t["runs_with_role"], t["roles_without_run"]) == (9, 8, 6, 1)
          and t["adds_up"] and t["by_purpose"]["none"] == dict(runs=1, attempts=2, repeated=1) and t["by_purpose"]["tuning result"] == dict(runs=2, attempts=2, repeated=0))
    ok &= CS.purpose(P.job(c, "all", 0, T.spec("fixed", lr, T.PUBLISHED["fixed"])), [c + "|published|fixed|0", c + "|target|fixed|0"]) == "published+reference"
    plan2, done2, _ = play()
    t2 = CS.trainings_of(plan2, done2.__getitem__)
    ok &= (sum(v["planned_runs"] for v in t2.values()) == len(done2) == len(plan2.asked) and all(v["adds_up"] and v["attempts"] == v["planned_runs"] and v["roles"] == 57 for v in t2.values())
           and all(v["by_purpose"]["search"]["runs"] == 7 and v["by_purpose"]["search GCE"]["runs"] == 7 for v in t2.values()))
    return ok, (purposes == want, t["planned_runs"], t["attempts"], t["repeats"], t["roles_of_repeated_runs"], by_role, {k: sorted(v["by_purpose"]) for k, v in t2.items()})


attempt("v8: repeats are counted once per physical training, by condition and purpose, apart from the scoring roles", trainings_counted_once)


def tables_v8():
    """version 8: without a target the report says that the hit rate is not available and prints the reconciled trainings; the
    count of finite networks with a decay factor that was not positive is checked, with the count without such a network as control"""
    import cifar_analyze as CA

    def scores_of(plan, done):
        return {role: dict(run=None, reason=x["reason"]) if x["run"] is None else dict(run=x["run"], reason=x["reason"], usable=done[x["run"]]["usable"], finite=True, dose=done[x["run"]]["dose"],
                                                                                    correct=60, n=100, ece=.05, nll=1.0, confidence=.6, train_correct_labels=.7, train_wrong_labels=.1)
                for role, x in plan.roles.items()}
    plan, done, _ = play("fixed")
    text = CA.report(CA.analyse(scores_of(plan, done), plan.notes, P.CONDITIONS, CS.trainings_of(plan, done.__getitem__)))
    no_target = text.count("Hit rate: not available, because there is no target.") == 3 and "Hits within 10%" not in text and text.count("Runs, attempts and roles add up: yes.") == 3
    plan, done, _ = play()
    sc = scores_of(plan, done)
    base = CA.analyse(sc, plan.notes, P.CONDITIONS)
    sc["clean|published|SWD|1"] = dict(sc["clean|published|SWD|1"], usable=False)   # a finite network whose decay factor was not positive
    res = CA.analyse(sc, plan.notes, P.CONDITIONS)
    text = CA.report(res)
    f, f0 = res["clean"]["factor_not_positive"], base["clean"]["factor_not_positive"]
    factor = ("published|SWD|1" in f and "published|SWD|1" not in f0 and len(f) == len(f0) + 1 and res["random1"]["factor_not_positive"] == base["random1"]["factor_not_positive"]
              and "a decay factor that was not positive: %d (" % len(f) in text and "Hits within 10%" in text and "Trainings of the plan: not available" in text)
    return no_target and factor, (no_target, f0, f)


attempt("v8: no target gives 'hit rate not available'; the count of non-positive factors is checked", tables_v8)


def tolerance_grid():
    """version 8: the tolerance is .00005 as named in the protocol; on 50,000 images it accepts the same counts as .000051 did:
    up to 2 images (.00004) from the published share; 3 images (.00006) are refused (positive control)"""
    big = np.arange(50000) % 10
    rows = []
    for c, w in (("random1", .1723), ("worst", .4021)):
        for d in range(-4, 5):
            v = big.copy()
            v[:round(w * 50000) + d] = (v[:round(w * 50000) + d] + 1) % 10
            rows.append((d, CD.check(big, {c: v}) == [], CD.check(big, {c: v}, tolerance=5.1e-5) == []))
    accepted = sorted({d for d, a, _ in rows if a})
    return all(a == b for _, a, b in rows) and accepted == [-2, -1, 0, 1, 2] and CD.check.__defaults__[1] == 5e-5, (accepted, [r for r in rows if r[1] != r[2]])


attempt("v8: the tolerance of the shares of wrong labels is .00005 and accepts the same counts on 50,000 images as .000051", tolerance_grid)

# ---------------------------------------------------------------------------------------------- lock record, pinned container, data of the main run
protocol = WORK / "F06_MC010_PROTOCOL.md"
protocol.write_text("# test protocol\n", encoding="utf-8", newline="\n")
files = [HERE / n for n in C.PROGRAMS] + sorted((HERE.parent / "src").glob("*.py")) + [config_path, protocol, PIN]
rel = lambda p: os.path.relpath(p, WORK).replace("\\", "/")


def lock_record(**changes):
    """LOCK.json as make_lock.py writes it; returns its digest"""
    listed = {rel(p): D.sha(p) for p in files}
    listed.update(changes)
    D.write_json(WORK / "LOCK.json", dict(change_id="F06-MC-010", protocol_sha256=D.sha(protocol), files={n: h for n, h in listed.items() if h is not None}))
    return D.sha(WORK / "LOCK.json")


def data_of(folder, digest, **more):
    """a copy of the data whose manifest names the published lock record, as cifar_data.py writes it for the main run"""
    shutil.copytree(WORK / "data", folder)
    D.write_json(folder / "MANIFEST.json", dict(V.read_json(WORK / "data" / "MANIFEST.json"), lock_sha256=digest, prepared_at="2026-12-18T12:00:00+03:00", **more))
    return folder


published = lock_record()
main_data = data_of(WORK / "data_main", published)
locked = lambda digest, data=main_data, pin=True: ("--data", data, "--config", config_path, "--cpu", "--conditions", "clean", "--freeze", WORK / "LOCK.json", "--lock-sha256", digest, "--max-runs", 1) + (("--image-digest", PIN) if pin else ())
one = call("cifar_run.py", "--run", WORK / "locked", *locked(lock_record()))
two = call("cifar_run.py", "--run", WORK / "locked2", *locked(lock_record(**{rel(HERE / "cifar_plan.py"): "0" * 64})))
three = call("cifar_run.py", "--run", WORK / "locked3", *locked(lock_record(**{rel(HERE / "cifar_train.py"): None})))
four = call("cifar_run.py", "--run", WORK / "locked4", *locked("0" * 64)) if lock_record() else None
check("with the published lock record the program starts; a changed or unlisted program and another digest are refused", (one[0], two[0], three[0], four[0]) == (75, 4, 4, 4), (one[0], two[0], three[0], four[0], one[1][-300:]))


def main_container():
    """v5 (decision 1): the main run needs the pinned graphics container, at the first start and at every later start"""
    a = call("cifar_run.py", "--run", WORK / "locked5", *locked(published, pin=False))
    b = call("cifar_run.py", "--run", WORK / "locked5", *locked(published), env_more=dict(F06_IMAGE=""))
    c = call("cifar_run.py", "--run", WORK / "locked", *locked(published), env_more=dict(F06_IMAGE=CPU_PIN))
    start = V.read_json(WORK / "locked" / "start.json")
    return (a[0] == 4 and "needs the file with the pinned container digests" in a[1] and b[0] == 4 and "F06_IMAGE is empty" in b[1] and c[0] == 4 and "not the pinned one" in c[1]
            and start["environment"]["image"] == GPU_PIN and start["image_digest_file"] == D.sha(PIN) and not (WORK / "locked5").exists()), (a[0], b[0], c[0])


attempt("v5: the main run refuses a missing file of pinned containers, an empty F06_IMAGE and another container; its start record names the pinned one", main_container)


def main_data_bound():
    """v5 (decisions 1 and 2): the data of the main run were prepared under the published lock record; the start record binds the whole manifest"""
    a = call("cifar_run.py", "--run", WORK / "locked6", *locked(published, data=WORK / "data"))
    other = data_of(WORK / "data_other_mean", published, mean=[.5, .5, .5])
    b = call("cifar_run.py", "--run", WORK / "locked", *locked(published, data=other))
    record = V.read_json(WORK / "locked" / "start.json")
    return (a[0] == 4 and "not prepared under the published lock record" in a[1] and b[0] == 4 and "data differs from the first start" in b[1]
            and record["data"]["mean"] == V.read_json(main_data / "MANIFEST.json")["mean"] and record["data"]["lock_sha256"] == published), (a[0], b[0])


attempt("v5: data that were not prepared under the published lock record are refused; another mean of the images is another start", main_data_bound)


def filled_without_start():
    shutil.copytree(WORK / "locked", WORK / "locked_copy", ignore=shutil.ignore_patterns("start.json"))
    code, out = call("cifar_run.py", "--run", WORK / "locked_copy", *locked(published))
    return code == 4 and "earlier run but no start.json" in out and not (WORK / "locked_copy" / "start.json").exists(), out[-160:]


attempt("v5: a filled run folder without its start record is refused", filled_without_start)


def data_main():
    """v5 (decision 2): cifar_data.py checks the lock record and its published digest before either file of the data is read"""
    base = ("--images", WORK / "no_images.tar.gz", "--labels", WORK / "no_labels.pt")
    a = call("cifar_data.py", *base, "--out", WORK / "prepared_a")
    b = call("cifar_data.py", *base, "--out", WORK / "prepared_b", "--freeze", WORK / "LOCK.json", "--lock-sha256", "0" * 64)
    c = call("cifar_data.py", *base, "--out", WORK / "prepared_c", "--freeze", WORK / "LOCK.json", "--lock-sha256", lock_record())
    CD.store(WORK / "prepared_d", x, y, xt, yt, labels, {"artificial": "0"}, "f" * 64)
    m = V.read_json(WORK / "prepared_d" / "MANIFEST.json")
    return (a[0] == 4 and b[0] == 4 and "not the published one" in b[1] and c[0] != 4 and "no_images" in c[1] and not any((WORK / n).exists() for n in ("prepared_a", "prepared_b", "prepared_c"))
            and m["lock_sha256"] == "f" * 64 and m["prepared_at"].startswith("20")), (a[0], b[0], c[0])


attempt("v5: the CIFAR data are opened only after the lock record and its published digest were checked; the manifest names the digest and the time", data_main)

# ---------------------------------------------------------------------------------------------- version 9: binding, claims, job names, lock, job files
S9, S9B, CFG8 = "a" * 64, "b" * 64, dict(CONFIG, scale=8.0)


def outcome(fn):
    try:
        return "ok", fn()
    except (ValueError, RuntimeError) as e:
        return type(e).__name__, str(e)


def test_checkpoint_bound():
    """version 9: a checkpoint and a kept result name the run, its settings, the start and the attempt; a checkpoint of attempt 1
    is refused as attempt 2 (v8c continued it), the same binding goes on (negative control), and the kept result names its binding and jobs"""
    folder = WORK / "bind9"
    folder.mkdir()
    one, two = C.binding(job8, S9, 1), C.binding(job8, S9, 2, "f" * 64)
    first = R.train(job8, images8, CONFIG, folder, stop_at=0, start=S9, bind=one)
    wrong = outcome(lambda: R.train(job8, images8, CONFIG, folder, start=S9, bind=two))
    done = R.train(job8, images8, CONFIG, folder, start=S9, result=folder / C.KEPT, bind=one)
    entry = R.kept_entry(folder / C.KEPT, job8, folder, S9, one)
    foreign = outcome(lambda: R.kept_entry(folder / C.KEPT, job8, folder, S9, two))
    return (first is None and wrong[0] == "ValueError" and "another run, setting or attempt" in wrong[1] and done is not None and entry["bind"] == one
            and entry["jobs"] == [os.environ.get("SLURM_JOB_ID")] and foreign[0] == "ValueError" and one["settings"] != C.binding(dict(job8, seed=2), S9, 1)["settings"]), (wrong, foreign)


attempt("test_checkpoint_bound: v9: checkpoints and kept results are bound to run, settings, start and attempt", test_checkpoint_bound)


def test_second_state_and_foreign_first_attempt():
    """version 9: at both interruption boundaries of a run trained twice (after the move of the first attempt, before
    record_attempt2.json; after record_attempt2.json, before publication) a changed network of the second attempt and a first attempt of another
    start are refused and nothing is trained. v8c returned record_attempt2.json without its kept result (changed second state accepted) and
    took any first attempt before record_attempt2.json (foreign first attempt accepted). Negative control: the untouched copies give the record
    of the first call, bound to the first record, without training"""
    base, other = WORK / "twice9", WORK / "twice9b"
    base.mkdir(), other.mkdir()
    r = C.train_with_repeat(job8, broken8, CFG8, base, lambda **_: None, None, S9)
    C.train_with_repeat(job8, broken8, CFG8, other, lambda **_: None, None, S9B)
    rows, epochs = {}, []
    for boundary in ("before record_attempt2.json", "after record_attempt2.json"):
        for case in ("untouched", "changed second state", "foreign first attempt"):
            folder = WORK / ("twice9_%d_%d" % (len(rows) // 3, len(rows) % 3))
            shutil.copytree(base, folder)
            first = folder.with_name(folder.name + "__first")
            os.rename(folder / "first_attempt", first)
            if boundary.startswith("before"):
                (folder / "record_attempt2.json").unlink()
            if case == "changed second state":
                p = folder / "state.pt"
                p.write_bytes(p.read_bytes()[:-1] + bytes([p.read_bytes()[-1] ^ 1]))
            if case == "foreign first attempt":
                shutil.rmtree(first)
                shutil.copytree(other / "first_attempt", first)
            rows[boundary, case] = outcome(lambda: C.train_with_repeat(job8, broken8, CFG8, folder, lambda **row: epochs.append(row["epoch"]), None, S9))
    fine = [rows[b, "untouched"] for b in ("before record_attempt2.json", "after record_attempt2.json")]
    ok = (r["attempts"] == 2 and r["bind"] == C.binding(job8, S9, 2, r["first_attempt"]["record_sha256"]) and not epochs
          and all(x[0] == "ok" and x[1] == r for x in fine)
          and all(rows[b, "changed second state"][0] == "ValueError" and rows[b, "foreign first attempt"][0] == "RuntimeError" for b in ("before record_attempt2.json", "after record_attempt2.json")))
    return ok, ({k: v[0] for k, v in rows.items()}, epochs)


attempt("test_second_state_and_foreign_first_attempt: v9: a changed second state and a foreign first attempt are refused at both interruption boundaries", test_second_state_and_foreign_first_attempt)


def test_completion_rechecked_under_claim():
    """version 9: a worker that gets the claim of a run which another worker published (and released) between the first check and
    the claim does not train it again and frees the claim (v8c trained it); an open run gives the claim (negative control)"""
    run9 = WORK / "claims9"
    (run9 / "claims").mkdir(parents=True), (run9 / "runs").mkdir()
    x, y = dict(id="r9_published_meanwhile"), dict(id="r9_open")
    keep_take = C.Claim.take

    def take(self):
        got = keep_take(self)
        if self.path.stem == x["id"]:
            (run9 / "runs" / x["id"]).mkdir()
            D.write_json(run9 / "runs" / x["id"] / "record.json", {})
        return got
    C.Claim.take = take
    try:
        meanwhile = C.take_open(run9, x)
    finally:
        C.Claim.take = keep_take
    claim = C.take_open(run9, y)
    ok = meanwhile is None and not (run9 / "claims" / (x["id"] + ".json")).exists() and claim is not None and claim.mine()
    claim.free()
    return ok, (meanwhile, claim)


attempt("test_completion_rechecked_under_claim: v9: completion is checked again under the acquired claim", test_completion_rechecked_under_claim)


def test_stale_takeover_serialized():
    """version 9: a worker that saw a stale claim, while another worker took it over before the rename, puts the new claim back
    and does not take the run (v8c moved the new claim away and took the run: two owners); a stale claim that nobody touches is taken over once
    (negative control)"""
    p = WORK / "claims9" / "claims" / "r9_stale.json"
    D.write_json(p, dict(token="dead"))
    os.utime(p, (time.time() - 3600,) * 2)
    keep_token = C.token_of

    def token_of(path):
        t = keep_token(path)
        if Path(path) == p and t == "dead":                                    # between observation and rename another worker takes over
            p.unlink()
            D.write_json(p, dict(token="other"))
        return t
    w = C.Claim(WORK / "claims9", "r9_stale")
    C.token_of = token_of
    try:
        raced = w.take()
    finally:
        C.token_of = keep_token
    kept_other = C.token_of(p) == "other" and not w.mine()
    D.write_json(p, dict(token="dead"))
    os.utime(p, (time.time() - 3600,) * 2)
    w2 = C.Claim(WORK / "claims9", "r9_stale")
    once = w2.take() and w2.mine() and not C.Claim(WORK / "claims9", "r9_stale").take()
    w2.free()
    return raced is False and kept_other and once, (raced, kept_other, once)


attempt("test_stale_takeover_serialized: v9: stale-claim takeover cannot interleave into two owners", test_stale_takeover_serialized)


def test_one_worker_per_run_folder():
    """version 9: with --single a worker holds the run folder and frees it at the end; a second worker is
    refused (exit code 4) while another one holds it, naming its job. Every log line names the job (completion included; v8c wrote no job on
    it), the record names its job, the jobs of its attempt and its binding, and start.json names the job of the first start"""
    r9 = WORK / "single9"
    holder = r9 / "claims" / (C.ONE_WORKER + ".json")
    arg = ("--run", r9, "--data", WORK / "data", "--config", config_path, "--cpu", "--conditions", "clean", "--trial", "--max-runs", 1, "--single")
    a = call("cifar_run.py", *arg, env_more=dict(SLURM_JOB_ID="4242"))
    freed = not holder.exists()
    D.write_json(holder, dict(token="other", job="777", host="gpunode9", since="2026-12-20T16:00:00+03:00"))
    b = call("cifar_run.py", *arg, env_more=dict(SLURM_JOB_ID="4243"))
    holder.unlink()
    lines = [json.loads(line) for p in (r9 / "units").glob("*.jsonl") for line in p.read_text(encoding="utf-8").splitlines()]
    rec = V.read_json(next((r9 / "runs").glob("*/record.json")))
    start = V.read_json(r9 / "start.json")
    plan9 = C.plan_of(r9, CONFIG, manifest, ("clean",))
    plan9.open_runs()                                                          # fix 1: Plan.asked is filled only by open_runs() (cifar_plan.py 124)
    job9 = plan9.asked.get(rec["id"])
    ok = (a[0] == 75 and freed and b[0] == 4 and "another worker holds this run folder" in b[1] and "job 777" in b[1] and lines
          and all(x.get("job") in ("4242", "4243") and x.get("host") for x in lines) and any(x["state"] == "completed" and x["job"] == "4242" for x in lines)
          and rec["job"] == "4242" and rec["jobs"] == ["4242"] and job9 is not None and rec["bind"] == C.binding(job9, D.sha(r9 / "start.json"), 1)
          and start["first_job"] == "4242")
    return ok, (a[0], b[0], freed, sorted({x["state"] for x in lines}), rec["id"], job9 is not None, b[1][-200:])


attempt("test_one_worker_per_run_folder: v9: one worker per run folder with --single; every event names its job", test_one_worker_per_run_folder)


def test_every_log_line_names_the_job():
    """version 9: every line of the log of the units names the Slurm job and the host, also an interruption (v8c:
    only the lines that passed the job explicitly); a job given explicitly stays (negative control)"""
    (WORK / "note9").mkdir()
    keep = os.environ.get("SLURM_JOB_ID")
    os.environ["SLURM_JOB_ID"] = "5151"
    try:
        C.note(WORK / "note9", "units", run="x", state="interrupted")
        C.note(WORK / "note9", "units", run="x", state="running", job="explicit")
    finally:
        if keep is None:
            os.environ.pop("SLURM_JOB_ID", None)
        else:
            os.environ["SLURM_JOB_ID"] = keep
    rows = C.read_log(WORK / "note9")
    return [(x["state"], x["job"]) for x in rows] == [("interrupted", "5151"), ("running", "explicit")] and all(x["host"] for x in rows), rows


attempt("test_every_log_line_names_the_job: v9: every log line of the worker names the Slurm job", test_every_log_line_names_the_job)


def test_history_reconciled():
    """version 9: attempts are reconciled with the execution history. A run with two logged completions, a published run the plan
    did not ask for, a folder left in work/ and an unreadable log line are faults (positive control); the consistent history of a run trained
    twice across two jobs adds up (negative control), and so does the worker run of these tests"""
    recs = {"a": dict(attempts=1), "b": dict(attempts=2)}
    rows = [dict(run="a", state="running", job="1"), dict(run="a", state="completed", job="1"), dict(run="b", state="running", job="1"), dict(run="b", state="repeated once", job="1"),
            dict(run="b", state="interrupted", job="1"), dict(run="b", state="running", job="2"), dict(run="b", state="completed", job="2")]
    good9 = CS.reconcile(recs, rows, ["a", "b"], [])
    bad9 = CS.reconcile(recs, rows + [dict(run="a", state="completed", job="3")], ["a", "b", "c"], ["b__first"], 1)
    real = V.read_json(WORK / "scores" / "scores.json")["history"]
    ok = (good9["adds_up"] and good9["jobs"] == ["1", "2"] and good9["attempts"] == 3 and good9["completions_logged"] == 2 and good9["repeats_logged"] == 1
          and not bad9["adds_up"] and len(bad9["faults"]) == 4 and real["adds_up"] and real["runs"] == real["completions_logged"] > 0)
    return ok, (bad9["faults"], real["faults"][:3])


attempt("test_history_reconciled: v9: attempts are reconciled with the log of all workers", test_history_reconciled)


def test_lock_checked_before_inputs():
    """version 9 (Part B half): cifar_data.lock_faults, which jobs/cifarprep7.slurm runs before it hashes the CIFAR inputs, accepts
    the published lock record (negative control) and refuses another digest, a missing digest and a changed program; in the job file the
    check comes before the first hashing of an input (v8c hashed the inputs before Python had read the record)"""
    published9 = lock_record()
    ok_lock = CD.lock_faults(WORK / "LOCK.json", published9)
    other, missing = CD.lock_faults(WORK / "LOCK.json", "0" * 64), CD.lock_faults(WORK / "LOCK.json", None)
    changed = CD.lock_faults(WORK / "LOCK.json", lock_record(**{rel(HERE / "cifar_plan.py"): "0" * 64}))
    lock_record()
    job = (HERE.parent / "jobs" / "cifarprep7.slurm").read_text(encoding="utf-8")
    order = 0 < job.find("CD.lock_faults(") < job.find('sha256sum "$IMAGES"') and job.find("CD.lock_faults(") < job.find("cifar_data.py\" --images")
    return (ok_lock == [] and "the lock record is not the published one" in other and missing and any(f.startswith("changed or missing") for f in changed) and order), (ok_lock, other, changed, order)


attempt("test_lock_checked_before_inputs: v9: the lock record is validated completely before a CIFAR input is hashed or read", test_lock_checked_before_inputs)


def test_job_files_bind_the_device():
    """version 9: a static pin of the job files, which only a GPU job
    can run (jobs/gpucheck7.slurm exercises the device check itself). Both GPU job files refuse an empty CUDA_VISIBLE_DEVICES before the
    container starts, pass it into apptainer exec --cleanenv, check the device inside before the speed run or any training or scoring, and
    pass --single and the minutes guard; every job file of Part B prints scontrol show job before its work. v8c had none of these"""
    text = {n: (HERE.parent / "jobs" / (n + ".slurm")).read_text(encoding="utf-8") for n in ("gpucheck7", "cifar5", "cifarprep7", "prepnew7")}
    out = {}
    for n in ("gpucheck7", "cifar5"):
        t = text[n]
        # version 9.2: the device block (GRES index -> minor number -> UUID) replaces the refusal of an empty CUDA_VISIBLE_DEVICES
        refuse, box, inside = t.find("# >>> device block"), t.find("in_box() {"), t.find("norm(seen[0]) == norm(want)")
        work = t.find("cifar_speed.py\" \"$O/speed\"") if n == "gpucheck7" else t.find("cifar_run.py\" --run")
        out[n] = (0 < refuse < box < inside < work and 'CUDA_VISIBLE_DEVICES="$CVD"' in t[box:box + 400] and "--query-gpu=index,uuid,name,memory.used,memory.total,utilization.gpu" in t
                  and 'nvidia-smi -i "$SET"' in t and 'CVD="$UUID"' in t and "exit 4" in t[inside:inside + 1200])
    out["cifar5 single and minutes"] = "--minutes \"$M\" --single" in text["cifar5"] and "--out \"$W/out/${R}_scores\" --minutes \"$M\"" in text["cifar5"]
    out["gpucheck7 rules A, B, GCE"] = 'for k in ("A", "B", "gce")' in text["gpucheck7"] and "rules_continued_is_identical" in text["gpucheck7"]
    for n, t in text.items():
        out["log " + n] = 0 < t.find("scontrol -d -o show job") < t.find('cd "$W"') and 'echo "SCONTROL $JOBINFO"' in t and "ARGUMENTS" in t
    return all(out.values()), {k: v for k, v in out.items() if not v}


attempt("test_job_files_bind_the_device: v9: the GPU job files bind and check the assigned GPU; every job log names the job", test_job_files_bind_the_device)


# ---------------------------------------------------------------------------------------------- version 9.1
def test_early_network_bound():
    """version 9.1: the sha256 of the early network is recorded when it is written and carried in every later checkpoint. After a
    checkpoint beyond the stopping epoch, another valid network in its place and a missing one are refused before the continuation, and an
    added network before the record (v9b went on and gave the substituted network a fresh checksum at completion). Negative control: the
    untouched copy goes on, and its kept result names the early network with the checksum recorded when it was written"""
    job5 = P.job("random1", "all", 1, T.spec("none", .001), 1)
    base = WORK / "early9"
    base.mkdir()
    first = R.train(job5, images8, CONFIG, base, stop_at=0, start=S9)            # epoch 1, the stopping epoch: state_stop.pt and a checkpoint
    second = R.train(job5, images8, CONFIG, base, stop_at=0, start=S9)           # epoch 2: a checkpoint beyond the stopping epoch
    written = torch.load(base / "checkpoint.pt", weights_only=True)["state"].get("stop_sha256")
    out = {}
    for case in ("untouched", "changed", "missing", "added"):
        f = WORK / ("early9_" + case)
        shutil.copytree(base, f)
        if case == "changed":
            shutil.copyfile(WORK / "one" / "state.pt", f / "state_stop.pt")    # a valid network of another training
        if case == "missing":
            (f / "state_stop.pt").unlink()
        if case == "added":
            shutil.copyfile(WORK / "one" / "state.pt", f / "state_extra.pt")
        out[case] = outcome(lambda: R.train(job5, images8, CONFIG, f, start=S9, result=f / C.KEPT))
    entry = R.kept_entry(WORK / "early9_untouched" / C.KEPT, job5, WORK / "early9_untouched", S9) if out["untouched"][0] == "ok" else {}
    ok = (first is None and second is None and written == R.file_sha(base / "state_stop.pt") and out["untouched"][0] == "ok"
          and entry.get("stop_sha256") == written and entry["states"].get("state_stop.pt") == written
          and out["changed"][0] == "ValueError" and "early network" in out["changed"][1] and out["missing"][0] == "ValueError" and "early network" in out["missing"][1]
          and out["added"][0] == "ValueError" and "stored networks" in out["added"][1])
    return ok, {k: (v[0], str(v[1])[-120:]) for k, v in out.items()}


attempt("test_early_network_bound: v9.1: the early network is bound to the checksum recorded when it was written", test_early_network_bound)


def test_feedback_exercised():
    """version 9.1: with three epochs the controller of A and B updates after epoch 2 and epoch 3 applies a positive coefficient;
    a training interrupted after epoch 2, so that the updated coefficient crosses the checkpoint, gives the same applied coefficient trace and
    the same network. Positive control: with two epochs, the length of the speed check of v9b, the coefficient stays zero throughout. The speed
    check and the verdict of gpucheck7 are pinned to three epochs, the interruption after epoch 2, the trace comparison and constant-rule GCE"""
    out = {}
    for rule in ("A", "B"):
        job7 = P.job("random1", "all", 1, T.spec(rule, .001, 400.0))
        a, b, c = (WORK / ("feedback9_%s_%s" % (rule, n)) for n in ("whole", "cut", "two"))
        a.mkdir(), b.mkdir(), c.mkdir()
        whole = R.train(job7, images8, dict(CONFIG, epochs=3), a)
        cut = [R.train(job7, images8, dict(CONFIG, epochs=3), b, stop_at=0) for _ in range(2)]
        cut.append(R.train(job7, images8, dict(CONFIG, epochs=3), b))
        two = R.train(job7, images8, dict(CONFIG, epochs=2), c)
        t = whole["trace"]
        out[rule] = (t["internal"][:2] == [0, 0] and t["internal"][2] > 0 and (t["coefficient"][2] or 0) > 0 and cut[:2] == [None, None]
                     and plain(cut[2]) == plain(whole) and same(a / "state.pt", b / "state.pt") and max(two["trace"]["internal"]) == 0)
    speed = (HERE / "cifar_speed.py").read_text(encoding="utf-8")
    verdict = (HERE.parent / "jobs" / "gpucheck7.slurm").read_text(encoding="utf-8")
    pins = ("FEEDBACK_EPOCHS, FEEDBACK_STOP = 3, 2" in speed and 'SPECS["gce"] = dict(rule="fixed"' in speed and "rules_applied_trace" in speed
            and 'at[k]["first"] == at[k]["repeat"] == at[k]["continued"]' in verdict and 'at[k]["first"]["internal"][2] > 0' in verdict and 'rs.get("gce_rule") == "fixed"' in verdict)
    return all(out.values()) and pins, (out, pins)


attempt("test_feedback_exercised: v9.1: the GPU check of A and B exercises a controller update and its application; GCE uses the constant rule", test_feedback_exercised)


def test_job_routes():
    """version 9.1 (job files only): cifar5.slurm states the four-hour plan with --minutes 225 in both routes and has no
    longer example (v9b advertised 4200 minutes under three days); the two preparation jobs keep their debug defaults and name the fallback on
    the normal CPU_PARTITION partition with -p CPU_PARTITION -c 56"""
    text = {n: (HERE.parent / "jobs" / (n + ".slurm")).read_text(encoding="utf-8") for n in ("cifar5", "cifarprep7", "prepnew7")}
    c5 = text["cifar5"]
    route = ("4200" not in c5 and "3-00:00:00" not in c5 and "#SBATCH --time=04:00:00" in c5 and 'M="${8:-225}"' in c5 and c5.count("--time=04:00:00 --no-requeue") >= 4
             and "run, fallback route: sbatch -p GPU_PARTITION" in c5 and "run, main route:     sbatch -p debug -C GPU_PARTITION" in c5)
    prep = all("#SBATCH -p debug" in t and "#SBATCH -c 4" in t and "fallback route: sbatch -p CPU_PARTITION -c 56" in t for n, t in text.items() if n != "cifar5")
    return route and prep, (route, prep)


attempt("test_job_routes: v9.1: the job files state the four-hour plan and the CPU_PARTITION fallback of the preparations", test_job_routes)

# ---------------------------------------------------------------------------------------------- version 9.2
STUB_NVIDIA_SMI = """#!/bin/bash
# stub of nvidia-smi for the device tests: the GPUs of STUB_GPUS, one per line "index|uuid|name|minor number"
case "$*" in
  -q)
    while IFS='|' read -r i u n m; do
      [ -n "$i" ] || continue
      echo "GPU 00000000:0$i:00.0"
      echo "    Product Name                          : $n"
      echo "    GPU UUID                              : $u"
      echo "    Minor Number                          : $m"
    done <<< "$STUB_GPUS"
    exit 0 ;;
  *--query-gpu=index,uuid,name,memory.used*)
    echo "index, uuid, name, memory.used [MiB], memory.total [MiB], utilization.gpu [%]"
    while IFS='|' read -r i u n m; do
      if [ -n "$i" ]; then echo "$i, $u, $n, 1 MiB, 16384 MiB, 0 %"; fi
    done <<< "$STUB_GPUS"
    exit 0 ;;
  "-i "*)
    while IFS='|' read -r i u n m; do
      if [ "$i" = "$2" ] || [ "$u" = "$2" ]; then echo "$u"; exit 0; fi
    done <<< "$STUB_GPUS"
    echo "No devices were found"
    exit 6 ;;
  *)
    echo "stub nvidia-smi: unexpected arguments: $*" >&2
    exit 2 ;;
esac
"""
STUB_SCONTROL = """#!/bin/bash
# stub of scontrol for the device tests: the GRES index of STUB_IDX (no index if it is unset or empty)
if [ -n "${STUB_IDX:-}" ]; then g="GRES=gpu:1(IDX:$STUB_IDX)"; else g="GRES=gpu:1"; fi
echo "JobId=${SLURM_JOB_ID:-0} JobName=f06-device-test Partition=debug TimeLimit=01:00:00 JOB_GRES=gpu:1   Nodes=gpunode9 CPU_IDs=0-9 Mem=20000 $g MinCPUsNode=10"
"""


def test_gpu_bound_by_gres_index(bash=None):
    """version 9.2: the device block of jobs/gpucheck7.slurm and jobs/cifar5.slurm (the same lines in both) identifies the GPU from
    the GRES index of the job and the minor number of the node's GPUs, independently of CUDA_VISIBLE_DEVICES. It runs here in bash with stub
    nvidia-smi and scontrol first on PATH. Positive: a node that confines the job (one GPU, minor 2, IDX 2, variable 0, as on
    gpunode1); a node that does not (four GPUs, IDX 2, variable 2); the same with the variable unset and empty: the UUID of the GPU with minor
    number 2 is passed. Negative, each with exit code 4 before any work: minor number different from IDX; two GPUs with that minor number; IDX
    missing; a variable that names another GPU; a GPU that is not a V100. v9.1 bound the GPU through CUDA_VISIBLE_DEVICES alone (an empty
    variable was refused, a variable naming the wrong GPU was followed)"""
    bash = bash or shutil.which("bash")
    if bash is None:
        return False, "bash is not on PATH"
    stub = WORK / "stub_bin"
    stub.mkdir(exist_ok=True)
    for name, body in (("nvidia-smi", STUB_NVIDIA_SMI), ("scontrol", STUB_SCONTROL)):
        (stub / name).write_text(body, encoding="utf-8", newline="\n")
        (stub / name).chmod(0o755)
    v100, p100 = "Tesla V100-SXM2-16GB", "Tesla P100-PCIE-16GB"
    u = lambda i: "GPU-%08d-0000-0000-0000-%012d" % (i, i)
    four = [(i, u(i), v100, i) for i in range(4)]
    cases = [("confined node: one GPU, minor 2, IDX 2, variable 0", [(0, u(2), v100, 2)], "2", "0", 0),
             ("unconfined node: four GPUs, IDX 2, variable 2", four, "2", "2", 0),
             ("unconfined node: four GPUs, IDX 2, variable unset", four, "2", None, 0),
             ("unconfined node: four GPUs, IDX 2, variable empty", four, "2", "", 0),
             ("minor number different from IDX", [(0, u(1), v100, 1)], "2", "0", 4),
             ("two GPUs with the minor number of IDX", [(0, u(1), v100, 2), (1, u(2), v100, 2)], "2", None, 4),
             ("IDX missing", four, None, "2", 4),
             ("the variable names another GPU", four, "2", "1", 4),
             ("the GPU is not a V100", [(0, u(2), p100, 2)], "2", "0", 4)]
    blocks, out = {}, {}
    for n in ("gpucheck7", "cifar5"):
        t = (HERE.parent / "jobs" / (n + ".slurm")).read_text(encoding="utf-8")
        blocks[n] = t[t.index("# >>> device block"):t.index("# <<< device block <<<")]
        script = WORK / ("device_block_%s.sh" % n)
        script.write_text("set -euo pipefail\n" + blocks[n] + 'echo "WORK WOULD START: CUDA_VISIBLE_DEVICES=$CVD"\n', encoding="utf-8", newline="\n")
        for label, gpus, idx, cvd, want in cases:
            env = dict(os.environ, PATH=str(stub) + os.pathsep + os.environ.get("PATH", ""), SLURM_JOB_ID="4711", STUB_GPUS="\n".join("|".join(map(str, g)) for g in gpus))
            env.pop("CUDA_VISIBLE_DEVICES", None), env.pop("STUB_IDX", None)
            if cvd is not None:
                env["CUDA_VISIBLE_DEVICES"] = cvd
            if idx is not None:
                env["STUB_IDX"] = idx
            p = subprocess.run([bash, str(script)], env=env, capture_output=True, text=True, timeout=60)
            if want == 0:
                ok = (p.returncode == 0 and "WORK WOULD START: CUDA_VISIBLE_DEVICES=%s" % u(2) in p.stdout and "GRES index 2, minor number 2, %s" % u(2) in p.stdout
                      and "passed into the container: CUDA_VISIBLE_DEVICES=%s" % u(2) in p.stdout)
            else:
                ok = p.returncode == 4 and "REFUSED" in p.stdout and "WORK WOULD START" not in p.stdout
            out["%s: %s" % (n, label)] = True if ok else (p.returncode, (p.stdout + p.stderr)[-300:])
    return all(v is True for v in out.values()) and blocks["gpucheck7"] == blocks["cifar5"], {k: v for k, v in out.items() if v is not True}


attempt("test_gpu_bound_by_gres_index: v9.2: the GPU is bound through the GRES index and the minor number, on confining and non-confining nodes", test_gpu_bound_by_gres_index)
print("%d passed, %d failed" % (good, bad))
sys.exit(bad > 0)
