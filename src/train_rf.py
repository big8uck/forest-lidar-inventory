"""Step 2d: Random Forest, tuned lightly on VALIDATION only (adapted from an earlier point-cloud pipeline).

Headline metric: pooled mIoU over the 4 merged classes, all validation voxels together.
Order: 1. sampling scheme, 2. small parameter grid, 3. smoothing radius for the chosen model,
4. the same settings without intensity, 5. the same settings with 5 unmerged classes,
6. permutation importance. Results of each job go to results/rf_runs.json (resumable).

Usage: .venv/bin/python src/train_rf.py
"""

from __future__ import annotations

import json
import time

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier

from features import NAMES
from pointio import RESULTS_DIR
from rfcommon import (COLS, IGNORE, MERGED, MODEL_DIR, PRED_DIR, SEED, UNMERGED, balanced_sample, collection, confusion,
                      features, files, miou, rows_of, smooth_labels)
from runinfo import run_isolated

PER_CLASS = 200_000
BASE = {"n_estimators": 200, "n_jobs": -1, "random_state": SEED}
START = {"max_features": "sqrt", "min_samples_leaf": 5}
GRID = [START, {"max_features": "sqrt", "min_samples_leaf": 20},
        {"max_features": 0.3, "min_samples_leaf": 5}, {"max_features": 0.3, "min_samples_leaf": 20}]
SMOOTH_RADII = (0.10, 0.15, 0.20, 0.30, 0.40)
CHUNK = 500_000
PERM_ROWS = 60_000    # validation voxels per collection for permutation importance
GROUPS = {"Shape features (3 radii)": [n for n in NAMES if n.split("_")[0] in
                                       ("linearity", "planarity", "sphericity", "verticality", "axis")],
          "Count ratios": [n for n in NAMES if n.startswith("count_ratio")],
          "z range": ["z_range_0.50"], "Height above ground": ["height_above_ground"],
          "Returns": ["return_number", "n_returns", "return_ratio", "last_return"], "Intensity": ["intensity_rank"]}
RUNS = RESULTS_DIR / "rf_runs.json"


def predict(model, X) -> np.ndarray:
    return np.concatenate([model.predict(np.asarray(X[s:s + CHUNK])) for s in range(0, len(X), CHUNK)]).astype(np.uint8)


def val_files():
    for p in files():
        r = rows_of(p)
        v = np.flatnonzero(r["val"])
        if len(v):
            yield p, v, r


def add(cms: dict, p, cm: np.ndarray) -> None:
    c = collection(p)
    cms[c] = cms.get(c, 0) + cm


def summary(cms: dict) -> dict:
    return {"cm": {c: cms[c].tolist() for c in COLS}, "miou": miou(sum(cms.values()))}


def fit(tag: str, target: str, scheme: str, params: dict, drop: list[str]) -> dict:
    X, y = balanced_sample(target, scheme, PER_CLASS)
    cols = [i for i, n in enumerate(NAMES) if n not in drop]
    model = RandomForestClassifier(**BASE, **params)
    t0 = time.perf_counter()
    model.fit(X[:, cols], y)
    fit_s, n = time.perf_counter() - t0, len(y)
    per_class = np.bincount(y).tolist()
    del X, y
    k = len(MERGED if target == "y4" else UNMERGED)
    out, cms = PRED_DIR / tag, {}
    out.mkdir(parents=True, exist_ok=True)
    for p, v, r in val_files():
        pred = predict(model, np.asarray(features(p)[v])[:, cols])
        np.save(out / f"{p.stem}.npy", pred)
        add(cms, p, confusion(r[target][v], pred, k))
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "features": [NAMES[i] for i in cols], "params": params, "scheme": scheme,
                 "target": target}, MODEL_DIR / f"{tag}.joblib", compress=3)
    return {**summary(cms), "params": params, "scheme": scheme, "dropped": drop, "fit_s": fit_s, "n_train": n,
            "per_class": per_class}


def smooth(tag: str, target: str, radius: float) -> dict:
    k = len(MERGED if target == "y4" else UNMERGED)
    out, cms = PRED_DIR / f"{tag}_smooth", {}
    out.mkdir(parents=True, exist_ok=True)
    for p, v, r in val_files():
        s = smooth_labels(r["xyz"][v], np.load(PRED_DIR / tag / f"{p.stem}.npy"), radius, k)
        np.save(out / f"{p.stem}_{radius:.2f}.npy", s)
        add(cms, p, confusion(r[target][v], s, k))
    return summary(cms)


def importance(tag: str) -> dict:
    """Shuffle a feature (or a group of features together) and measure the drop in mIoU.

    The same number of voxels from each collection. Shuffling happens WITHIN a collection,
    so it does not mix the density or sensor of two collections.
    """
    model = joblib.load(MODEL_DIR / f"{tag}.joblib")["model"]
    rng = np.random.default_rng(SEED)
    Xs, ys = {c: [] for c in COLS}, {c: [] for c in COLS}
    for p, v, r in val_files():
        v = v[r["y4"][v] != IGNORE]
        Xs[collection(p)].append(np.asarray(features(p)[v]))
        ys[collection(p)].append(r["y4"][v])
    X, y, c = [], [], []
    for i, n in enumerate(COLS):
        a, b = np.concatenate(Xs.pop(n)), np.concatenate(ys.pop(n))
        s = rng.choice(len(b), min(PERM_ROWS, len(b)), replace=False)
        X.append(a[s]), y.append(b[s]), c.append(np.full(len(s), i))
    X, y, c = map(np.concatenate, (X, y, c))
    score = lambda Z: miou(confusion(y, predict(model, Z), len(MERGED)))
    base, res = score(X), {}
    for name, feats in {**{n: [n] for n in NAMES}, **{f"group: {g}": f for g, f in GROUPS.items()}}.items():
        j = [NAMES.index(f) for f in feats]
        drops = []
        for _ in range(3):
            Z = X.copy()
            for i in range(len(COLS)):
                m = np.flatnonzero(c == i)
                Z[np.ix_(m, j)] = X[np.ix_(rng.permutation(m), j)]
            drops.append(base - score(Z))
        res[name] = [float(np.mean(drops)), float(np.std(drops))]
    return {"base": base, "drop": res, "rows": len(y)}


def main() -> None:
    runs = json.loads(RUNS.read_text()) if RUNS.exists() else {}

    def job(name, fn, *args):
        if name not in runs:
            runs[name] = run_isolated(fn, args)
            RUNS.write_text(json.dumps(runs, indent=1) + "\n")
        r = runs[name]
        print(f"{name}: mIoU {r.get('miou', r.get('base')):.4f}, {r['seconds']:.0f} s, {r['peak_mem_mb']:.0f} MB", flush=True)
        return r

    for s in ("natural", "by_collection"):
        job(f"sampling_{s}", fit, f"sampling_{s}", "y4", s, START, [])
    scheme = max(("natural", "by_collection"), key=lambda s: runs[f"sampling_{s}"]["miou"])
    runs["grid_0"] = runs[f"sampling_{scheme}"]
    for i, p in enumerate(GRID[1:], 1):
        job(f"grid_{i}", fit, f"grid_{i}", "y4", scheme, p, [])
    b = max(range(len(GRID)), key=lambda i: runs[f"grid_{i}"]["miou"])
    best = f"sampling_{scheme}" if b == 0 else f"grid_{b}"
    for r in SMOOTH_RADII:
        job(f"smooth_{r:.2f}", smooth, best, "y4", r)
    radius = max(SMOOTH_RADII, key=lambda r: runs[f"smooth_{r:.2f}"]["miou"])
    if runs[f"smooth_{radius:.2f}"]["miou"] <= runs[f"grid_{b}"]["miou"]:
        radius = 0.0
    runs["selected"] = {"tag": best, "grid": b, "scheme": scheme, "params": GRID[b], "radius": radius}
    RUNS.write_text(json.dumps(runs, indent=1) + "\n")
    print("selected", runs["selected"], flush=True)
    job("no_intensity", fit, "no_intensity", "y4", scheme, GRID[b], ["intensity_rank"])
    job("unmerged", fit, "unmerged", "y5", scheme, GRID[b], [])
    if radius:
        job("no_intensity_smooth", smooth, "no_intensity", "y4", radius)
        job("unmerged_smooth", smooth, "unmerged", "y5", radius)
    job("importance", importance, best)


if __name__ == "__main__":
    main()
