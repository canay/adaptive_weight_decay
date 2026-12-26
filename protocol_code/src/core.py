"""F06-MC-010 training core. All update equations are written out in the appendix of the protocol.

One small network, one flat parameter vector, one Adam step that every weight-decay rule shares. The rules differ only in
(a) the factor that multiplies the weights before the Adam move or (b) the shrinkage after it (AdaDecay, CPR), exactly as in the
earlier experiments. At zero strength each factor is the number 1.0, so every rule is bit-identical to training without decay.

Delivered total decay ("dose"): -log|1 - lr * coefficient|, averaged over all parameters of the network and summed over the
steps. It is computed from the coefficient itself. Sums are kept in double precision.

Strength is always in the native unit of the rule: fixed = lambda; A, B = multiplier of the internal coefficient;
AdaDecay = global strength; AWD = alpha_awd; SWD = base coefficient; CWD = coefficient on the masked weights.
"""
import math

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

BETA1, BETA2, EPS = .9, .999, 1e-8
WINDOWS, BATCH, LAMBDA_MAX, AVERAGED = 30, 128, 30.0, 10         # AVERAGED: number of last windows whose final weights are averaged
PUBLISHED = {"fixed": 1.0, "A": 1.0, "B": 1.0, "Bpeak": 1.0, "AdaDecay": 1.0, "AWD": .022, "SWD": 5e-4, "CWD": 1.0}
CONTROLLERS = ("A", "B", "Bpeak")
SCALAR = CONTROLLERS + ("none", "fixed", "path")          # one coefficient for all weights, constant inside a window
TRACE = ("lambda_internal", "coefficient", "dose", "train_loss", "weight_norm", "mask_share", "release")


def setup(deterministic=True):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(deterministic)


def make_net(d, k, hidden, seed):
    """PyTorch default initialisation after torch.manual_seed(seed)"""
    torch.manual_seed(seed)
    layers, prev = [], d
    for h in hidden:
        layers += [nn.Linear(prev, h), nn.ReLU()]
        prev = h
    return nn.Sequential(*layers, nn.Linear(prev, k))


def flatten(net):
    """move all parameters and gradients of the network into two flat vectors; returns them and the slice of each tensor"""
    ps = list(net.parameters())
    with torch.no_grad():
        theta = torch.cat([p.reshape(-1) for p in ps])
        grad = torch.zeros_like(theta)
        slices, i = [], 0
        for p in ps:
            n = p.numel()
            p.data = theta[i:i + n].view_as(p)
            p.grad = grad[i:i + n].view_as(p)
            slices.append((i, i + n, p.dim() > 1))
            i += n
    return theta, grad, slices


def batches(n, steps, seed):
    """with-replacement mini-batch indices, the same stream as one torch.randint call per step"""
    return torch.randint(n, (steps, BATCH), generator=torch.Generator().manual_seed(seed))


def tensor_norm(theta, slices):
    """the norm formula of the archived experiments: squares summed per tensor, then over tensors, in single precision"""
    return float(torch.sqrt(sum(theta[a:b].pow(2).sum() for a, b, _ in slices)))


def gce(logits, y, q):
    """generalised cross entropy, (1 - p_y^q) / q"""
    logp = torch.log_softmax(logits, 1).gather(1, y[:, None]).squeeze(1)
    return ((1 - torch.exp(q * logp)) / q).mean()


def logdose(x):
    """-log|1 - x| for a scalar x = lr * coefficient, in double precision"""
    if x == 1.0:
        return math.inf
    return -math.log1p(-x) if x < 1 else -math.log(abs(1 - x))


def train(X, y, k, spec, J, init_seed, steps, hidden=(64, 32), monitor=None, stop_window=None):
    """Train one network.

    spec: rule, lr, strength, and alpha (AdaDecay), warm (CPR), path (rule "path": one coefficient per window), loss, q.
    J: mini-batch indices, steps * WINDOWS rows. monitor(net): called after every window, its results are returned.
    stop_window: end the training after this window. The result "average" is the mean of the weights at the ends of the last ten
    windows; it is None if the training ended early. The training itself does not use it.
    """
    rule, lr, s = spec["rule"], float(spec["lr"]), float(spec.get("strength", 0.0))
    net = make_net(X.shape[1], k, hidden, init_seed)
    theta, grad, slices = flatten(net)
    N, total, size = theta.numel(), steps * WINDOWS, np.array([b - a for a, b, _ in slices])
    if len(J) != total:
        raise ValueError("number of mini-batches does not match the number of steps")
    m, v = torch.zeros_like(theta), torch.zeros_like(theta)
    q = spec.get("q") if spec.get("loss", "ce") == "gce" else None
    alpha, path = spec.get("alpha", 4.0), spec.get("path")
    if rule == "path" and len(path) != WINDOWS:
        raise ValueError("an open-loop program needs one coefficient per window")
    warm = math.ceil(spec["warm"] * total) if rule == "CPR" else None
    cpr = [[a, b, 0.0, 0.0] for a, b, w in slices if w] if rule == "CPR" else None
    tally = np.zeros((total, len(slices)), np.int64) if rule == "CWD" else None
    sums = torch.zeros(N, dtype=torch.float64) if rule in ("AdaDecay", "CPR") else None
    trace, seen, tensor_dose, average = [], [], np.zeros(len(slices)), torch.zeros(N, dtype=torch.float64)
    lam, gbar, ema, prev = 0.0, 0.0, 0.0, None
    norm0 = peak = norm_prev = tensor_norm(theta, slices)
    fmin, dose, t, ok = 1.0, 0.0, 0, True

    for w in range(WINDOWS if stop_window is None else stop_window):
        internal, begin = lam, t
        c = s if rule in ("fixed", "CWD") else 0.0
        if rule in CONTROLLERS:
            c = s * lam
        elif rule == "path":
            c = float(path[w])
        losses, csum, dsum = [], 0.0, 0.0
        for _ in range(steps):
            j = J[t]
            t += 1
            grad.zero_()
            out = net(X[j])
            loss = F.cross_entropy(out, y[j]) if q is None else gce(out, y[j], q)
            value = float(loss.detach())
            if not math.isfinite(value):
                ok = False
                break
            loss.backward()
            losses.append(value)
            with torch.no_grad():
                if rule == "AWD":
                    raw = s * math.sqrt(float(torch.dot(grad, grad))) / max(math.sqrt(float(torch.dot(theta, theta))), 1e-12)
                    ema = .1 * ema + .9 * raw
                    c = ema
                m.lerp_(grad, 1 - BETA1)
                v.mul_(BETA2).addcmul_(grad, grad, value=1 - BETA2)
                c1, c2 = 1 - BETA1 ** t, 1 - BETA2 ** t
                if rule == "SWD":
                    c = s / max(math.sqrt(float(v.sum()) / c2 / N), 1e-12)
                f = 1 - lr * c
                if rule == "CWD":
                    mask = m * theta >= 0
                    tally[t - 1] = [int(mask[a:b].sum()) for a, b, _ in slices]
                    theta.mul_(torch.where(mask, f, 1.0))
                else:
                    theta.mul_(f)
                    csum += c
                    dsum += logdose(lr * c)
                fmin = min(fmin, f)
                theta.addcdiv_(m, (v.sqrt() / c2 ** .5).add_(EPS), value=-(lr / c1))
                if rule == "AdaDecay":
                    x = adadecay_theta(grad, slices, alpha).mul_(lr * s)
                    theta.mul_(1 - x)
                    sums.sub_(torch.log1p(-x))
                    fmin = min(fmin, 1 - float(x.max()))
                elif rule == "CPR":
                    fmin = min(fmin, cpr_shrink(theta, cpr, t, warm, sums))
        finite, n = ok and bool(torch.isfinite(theta).all() and torch.isfinite(m).all() and torch.isfinite(v).all()), max(len(losses), 1)   # weights and both Adam moments
        share = 1.0
        if tally is not None or sums is not None:
            if tally is not None:
                per, unit = tally[begin:t].sum(0).astype(float), logdose(lr * c)
                share = per.sum() / N / n
            else:
                per, unit = np.array([float(sums[a:b].sum()) for a, b, _ in slices]), 1.0
                sums.zero_()
            tensor_dose += per * unit
            dsum = per.sum() * unit / N
            csum = -math.expm1(-dsum / n) / lr * len(losses)
        else:
            tensor_dose += dsum * size
        dose += dsum
        norm = tensor_norm(theta, slices)
        growth = (norm - norm_prev) / (norm_prev + 1e-12)
        norm_prev, gbar, peak = norm, .5 * gbar + .5 * growth, max(peak, norm)
        mean_loss = float(np.mean(losses)) if losses else math.nan
        r = 0.0 if prev is None else (prev - mean_loss) / (prev + 1e-8)
        prev = mean_loss
        release = rule == "Bpeak" and norm < .7 * peak and r < .01
        coefficient = c if rule in SCALAR else csum / n
        trace.append((internal, coefficient, dsum, mean_loss, norm, share, float(release)))
        if not finite:
            ok = False
            break
        if rule in CONTROLLERS and 2 <= w + 1 < WINDOWS:
            signal = gbar / (lr * steps) if rule == "A" else (-1.0 if release else 10 * r)
            lam = min(LAMBDA_MAX, max(0.0, lam + min(1.0, max(-1.0, signal))))
        if w >= WINDOWS - AVERAGED:
            average += theta
        if monitor is not None:
            seen.append(monitor(net))
    average = (average / AVERAGED).float() if ok and len(trace) == WINDOWS else None
    while len(trace) < WINDOWS:
        trace.append((math.nan,) * len(TRACE))
    return dict(theta=theta.clone(), average=average, dose=dose, finite=ok, nonpositive=fmin <= 0, factor_min=fmin, norm0=norm0, seen=seen, trace=np.array(trace, dtype=np.float64),
                tensor_dose=tensor_dose / size, steps_done=t)


def adadecay_theta(grad, slices, alpha):
    """2 * sigmoid(alpha * z) with z = standardised |gradient| inside each tensor"""
    th = grad.abs()
    for a, b, _ in slices:
        x = th[a:b]
        sd, mu = torch.std_mean(x, unbiased=False)
        x.sub_(mu).div_(sd + 1e-12)
    return th.mul_(alpha).sigmoid_().mul_(2)


def cpr_shrink(theta, state, t, warm, sums):
    """constrained parameter regularisation on the weight matrices only (native variant), after the Adam move"""
    low = 1.0
    for st in state:
        a, b = st[0], st[1]
        p = theta[a:b]
        if t == warm:
            st[3] = float(p.square().sum())
        elif t > warm:
            st[2] = max(0.0, st[2] + (float(p.square().sum()) - st[3]) / (b - a))
            g = 1 - 2 * st[2]
            p.mul_(g)
            if g != 1.0:
                sums[a:b] -= math.log(abs(g)) if g else -math.inf
            low = min(low, g)
    return low


def load_theta(net, theta):
    """write a flat vector into the parameters of a network"""
    i = 0
    with torch.no_grad():
        for p in net.parameters():
            p.copy_(theta[i:i + p.numel()].view_as(p))
            i += p.numel()
    return net


def logits(d, k, hidden, theta, X):
    net = load_theta(make_net(d, k, hidden, 0), theta)
    with torch.no_grad():
        return net(X)
