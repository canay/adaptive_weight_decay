"""F06-MC-010 Part B: speed, memory and repeatability of the training program on one GPU, with random images and random labels.

  python cifar/cifar_speed.py <output folder>

No CIFAR file is read. The numbers decide the memory layout and the deterministic mode before any result exists (protocol Section 15).

Version 9: besides the constant rule, the trainings of rule A, rule B and the GCE run are also repeated and continued (stopped
after one epoch and continued) in the setting of the rule rows (CONFIG: deterministic mode, channels last, half precision, the setting of
configs/cifar.json), about two minutes more. speed.json names that setting (rules_setting) and the results (rules_repeat_is_identical,
rules_continued_is_identical); jobs/gpucheck7.slurm requires them identical and the setting equal to configs/cifar.json. Every row keeps its
seconds per epoch.

Version 9.1: A and B are repeated and continued with three epochs (the controller updates after epoch 2 and epoch 3 applies
the new coefficient; two epochs never update), the continued training is interrupted after epoch 2, and the applied coefficient trace of
the first, repeated and continued training is recorded (rules_applied_trace). The GCE row and its repeat and continuation use the constant
rule, as D7 does. gpucheck7's verdict requires identical traces and a positive applied coefficient in epoch 3.
"""
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
import numpy as np
import torch

import cifar_train as R

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
CONFIG = dict(lr=.001, batch=128, epochs=2, classes=10, width=64, blocks=[2, 2, 2, 2], amp=True, channels_last=True, checkpoint=10, deterministic=True)
N, RESULT = 50000, dict(rows=[])
device = torch.device("cuda")
RESULT.update(device=torch.cuda.get_device_name(device), torch=torch.__version__, cuda=torch.version.cuda, cudnn=torch.backends.cudnn.version(), architectures=torch.cuda.get_arch_list(), host=os.uname().nodename)
print(json.dumps(RESULT), flush=True)
g = np.random.default_rng(1)
images = R.Images.__new__(R.Images)
images.labels = {"clean": g.integers(0, 10, N), "held_clean": np.zeros(N, bool)}
images.load(torch.from_numpy(g.integers(0, 256, (N, 3, 32, 32), dtype=np.uint8)), dict(mean=[.5] * 3, sd=[.25] * 3), device)


def run(name, spec, stop=0, **more):
    """one short training; returns the record and the final weights. stop: the number of epochs after which the training is interrupted and
    then continued (version 9.1: also more than one; True counts as one)"""
    config = dict(CONFIG, **more)
    torch.use_deterministic_algorithms(config["deterministic"])
    torch.backends.cudnn.benchmark = not config["deterministic"]
    torch.cuda.reset_peak_memory_stats()
    folder = OUT / name
    folder.mkdir(exist_ok=True)
    job = dict(id=name, condition="clean", part="all", seed=0, spec=dict(spec, lr=config["lr"]))
    r = R.train(job, images, config, folder, stop_at=time.time() if stop else None)
    if stop:                                                                 # the first call ended after one epoch; the last one goes on
        assert r is None and (folder / "checkpoint.pt").exists()
        for _ in range(int(stop) - 1):                                       # version 9.1: each further call ends after one more epoch
            r = R.train(job, images, config, folder, stop_at=time.time())
            assert r is None and (folder / "checkpoint.pt").exists()
        r = R.train(job, images, config, folder)
    state = torch.load(folder / "state.pt", weights_only=True)
    (folder / "state.pt").unlink()
    row = dict(name=name, spec=spec, settings=more, seconds=[round(x, 2) for x in r["trace"]["seconds"]], retries=r["trace"]["retries"], usable=r["usable"], memory_gb=round(torch.cuda.max_memory_allocated() / 2 ** 30, 2))
    RESULT["rows"].append(row)
    print(json.dumps(row), flush=True)
    return r, state


def equal(a, b):
    strip = lambda r: {k: v for k, v in r.items() if k not in ("seconds", "trace", "id")}
    traces = all(a[0]["trace"][k] == b[0]["trace"][k] for k in a[0]["trace"] if k != "seconds")
    return bool(strip(a[0]) == strip(b[0]) and traces and all(torch.equal(a[1][k], b[1][k]) for k in a[1]))


fixed = dict(rule="fixed", strength=.1)
run("warm_up", fixed)
first = {}
for deterministic in (True, False):
    for last in (True, False):
        first[deterministic, last] = run("fixed_%s_%s" % ("deterministic" if deterministic else "free", "last" if last else "first"), fixed, deterministic=deterministic, channels_last=last)
run("fixed_deterministic_last_single_precision", fixed, amp=False)
SPECS, rules = {}, {}
for rule, strength in (("A", 1.0), ("B", 1.0), ("AdaDecay", 1.0), ("AWD", .022), ("SWD", .0005), ("CWD", 1.0)):     # version 8: B as well
    SPECS[rule] = dict(rule=rule, strength=strength, **({"alpha": 4.0} if rule == "AdaDecay" else {}))
    rules[rule] = run("rule_" + rule, SPECS[rule])
SPECS["gce"] = dict(rule="fixed", strength=.1, loss="gce", q=.7)              # version 9.1: GCE with the constant rule, as in D7
rules["gce"] = run("gce", SPECS["gce"])
RESULT["repeat_is_identical"] = {("deterministic" if d else "free") + (", channels last" if l else ", channels first"): equal(v, run("repeat_%d_%d" % (d, l), fixed, deterministic=d, channels_last=l)) for (d, l), v in first.items() if d or l}
RESULT["continued_is_identical"] = {("channels last" if l else "channels first"): equal(first[True, l], run("continued_%d" % l, fixed, stop=True, channels_last=l)) for l in (True, False)}
# version 9: rule A, rule B and the GCE run repeated and continued in the setting of their rows above (no further settings).
# Version 9.1: with two epochs the controller of A and B never updates (2 <= w + 1 < windows cannot hold), so A and B are
# checked with three epochs: the controller updates after epoch 2 and epoch 3 applies the new coefficient; the continued training is
# interrupted after epoch 2, so that the updated coefficient crosses the checkpoint. The applied coefficient trace (internal coefficient and
# applied decay coefficient per epoch) of the first, the repeated and the continued training is recorded and compared. GCE: constant rule.
FEEDBACK_EPOCHS, FEEDBACK_STOP = 3, 2
ref = {k: run("feedback_" + k, SPECS[k], epochs=FEEDBACK_EPOCHS) for k in ("A", "B")}
rep = {k: run("repeat_feedback_" + k, SPECS[k], epochs=FEEDBACK_EPOCHS) for k in ("A", "B")}
cont = {k: run("continued_feedback_" + k, SPECS[k], stop=FEEDBACK_STOP, epochs=FEEDBACK_EPOCHS) for k in ("A", "B")}
ref["gce"], rep["gce"], cont["gce"] = rules["gce"], run("repeat_gce", SPECS["gce"]), run("continued_gce", SPECS["gce"], stop=True)
applied = lambda r: dict(internal=r[0]["trace"]["internal"], coefficient=r[0]["trace"]["coefficient"])
RESULT["rules_setting"] = dict(deterministic=CONFIG["deterministic"], channels_last=CONFIG["channels_last"], amp=CONFIG["amp"], feedback_epochs=FEEDBACK_EPOCHS,
                               feedback_interrupted_after=FEEDBACK_STOP, gce_rule=SPECS["gce"]["rule"])
RESULT["rules_repeat_is_identical"] = {k: equal(ref[k], rep[k]) for k in ("A", "B", "gce")}
RESULT["rules_continued_is_identical"] = {k: equal(ref[k], cont[k]) for k in ("A", "B", "gce")}
RESULT["rules_applied_trace"] = {k: dict(first=applied(ref[k]), repeat=applied(rep[k]), continued=applied(cont[k])) for k in ("A", "B")}
(OUT / "speed.json").write_text(json.dumps(RESULT, indent=1), encoding="utf-8")
print(json.dumps({k: RESULT[k] for k in ("repeat_is_identical", "continued_is_identical", "rules_setting", "rules_repeat_is_identical", "rules_continued_is_identical", "rules_applied_trace")}), flush=True)
