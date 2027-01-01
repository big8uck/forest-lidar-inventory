"""Step 2c: features per voxel (adapted from an earlier point-cloud pipeline).

Changes from the earlier version: no RGB; no features for long straight objects; raw neighbour counts replaced
by count ratios; larger radii (trunks and crowns are large); ground model
instead of a cell percentile; return features; one extra shape feature, axis_verticality.
Out-points are neighbours, but get no feature row. Labels are used ONLY to skip them.

Shape words: linearity = like a line, planarity = like a sheet, sphericity = like a cloud.
verticality = the local surface stands upright. axis_verticality = the local line points up.

Output: data/processed/<file>.features.npy, one row per voxel that is not an out-point.
Usage: .venv/bin/python src/features.py
"""

from __future__ import annotations

import itertools
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from ground import height_above_ground
from pointio import PROCESSED_DIR, RESULTS_DIR
from preprocess import OUT
from runinfo import run_isolated

RADII = (0.20, 0.50, 1.00)
SUPPORT_VOXEL = {0.20: None, 0.50: 0.10, 1.00: 0.20}   # coarser copy = far fewer neighbours
MIN_NEIGHBOURS = 5
CHUNK_NEIGHBOURS = 4_000_000
SHAPE = ("linearity", "planarity", "sphericity", "verticality", "axis_verticality")
NAMES = [f"{s}_{r:.2f}" for r in RADII for s in SHAPE] + [
    "count_ratio_0.20_0.50", "count_ratio_0.50_1.00", "z_range_0.50", "height_above_ground",
    "return_number", "n_returns", "return_ratio", "last_return", "intensity_rank"]


def feature_path(npz: Path) -> Path:
    return npz.with_suffix(".features.npy")


def voxel_centroids(xyz: np.ndarray, voxel: float) -> np.ndarray:
    ijk = np.floor(xyz / voxel).astype(np.int64)
    ijk -= ijk.min(axis=0)
    dims = ijk.max(axis=0) + 1
    _, inv, cnt = np.unique((ijk[:, 0] * dims[1] + ijk[:, 1]) * dims[2] + ijk[:, 2],
                            return_inverse=True, return_counts=True)
    return np.column_stack([np.bincount(inv, weights=xyz[:, i]) / cnt for i in range(3)])


def neighbourhood_stats(query, support, tree, r, want_zrange):
    """Counts, covariance (n,3,3) and z range of the support points within r (in chunks)."""
    n = len(query)
    counts = tree.query_ball_point(query, r, return_length=True, workers=-1).astype(np.int64)
    cov = np.full((n, 3, 3), np.nan)
    zr = np.zeros(n) if want_zrange else None
    ends = np.cumsum(counts)
    start = 0
    while start < n:
        base = ends[start - 1] if start else 0
        stop = max(int(np.searchsorted(ends, base + CHUNK_NEIGHBOURS, side="right")), start + 1)
        c = counts[start:stop]
        ok = np.flatnonzero(c > 0) + start
        if len(ok):
            nb = tree.query_ball_point(query[start:stop], r, workers=-1, return_sorted=False)
            idx = np.fromiter(itertools.chain.from_iterable(nb), dtype=np.int64, count=int(c.sum()))
            del nb
            rel = support[idx] - np.repeat(query[start:stop], c, axis=0)
            del idx
            ck = c[c > 0]
            seg = np.cumsum(ck) - ck
            m = np.column_stack([np.add.reduceat(rel[:, i], seg) for i in range(3)]) / ck[:, None]
            for i in range(3):
                for j in range(i, 3):
                    v = np.add.reduceat(rel[:, i] * rel[:, j], seg) / ck - m[:, i] * m[:, j]
                    cov[ok, i, j] = v
                    cov[ok, j, i] = v
            if want_zrange:
                zr[ok] = np.maximum.reduceat(rel[:, 2], seg) - np.minimum.reduceat(rel[:, 2], seg)
            del rel
        start = stop
    return counts, cov, zr


def shape_features(cov, valid) -> dict[str, np.ndarray]:
    res = {k: np.full(len(cov), np.nan) for k in SHAPE}
    valid = valid & np.isfinite(cov).all(axis=(1, 2))
    w, v = np.linalg.eigh(cov[valid])   # ascending: l3, l2, l1
    w = np.clip(w, 0, None)
    l3, l2, l1 = w.T
    good = l1 > 0
    s = np.where(good, l1, 1.0)
    for k, a in zip(SHAPE, ((l1 - l2) / s, (l2 - l3) / s, l3 / s, 1 - np.abs(v[:, 2, 0]), np.abs(v[:, 2, 2]))):
        res[k][valid] = np.where(good, a, np.nan)
    return res


def feature_matrix(p: Path, q: np.ndarray) -> tuple[np.ndarray, dict]:
    """Features of the voxels q (row numbers). All voxels of the file are neighbours."""
    with np.load(p) as d:
        xyz = d["xyz"].astype(np.float64)
        point = {k: d[k][q] for k in ("return_number", "n_returns", "return_ratio", "last_return", "intensity_rank")}
    query = xyz[q]
    full, ten = cKDTree(xyz), voxel_centroids(xyz, 0.10)
    ten_tree = cKDTree(ten)
    count = lambda tree, r: tree.query_ball_point(query, r, return_length=True, workers=-1)

    cols, filled = {}, {}
    for r in RADII:
        sv = SUPPORT_VOXEL[r]
        sup, tree = (xyz, full) if sv is None else (ten, ten_tree) if sv == 0.10 else (None, None)
        if sup is None:
            sup = voxel_centroids(xyz, sv)
            tree = cKDTree(sup)
        n, cov, zr = neighbourhood_stats(query, sup, tree, r, r == 0.50)
        sf = shape_features(cov, n >= MIN_NEIGHBOURS)
        del cov
        filled[f"too_few_{r:.2f}_pct"] = 100 * float(np.isnan(sf["linearity"]).mean())
        cols |= {f"{k}_{r:.2f}": sf[k] for k in SHAPE}
        if zr is not None:
            cols["z_range_0.50"] = zr
    # Too few neighbours: take the value of the next larger radius, then the file median.
    for k in SHAPE:
        big = cols[f"{k}_1.00"]
        big[np.isnan(big)] = np.nanmedian(big)
        for a, b in (("0.50", "1.00"), ("0.20", "0.50")):
            m = np.isnan(cols[f"{k}_{a}"])
            cols[f"{k}_{a}"][m] = cols[f"{k}_{b}"][m]
    # Each ratio uses one cloud for both counts, so overall density cancels out.
    cols["count_ratio_0.20_0.50"] = count(full, 0.20) / count(full, 0.50)
    cols["count_ratio_0.50_1.00"] = count(ten_tree, 0.50) / np.maximum(count(ten_tree, 1.00), 1)
    cols["height_above_ground"] = height_above_ground(xyz)[q]
    cols |= point
    F = np.column_stack([cols[k] for k in NAMES]).astype(np.float32)
    assert np.isfinite(F).all()
    return F, filled


def features_file(path: str) -> dict:
    p = Path(path)
    with np.load(p) as d:
        q = np.flatnonzero(d["label"] != OUT)
        # For the check of the ground model only (never a feature): labelled bare terrain.
        terrain = ((d["label"] == 0) & ~d["is_lowveg"] & ~d["val"])[q]
    F, filled = feature_matrix(p, q)
    np.save(feature_path(p), F)
    h = F[terrain, NAMES.index("height_above_ground")]
    g = {} if not terrain.any() else {"terrain_h_p5": np.percentile(h, 5), "terrain_h_median": np.median(h),
                                      "terrain_h_p95": np.percentile(h, 95),
                                      "terrain_within_20cm_pct": 100 * np.mean(np.abs(h) <= 0.2)}
    return {"file": p.stem, "rows": len(F), **filled, **{k: float(v) for k, v in g.items()}}


def main() -> None:
    rows = []
    for p in sorted(PROCESSED_DIR.glob("*.npz")):
        r = run_isolated(features_file, (str(p),))
        rows.append(r)
        print(f"{r['file']}: {r['rows']:,} rows, {r['seconds']:.0f} s, {r['peak_mem_mb']:.0f} MB, terrain height median "
              f"{r.get('terrain_h_median', float('nan')):.2f} m, free {shutil.disk_usage('.').free / 1e9:.1f} GB", flush=True)
    pd.DataFrame(rows).to_csv(RESULTS_DIR / "features.csv", index=False)


if __name__ == "__main__":
    main()
