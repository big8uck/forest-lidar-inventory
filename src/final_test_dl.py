"""Step 8b: the ONE test run of the frozen PTv3 (epoch 80), next to the saved Random Forest test results.

Only Step 2 (the classes) is different. The voxels are those of the Random Forest test run, and Steps 3-4 are the same
frozen functions with the final Method A setting. The rules were fixed before the run: results/dl_final_test_rules.md.
The Random Forest is not run again: trees and DBH come from results/final_test.json. Its class tables are counted again
from the saved predictions, only to add the unsmoothed and the leak-free trunk tables, and must agree with that file.

Before: .venv-dl/bin/python src/predict_dl.py check, and later test
Output: results/dl_final_test.json (the script refuses to run again if it exists)
Usage: .venv/bin/python src/final_test_dl.py check     the same code on VALIDATION: must agree with results/dl_comparison.json
       .venv/bin/python src/final_test_dl.py test
"""

from __future__ import annotations

import json
import os
import sys

MODE = sys.argv[1] if len(sys.argv) > 1 else "check"
os.environ["FOREST_PROCESSED"] = "processed_test" if MODE == "test" else "processed"   # before the other modules are imported

import numpy as np
from scipy.spatial import cKDTree

from circles import SLAB
from cross_region import DIR, evaluate, path_of
from pointio import RESULTS_DIR
from preprocess import OUT as OUT_POINT
from rfcommon import MERGED, confusion, files, miou, rows_of, smooth_labels
from run_trees import load, short, total
from runinfo import run_isolated
from train_rf import RUNS as RF_RUNS
from tree_eval import score, truth

OUT = RESULTS_DIR / "dl_final_test.json"
RF, DL = "Random Forest", "PTv3"
FOLDER = {RF: "main", DL: "ptv3" if MODE == "test" else "ptv3_local"}


def class_tables(name: str, folder: str) -> dict:
    """Confusion tables: smoothed, raw, and raw at 1.0-1.6 m. For the RMIT test file also ("_far") without the voxels
    closer than 1 m to a training point."""
    r = rows_of(path_of(name))
    v = np.flatnonzero(r["val"])
    d = load(name)
    q = d["label"] != OUT_POINT
    raw, xyz, y, h = np.load(DIR / folder / f"{name}.pred.npy")[q], r["xyz"][v], r["y4"][v], d["h"][q]
    P = {"cm": smooth_labels(xyz, raw, json.loads(RF_RUNS.read_text())["selected"]["radius"], len(MERGED)), "cm_raw": raw}
    low = (h >= SLAB[0]) & (h < SLAB[1])
    masks = {"": np.ones(len(y), bool)}
    if MODE == "test" and name.startswith("RMIT"):
        from final_test import DEV_DIR, NEAR_M
        with np.load(DEV_DIR / "RMIT__train.npz") as f:
            train = f["xyz"][~(f["val"] | f["buffer"])]
        masks["_far"] = np.isinf(cKDTree(train).query(xyz, distance_upper_bound=NEAR_M, workers=-1)[0])
    res = {}
    for k, m in masks.items():
        res |= {f"{c}{k}": confusion(y[m], p[m], 4).tolist() for c, p in P.items()}
        res[f"cm_breast{k}"] = confusion(y[m & low], raw[m & low], 4).tolist()
    return res


def trees(name: str) -> dict:
    """Frozen Steps 3-4 on the PTv3 classes, scored like in final_test.py."""
    r = evaluate(name, FOLDER[DL], final=True)
    res = {"A": r["chosen"], "measured": r["measured"]}
    if MODE == "test" and name.startswith("RMIT"):
        from final_test import DEV_DIR, SHARED_M, leak_free
        d = load(name)
        t, ids, *_ = truth(name, d["label"], d["tree"], d["h"])
        with np.load(DEV_DIR / "RMIT__train.npz") as f:
            train = f["xyz"][~(f["val"] | f["buffer"]) & (f["label"] != OUT_POINT)]
        t2, keep = leak_free(t, np.isfinite(cKDTree(train).query(d["xyz"], distance_upper_bound=SHARED_M, workers=-1)[0]))
        res |= {"A_clean": short(score(t2, np.load(DIR / FOLDER[DL] / f"{name}.seg.npy"))), "clean_ids": ids[keep - 1].tolist()}
    return res


def plain(x):
    return json.loads(json.dumps(x, default=lambda v: v.item()))


def main() -> None:
    if MODE == "test" and OUT.exists():
        sys.exit("The PTv3 test run was already done. It is done only once.")
    names = sorted(p.name.removesuffix(".pred.npy") for p in (DIR / FOLDER[DL]).glob("*.pred.npy"))
    assert len(names) == (11 if MODE == "test" else 6) and set(names) <= {p.stem for p in files()}, names
    res = {}
    for n in names:   # one file per plot, so that an interrupted run can continue; no score is printed before the end
        part = DIR / FOLDER[DL] / f"{n}.result.json"
        if MODE == "check" or not part.exists():
            r = plain(run_isolated(class_tables, (n, FOLDER[DL])) | run_isolated(trees, (n,)))
            (part.parent / "part.json").write_text(json.dumps(r))
            (part.parent / "part.json").rename(part)
        res[n] = json.loads(part.read_text())
        print("done", n, flush=True)
    if MODE == "check":
        K = json.loads((RESULTS_DIR / "dl_comparison.json").read_text())["results"][DL]   # Kaggle predictions, src/evaluate_dl.py
        for n, r in res.items():
            a, b = total([r["A"]]), total([K[n]["chosen"]])
            print(f"{n}: mIoU {miou(np.array(r['cm_raw'])):.5f} here, {miou(np.array(K[n]['cm_raw'])):.5f} from Kaggle | trees found {a['tp']}, {b['tp']} | false {a['false']}, {b['false']}")
        p = [miou(sum(np.array(r["cm_raw"]) for r in x.values())) for x in (res, K)]
        assert abs(p[0] - p[1]) < 0.002, p   # the limit that evaluate_dl.py uses
        print(f"CHECK_OK: pooled mIoU {p[0]:.5f} here, {p[1]:.5f} from Kaggle")
        return
    F, R = json.loads((RESULTS_DIR / "final_test.json").read_text()), {}
    assert set(F) == set(res)
    for n in names:
        c, f = plain(run_isolated(class_tables, (n, FOLDER[RF]))), F[n]
        assert c["cm"] == f["main"]["cm"] and c["cm_breast"] == f["cm_breast"], n
        R[n] = c | {k: f[k] for k in ("A", "measured", "A_clean", "clean_ids") if k in f}
        if n.startswith("RMIT"):
            assert c["cm_far"] == f["main"]["cm_far"] and f["clean_ids"] == res[n]["clean_ids"]
    print("RF_OK: same as results/final_test.json", flush=True)
    OUT.write_text(json.dumps({"predict": json.loads((DIR / FOLDER[DL] / "run.json").read_text()), "models": {RF: R, DL: res}}) + "\n")
    print("DL_TEST_OK", flush=True)


if __name__ == "__main__":
    main()
