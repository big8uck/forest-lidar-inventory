"""Step 5: cross-region test (leave one collection out). Validation plots only. Nothing is tuned here.

For each collection: train the Step 2 Random Forest on the training plots of the OTHER four, with the same
features, settings and class-balanced sampling. Then run the frozen Steps 2-4 on the validation plots of the
collection that was left out. Only the forest is trained again: the settings themselves were chosen earlier with all
collections. The intensity rank uses the points of the left-out collection, but no labels.

Method A uses the same settings per plot as the in-region result (chosen without the scored plot; only TUWIEN
differs from the final setting). The final setting for all plots is saved too ("chosen").

Output: results/cross_region.json; data/processed/cross/<file>.npz (pred, smooth, seg)
Usage: .venv/bin/python src/cross_region.py            all five
       .venv/bin/python src/cross_region.py check      same code with the in-region model: must give the saved results
"""

from __future__ import annotations

import json
import sys

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier

from circles import SLAB
from features import feature_matrix
from measure import OUT as MEASURED, measure
from pointio import PROCESSED_DIR, RESULTS_DIR
from preprocess import OUT as OUT_POINT
from rfcommon import COLS, MERGED, MODEL_DIR, balanced_sample, confusion, features, files, rows_of, smooth_labels
from run_trees import PATH, RUNS as TREE_RUNS, SEED, load, plots, short
from runinfo import run_isolated
from split_trunks import OUT as SPLIT, load_raw, split_seeds
from train_rf import BASE, PER_CLASS, RUNS as RF_RUNS, predict
from tree_eval import score, truth
from trees import Graph, seeds

DIR = PROCESSED_DIR / "cross"
OUT = RESULTS_DIR / "cross_region.json"


def path_of(name: str):
    return next(p for p in files() if p.stem == name)


def out_features(name: str) -> dict:
    """Features of the validation out-points (needed as input for the tree segmentation, never scored)."""
    p = path_of(name)
    with np.load(p) as d:
        q = np.flatnonzero(d["val"] & (d["label"] == OUT_POINT))
    np.save(DIR / f"{name}.outF.npy", feature_matrix(p, q)[0])
    return {"rows": len(q)}


def predict_plots(model, names: list[str], folder: str) -> None:
    """Unsmoothed class of every validation voxel, in the row order of data/processed/trees/<file>.npz."""
    (DIR / folder).mkdir(exist_ok=True)
    for name in names:
        p, label = path_of(name), load(name)["label"]
        pred = np.full(len(label), 255, np.uint8)
        pred[label != OUT_POINT] = predict(model, np.asarray(features(p)[np.flatnonzero(rows_of(p)["val"])]))
        F = np.load(DIR / f"{name}.outF.npy")
        if len(F):
            pred[label == OUT_POINT] = predict(model, F)
        assert (pred < len(MERGED)).all()
        np.save(DIR / folder / f"{name}.pred.npy", pred)


def train(col: str) -> dict:
    sel = json.loads(RF_RUNS.read_text())["selected"]
    X, y = balanced_sample("y4", sel["scheme"], PER_CLASS, without=col)
    model = RandomForestClassifier(**BASE, **sel["params"]).fit(X, y)
    per_class = np.bincount(y).tolist()
    del X, y
    predict_plots(model, [n for n in plots() if n.startswith(col)], "held_out")
    return {"per_class": per_class}


def check_model() -> dict:
    sel = json.loads(RF_RUNS.read_text())["selected"]
    predict_plots(joblib.load(MODEL_DIR / f"{sel['tag']}.joblib")["model"], plots(), "check")
    return {}


def evaluate(name: str, folder: str, final: bool = False) -> dict:
    """Frozen Steps 2-4 for one plot with the given class predictions. final: only the final Method A setting."""
    d = load(name)
    pred = np.load(DIR / folder / f"{name}.pred.npy")
    p = path_of(name)
    r = rows_of(p)
    v = np.flatnonzero(r["val"])
    s = pred[d["label"] != OUT_POINT]
    radius = json.loads(RF_RUNS.read_text())["selected"]["radius"]
    smooth = smooth_labels(r["xyz"][v], s, radius, len(MERGED))
    y, h = r["y4"][v], d["h"][d["label"] != OUT_POINT]
    low = (h >= SLAB[0]) & (h < SLAB[1])
    res = {"cm": confusion(y, smooth, 4).tolist(), "cm_raw": confusion(y, s, 4).tolist(), "cm_breast": confusion(y[low], s[low], 4).tolist()}

    d["pred"] = pred
    M = json.loads(TREE_RUNS.read_text())["methods"]["A"]
    t, *_ = truth(name, d["label"], d["tree"], d["h"])
    g, raw = Graph(d["xyz"], pred), load_raw(name)
    for key, q in (("chosen", M["chosen"]),) if final else (("held_out", M["fold_params"][name]), ("chosen", M["chosen"])):
        rows, ids = seeds(d["xyz"], d["h"], pred, *(q[c] for c in SEED))
        n0 = int(ids.max()) if len(ids) else 0
        if n0:
            rows, ids, _ = split_seeds(d["xyz"], rows, ids, raw, pred)
        seg = g.paths(rows, ids, *(q[c] for c in PATH))
        res[key] = {**short(score(t, seg)), "seeds": [n0, int(ids.max()) if len(ids) else 0]}
        if final or key == "held_out":
            np.save(DIR / folder / f"{name}.seg.npy", seg.astype(np.int32))
            res["measured"] = measure(name, d, seg)
    return res


def main() -> None:
    DIR.mkdir(exist_ok=True)
    for name in plots():
        if not (DIR / f"{name}.outF.npy").exists():
            print("out-point features", name, run_isolated(out_features, (name,)), flush=True)
    if sys.argv[1:] == ["check"]:
        print(run_isolated(check_model, ()), flush=True)
        S, M = json.loads(SPLIT.read_text()), json.loads(MEASURED.read_text())
        R = json.loads(RF_RUNS.read_text())
        cms = {}
        for name in plots():
            assert (np.load(DIR / "check" / f"{name}.pred.npy") == load(name)["pred"]).all(), name
            r = run_isolated(evaluate, (name, "check"))
            for k in ("held_out", "chosen"):
                assert all(r[k][q] == S[name][k]["after"][q] for q in ("match", "iou", "false")), (name, k)
            same = json.dumps(r["measured"], default=lambda v: v.item()) == json.dumps([m for m in M if m["plot"] == name])
            c = name.split("__")[0]
            cms[c] = cms.get(c, 0) + np.array(r["cm"])
            assert same, name
            print("same as in-region:", name, flush=True)
        sm = R[f"smooth_{R['selected']['radius']:.2f}"]["cm"]
        assert all((cms[c] == np.array(sm[c])).all() for c in COLS)
        print("CHECK_OK", flush=True)
        return
    done = json.loads(OUT.read_text()) if OUT.exists() else {}
    for col in COLS:
        if col in done:
            continue
        info = run_isolated(train, (col,))
        print("without", col, info, flush=True)
        ev = {n: run_isolated(evaluate, (n, "held_out")) for n in plots() if n.startswith(col)}
        done[col] = {**info, "plots": ev}
        OUT.write_text(json.dumps(done, default=lambda v: v.item()) + "\n")
        for n, r in ev.items():
            print("  ", n, "true", len(r["held_out"]["match"]), "found", sum(m > 0 for m in r["held_out"]["match"]), "false", r["held_out"]["false"], flush=True)
    print("CROSS_OK", flush=True)


if __name__ == "__main__":
    main()
