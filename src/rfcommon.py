"""Shared pieces for the Random Forest: labels, sampling, metrics, smoothing.
Copied from the rail project (rfcommon.py, improve_rf.py) and adapted.

IoU of a class = correct voxels / (all voxels that are this class in the truth OR in the
prediction). mIoU = mean over classes, so rare classes count as much as common ones.
All scores are on 5 cm voxels. Out-points are never in X, y or a score.
"""

from __future__ import annotations

import itertools
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from features import NAMES, feature_path
from pointio import COLLECTIONS, PROCESSED_DIR
from preprocess import OUT, UNCLASSIFIED

SEED = 42
COLS = list(COLLECTIONS)
MERGED = ["Ground", "Stem", "Live branches", "Woody branches"]
UNMERGED = ["Terrain", "Low vegetation", "Stem", "Live branches", "Woody branches"]
IGNORE = 255
SAMPLE_PATH = PROCESSED_DIR / "samples"
MODEL_DIR = PROCESSED_DIR / "models"
PRED_DIR = PROCESSED_DIR / "predictions"
CHUNK_NEIGHBOURS = 4_000_000


def files() -> list[Path]:
    return sorted(PROCESSED_DIR.glob("*.npz"))


def collection(p: Path) -> str:
    return p.name.split("__")[0]


def rows_of(p: Path) -> dict[str, np.ndarray]:
    """Per feature row: xyz, tree, val, buffer, y4 (merged) and y5 (unmerged). Unclassified = 255."""
    with np.load(p) as d:
        lab, low = d["label"], d["is_lowveg"]
        q = lab != OUT
        out = {k: d[k][q] for k in ("xyz", "tree", "val", "buffer")}
    lab, low = lab[q], low[q]
    out["y4"] = np.where(lab == UNCLASSIFIED, IGNORE, lab).astype(np.uint8)
    y5 = np.where(lab == 0, low, lab + 1)
    out["y5"] = np.where(lab == UNCLASSIFIED, IGNORE, y5).astype(np.uint8)
    return out


def features(p: Path) -> np.ndarray:
    return np.load(feature_path(p), mmap_mode="r")


def balanced_sample(target: str, scheme: str, per_class: int, without: str = "") -> tuple[np.ndarray, np.ndarray]:
    """per_class TRAINING voxels per class (validation and buffer excluded).

    scheme 'natural': random over all collections, so NIBIO dominates.
    scheme 'by_collection': the same number from each collection where possible; a shortage
    in one collection is filled from the others.
    without: leave one collection out completely (Step 5).
    """
    cache = SAMPLE_PATH / f"{target}_{scheme}_{per_class}{'_without_' + without if without else ''}.npz"
    if cache.exists():
        with np.load(cache) as d:
            return d["X"], d["y"]
    fs = files()
    ys = []
    for p in fs:
        r = rows_of(p)
        ys.append(np.where(r["val"] | r["buffer"] | (collection(p) == without), IGNORE, r[target]))
    fid = np.repeat(np.arange(len(fs)), [len(y) for y in ys])
    row = np.concatenate([np.arange(len(y)) for y in ys])
    y = np.concatenate(ys)
    col = np.array([COLS.index(collection(p)) for p in fs])[fid]
    rng = np.random.default_rng(SEED)
    chosen = []
    for c in range(len(MERGED if target == "y4" else UNMERGED)):
        m = y == c
        if scheme == "natural":
            pool = [np.flatnonzero(m)]
        else:
            pool = [np.flatnonzero(m & (col == k)) for k in range(len(COLS))]
        left = per_class
        for i, idx in enumerate(sorted(pool, key=len)):   # smallest first, so shortages are refilled
            n = min(len(idx), left // (len(pool) - i))
            chosen.append(rng.choice(idx, n, replace=False))
            left -= n
    chosen = np.concatenate(chosen)
    X = np.empty((len(chosen), len(NAMES)), dtype=np.float32)
    for i, p in enumerate(fs):
        m = np.flatnonzero(fid[chosen] == i)
        if len(m):
            m = m[np.argsort(row[chosen[m]])]   # read the file in order
            X[m] = features(p)[row[chosen[m]]]
    perm = rng.permutation(len(chosen))
    X, y = X[perm], y[chosen][perm]
    SAMPLE_PATH.mkdir(parents=True, exist_ok=True)
    np.savez(cache, X=X, y=y)
    return X, y


def confusion(y: np.ndarray, pred: np.ndarray, k: int) -> np.ndarray:
    """Rows = truth, columns = prediction. Unclassified truth is skipped."""
    m = y != IGNORE
    return np.bincount(y[m].astype(np.int64) * k + pred[m], minlength=k * k).reshape(k, k)


def metrics(cm: np.ndarray, names: list[str]) -> pd.DataFrame:
    """IoU, precision, recall. A class absent from the truth gets NaN and is left out of mIoU."""
    tp = np.diag(cm).astype(float)
    truth, pred = cm.sum(axis=1), cm.sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        df = pd.DataFrame({"IoU": tp / (truth + pred - tp), "precision": tp / pred, "recall": tp / truth}, index=names)
    df.loc[truth == 0] = np.nan
    return df


def miou(cm: np.ndarray) -> float:
    return float(metrics(cm, list(range(len(cm)))).IoU.mean())


def smooth_labels(xyz: np.ndarray, pred: np.ndarray, r: float, k: int) -> np.ndarray:
    """Majority label among neighbours within r (3D); ties keep the own label."""
    xyz = xyz.astype(np.float64)
    tree = cKDTree(xyz)
    counts = tree.query_ball_point(xyz, r, return_length=True, workers=-1).astype(np.int64)
    out = np.empty_like(pred)
    ends = np.cumsum(counts)
    start = 0
    while start < len(xyz):
        base = ends[start - 1] if start else 0
        stop = max(int(np.searchsorted(ends, base + CHUNK_NEIGHBOURS, side="right")), start + 1)
        c = counts[start:stop]
        nb = tree.query_ball_point(xyz[start:stop], r, workers=-1, return_sorted=False)
        idx = np.fromiter(itertools.chain.from_iterable(nb), dtype=np.int64, count=int(c.sum()))
        seg = np.repeat(np.arange(stop - start), c)
        votes = np.bincount(seg * k + pred[idx], minlength=(stop - start) * k).reshape(-1, k).astype(float)
        votes[np.arange(stop - start), pred[start:stop]] += 0.5
        out[start:stop] = votes.argmax(axis=1)
        start = stop
    return out
