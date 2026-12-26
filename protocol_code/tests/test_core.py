"""Unit tests of the training core. Run: python test_core.py <project root>

The references are PyTorch's own AdamW and the archived code of the two follow-up experiments, imported unchanged."""
import math
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
PRJ = Path(sys.argv[1])
OLD = PRJ / "experiments/2026-09-04_method_specific_search/src"
sys.path[:0] = [str(HERE.parent / "src"), str(OLD / "vendor")]
import core as K                                                              # noqa: E402
import common6 as C                                                           # noqa: E402
from pytorch_cpr import AdamCPR as _CPR                                       # noqa: E402
from strong_baseline_fidelity import AdamDecayVariant                         # noqa: E402


class AdamCPR(_CPR):
    def _cuda_graph_capture_health_check(self):
        base = torch.optim.Optimizer
        f = getattr(base, "_cuda_graph_capture_health_check", None) or base._accelerator_graph_capture_health_check
        return f(self)


K.setup()
g0 = torch.Generator().manual_seed(11)
N, D, KC = 700, 12, 3
X = torch.randn(N, D, generator=g0)
TRUE = (X @ torch.randn(D, KC, generator=g0) + .5 * torch.randn(N, KC, generator=g0)).argmax(1)
Y = torch.where(torch.rand(N, generator=g0) < .2, torch.randint(KC, (N,), generator=g0), TRUE)
STEPS = math.ceil(N / K.BATCH)


def run(rule, lr=.003, strength=None, seed=3, steps=STEPS, hidden=(64, 32), bseed=60003, **kw):
    spec = dict(rule=rule, lr=lr, strength=K.PUBLISHED.get(rule, 0.0) if strength is None else strength, **{a: kw.pop(a) for a in ("alpha", "warm", "path", "loss", "q") if a in kw})
    return K.train(X, Y, KC, spec, K.batches(N, steps * K.WINDOWS, bseed), seed, steps, hidden, **kw)


def archive_loop(rule, lr, strength, seed=3, steps=STEPS, warm=None, alpha=4.0, limit=None):
    """the training loop of the archived search engine (engine.py), reduced to its arithmetic"""
    net = C.make_mlp(D, KC, seed - 40000)
    ps = list(net.parameters())
    total = steps * 30
    if rule in ("AWD", "SWD", "CWD"):
        opt = AdamDecayVariant(ps, rule.lower(), lr, strength=strength / K.PUBLISHED[rule])
    elif rule == "CPR":
        opt = AdamCPR(net, lr=lr, betas=(.9, .999), eps=1e-8, foreach=False, kappa_init_method="warm_start", kappa_init_param=math.ceil(warm * total), kappa_update=1., reg_function="l2", reg_by_lr=False)
    else:
        opt = torch.optim.AdamW(ps, lr=lr, betas=(.9, .999), eps=1e-8, weight_decay=0., foreach=False)
    gen = torch.Generator().manual_seed(60003)
    lam, wp, gbar, prev, path, coef = (1.0 if rule == "fixed" else 0.0), C.param_norm(net), 0.0, None, [], []
    t = 0
    for w in range(30):
        path.append(lam)
        losses = []
        for _ in range(steps):
            j = torch.randint(N, (128,), generator=gen)
            opt.zero_grad() if rule in ("AWD", "SWD", "CWD") else opt.zero_grad(set_to_none=True)
            loss = F.cross_entropy(net(X[j]), Y[j])
            loss.backward()
            if rule == "AdaDecay":
                with torch.no_grad():
                    th = []
                    for p in ps:
                        a = p.grad.abs()
                        z = (a - a.mean()) / (a.std(unbiased=False) + 1e-12)
                        th.append(2 * torch.sigmoid(alpha * z))
                opt.step()
                with torch.no_grad():
                    for p, h in zip(ps, th):
                        p.mul_(1 - lr * strength * h)
            elif rule in ("AWD", "SWD", "CWD"):
                coef.append(opt.step()["cwd_mask_fraction" if rule == "CWD" else "effective_decay"])
            else:
                if rule != "CPR":
                    opt.param_groups[0]["weight_decay"] = strength * lam
                opt.step()
            losses.append(float(loss.detach()))
            t += 1
            if t == limit:
                return net, path, coef, losses
        wn = C.param_norm(net)
        growth = (wn - wp) / (wp + 1e-12)
        wp, gbar = wn, .5 * gbar + .5 * growth
        tl = float(np.mean(losses))
        rd = 0. if prev is None else (prev - tl) / (prev + 1e-8)
        prev = tl
        if rule in ("A", "B") and 2 <= w + 1 < 30:
            lam = min(30., max(0., lam + min(1., max(-1., gbar / (lr * steps) if rule == "A" else 10 * rd))))
    return net, path, coef, losses


def vec(net):
    return torch.cat([p.detach().reshape(-1) for p in net.parameters()])


def test_batches_are_the_old_stream():
    J, gen = K.batches(N, 500, 77), torch.Generator().manual_seed(77)
    assert all(torch.equal(J[i], torch.randint(N, (128,), generator=gen)) for i in range(500))


def test_initialisation_is_the_old_one():
    assert torch.equal(vec(C.make_mlp(D, KC, 5)), vec(K.make_net(D, KC, (64, 32), 40005)))


def test_fixed_is_torch_adamw():
    for lam, lr in ((1.0, .003), (10.0, .009), (0.0, .001)):
        net = K.make_net(D, KC, (64, 32), 3)
        opt = torch.optim.AdamW(net.parameters(), lr=lr, betas=(.9, .999), eps=1e-8, weight_decay=lam, foreach=False)
        for j in K.batches(N, STEPS * 30, 60003):
            opt.zero_grad(set_to_none=True)
            F.cross_entropy(net(X[j]), Y[j]).backward()
            opt.step()
        r = run("fixed", lr, lam)
        assert torch.equal(r["theta"], vec(net)), (lam, lr)
        assert math.isclose(r["dose"], -30 * STEPS * math.log1p(-lr * lam), rel_tol=1e-12, abs_tol=0.0)


def test_controllers_are_the_archived_ones():
    for rule in ("A", "B"):
        for lr, s in ((.003, 1.0), (.009, .1), (.001, 3.0)):
            net, path, _, _ = archive_loop(rule, lr, s)
            r = run(rule, lr, s)
            assert torch.equal(r["theta"], vec(net)), (rule, lr, s)
            assert list(r["trace"][:, 0]) == path and max(path) > 0
            assert math.isclose(r["dose"], sum(-STEPS * math.log1p(-lr * s * x) for x in path), rel_tol=1e-12)


def test_no_decay_is_bit_identical_for_every_rule():
    ref = run("none")["theta"]
    cases = [("fixed", {}), ("A", {}), ("B", {}), ("Bpeak", {}), ("AdaDecay", {"alpha": 1.0}), ("AdaDecay", {"alpha": 4.0}), ("AWD", {}), ("SWD", {}), ("CWD", {}),
             ("CPR", {"warm": 1.0}), ("path", {"path": [0.0] * 30})]
    for rule, kw in cases:
        r = run(rule, strength=0.0, **kw)
        assert torch.equal(r["theta"], ref), rule
        assert r["dose"] == 0.0, rule


def test_other_rules_follow_the_archived_updates():
    """same update up to rounding: the order of the arithmetic differs, so only the first steps can be compared closely"""
    for rule, s in (("AWD", .022), ("AWD", 10.0), ("SWD", 5e-4), ("SWD", .01), ("CWD", 1.0), ("CWD", 10.0), ("AdaDecay", 1.0), ("AdaDecay", 10.0)):
        net, _, coef, _ = archive_loop(rule, .003, s, limit=60)
        r = run(rule, .003, s, steps=2)                                       # 2 steps x 30 windows = the same 60 mini-batches
        ref = vec(net)
        gap = float((r["theta"] - ref).norm() / ref.norm())
        assert gap < 2e-5, (rule, s, gap)
        if coef:                                                              # CWD: share of decayed weights; AWD, SWD: coefficient
            mine = r["trace"][:, 5 if rule == "CWD" else 1]
            theirs = [(coef[2 * i] + coef[2 * i + 1]) / 2 for i in range(30)]
            assert np.allclose(mine, theirs, rtol=2e-4), (rule, s, np.max(np.abs(mine / np.array(theirs) - 1)))


def test_cpr_follows_the_official_code():
    for warm in (1 / 4, 1 / 16):
        net, _, _, _ = archive_loop("CPR", .003, 0.0, steps=2, warm=warm, limit=60)
        r = run("CPR", .003, 0.0, steps=2, warm=warm)
        ref = vec(net)
        assert float((r["theta"] - ref).norm() / ref.norm()) < 2e-5 and r["dose"] > 0, warm


def test_replay_of_a_path_is_the_same_run():
    r = run("A")
    p = run("path", path=list(r["trace"][:, 1]))
    assert torch.equal(r["theta"], p["theta"]) and r["dose"] == p["dose"]


def test_stopping_after_a_window_is_the_network_of_that_window():
    kept = []
    run("none", monitor=lambda net: kept.append(torch.cat([p.detach().reshape(-1).clone() for p in net.parameters()])))
    for w in (1, 7, 30):
        assert torch.equal(run("none", stop_window=w)["theta"], kept[w - 1]), w


def test_average_of_the_last_ten_windows():
    kept = []
    r = run("B", monitor=lambda net: kept.append(torch.cat([p.detach().reshape(-1).clone() for p in net.parameters()])))
    by_hand = torch.stack(kept[20:]).double().mean(0)
    assert r["average"].dtype == torch.float32 and torch.allclose(r["average"].double(), by_hand, rtol=1e-6, atol=1e-9)
    assert not torch.equal(r["average"], r["theta"]) and torch.equal(r["theta"], kept[-1])
    assert run("B", stop_window=29)["average"] is None and run("fixed", .003, 1e9)["average"] is None


def test_dose_of_masked_and_per_weight_rules():
    """recount from the factors that were really applied"""
    for rule, s in (("CWD", 3.0), ("AdaDecay", 3.0)):
        r = run(rule, strength=s)
        n = np.array([64 * D, 64, 64 * 32, 32, 32 * KC, KC], dtype=float)
        assert math.isclose(r["dose"], float((r["tensor_dose"] * n).sum() / n.sum()), rel_tol=1e-9), rule
        assert math.isclose(r["dose"], float(r["trace"][:, 2].sum()), rel_tol=1e-12), rule
        assert 0 < r["dose"] < 2 * STEPS * 30 * -math.log1p(-.009), rule


def test_invalid_factor_and_divergence_are_flagged():
    r = run("fixed", .003, 400.0)
    assert r["nonpositive"] and r["factor_min"] < 0
    r = run("fixed", .003, 1e9)
    assert not r["finite"] and r["steps_done"] < STEPS * 30


def test_peak_norm_release_only_changes_the_update_after_the_release():
    b, p = run("B"), run("Bpeak")
    first = next((i for i in range(30) if p["trace"][i, 6]), None)
    upto = 30 if first is None else first + 1
    assert np.array_equal(b["trace"][:upto, 0], p["trace"][:upto, 0])


def test_gce_gradient_against_finite_differences():
    z = torch.randn(6, KC, dtype=torch.float64, generator=g0, requires_grad=True)
    y = torch.randint(KC, (6,), generator=g0)
    assert torch.autograd.gradcheck(lambda u: K.gce(u, y, .7), (z,))
    with torch.no_grad():
        p = torch.softmax(z, 1)[torch.arange(6), y]
        assert math.isclose(float(K.gce(z, y, .7)), float(((1 - p ** .7) / .7).mean()), rel_tol=1e-12)


if __name__ == "__main__":
    import time
    bad = 0
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            t = time.perf_counter()
            try:
                f()
                print("PASS %-62s %5.1f s" % (name, time.perf_counter() - t), flush=True)
            except Exception as e:
                bad += 1
                print("FAIL %-62s %s: %s" % (name, type(e).__name__, e), flush=True)
    print("failed:", bad)
    sys.exit(1 if bad else 0)
