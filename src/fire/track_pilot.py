"""Step B5, pilot: how well do tree tops repeat at B2 density? 2022 points ONLY, so no growth can be seen.

Two thinned copies of the same scan (seed s and s + 10) see the same trees. Tops should be at the same place.
chance = match rate after moving one copy by 20 m: how often a top finds a partner by luck alone.
"""
import itertools
import json

import numpy as np
from scipy.ndimage import maximum_filter

from common import OUT, SQUARES, WORK
from tops import assign, local_max, mutual, tops

NAMES = ("tops", "full_tops", "repeat", "chance", "in_full", "sd_h", "robust_h", "bias_h", "d50", "d80")


def full_tops(g, t):
    g = np.where(np.isfinite(g), g, 0)   # dense scan: first keep pixels that are highest among their 8 neighbours (saves memory)
    y, x = np.nonzero((g >= t["min_height"]) & (g >= maximum_filter(g, 3)))
    return local_max(np.c_[x + 0.5, y + 0.5, g[y, x]].astype(float), t)


def chance(a, b, gate):
    r = []
    for dx, dy in ((20, 0), (-20, 0), (0, 20), (0, -20)):
        k = (a[:, 0] + dx > 2) & (a[:, 0] + dx < 998) & (a[:, 1] + dy > 2) & (a[:, 1] + dy < 998)
        r.append(len(assign(a[k] + [dx, dy, 0], b, gate)) / k.sum())
    return float(np.mean(r))


def main():
    out = []
    D, full = {}, {}
    for s in SQUARES:
        with np.load(WORK / f"tops_{s}.npz") as z:
            D[s], full[s] = [(z[f"p2022_{k}"], z[f"p2022_{k + 10}"]) for k in range(2)], z["full2022"]
    for r0, slope in itertools.product((1.5, 2.5, 3.5), (0.05, 0.1, 0.15)):
        t = {"min_height": 5.0, "r0": r0, "slope": slope}
        row = {"r0": r0, "slope": slope}
        for s in SQUARES:
            F, m = full_tops(full[s], t), []
            for p, q in D[s]:
                a, b = tops(p, t), tops(q, t)
                d = mutual(a, b, 3.0)[1]
                i, f = assign(a, b, 1.5), assign(a, F, 1.5)
                h = a[i[:, 0], 2] - b[i[:, 1], 2]
                m.append([len(a), len(F), len(i) / len(a), chance(a, b, 1.5), len(f) / len(a), h.std(), 1.4826 * np.median(np.abs(h - np.median(h))),
                          (a[f[:, 0], 2] - F[f[:, 1], 2]).mean(), np.median(d), np.percentile(d, 80)])
            row[s] = dict(zip(NAMES, np.mean(m, 0).round(3).tolist()))
        out.append(row)
        print(r0, slope, {s: [row[s][k] for k in NAMES] for s in "AD"}, flush=True)
    (OUT / "tracking_pilot.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
