"""Step 3a: input for the tree segmentation. Validation parts only.

Step 2 gave a class to every validation voxel except the out-points (trees at the plot edge).
A real scan has no "out-point" label, so these trees must be in the input too. Here the
Step 2 model (not trained again) also predicts their class. They are never scored.

Output: data/processed/trees/<file>.npz with xyz, h (height above ground, from the points),
pred (UNSMOOTHED class) and, for scoring only, label and tree.
Usage: .venv/bin/python src/tree_input.py
"""

from __future__ import annotations

import json

import joblib
import numpy as np

from features import NAMES, feature_matrix
from ground import height_above_ground
from pointio import PROCESSED_DIR
from preprocess import OUT
from rfcommon import MODEL_DIR, PRED_DIR, files
from runinfo import run_isolated
from train_rf import RUNS, predict

TREE_DIR = PROCESSED_DIR / "trees"


def make(path: str) -> dict:
    p = next(f for f in files() if str(f) == path)
    tag = json.loads(RUNS.read_text())["selected"]["tag"]
    with np.load(p) as d:
        xyz, label, tree, val = (d[k] for k in ("xyz", "label", "tree", "val"))
    out = np.flatnonzero(val & (label == OUT))
    F, _ = feature_matrix(p, out)
    m = joblib.load(MODEL_DIR / f"{tag}.joblib")
    assert m["features"] == NAMES
    pred = np.full(len(xyz), 255, np.uint8)
    pred[out] = predict(m["model"], F)
    pred[val & (label != OUT)] = np.load(PRED_DIR / tag / f"{p.stem}.npy")
    assert (pred[val] < 4).all()
    TREE_DIR.mkdir(exist_ok=True)
    np.savez(TREE_DIR / f"{p.stem}.npz", xyz=xyz[val], h=height_above_ground(xyz.astype(np.float64))[val].astype(np.float32),
             pred=pred[val], label=label[val], tree=tree[val])
    return {"voxels": int(val.sum()), "out_points": len(out)}


def has_val(p) -> bool:
    with np.load(p) as d:
        return bool(d["val"].any())


def main() -> None:
    for p in files():
        if has_val(p) and not (TREE_DIR / f"{p.stem}.npz").exists():
            print(p.stem, run_isolated(make, (str(p),)), flush=True)


if __name__ == "__main__":
    main()
