"""Step 4 input: RAW points (not voxels) with a link to their 5 cm voxel. Dev files only.

A trunk is only 10-50 cm wide, so 5 cm voxels are too coarse to measure it.
The voxel index is made exactly as in preprocess.py, so each raw point can take the class and
the tree number of its voxel. Height above ground = voxel height + the small z difference.

Output, data/processed/raw/:
  <file>.val.npz    all validation points: xyz, h, row (row in data/processed/trees/<file>.npz), cls, tree
  <file>.train.npz  training points 0.5-3.5 m above ground: xyz, h, cls, tree (to fix the circle checks)
cls and tree are the original labels: only for scoring, and for the "best case" measurement.

Usage: .venv/bin/python src/raw_points.py
"""

from __future__ import annotations

import json

import numpy as np

from ground import height_above_ground
from pointio import PROCESSED_DIR
from preprocess import VOXEL_M, out_path, read_clean
from runinfo import run_isolated
from split import SPLIT_PATH

RAW_DIR = PROCESSED_DIR / "raw"


def extract(rel: str, col: dict, allow_test: bool = False) -> dict:
    las, idx, xyz, _ = read_clean(rel, col, allow_test)
    cls = np.asarray(las.classification).astype(np.uint8)[idx]
    tree = np.asarray(las["treeID"]).astype(np.int32)[idx]
    del las
    ijk = np.floor(xyz / VOXEL_M).astype(np.int64)
    ijk -= ijk.min(axis=0)
    dim = ijk.max(axis=0) + 1
    _, inv = np.unique((ijk[:, 0] * dim[1] + ijk[:, 1]) * dim[2] + ijk[:, 2], return_inverse=True)
    del ijk
    p = out_path(rel)
    with np.load(p) as d:
        vox, val, buf = d["xyz"], d["val"], d["buffer"]
    assert inv.max() + 1 == len(vox)
    assert np.abs(xyz - vox[inv]).max() <= VOXEL_M + 1e-3   # same voxel, same order
    h = (height_above_ground(vox.astype(np.float64))[inv] + xyz[:, 2] - vox[inv, 2]).astype(np.float32)
    row = np.full(len(vox), -1, np.int32)
    row[val] = np.arange(val.sum())
    RAW_DIR.mkdir(exist_ok=True)
    n = {}
    for part, m in (("val", val[inv]), ("train", ~(val | buf)[inv] & (h > 0.5) & (h < 3.5))):
        n[part] = int(m.sum())
        if n[part]:
            extra = {"row": row[inv[m]]} if part == "val" else {}
            np.savez(RAW_DIR / f"{p.stem}.{part}.npz", xyz=xyz[m].astype(np.float32), h=h[m], cls=cls[m], tree=tree[m], **extra)
    return n


def main() -> None:
    for col in json.loads(SPLIT_PATH.read_text())["collections"].values():
        for rel in col["files"]:
            if not list(RAW_DIR.glob(out_path(rel).stem + ".*.npz")):
                print(rel, run_isolated(extract, (rel, col)), flush=True)
    print("RAW_OK", flush=True)


if __name__ == "__main__":
    main()
