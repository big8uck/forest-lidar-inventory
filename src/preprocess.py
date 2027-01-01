"""Step 2b: clean and downsample every DEV file (adapted from an earlier point-cloud pipeline).

Per file: remove dev points inside NIBIO test circles -> remove exact duplicates (same
x, y, z) -> subtract the collection offset -> intensity to percentile rank -> 5 cm voxels.
Output: data/processed/<collection>__<file>.npz. Test files are never opened.
Voxel majority label is taken over ground / stem / live / woody / out / unclassified, so the
merged and the unmerged labels always agree. RGB is not read.

Usage: .venv/bin/python src/preprocess.py
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from pointio import PROCESSED_DIR, RESULTS_DIR, find_data_dir, load_points
from runinfo import run_isolated
from split import SPLIT_PATH, outside_circles

VOXEL_M = 0.05
Q = np.linspace(0, 1, 1001)
CDF_PATH = RESULTS_DIR / "intensity_cdf.json"
# raw class -> voting group: 0 ground, 1 stem, 2 live, 3 woody, 4 out-point, 5 unclassified
GROUP = np.array([5, 0, 0, 4, 1, 2, 3])
OUT, UNCLASSIFIED = 4, 5


def out_path(rel: str):
    return PROCESSED_DIR / (rel.removesuffix(".las").replace("_annotated", "").replace("/", "__") + ".npz")


def read_clean(rel: str, col: dict, allow_test: bool = False):
    """Points of one file: outside the test circles, duplicates removed. Test files only for final_test.py."""
    las = load_points(find_data_dir(), rel, allow_test)
    x, y, z = (np.asarray(getattr(las, a), dtype=np.float64) for a in "xyz")
    n0 = len(x)
    keep = np.flatnonzero(outside_circles(x, y, col["test_circles"]))
    off = np.array(col["offset"])
    xyz = np.column_stack([x, y, z])[keep] - off
    mm = np.round(xyz * 1000).astype(np.int64)
    mm -= mm.min(axis=0)
    dim = mm.max(axis=0) + 1
    _, first = np.unique((mm[:, 0] * dim[1] + mm[:, 1]) * dim[2] + mm[:, 2], return_index=True)
    first.sort()
    return las, keep[first], xyz[first], {"raw": n0, "in_test_circle": n0 - len(keep),
                                          "duplicates": len(keep) - len(first)}


def is_val(xyz: np.ndarray, f: dict) -> tuple[np.ndarray, np.ndarray]:
    """(validation mask, buffer mask)."""
    if f["role"] != "block":
        return np.full(len(xyz), f["role"] == "val"), np.zeros(len(xyz), bool)
    t = xyz[:, "xy".index(f["axis"])]
    val = t >= f["cut"] if f["val_side"] == "high" else t < f["cut"]
    return val, ~val & (np.abs(t - f["cut"]) <= json.loads(SPLIT_PATH.read_text())["buffer_m"])


def intensity_quantiles(rel: str, col: dict) -> dict:
    las, idx, xyz, _ = read_clean(rel, col)
    val, _ = is_val(xyz, col["files"][rel])
    v, c = np.unique(np.asarray(las.intensity)[idx][~val], return_counts=True)
    return {"v": v, "c": c}


def preprocess(rel: str, col: dict, cdf: dict, allow_test: bool = False) -> dict:
    las, idx, xyz, info = read_clean(rel, col, allow_test)
    raw = np.asarray(las.classification).astype(np.int64)[idx]
    tree = np.asarray(las["treeID"]).astype(np.int64)[idx]
    rn = np.asarray(las.return_number).astype(np.float64)[idx]
    nr = np.maximum(np.asarray(las.number_of_returns).astype(np.float64)[idx], rn)
    rank = np.interp(np.asarray(las.intensity)[idx].astype(float), cdf["v"], cdf["rank"])
    del las

    ijk = np.floor(xyz / VOXEL_M).astype(np.int64)
    ijk -= ijk.min(axis=0)
    dim = ijk.max(axis=0) + 1
    _, inv, cnt = np.unique((ijk[:, 0] * dim[1] + ijk[:, 1]) * dim[2] + ijk[:, 2],
                            return_inverse=True, return_counts=True)
    nv = len(cnt)
    mean = lambda a: np.bincount(inv, weights=a, minlength=nv) / cnt
    vox = np.column_stack([mean(xyz[:, i]) for i in range(3)])
    votes = np.bincount(inv * 6 + GROUP[raw], minlength=nv * 6).reshape(nv, 6)
    lab = votes.argmax(axis=1).astype(np.uint8)
    low = np.bincount(inv, weights=raw == 1, minlength=nv) > np.bincount(inv, weights=raw == 2, minlength=nv)
    # Majority tree number: count (voxel, tree) pairs; the last pair after sorting by count wins.
    kt = tree.max() + 1
    pair, pc = np.unique(inv * kt + tree, return_counts=True)
    o = np.lexsort((pc, pair // kt))
    last = np.flatnonzero(np.r_[np.diff(pair[o] // kt) > 0, True])
    val, buf = is_val(vox, col["files"][rel])
    np.savez_compressed(
        out_path(rel), xyz=vox.astype(np.float32), label=lab, is_lowveg=low & (lab == 0),
        tree=(pair[o] % kt)[last].astype(np.int32), val=val, buffer=buf, n_raw=cnt.astype(np.int32),
        return_number=mean(rn).astype(np.float32), n_returns=mean(nr).astype(np.float32),
        return_ratio=mean(rn / nr).astype(np.float32), last_return=mean(rn == nr).astype(np.float32),
        intensity_rank=mean(rank).astype(np.float32))
    names = ["ground", "stem", "live", "woody", "out", "unclassified"]
    return {"file": rel, **info, "voxels": nv, "mixed_pct": 100 * float(np.mean(votes.max(axis=1) < cnt)),
            "buffer": int(buf.sum()),
            **{f"train_{n}": int(((lab == i) & ~val & ~buf).sum()) for i, n in enumerate(names)},
            **{f"val_{n}": int(((lab == i) & val).sum()) for i, n in enumerate(names)}}


def main() -> None:
    sp = json.loads(SPLIT_PATH.read_text())["collections"]
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    rows, cdfs = [], {}
    for name, col in sp.items():
        # Percentile rank within the collection, from the TRAINING points only.
        q = [run_isolated(intensity_quantiles, (r, col)) for r in col["files"]]
        q = [a for a in q if len(a["v"])]
        v, inv = np.unique(np.concatenate([a["v"] for a in q]), return_inverse=True)
        c = np.bincount(inv, weights=np.concatenate([a["c"] for a in q]))
        rank = (np.cumsum(c) - c / 2) / c.sum()   # mid-rank: ties get one shared value
        keep = np.unique(np.searchsorted(rank, Q).clip(0, len(v) - 1))
        cdfs[name] = {"v": v[keep].tolist(), "rank": rank[keep].round(5).tolist()}
        for rel in col["files"]:
            r = run_isolated(preprocess, (rel, col, cdfs[name]))
            rows.append(r)
            print(f"{rel}: {r['raw']:,} points -> {r['voxels']:,} voxels, {r['seconds']:.0f} s, "
                  f"{r['peak_mem_mb']:.0f} MB", flush=True)
    CDF_PATH.write_text(json.dumps(cdfs) + "\n")
    pd.DataFrame(rows).to_csv(RESULTS_DIR / "preprocess.csv", index=False)


if __name__ == "__main__":
    main()
