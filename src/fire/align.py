"""Do the 2018 and 2022 scans fit after the official datum change? Ground heights and tree-top positions.

Only unburnt, unmasked cells decide. No forest change is computed here: canopy is used for the position only.
Writes data/fire/work/dtm_<square>.npy (1 m ground model from 2022) and results/fire/alignment.json
(with the word "corrected": after correction.py, to alignment_corrected.json).
"""
import json
import sys

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

from common import CELL, OUT, SIZE, SQUARES, WORK, points, to_gda2020

FLAT, BLOCK = 10.0, 100  # degrees, metres
CORRECTED = "corrected" in sys.argv  # False: official datum change only


def grids(square):
    """2022: mean ground height and highest first return per 1 m pixel."""
    s, k = np.zeros(SIZE * SIZE), np.zeros(SIZE * SIZE)
    top = np.full(SIZE * SIZE, -np.inf)
    for x, y, z, p in points(square, 2022):
        i = y.astype(int) * SIZE + x.astype(int)
        g = np.asarray(p.classification) == 2
        s += np.bincount(i[g], z[g], SIZE * SIZE)
        k += np.bincount(i[g], minlength=SIZE * SIZE)
        f = np.asarray(p.return_number) == 1
        np.maximum.at(top, i[f], z[f])
    have = (k > 0).reshape(SIZE, SIZE)
    dtm = np.where(have, s.reshape(SIZE, SIZE) / np.maximum(k, 1).reshape(SIZE, SIZE), np.nan)
    near = distance_transform_edt(~have, return_distances=False, return_indices=True)
    w = gaussian_filter(have.astype(float), 2)
    smooth = gaussian_filter(np.where(have, dtm, 0), 2) / np.maximum(w, 1e-9)
    full = np.where(have, dtm, np.where(w > 0.01, smooth, dtm[tuple(near)]))
    return full, have, top.reshape(SIZE, SIZE)


def at(a, x, y, order=1):
    return map_coordinates(a, [y - 0.5, x - 0.5], order=order, mode="nearest")


def stats(v):
    med = np.median(v)
    return {"n": len(v), "median": round(float(med), 3), "mean": round(float(v.mean()), 3),
            "robust_sd": round(float(1.4826 * np.median(np.abs(v - med))), 3)}


def block_ci(v, b, f, seed=0, n=500):
    """95 % interval of a statistic from a bootstrap of whole 100 m blocks."""
    rng, ids = np.random.default_rng(seed), np.unique(b)
    idx = [np.flatnonzero(b == i) for i in ids]
    r = np.array([f(np.concatenate([idx[j] for j in rng.integers(0, len(ids), len(ids))])) for _ in range(n)])
    return np.round(np.percentile(r, (2.5, 97.5), axis=0), 3).tolist(), len(ids)


if __name__ == "__main__":
    res, pool = {}, []
    for s, (e, n) in SQUARES.items():
        m = np.load(WORK / f"masks_{s}.npz")
        cache = WORK / f"grids_{s}.npz"
        if not cache.exists():
            dtm, have, top = grids(s)
            np.savez_compressed(cache, dtm=dtm.astype(np.float32), have=have, top=top.astype(np.float32))
            np.save(WORK / f"dtm_{s}.npy", dtm.astype(np.float32))
        g = np.load(cache)
        dtm, have, top = g["dtm"].astype(float), g["have"], g["top"].astype(float)
        sm = gaussian_filter(dtm, 2)
        gy, gx = np.gradient(sm)
        slope = np.degrees(np.arctan(np.hypot(gx, gy)))
        good = m["usable"] & (m["severity"] == 0)
        G, C = [], []
        for x, y, z, p in points(s, 2018, corrected=CORRECTED):
            cell = (y // CELL).astype(int), (x // CELL).astype(int)
            i = y.astype(int), x.astype(int)
            b = (y // BLOCK).astype(int) * 10 + (x // BLOCK).astype(int)
            g = (np.asarray(p.classification) == 2) & have[i]
            G.append(np.c_[z - at(dtm, x, y), slope[i], at(gx, x, y), at(gy, x, y), good[cell], m["usable"][cell], b,
                           np.asarray(p.point_source_id)][g])
            f = (np.asarray(p.return_number) == 1) & good[cell]
            C.append(np.c_[x, y, z - at(dtm, x, y), b][f])
        G, C = np.concatenate(G), np.concatenate(C)
        flat = G[:, 1] < FLAT
        r = {"2022_pixels_with_ground_percent": round(100 * float(have.mean()), 1),
             "flat_usable_all_severities": stats(G[flat & (G[:, 5] > 0), 0])}
        if good.sum() > 100:
            u = G[G[:, 4] > 0]
            uf = u[u[:, 1] < FLAT]
            r["flat_unburnt"] = stats(uf[:, 0])
            r["flat_unburnt"]["ci95_median"], r["flat_unburnt"]["blocks"] = block_ci(uf, uf[:, 6], lambda i: np.median(uf[i, 0]))
            r["flat_unburnt_by_flight_line"] = {int(l): stats(uf[uf[:, 7] == l, 0]) for l in np.unique(uf[:, 7]) if (uf[:, 7] == l).sum() > 200}
            r["unburnt_by_slope"] = {f"{a}-{a + 10}": stats(u[(u[:, 1] >= a) & (u[:, 1] < a + 10), 0]) for a in (0, 10, 20, 30)
                                     if ((u[:, 1] >= a) & (u[:, 1] < a + 10)).sum() > 200}
            # Position from the ground: if 2018 points sit (dx, dy) too far east/north, dz = -(gx dx + gy dy) + dz0.
            keep = np.abs(u[:, 0] - np.median(u[:, 0])) < 1.0
            v = u[keep]
            A = np.c_[-v[:, 2], -v[:, 3], np.ones(len(v))]
            fit = lambda i: np.linalg.lstsq(A[i], v[i, 0], rcond=None)[0]
            r["position_from_ground_dx_dy_dz"] = np.round(fit(np.arange(len(v))), 3).tolist()
            r["position_from_ground_ci95"], _ = block_ci(v, v[:, 6], fit)
            # Position from the tree tops: shift that gives the best correlation of canopy heights.
            chm = gaussian_filter(np.clip(np.where(np.isfinite(top), top - dtm, 0), 0, 80), 0.7)
            sh = np.arange(-4, 4.01, 0.5)
            blocks, per = np.unique(C[:, 3], return_inverse=True)
            S = np.zeros((len(sh), len(sh), len(blocks), 6))
            a = np.clip(C[:, 2], 0, 80)
            for iy, dy in enumerate(sh):
                for ix, dx in enumerate(sh):
                    q = at(chm, C[:, 0] - dx, C[:, 1] - dy)
                    for k, w in enumerate((np.ones_like(a), a, q, a * a, q * q, a * q)):
                        S[iy, ix, :, k] = np.bincount(per, w, len(blocks))

            def best(ids):
                t = S[:, :, ids].sum(2)
                N = t[..., 0]
                c = (t[..., 5] / N - t[..., 1] * t[..., 2] / N**2) / np.sqrt((t[..., 3] / N - (t[..., 1] / N)**2) * (t[..., 4] / N - (t[..., 2] / N)**2))
                iy, ix = np.unravel_index(c.argmax(), c.shape)
                if not (0 < iy < len(sh) - 1 and 0 < ix < len(sh) - 1):
                    return np.array([np.nan, np.nan, c.max()])
                sub = lambda l, o, h: 0.5 * (l - h) / (l - 2 * o + h)
                return np.array([sh[ix] + 0.5 * sub(c[iy, ix - 1], c[iy, ix], c[iy, ix + 1]),
                                 sh[iy] + 0.5 * sub(c[iy - 1, ix], c[iy, ix], c[iy + 1, ix]), c.max()])
            rng = np.random.default_rng(0)
            bs = np.array([best(rng.integers(0, len(blocks), len(blocks))) for _ in range(300)])
            r["position_from_tree_tops_dx_dy_corr"] = np.round(best(np.arange(len(blocks))), 3).tolist()
            r["position_from_tree_tops_ci95"] = np.round(np.nanpercentile(bs, (2.5, 97.5), axis=0), 3).tolist()
        res[s] = r
        print(s, json.dumps(r, indent=1), flush=True)
    c = np.array([[e + 500, n + 500] for e, n in SQUARES.values()], float)
    x, y = to_gda2020(c[:, 0], c[:, 1])
    res["datum_change"] = {"name": "GDA94 to GDA2020 (1), EPSG 8048, 7 parameters", "east_m": np.round(x - c[:, 0], 4).tolist(),
                           "north_m": np.round(y - c[:, 1], 4).tolist()}
    print(res["datum_change"])
    (OUT / ("alignment_corrected.json" if CORRECTED else "alignment.json")).write_text(json.dumps(res, indent=1))
