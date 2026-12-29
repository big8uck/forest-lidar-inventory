"""Step 3c: score predicted trees against true trees. The only place where tree labels are read.

A predicted and a true tree match one-to-one (Hungarian matching) if their voxel IoU is >= 0.5.
Not scored: out-points, unclassified voxels, tree voxels without a treeID, and true trees with
less than 90 % of their voxels in the validation part (cut by the edge of a block).
A predicted tree with more than half of its voxels on such places is not counted as false.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import linear_sum_assignment

from preprocess import OUT, UNCLASSIFIED
from rfcommon import files

MIN_IOU, MIN_INSIDE = 0.5, 0.9


def truth(name: str, label, tree, h) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """(true tree index per voxel: -1 ignore, 0 no tree, 1..n; treeIDs; tree heights; cut trees)."""
    p = next(f for f in files() if f.stem == name)
    with np.load(p) as d:
        m = (d["label"] != OUT) & (d["tree"] > 0)
        total = np.bincount(d["tree"][m])
        inside = np.bincount(d["tree"][m & d["val"]], minlength=len(total))
    is_tree = np.isin(label, (1, 2, 3))
    ids = np.unique(tree[is_tree & (tree > 0)])
    keep = ids[inside[ids] >= MIN_INSIDE * total[ids]]
    t = np.zeros(len(label), int)
    t[(label == OUT) | (label == UNCLASSIFIED) | is_tree] = -1
    pos = np.searchsorted(keep, tree).clip(0, len(keep) - 1)
    ok = is_tree & (keep[pos] == tree)
    t[ok] = pos[ok] + 1
    height = np.array([h[t == i].max() for i in range(1, len(keep) + 1)])
    return t, keep, height, len(ids) - len(keep)


def score(t: np.ndarray, seg: np.ndarray) -> dict:
    """match[i] = predicted tree of true tree i+1 (0 = missed); iou; false = false predicted trees."""
    n, k = t.max(), seg.max()
    s = t >= 0
    size = np.bincount(seg, minlength=k + 1)
    inter = np.bincount(t[s] * (k + 1) + seg[s], minlength=(n + 1) * (k + 1)).reshape(n + 1, k + 1)
    a, b = inter.sum(axis=1)[1:], inter.sum(axis=0)[1:]
    iou = inter[1:, 1:] / np.maximum(a[:, None] + b[None] - inter[1:, 1:], 1)
    match, val = np.zeros(n, int), np.zeros(n)
    if k:
        # Only pairs over the limit count, so a bad pair can never block a good one.
        i, j = linear_sum_assignment(-np.where(iou >= MIN_IOU, iou, 0))
        ok = iou[i, j] >= MIN_IOU
        match[i[ok]], val[i[ok]] = j[ok] + 1, iou[i, j][ok]
    p = np.arange(1, k + 1)
    judged = (b >= 0.5 * size[1:]) & (size[1:] > 0)
    false = p[judged & ~np.isin(p, match)]
    return {"match": match, "iou": val, "false": false, "inter": inter, "best": iou.max(axis=1) if k else val}


def prf(tp: int, n_true: int, n_false: int) -> tuple[float, float, float]:
    p, r = tp / max(tp + n_false, 1), tp / max(n_true, 1)
    return p, r, 2 * tp / max(2 * tp + n_false + n_true - tp, 1)
