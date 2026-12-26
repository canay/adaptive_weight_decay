"""Read only. Columns of the three archived streams that are constant in the first window, and what the archived scaling makes of them later.

  python repeats/stream_scan.py <project folder>

Electricity comes from the local cache of scikit-learn (OpenML 151, version 1); the two other streams are generated.
"""
import sys
from pathlib import Path

import numpy as np

P = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(P / "code"))
import run_streaming_drift as R

for name in R.STREAMS:
    x, y, k, n = R.make_stream(name, 0)
    x = x.numpy().astype(np.float64)
    w = x[:R.WINDOW]
    constant = np.flatnonzero(w.max(0) == w.min(0))
    far = np.abs(x) > 1e3
    windows = [int(i) for i in np.unique(np.flatnonzero(far.any(1)) // R.WINDOW)]
    print("%s: %d rows, %d columns; constant in the first window: %s; rows with a value above 1000: %d (%.1f%%), first such window %s of %d; largest value %.1e; largest value in the other columns %.1f" % (
        name, n, x.shape[1], constant.tolist(), far.any(1).sum(), 100 * far.any(1).mean(), windows[0] if windows else None, (n + R.WINDOW - 1) // R.WINDOW, np.abs(x).max(), np.abs(np.delete(x, constant, 1)).max()))
    if len(constant):
        for j in constant:
            print("   column %d: first window %.6g to %.6g (scaled), whole stream %.3g to %.3g" % (j, w[:, j].min(), w[:, j].max(), x[:, j].min(), x[:, j].max()))
