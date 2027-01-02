"""What does thinning do? Each scan is compared only with itself (thinned minus full). No change between the years is computed.

Writes results/fire/thinning.json.
"""
import json

import numpy as np

from common import CELL, OUT, SQUARES, WORK
from metrics import K, NAMES, PULSES, load, metrics, thin

SEEDS = 10
out = {"pulses_per_cell": PULSES, "seeds": SEEDS, "names": NAMES}
for s in SQUARES:
    ok = np.load(WORK / f"masks_{s}.npz")["usable"].ravel()
    for year in (2018, 2022):
        cell, h, first, key = load(s, year)
        n = np.bincount(cell[first], minlength=K * K)
        use = ok & (n >= PULSES)
        full = metrics(cell, h, first)
        high = lambda m: np.bincount(cell[m], minlength=K * K) / CELL**2  # raw count of points above 4 m, per m2
        raw_full, raw_thin, runs, left = high(h > 4), [], [], []
        for seed in range(SEEDS):
            k = thin(cell, first, key, PULSES, seed)
            c, hh, f = cell[k], h[k], first[k]
            runs.append(metrics(c, hh, f))
            raw_thin.append(np.bincount(c[hh > 4], minlength=K * K) / CELL**2)
            left.append([np.bincount(c[f], minlength=K * K)[use].mean(), len(c[use[c]]) / use.sum() / CELL**2])
        runs = np.array(runs)
        d = runs - full
        strip = n / CELL**2 > 0.8 if year == 2018 else np.zeros(K * K, bool)
        r = {"usable_cells": int(ok.sum()), "cells_with_enough_pulses": int(use.sum()),
             "after_thinning_pulses_per_cell_and_points_per_m2": np.round(np.mean(left, 0), 2).tolist(),
             "full_points_per_m2": round(float(np.bincount(cell, minlength=K * K)[use].mean() / CELL**2), 2),
             "mean_effect": dict(zip(NAMES, np.nanmean(d[:, :, use], (0, 2)).round(4).tolist())),
             "typical_scatter_one_seed": dict(zip(NAMES, np.nanmedian(np.nanstd(runs[:, :, use], 0, ddof=1), 1).round(4).tolist())),
             "cells_without_value_percent": dict(zip(NAMES, (100 * np.isnan(runs[:, :, use]).mean((0, 2))).round(2).tolist()))}
        a, b = use & strip, use & ~strip
        if a.sum() > 50 and b.sum() > 50:
            r["flight_overlap"] = {"cells_in_strip": int(a.sum()), "cells_outside": int(b.sum()),
                                   "points_above_4m_per_m2_full_in_out": [round(float(raw_full[v].mean()), 3) for v in (a, b)],
                                   "points_above_4m_per_m2_thinned_in_out": [round(float(np.mean(raw_thin, 0)[v].mean()), 3) for v in (a, b)]}
        out[f"{s}_{year}"] = r
        print(s, year, json.dumps(r), flush=True)
        del cell, h, first, key
(OUT / "thinning.json").write_text(json.dumps(out, indent=1))
