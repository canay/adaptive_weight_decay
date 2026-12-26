"""F06-MC-010 Part B: one training run of ResNet-18 on CIFAR-10 with the labels of one condition (protocol Section 15).

Differences from Part A (src/core.py): the learning rate changes in every step (cosine, per step, down to zero); the decay acts on the weight
matrices only, and norms, masks and the total decay refer to them; the forward and backward pass may run in half precision. The order of the
operations in a step is the same.

Half precision: the loss is multiplied by a scale. If a gradient is not finite, the same mini-batch is computed again with half the scale
and with the statistics of the batch normalisation from before the attempt, so that no step is lost and the total decay of a constant stays
exact. The run ends as not finite if this does not help down to scale 1.

This program reads training images and the labels of its condition. It never opens the test images.
"""
import hashlib
import json
import math
import os
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from core import BETA1, BETA2, EPS, LAMBDA_MAX, adadecay_theta, gce, logdose, tensor_norm

INIT_SEED, ORDER_SEED = 515000, 525000
SCALE, SCALE_MAX, GROW_AFTER = 2. ** 14, 2. ** 16, 2000
COLUMNS = ("internal", "coefficient", "dose", "loss", "norm", "rate_sum", "decayed_share", "retries", "seconds")


# ---------------------------------------------------------------------------------------------- network
class Block(nn.Module):
    def __init__(self, a, b, stride):
        super().__init__()
        self.conv1, self.bn1 = nn.Conv2d(a, b, 3, stride, 1, bias=False), nn.BatchNorm2d(b)
        self.conv2, self.bn2 = nn.Conv2d(b, b, 3, 1, 1, bias=False), nn.BatchNorm2d(b)
        self.short = nn.Sequential(nn.Conv2d(a, b, 1, stride, bias=False), nn.BatchNorm2d(b)) if stride != 1 or a != b else nn.Identity()

    def forward(self, x):
        return F.relu(self.bn2(self.conv2(F.relu(self.bn1(self.conv1(x))))) + self.short(x))


class ResNet(nn.Module):
    """residual network for 32 x 32 images: first convolution 3 x 3 without pooling, four stages"""
    def __init__(self, k, width, blocks):
        super().__init__()
        self.conv1, self.bn1 = nn.Conv2d(3, width, 3, 1, 1, bias=False), nn.BatchNorm2d(width)
        layers, a = [], width
        for i, n in enumerate(blocks):
            for j in range(n):
                layers.append(Block(a, width * 2 ** i, 2 if i and not j else 1))
                a = width * 2 ** i
        self.layers, self.fc = nn.Sequential(*layers), nn.Linear(a, k)

    def forward(self, x):
        return self.fc(self.layers(F.relu(self.bn1(self.conv1(x)))).mean((2, 3)))


def make_net(config, seed):
    """PyTorch default initialisation after torch.manual_seed(seed)"""
    torch.manual_seed(seed)
    return ResNet(config["classes"], config["width"], config["blocks"])


# ---------------------------------------------------------------------------------------------- images
class Images:
    """all images on the device; a mini-batch is shifted by up to four pixels, mirrored and normalised there"""
    def __init__(self, folder, manifest, device):
        with np.load(Path(folder) / "train.npz") as z:
            x = torch.from_numpy(z["x"])
        with np.load(Path(folder) / "labels.npz") as z:
            self.labels = {n: z[n] for n in z.files}
        self.load(x, manifest, device)

    def load(self, x, manifest, device):
        self.n, self.device = len(x), device
        self.padded = F.pad(x, (4, 4, 4, 4)).to(device)
        self.mean, self.sd = (torch.tensor(manifest[n], dtype=torch.float32, device=device)[None, :, None, None] for n in ("mean", "sd"))
        self.line, self.channels = torch.arange(32, device=device), torch.arange(3, device=device)[None, :, None, None]
        return self

    def rows(self, condition, part):
        held = self.labels["held_" + condition]
        return np.arange(self.n) if part == "all" else np.flatnonzero(held if part == "held" else ~held)

    def observed(self, condition):
        return torch.from_numpy(self.labels[condition]).to(self.device)

    def take(self, rows, dy=None, dx=None, mirror=None):
        if dy is None:
            return self.norm(self.padded[rows, :, 4:36, 4:36])
        r = (dy[:, None] + self.line)[:, None, :, None]
        c = torch.where(mirror[:, None], dx[:, None] + 31 - self.line, dx[:, None] + self.line)[:, None, None, :]
        return self.norm(self.padded[rows[:, None, None, None], self.channels, r, c])

    def norm(self, x):
        return (x.float() / 255 - self.mean) / self.sd


class Order:
    """order, shifts and mirroring of every epoch from one generator on the processor, the same for all rules and machines"""
    def __init__(self, n, seed, skip=0):
        self.n, self.g = n, torch.Generator().manual_seed(seed)
        for _ in range(skip):
            self.epoch()

    def epoch(self):
        return torch.randperm(self.n, generator=self.g), torch.randint(9, (self.n, 2), generator=self.g), torch.randint(2, (self.n,), generator=self.g).bool()


# ---------------------------------------------------------------------------------------------- schedule
def steps_per_epoch(n, batch):
    return math.ceil(n / batch)


def rates(lr, steps, epochs):
    """learning rate of every step, one row per epoch"""
    t = np.arange(steps * epochs)
    return (lr / 2 * (1 + np.cos(np.pi * t / (steps * epochs)))).reshape(epochs, steps)


# ---------------------------------------------------------------------------------------------- one step
class Stepper:
    """flat parameter vector, one Adam step and the decay rule. everything=True: the decay acts on all parameters, as in Part A (tests)"""
    def __init__(self, net, spec, everything=False):
        ps = list(net.parameters())
        if not everything:
            ps = [p for p in ps if p.dim() > 1] + [p for p in ps if p.dim() <= 1]
        with torch.no_grad():
            self.theta = torch.cat([p.reshape(-1) for p in ps])
            self.grad, self.slices, i = torch.zeros_like(self.theta), [], 0
            for p in ps:
                j = i + p.numel()
                p.data, p.grad = self.theta[i:j].view_as(p), self.grad[i:j].view_as(p)
                if everything or p.dim() > 1:
                    self.slices.append((i, j, True))
                i = j
        self.n, self.m, self.v = self.slices[-1][1], torch.zeros_like(self.theta), torch.zeros_like(self.theta)
        self.rule, self.s, self.alpha = spec["rule"], float(spec.get("strength", 0.0)), spec.get("alpha", 4.0)
        self.t, self.ema, self.fmin = 0, 0.0, 1.0
        self.top = torch.zeros((), device=self.theta.device)
        self.open_window()

    def open_window(self):
        self.sum, self.csum, self.steps = 0.0, 0.0, 0
        self.more, self.decayed = torch.zeros((), dtype=torch.float64, device=self.theta.device), torch.zeros((), dtype=torch.int64, device=self.theta.device)

    def close_window(self):
        """total decay of the window, mean coefficient of the rules with one coefficient, share of the weights that decayed"""
        dose = self.sum + float(self.more)
        share = float(self.decayed) / self.n / max(self.steps, 1) if self.rule == "CWD" else 1.0
        mean = self.csum / max(self.steps, 1)
        self.open_window()
        return dose, mean, share

    def norm(self):
        return tensor_norm(self.theta, self.slices)

    def factor_min(self):
        return min(self.fmin, 1 - float(self.top))

    @torch.no_grad()
    def step(self, eta, c):
        """eta: learning rate of this step; c: coefficient of this window (rules fixed, A, B, path, CWD)"""
        rule, s, n, theta, g, m, v = self.rule, self.s, self.n, self.theta, self.grad, self.m, self.v
        W, G = theta[:n], g[:n]
        self.t += 1
        self.steps += 1
        if rule == "AWD":
            self.ema = .1 * self.ema + .9 * (s * math.sqrt(float(torch.dot(G, G))) / max(math.sqrt(float(torch.dot(W, W))), 1e-12))
            c = self.ema
        m.lerp_(g, 1 - BETA1)
        v.mul_(BETA2).addcmul_(g, g, value=1 - BETA2)
        c1, c2 = 1 - BETA1 ** self.t, 1 - BETA2 ** self.t
        if rule == "SWD":
            c = s / max(math.sqrt(float(v[:n].sum()) / c2 / n), 1e-12)
        f = 1 - eta * c
        if rule == "CWD":
            mask = m[:n] * W >= 0
            W.mul_(torch.where(mask, f, 1.0))
            count = mask.sum()
            self.decayed += count
            self.more += count.double() * (logdose(eta * c) / n)
        else:
            W.mul_(f)
            self.sum += logdose(eta * c)
            self.csum += c
        self.fmin = min(self.fmin, f)
        theta.addcdiv_(m, (v.sqrt() / c2 ** .5).add_(EPS), value=-(eta / c1))
        if rule == "AdaDecay":
            x = adadecay_theta(G, self.slices, self.alpha).mul_(eta * s)
            W.mul_(1 - x)
            self.more -= torch.log1p(-x).double().sum() / n
            self.top = torch.maximum(self.top, x.max())

    def save(self):
        return dict(theta=self.theta.cpu(), m=self.m.cpu(), v=self.v.cpu(), top=self.top.cpu(), t=self.t, ema=self.ema, fmin=self.fmin)

    def load(self, d):
        with torch.no_grad():
            for n in ("theta", "m", "v"):
                getattr(self, n).copy_(d[n])
        self.top, self.t, self.ema, self.fmin = d["top"].to(self.theta.device), d["t"], d["ema"], d["fmin"]


def controller(rule, lam, gbar, norm_prev, loss_prev, norm, loss, rate_sum, w, windows):
    """state of the rules A and B after window w (counted from 0): new coefficient, growth average"""
    gbar = .5 * gbar + .5 * (norm - norm_prev) / (norm_prev + 1e-12)
    r = 0.0 if loss_prev is None else (loss_prev - loss) / (loss_prev + 1e-8)
    if rule in ("A", "B") and 2 <= w + 1 < windows:
        signal = gbar / rate_sum if rule == "A" else 10 * r
        lam = min(LAMBDA_MAX, max(0.0, lam + min(1.0, max(-1.0, signal))))
    return lam, gbar


class Statistics:
    """running means and variances of all batch normalisations in one vector, so that they can be put back before a repeated attempt"""
    def __init__(self, net):
        parts = [(m, n) for m in net.modules() for n, b in m._buffers.items() if b is not None and b.is_floating_point()]
        self.now = torch.cat([m._buffers[n].reshape(-1) for m, n in parts]) if parts else torch.zeros(0)
        i = 0
        for m, n in parts:
            b = m._buffers[n]
            m._buffers[n] = self.now[i:i + b.numel()].view_as(b)
            i += b.numel()
        self.before = self.now.clone()

    def keep(self):
        self.before.copy_(self.now)

    def back(self):
        self.now.copy_(self.before)


def gradient(net, S, stats, x, target, q, state, amp):
    """loss of one mini-batch; the gradient is in S.grad. state: scale, good, retries. Returns None if no finite gradient was found."""
    stats.keep()
    while True:
        S.grad.zero_()
        with torch.autocast(x.device.type, dtype=torch.float16, enabled=amp):
            out = net(x)
        loss = F.cross_entropy(out.float(), target) if q is None else gce(out.float(), target, q)
        (loss * state["scale"]).backward()
        if bool(torch.isfinite(loss.detach()) & torch.isfinite(S.grad).all()):
            break
        stats.back()
        if state["scale"] <= 1:
            return None
        state.update(scale=state["scale"] / 2, good=0, retries=state["retries"] + 1)
    if state["scale"] != 1:
        S.grad.div_(state["scale"])
        state["good"] += 1
        if state["good"] >= GROW_AFTER:
            state.update(scale=max(state["scale"], min(SCALE_MAX, state["scale"] * 2)), good=0)
    return loss.detach()


# ---------------------------------------------------------------------------------------------- one run
def keep_file(value, path):
    tmp = Path(str(path) + ".tmp%d" % os.getpid())
    torch.save(value, tmp)
    os.replace(tmp, path)


def evaluate(net, images, rows, batch=1000):
    """logits without augmentation, single precision"""
    net.eval()
    with torch.no_grad():
        out = torch.cat([net(images.take(rows[i:i + batch])) for i in range(0, len(rows), batch)])
    net.train()
    return out


def early_network(state, epoch, low=None):
    """the record of the early network of a run with a stopping epoch, kept apart from the last network: it is stored (state_stop.pt) only if
    the training was finite at that epoch, and its usability and total decay are its own"""
    if low is None:
        return dict(epoch=epoch, finite=False, usable=False, dose=None, factor_min=None, reason="the training was not finite at the stopping epoch")
    doses = [row[2] for row in state["trace"]]
    good = low > 0 and None not in doses
    return dict(epoch=epoch, finite=True, usable=good, dose=math.fsum(doses) if good else None, factor_min=low if math.isfinite(low) else None,
                reason=None if good else "a decay factor was not positive before the stopping epoch")


def file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def kept_entry(result, job, folder, start, bind=None):
    """version 9: the whole kept file of a finished training (record, sha256 of the stored networks, binding, Slurm jobs), if it
    belongs to this job, this start, this binding (run, settings, start, attempt, first record; checked if `bind` is given) and exactly the
    stored networks in `folder` (no network missing, changed or added); otherwise ValueError"""
    with open(result, encoding="utf-8") as f:
        d = json.load(f)
    folder = Path(folder)
    if (d.get("start") != start or d["record"].get("id") != job.get("id") or (bind is not None and d.get("bind") != bind)
            or sorted(p.name for p in folder.glob("state*.pt")) != sorted(d["states"]) or any(file_sha(folder / n) != h for n, h in d["states"].items())
            or d["states"].get("state_stop.pt") != d.get("stop_sha256")):         # version 9.1: the early network as it was written
        raise ValueError("the kept record %s belongs to another run, start, setting, attempt or network" % result)
    return d


def early_fault(job, state, folder):
    """version 9.1: the early network of a run with a stopping epoch, checked before a continuation. Once the checkpoint lies at or
    beyond the stopping epoch, state_stop.pt is never written again: it must exist with exactly the sha256 recorded when it was written
    (state["stop_sha256"], carried in every later checkpoint), or must not exist if the training did not store it. Before the stopping epoch
    a file left by an interrupted epoch is written again when that epoch is reached, so it is not read. Returns the fault or None"""
    if not job.get("stop") or state["epoch"] < job["stop"]:
        return None
    want, path = state.get("stop_sha256"), Path(folder) / "state_stop.pt"
    if want is None:
        return "an early network that this training did not store" if path.exists() else None
    if not path.is_file() or file_sha(path) != want:
        return "the early network is missing or differs from the one written at epoch %d" % job["stop"]
    return None


def kept_result(result, job, folder, start, bind=None):
    """version 8: the record of a training that had ended before its caller was interrupted, if it belongs to this job, this
    start and the stored networks in `folder`; a kept record of another run, start or network is refused (version 9: also another binding)"""
    return kept_entry(result, job, folder, start, bind)["record"]


def train(job, images, config, folder, beat=lambda **_: None, stop_at=None, start=None, result=None, bind=None):
    """job: condition, part (all or inner), seed, spec, stop (epoch whose network is stored in addition, or None).

    Returns the record, or None if stop_at (time) was reached; then the next call goes on from the last checkpoint in `folder`.
    beat(epoch=, epochs=, loss=) is called after every epoch, before anything is written. start: digest of start.json of the run folder;
    every checkpoint names it, and a checkpoint of another start is refused.

    result (version 8): a file for the record of the finished training. It is written, with the sha256 of the stored networks,
    before the checkpoint is removed; a later call that finds it returns that record and trains nothing. So an interruption between the end
    of a training and the record of its caller never trains the attempt again. Without result (default) nothing changes.

    bind (version 9): what the checkpoints and the kept file of this attempt are bound to (run, settings, start, attempt and the
    sha256 of the first record); a checkpoint or kept file with another binding is refused. The checkpoints and the kept file also name the
    Slurm jobs that trained the attempt (SLURM_JOB_ID, in order). Neither changes the training or its record."""
    folder, device = Path(folder), images.device
    if result is not None and Path(result).exists():
        return kept_result(result, job, folder, start, bind)
    jobs = []
    spec, amp = job["spec"], bool(config["amp"]) and device.type == "cuda"
    rows, held = images.rows(job["condition"], job["part"]), images.rows(job["condition"], "held") if job["part"] == "inner" else None
    y, batch, windows = images.observed(job["condition"]), config["batch"], config["epochs"]
    steps = steps_per_epoch(len(rows), batch)
    eta, rule, q = rates(spec["lr"], steps, windows), spec["rule"], spec["q"] if spec.get("loss") == "gce" else None
    net = make_net(config, INIT_SEED + job["seed"]).to(device).train()
    S, stats = Stepper(net, spec), Statistics(net)
    state = dict(epoch=0, lam=0.0, gbar=0.0, loss_prev=None, norm_prev=S.norm(), norm0=S.norm(), scale=float(config.get("scale", SCALE if amp else 1.0)), good=0, retries=0, trace=[], val=[], ok=True)
    if (folder / "checkpoint.pt").exists():
        d = torch.load(folder / "checkpoint.pt", map_location="cpu", weights_only=True)
        if d.get("start") != start:
            raise ValueError("the checkpoint in %s belongs to another start of the run folder" % folder)
        if bind is not None and d.get("bind") != bind:                       # version 9
            raise ValueError("the checkpoint in %s belongs to another run, setting or attempt" % folder)
        S.load(d["stepper"])
        stats.now.copy_(d["statistics"])
        state, jobs = d["state"], list(d.get("jobs") or [])
        fault = early_fault(job, state, folder)                                # version 9.1: before the continuation
        if fault:
            raise ValueError("the checkpoint in %s cannot go on: %s" % (folder, fault))
    if not jobs or jobs[-1] != os.environ.get("SLURM_JOB_ID"):
        jobs.append(os.environ.get("SLURM_JOB_ID"))
    order = Order(len(rows), ORDER_SEED + job["seed"], skip=state["epoch"])
    rows_t, held_t = torch.from_numpy(rows).to(device), None if held is None else torch.from_numpy(held).to(device)
    for w in range(state["epoch"], windows):
        if not state["ok"]:
            break
        tic, losses, done = time.time(), torch.zeros(steps, device=device), 0
        state["retries"] = 0
        perm, shift, mirror = (x.to(device) for x in order.epoch())
        c = S.s if rule in ("fixed", "CWD") else S.s * state["lam"] if rule in ("A", "B") else float(spec["path"][w]) if rule == "path" else 0.0
        for i in range(steps):
            p = slice(i * batch, (i + 1) * batch)
            b = rows_t[perm[p]]
            x = images.take(b, shift[p, 0], shift[p, 1], mirror[p])
            if config["channels_last"]:
                x = x.contiguous(memory_format=torch.channels_last)
            loss = gradient(net, S, stats, x, y[b], q, state, amp)
            if loss is None:
                state["ok"] = False
                break
            S.step(float(eta[w, i]), c)
            losses[i] = loss
            done += 1
        dose, mean, share = S.close_window()
        norm, total = S.norm(), float(eta[w].sum())
        loss = float(np.mean(losses[:done].double().cpu().numpy())) if done else math.nan
        state["ok"] = state["ok"] and math.isfinite(norm) and math.isfinite(loss)
        if state["ok"] and not bool(torch.isfinite(S.theta).all() and torch.isfinite(S.m).all() and torch.isfinite(S.v).all() and torch.isfinite(stats.now).all()):
            state["ok"] = False                                               # version 8: every parameter, both Adam moments and the batch statistics, as in Part A
            state["reason"] = "a parameter, an Adam moment or a batch statistic was not finite after epoch %d" % (w + 1)
        internal = state["lam"]
        if state["ok"]:
            state["lam"], state["gbar"] = controller(rule, state["lam"], state["gbar"], state["norm_prev"], state["loss_prev"], norm, loss, total, w, windows)
            state.update(norm_prev=norm, loss_prev=loss)
            if held is not None:                                              # version 6: held-out logits are checked before they are counted
                z = evaluate(net, images, held_t)
                if bool(torch.isfinite(z).all()):
                    state["val"].append(int((z.argmax(1) == y[held_t]).sum()))
                else:                                                         # the run is not finite from here on; nothing of this epoch is counted
                    state["ok"] = False
                    state["reason"] = "the held-out logits were not finite after epoch %d" % (w + 1)
        number = lambda v: v if v is not None and math.isfinite(v) else None
        state["trace"].append([internal, number(mean) if rule in ("none", "fixed", "A", "B", "path", "AWD", "SWD") else None, number(dose), number(loss), number(norm), total, share, state["retries"], time.time() - tic])
        state["epoch"] = w + 1
        beat(epoch=w + 1, epochs=windows, loss=number(loss))
        if job.get("stop") == w + 1:                                         # the early network: stored and judged apart from the last one
            if state["ok"]:
                keep_file(dict(theta=S.theta.cpu(), statistics=stats.now.cpu()), folder / "state_stop.pt")
                state["stop_sha256"] = file_sha(folder / "state_stop.pt")        # version 9.1: kept in every later checkpoint
            state["early"] = early_network(state, w + 1, S.factor_min() if state["ok"] else None)
        late = stop_at is not None and time.time() > stop_at
        if w + 1 < windows and state["ok"] and (late or (w + 1) % config["checkpoint"] == 0):
            keep_file(dict(stepper=S.save(), statistics=stats.now.cpu(), state=state, start=start, bind=bind, jobs=jobs), folder / "checkpoint.pt")
            if late:
                return None
    keep_file(dict(theta=S.theta.cpu(), statistics=stats.now.cpu()), folder / "state.pt")
    # version 9.1: exactly the networks of this training (state.pt, and state_stop.pt only if it was stored, with the sha256
    # recorded when it was written), before the record and the kept result name them
    expected, found = {"state.pt"} | ({"state_stop.pt"} if state.get("stop_sha256") else set()), {p.name for p in folder.glob("state*.pt")}
    if found != expected or (state.get("stop_sha256") and file_sha(folder / "state_stop.pt") != state["stop_sha256"]):
        raise ValueError("the stored networks in %s are not those of this training (found %s, expected %s, or the early network changed)" % (folder, sorted(found), sorted(expected)))
    t = list(zip(*state["trace"]))
    low = S.factor_min()
    good = bool(state["ok"] and low > 0)
    early = None
    if job.get("stop"):
        early = state.get("early") or dict(epoch=job["stop"], finite=False, usable=False, dose=None, factor_min=None, reason="the training ended before the stopping epoch")
    # version 7: the reason of a training that is not finite is kept in its record
    reason = None if state["ok"] else state.get("reason") or "the loss, a gradient down to loss scale 1, the norm or the weights were not finite"
    out = dict(job, steps=steps, epochs=windows, finite=state["ok"], reason=reason, usable=good, dose=math.fsum(t[2]) if good else None, factor_min=low if math.isfinite(low) else None, norm0=state["norm0"], decay_weights=S.n,
               parameters=S.theta.numel(), trace={n: list(v) for n, v in zip(COLUMNS, t)}, val_by_epoch=state["val"], val_n=0 if held is None else len(held), seconds=float(sum(t[8])), amp=amp,
               device=torch.cuda.get_device_name(device) if device.type == "cuda" else "cpu", early=early)
    if result is not None:                                                    # version 8: kept before the checkpoint goes
        tmp = Path(str(result) + ".tmp%d" % os.getpid())
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(dict(start=start, record=out, states={p.name: file_sha(p) for p in sorted(folder.glob("state*.pt"))}, bind=bind, jobs=jobs,
                           stop_sha256=state.get("stop_sha256")), f, sort_keys=True)
        os.replace(tmp, result)
    (folder / "checkpoint.pt").unlink(missing_ok=True)
    return json.loads(json.dumps(out)) if result is not None else out    # the same record as a later call reads from the file


def restore(config, saved, device):
    """network of a stored state, ready for evaluation"""
    net = make_net(config, 0).to(device)
    S, stats = Stepper(net, dict(rule="none", lr=0.0)), Statistics(net)
    with torch.no_grad():
        S.theta.copy_(saved["theta"])
    stats.now.copy_(saved["statistics"])
    return net.eval()
