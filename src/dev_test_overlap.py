"""Step 6a: how close are the TRAINING points to the official test files? Run before any test score exists.

Reads x, y, z and treeID of the test files (the first time that test points are opened). No model is used.
RMIT and TUWIEN are one continuous area, cut into train.las and test.las by the authors of the dataset.
Training points = dev points that are not validation and not in the 1 m buffer around the validation block.

Output: results/dev_test_overlap.json     Usage: .venv/bin/python src/dev_test_overlap.py
"""

from __future__ import annotations

import json

import numpy as np
from scipy.spatial import cKDTree

from pointio import RESULTS_DIR, find_data_dir, load_points, read_split
from preprocess import is_val, read_clean
from runinfo import run_isolated
from split import SPLIT_PATH

OUT = RESULTS_DIR / "dev_test_overlap.json"
CELL = 0.25          # ground cells for the overlap area (m)
LIMITS = (0.05, 1.0, 2.0)   # 1.0 m = largest feature radius


def key(xyz: np.ndarray, lo: np.ndarray, dim: np.ndarray) -> np.ndarray:
    m = np.round(xyz * 1000).astype(np.int64) - lo
    return (m[:, 0] * dim[1] + m[:, 1]) * dim[2] + m[:, 2]


def compare(test: str, col: dict, dev: list[str]) -> dict:
    las = load_points(find_data_dir(), test, allow_test=True)
    test_cls = np.asarray(las.classification)
    t = np.column_stack([np.asarray(las[a], dtype=np.float64) for a in "xyz"]) - np.array(col["offset"])
    ids = np.unique(np.asarray(las["treeID"])[np.isin(np.asarray(las.classification), (4, 5, 6))])
    del las
    lo2, hi2 = t[:, :2].min(axis=0) - 3, t[:, :2].max(axis=0) + 3
    near, shared, inval = [], set(), []
    for rel in dev:
        d, idx, xyz, _ = read_clean(rel, col)
        val, buf = is_val(xyz, col["files"][rel])
        m = ~(val | buf) & (xyz[:, :2] >= lo2).all(axis=1) & (xyz[:, :2] <= hi2).all(axis=1)
        near.append(xyz[m])
        m = val & (xyz[:, :2] >= lo2).all(axis=1) & (xyz[:, :2] <= hi2).all(axis=1)
        inval.append(xyz[m])
        if len(dev) == 1:   # one area cut in two: the same tree number can be the same tree
            tr = ~(val | buf) & np.isin(np.asarray(d.classification)[idx], (4, 5, 6))
            shared |= set(np.unique(np.asarray(d["treeID"])[idx][tr]).tolist()) & set(ids.tolist()) - {0}
    p = np.concatenate(near)
    res = {"test_points": len(t), "train_points_within_3m_box": len(p), "shared_tree_ids": sorted(map(int, shared))}
    v = np.concatenate(inval)
    lo = np.round(np.minimum(t.min(axis=0), v.min(axis=0) if len(v) else t.min(axis=0)) * 1000).astype(np.int64)
    dim = np.round(np.maximum(t.max(axis=0), v.max(axis=0) if len(v) else t.max(axis=0)) * 1000).astype(np.int64) - lo + 1
    res["identical_to_validation"] = int(np.isin(key(t, lo, dim), key(v, lo, dim)).sum())
    scored = test_cls != 3
    res["scored_points"] = int(scored.sum())
    res["scored_identical"] = 0
    if len(p) == 0:
        return {**res, "identical": 0, "min_xy_distance": None, "within": {str(a): 0.0 for a in LIMITS}, "overlap_area_m2": 0.0, "test_area_m2": None}
    lo = np.round(np.minimum(t.min(axis=0), p.min(axis=0)) * 1000).astype(np.int64)
    dim = np.round(np.maximum(t.max(axis=0), p.max(axis=0)) * 1000).astype(np.int64) - lo + 1
    same = np.isin(key(t, lo, dim), key(p, lo, dim))
    res["identical"], res["scored_identical"] = int(same.sum()), int((same & scored).sum())
    cells = [set(map(tuple, np.unique(np.floor(a[:, :2] / CELL).astype(int), axis=0).tolist())) for a in (t, p)]
    res["overlap_area_m2"], res["test_area_m2"] = len(cells[0] & cells[1]) * CELL ** 2, len(cells[0]) * CELL ** 2
    q = cKDTree(p).query(t, distance_upper_bound=max(LIMITS), workers=-1)[0]   # 3-D distance to the nearest training point
    res["within"] = {str(a): float((q <= a).mean()) for a in LIMITS}
    xy = cKDTree(np.unique(np.round(p[:, :2], 2), axis=0)).query(np.unique(np.round(t[:, :2], 2), axis=0), workers=-1)[0]
    res["min_xy_distance"] = float(xy.min())
    return res


def main() -> None:
    s = read_split(find_data_dir())
    s = s[s["exists"] & (s.split == "test")]
    res = {}
    for name, col in json.loads(SPLIT_PATH.read_text())["collections"].items():
        for test in s[s.folder == name].path:
            r = run_isolated(compare, (test, col, list(col["files"])))
            res[test] = {k: v for k, v in r.items() if k not in ("seconds", "peak_mem_mb")}
            print(test, res[test], flush=True)
    OUT.write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
