"""Hold-out test of the flight-line shifts: fit on half of the 2018 ground points, test on the other half.

Two kinds of halves: random points (easy: neighbours are almost copies) and whole 100 m blocks (harder).
correction.json is not changed. Writes results/fire/holdout.json.
"""
import json

import laspy
import numpy as np
from scipy.ndimage import gaussian_filter

from align import FLAT, at
from common import CELL, OUT, SIZE, SQUARES, WORK, files, to_gda2020

SPLITS = 10
FIXED = json.loads((OUT / "correction.json").read_text())


def read():
    """Ground points as in correction.py: ground label for lines 10, 12, 13; last returns of class 12 for lines 11, 14."""
    out = {l: [] for l in (10, 11, 12, 13, 14)}
    grids = {}
    for q, (s, (e, n)) in enumerate(SQUARES.items()):
        dtm = np.load(WORK / f"dtm_{s}.npy").astype(float)
        gy, gx = np.gradient(gaussian_filter(dtm, 1))
        m = np.load(WORK / f"masks_{s}.npz")
        grids[q] = dtm, gx, gy, m["usable"] & (m["severity"] == 0)
        p = laspy.read(files(s, 2018)[0])
        x, y, c, line = np.asarray(p.x), np.asarray(p.y), np.asarray(p.classification), np.asarray(p.point_source_id)
        last = np.asarray(p.return_number) == np.asarray(p.number_of_returns)
        box = (x > e - 9) & (x < e + 1009) & (y > n - 9) & (y < n + 1009)
        for l in out:
            k = box & (line == l) & ((c == 12) & last if l in (11, 14) else c == 2)
            if k.sum() > 5000:
                a, b = to_gda2020(x[k], y[k])
                out[l].append((np.full(k.sum(), q), a - e, b - n, np.asarray(p.z)[k]))
    return {l: [np.concatenate([v[i] for v in vs]) for i in range(4)] for l, vs in out.items()}, grids


def system(d, grids, shift):
    q, x, y, z = d
    x, y = x - shift[0], y - shift[1]
    A, v, slope = np.zeros((len(x), 2)), np.zeros(len(x)), np.zeros(len(x))
    for i in np.unique(q):
        m = q == i
        dtm, gx, gy, _ = grids[i]
        A[m, 0], A[m, 1], v[m] = -at(gx, x[m], y[m]), -at(gy, x[m], y[m]), z[m] - at(dtm, x[m], y[m])
    return A, v


def fit(d, grids, steps=3):
    """Same method as correction.py."""
    shift, q = np.zeros(2), d[0]
    for _ in range(steps):
        A, v = system(d, grids, shift)
        A = np.c_[A, *[(q == i).astype(float) for i in np.unique(q)]]
        k = np.abs(v - np.median(v)) < 1.5
        for _ in range(3):
            c = np.linalg.lstsq(A[k], v[k], rcond=None)[0]
            r = v - A @ c
            k = np.abs(r) < 3 * 1.4826 * np.median(np.abs(r[k]))
        shift += c[:2]
    return shift


def spread(d, grids, shift):
    """Robust spread of the height difference in metres, each square around its own middle value."""
    _, v = system(d, grids, shift)
    r = np.concatenate([v[d[0] == i] - np.median(v[d[0] == i]) for i in np.unique(d[0])])
    r = r[np.abs(r) < 1.5]
    return float(1.4826 * np.median(np.abs(r)))


if __name__ == "__main__":
    data, grids = read()
    out = {"splits": SPLITS, "lines": {}}
    halves = {kind: [] for kind in ("random_points", "blocks_100m")}
    for l, d in data.items():
        q, x, y, z = d
        block = q * 1000 + (y.clip(0, 999) // 100).astype(int) * 10 + (x.clip(0, 999) // 100).astype(int)
        res = {"points": len(x), "blocks": len(np.unique(block)), "squares": [list(SQUARES)[i] for i in np.unique(q)], "committed_shift": FIXED["lines"][str(l)]}
        for kind in halves:
            a, b, s0, s1 = [], [], [], []
            for seed in range(SPLITS):
                rng = np.random.default_rng(seed)
                if kind == "random_points":
                    half = rng.random(len(x)) < 0.5
                else:
                    ids = np.unique(block)
                    half = np.isin(block, rng.permutation(ids)[:len(ids) // 2])
                one, two = [v[half] for v in d], [v[~half] for v in d]
                sh = fit(one, grids)
                a.append(sh), b.append(fit(two, grids))
                s0.append(spread(two, grids, (0, 0))), s1.append(spread(two, grids, sh))
            a, b = np.array(a), np.array(b)
            gap = np.hypot(*(a - b).T)
            res[kind] = {"shift_sd_east_north": np.round(a.std(0, ddof=1), 3).tolist(), "gap_between_halves_mean_max": [round(float(gap.mean()), 3), round(float(gap.max()), 3)],
                         "test_half_spread_before_after": [round(float(np.mean(s0)), 3), round(float(np.mean(s1)), 3)]}
        out["lines"][l] = res
        print(l, json.dumps(res), flush=True)
    # Height: fit the middle value on half of the flat unburnt blocks of A and B, test on the other half.
    V, B = [], []
    for l in (12, 13):
        d = data[l]
        sh = FIXED["lines"][str(l)]
        A, v = system(d, grids, sh)
        for i in (0, 1):
            m = d[0] == i
            cx, cy = (((d[j][m] - sh[j - 1]).clip(0, 999)) // CELL for j in (1, 2))
            ok = grids[i][3][cy.astype(int), cx.astype(int)] & (np.degrees(np.arctan(np.hypot(*A[m].T))) < FLAT)
            V.append(v[m][ok]), B.append((i * 1000 + cy // 5 * 10 + cx // 5)[ok])
    V, B = np.concatenate(V), np.concatenate(B)
    rest = []
    for seed in range(SPLITS):
        ids = np.random.default_rng(seed).permutation(np.unique(B))
        h = np.isin(B, ids[:len(ids) // 2])
        rest.append(np.median(V[~h]) - np.median(V[h]))
    out["height"] = {"points": len(V), "blocks": len(np.unique(B)), "rest_in_test_half_sd": round(float(np.std(rest, ddof=1)), 4),
                     "rest_in_test_half_largest": round(float(np.abs(rest).max()), 4)}
    print(out["height"])
    (OUT / "holdout.json").write_text(json.dumps(out, indent=1))
