"""Step 6b: the ONE run of the frozen pipeline on the 11 official test files.

Same functions, models and settings as Steps 2-4; nothing is trained or chosen here. Models: `grid_2` (4 classes),
`no_intensity`, `unmerged` (5 classes), all trained on the dev TRAINING plots. Trees: Method A with the final setting and
the trunk split; Method B with its final setting, for reference.
RMIT test and training files share points, so it also gets a "leak-free" score. The rules were fixed before the run:
results/final_test_rules.md.

Output: results/final_test.json (the script refuses to run again if it exists), data/processed_test/
Usage: .venv/bin/python src/final_test.py check     the same code on the VALIDATION files: must give the saved results
       .venv/bin/python src/final_test.py test
"""

from __future__ import annotations

import json
import os
import sys

MODE = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("FOREST_MODE", "check")
os.environ["FOREST_MODE"] = MODE                          # child processes read the same two values
os.environ["FOREST_PROCESSED"] = f"processed_{MODE}"      # before the other modules are imported

import joblib
import numpy as np
from scipy.spatial import cKDTree

from cross_region import DIR, evaluate, out_features, path_of
from features import NAMES, features_file
from ground import height_above_ground
from pointio import PROCESSED_DIR, PROJECT_ROOT, RESULTS_DIR, find_data_dir, read_split
from preprocess import CDF_PATH, OUT as OUT_POINT, out_path, preprocess
from raw_points import RAW_DIR, extract
from rfcommon import MERGED, UNMERGED, confusion, features, rows_of, smooth_labels
from run_trees import RUNS as TREE_RUNS, load, segment, short
from runinfo import run_isolated
from split import SPLIT_PATH
from train_rf import RUNS as RF_RUNS, predict
from tree_eval import score, truth
from tree_input import TREE_DIR

DEV_DIR = PROJECT_ROOT / "data" / "processed"
OUT = RESULTS_DIR / "final_test.json"
MODELS = {"main": None, "no_intensity": "no_intensity", "unmerged": "unmerged"}
NEAR_M = 1.0
SHARED_M, MAX_SHARED = 0.10, 0.10   # results/final_test_rules.md, rule 3


def jobs() -> list[tuple[str, dict]]:
    """(file, collection record). A test file is used completely, so its role is 'val'."""
    C = json.loads(SPLIT_PATH.read_text())["collections"]
    if MODE == "check":
        return [(r, c) for c in C.values() for r, f in c["files"].items() if f["role"] != "train"]
    s = read_split(find_data_dir())
    s = s[s["exists"] & (s.split == "test")]
    return [(r, {"offset": C[f]["offset"], "test_circles": [], "files": {r: {"role": "val"}}}) for r, f in zip(s.path, s.folder)]


def prepare(rel: str, col: dict) -> dict:
    allow = MODE == "test"
    r = preprocess(rel, col, json.loads(CDF_PATH.read_text())[rel.split("/")[0]], allow)
    extract(rel, col, allow)
    p = out_path(rel)
    with np.load(p) as d:
        xyz, label, tree, val = (d[k] for k in ("xyz", "label", "tree", "val"))
    np.savez(TREE_DIR / f"{p.stem}.npz", xyz=xyz[val], h=height_above_ground(xyz.astype(np.float64))[val].astype(np.float32), label=label[val], tree=tree[val])
    return {"voxels": int(val.sum()), "raw": r["raw"]}


def predict_all(names: list[str], key: str) -> dict:
    tag = MODELS[key] or json.loads(RF_RUNS.read_text())["selected"]["tag"]
    m = joblib.load(DEV_DIR / "models" / f"{tag}.joblib")
    cols = [NAMES.index(n) for n in m["features"]]
    (DIR / key).mkdir(parents=True, exist_ok=True)
    for name in names:
        p = path_of(name)
        with np.load(p) as d:
            label = d["label"][d["val"]]
        saved = DIR / key / f"{name}.pred.npy"
        if saved.exists() and saved.stat().st_size == len(label) + 128:   # complete file (128 = npy header): resume after an interruption
            continue
        pred = np.full(len(label), 255, np.uint8)
        pred[label != OUT_POINT] = predict(m["model"], np.asarray(features(p)[np.flatnonzero(rows_of(p)["val"])])[:, cols])
        F = np.load(DIR / f"{name}.outF.npy")
        if len(F):
            pred[label == OUT_POINT] = predict(m["model"], F[:, cols])
        np.save(DIR / key / f"{name}.pred.npy", pred)
    return {}


def classes(name: str, key: str) -> dict:
    """Confusion after the 0.40 m smoothing; for the main model also without the voxels near training points."""
    p, r = path_of(name), rows_of(path_of(name))
    v = np.flatnonzero(r["val"])
    with np.load(p) as d:
        q = d["label"][d["val"]] != OUT_POINT
    k, y = (len(UNMERGED), r["y5"][v]) if key == "unmerged" else (len(MERGED), r["y4"][v])
    s = smooth_labels(r["xyz"][v], np.load(DIR / key / f"{name}.pred.npy")[q], json.loads(RF_RUNS.read_text())["selected"]["radius"], k)
    res = {"cm": confusion(y, s, k).tolist()}
    if key == "main" and MODE == "test" and name.split("__")[0] in ("RMIT", "TUWIEN"):
        with np.load(DEV_DIR / f"{name.split('__')[0]}__train.npz") as d:
            train = d["xyz"][~(d["val"] | d["buffer"])]
        far = np.isinf(cKDTree(train).query(r["xyz"][v], distance_upper_bound=NEAR_M, workers=-1)[0])
        res |= {"cm_far": confusion(y[far], s[far], k).tolist(), "far_share": float(far.mean())}
    return res


def leak_free(t: np.ndarray, shared: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """True trees with 10 % or more shared voxels, and shared places without a tree, become 'not scored' (-1).
    Returns the new tree index per voxel and the old numbers of the trees that stay."""
    n = np.bincount(t[t > 0], minlength=t.max() + 1)
    s = np.bincount(t[(t > 0) & shared], minlength=t.max() + 1)
    keep = np.flatnonzero((n > 0) & (s < MAX_SHARED * n))
    new = np.full(t.max() + 1, -1)
    new[0] = 0
    new[keep] = np.arange(1, len(keep) + 1)
    out = np.where(t >= 0, new[np.maximum(t, 0)], -1)
    out[shared & (t == 0)] = -1
    return out, keep


def trees(name: str) -> dict:
    r = evaluate(name, "main", final=True)
    d = load(name)
    t, ids, height, _ = truth(name, d["label"], d["tree"], d["h"])
    d["pred"] = np.load(DIR / "main" / f"{name}.pred.npy")
    seg = segment("B", d, json.loads(TREE_RUNS.read_text())["methods"]["B"]["chosen"])
    np.save(TREE_DIR / f"{name}.B.npy", seg.astype(np.int32))
    a = np.load(DIR / "main" / f"{name}.seg.npy")
    np.save(TREE_DIR / f"{name}.A.npy", a)   # for render_trees.py
    extra = {}
    if MODE == "test" and name.startswith("RMIT"):
        with np.load(DEV_DIR / "RMIT__train.npz") as f:
            train = f["xyz"][~(f["val"] | f["buffer"]) & (f["label"] != OUT_POINT)]
        shared = np.isfinite(cKDTree(train).query(d["xyz"], distance_upper_bound=SHARED_M, workers=-1)[0])
        t2, keep = leak_free(t, shared)
        extra = {"A_clean": short(score(t2, a)), "B_clean": short(score(t2, seg)), "clean_ids": ids[keep - 1].tolist()}
    return {**extra, "cm_breast": r["cm_breast"], "A": r["chosen"], "B": short(score(t, seg)), "height": height.tolist(), "measured": r["measured"]}


def compare_with_saved(res: dict) -> None:
    """check mode: everything must be identical to the saved validation results."""
    S, T = json.loads((RESULTS_DIR / "trunk_split.json").read_text()), json.loads(TREE_RUNS.read_text())["methods"]["B"]["chosen_plots"]
    R, X = json.loads(RF_RUNS.read_text()), json.loads((RESULTS_DIR / "cross_region.json").read_text())
    M = json.loads((RESULTS_DIR / "measurements.json").read_text())
    rad = f"smooth_{R['selected']['radius']:.2f}"
    for key, ref in (("main", rad), ("no_intensity", "no_intensity_smooth"), ("unmerged", "unmerged_smooth")):
        for c in R[ref]["cm"]:
            assert (sum(np.array(r[key]["cm"]) for n, r in res.items() if n.startswith(c)) == np.array(R[ref]["cm"][c])).all(), (key, c)
    for n, r in res.items():
        assert all(r["A"][q] == S[n]["chosen"]["after"][q] for q in ("match", "iou", "false")), n
        assert r["B"] == T[n], n
        if not n.startswith("TUWIEN"):   # there the saved measurements use the held-out setting, not the final one
            assert json.dumps(r["measured"]) == json.dumps([m for m in M if m["plot"] == n]), n
    print("CHECK_OK: same as the saved validation results", flush=True)


def main() -> None:
    if MODE == "test" and OUT.exists():
        sys.exit("The test run was already done. It is done only once.")
    for d in (PROCESSED_DIR, TREE_DIR, DIR, RAW_DIR):
        d.mkdir(parents=True, exist_ok=True)
    J = jobs()
    for rel, col in J:
        name = out_path(rel).stem
        if (DIR / f"{name}.outF.npy").exists():
            continue
        a = run_isolated(prepare, (rel, col))
        b = run_isolated(features_file, (str(out_path(rel)),))
        run_isolated(out_features, (name,))
        print(name, f"{a['raw']:,} points, {a['voxels']:,} voxels, {a['seconds'] + b['seconds']:.0f} s, {max(a['peak_mem_mb'], b['peak_mem_mb']):.0f} MB", flush=True)
    names = [out_path(rel).stem for rel, _ in J]
    for key in MODELS:
        print("classes", key, f"{run_isolated(predict_all, (names, key))['seconds']:.0f} s", flush=True)
    res = {}
    for n in names:
        res[n] = {k: run_isolated(classes, (n, k)) for k in MODELS} | run_isolated(trees, (n,))
        res[n] = json.loads(json.dumps(res[n], default=lambda v: v.item()))
        print("done", n, flush=True)
    if MODE == "check":
        compare_with_saved(res)
    else:
        OUT.write_text(json.dumps(res) + "\n")
        print("TEST_OK", flush=True)


if __name__ == "__main__":
    main()
