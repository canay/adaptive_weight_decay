"""Read-only coefficient diagnostics, never used by training or inference.

Coordinate-weighted log magnitudes of analytic decay factors are not norms of
the complete optimizer update. Masked/coordinate factors have no scalar product.
"""
import math
import numpy as np

def scalar_diag(decay, lr, active_fraction=1.):
    f=1.-lr*decay; q=float(active_fraction)
    return dict(coefficient_mean=float(decay*q),factor_min=float(1. if q==0 else min(f,1.) if q<1. else f),
        negative_log_abs_factor_mean=(-q*math.log(abs(f)) if f!=0 or q==0 else None) if q else 0.,
        nonpositive_fraction=q*float(f<=0),zero_fraction=q*float(f==0))

def coordinate_diag(theta, strength, lr):
    coeff=np.concatenate([t.detach().cpu().numpy().astype(np.float64).ravel() for t in theta])*strength
    factors=1.-lr*coeff; zero=bool(np.any(factors==0))
    return dict(coefficient_mean=float(coeff.mean()),factor_min=float(factors.min()),
        negative_log_abs_factor_mean=None if zero else float(-np.log(np.abs(factors)).mean()),
        nonpositive_fraction=float(np.mean(factors<=0)),zero_fraction=float(np.mean(factors==0)))

def window_diag(rows):
    assert rows
    return dict(coefficient_mean=float(np.mean([r['coefficient_mean'] for r in rows])),
        factor_min=min(r['factor_min'] for r in rows),
        negative_log_abs_factor_mean=(None if any(r['negative_log_abs_factor_mean'] is None for r in rows)
            else float(np.mean([r['negative_log_abs_factor_mean'] for r in rows]))),
        nonpositive_fraction=float(np.mean([r['nonpositive_fraction'] for r in rows])),
        zero_fraction=float(np.mean([r['zero_fraction'] for r in rows])))
