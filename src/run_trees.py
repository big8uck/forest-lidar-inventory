"""Step 3d: try all settings on VALIDATION, choose one, and save all scores. Test files are never opened.

1. compute: score every setting on every plot. Slow; saved per plot in data/processed/trees/all_runs.json.
2. choose: one setting for all plots. For each setting and plot, gap = best F1 of any setting on that
   plot minus the F1 of this setting. The smallest mean gap wins (then the highest pooled F1). This prefers a
   setting that is good on every plot over one that is excellent on a single plot.
3. held out: make the same choice WITHOUT a plot, then score that plot. The six results together are the
   headline score. In-sample scores (chosen and scored on the same plots) are too optimistic.

Output: results/tree_runs.json, and per plot the HELD-OUT segmentation data/processed/trees/<file>.<method>.npy
Usage: .venv/bin/python src/run_trees.py
"""

from __future__ import annotations

import itertools
import json
import time

import numpy as np

from pointio import RESULTS_DIR
from tree_eval import prf, score, truth
from tree_input import TREE_DIR
from trees import Graph, chm_watershed, nearest_stem, seeds

SEED, PATH = ("eps", "min_samples", "min_extent"), ("power", "side_cost", "stem_cost")


def grid(names, *values) -> list[dict]:
    return [dict(zip(names, v)) for v in itertools.product(*values)]


SEED_VALUES = (0.2, 0.3, 0.4, 0.5), (5, 10), (1.0, 1.5)
GRIDS = {"A": grid(SEED + PATH, *SEED_VALUES, (1.0, 1.25, 1.5, 2.0), (2.0, 4.0), (1.0, 0.25)),
         "A_before": grid(SEED + PATH, *SEED_VALUES, (2.0,), (1.0,), (1.0, 0.25)),   # first design of the path cost
         "A_nearest": grid(SEED, *SEED_VALUES),
         "B": grid(("cell", "sigma_m", "min_dist_m"), (0.25, 0.5), (0.0, 0.25, 0.5, 0.75, 1.0), (0.5, 1.0, 1.5, 2.0))}
RUNS, ALL = RESULTS_DIR / "tree_runs.json", TREE_DIR / "all_runs.json"


def plots() -> list[str]:
    return sorted(p.stem for p in TREE_DIR.glob("*.npz"))


def load(name: str) -> dict:
    with np.load(TREE_DIR / f"{name}.npz") as d:
        return {k: d[k] for k in d.files}


def segment(method: str, d: dict, q: dict, g: Graph | None = None) -> np.ndarray:
    if method == "B":
        return chm_watershed(d["xyz"], d["h"], d["pred"], **q)
    r, k = seeds(d["xyz"], d["h"], d["pred"], *(q[c] for c in SEED))
    if method == "A_nearest":
        return nearest_stem(d["xyz"], d["pred"], r, k)
    return (g or Graph(d["xyz"], d["pred"])).paths(r, k, *(q[c] for c in PATH))


def short(s: dict) -> dict:
    return {"match": s["match"].tolist(), "iou": np.round(s["iou"], 4).tolist(), "false": len(s["false"])}


def total(rows: list[dict]) -> dict:
    """Pooled score of several plots."""
    n = sum(len(r["match"]) for r in rows)
    tp = sum(sum(m > 0 for m in r["match"]) for r in rows)
    fp = sum(r["false"] for r in rows)
    p, r, f = prf(tp, n, fp)
    return {"true": n, "tp": tp, "false": fp, "precision": p, "recall": r, "f1": f,
            "matched_iou": sum(sum(x["iou"]) for x in rows) / max(tp, 1)}


def compute(name: str) -> dict:
    d = load(name)
    t, ids, height, cut = truth(name, d["label"], d["tree"], d["h"])
    g = Graph(d["xyz"], d["pred"])
    return {"tree_ids": ids.tolist(), "height": height.round(2).tolist(), "cut_trees": cut,
            "runs": {m: [short(score(t, segment(m, d, q, g))) for q in qs] for m, qs in GRIDS.items()}}


def choose(runs: dict, names: list[str], stable: bool = True) -> int:
    """runs[plot] = one score per setting. Returns the number of the chosen setting."""
    f1 = np.array([[total([r])["f1"] for r in runs[n]] for n in names])
    pooled = np.array([total(list(rows))["f1"] for rows in zip(*(runs[n] for n in names))])
    gap = (f1.max(axis=1, keepdims=True) - f1).mean(axis=0)
    return int(np.lexsort((-pooled, gap.round(6)))[0]) if stable else int(pooled.argmax())


def main() -> None:
    done = json.loads(ALL.read_text()) if ALL.exists() else {}
    names = plots()
    for name in names:
        if name not in done:
            t0 = time.perf_counter()
            done[name] = compute(name)
            ALL.write_text(json.dumps(done, default=lambda v: v.item()))
            print(f"{name}: {len(done[name]['tree_ids'])} trees, {time.perf_counter() - t0:.0f} s", flush=True)

    res = {"plots": {n: {k: v for k, v in done[n].items() if k != "runs"} for n in names}, "methods": {}}
    for m, qs in GRIDS.items():
        runs = {n: done[n]["runs"][m] for n in names}
        b, top = choose(runs, names), choose(runs, names, stable=False)
        fold = {n: choose(runs, [k for k in names if k != n]) for n in names}
        fold_top = {n: choose(runs, [k for k in names if k != n], stable=False) for n in names}
        res["methods"][m] = {
            "settings": len(qs), "chosen": qs[b], "best_in_sample": qs[top],
            "chosen_plots": {n: runs[n][b] for n in names}, "best_plots": {n: runs[n][top] for n in names},
            "fold_params": {n: qs[fold[n]] for n in names}, "held_out": {n: runs[n][fold[n]] for n in names},
            "held_out_f1_best_rule": total([runs[n][fold_top[n]] for n in names])["f1"],
            "grid": [{**q, "pooled_f1": round(total([runs[n][i] for n in names])["f1"], 4),
                      "f1": [round(total([runs[n][i]])["f1"], 4) for n in names]} for i, q in enumerate(qs)]}
        r = res["methods"][m]
        print(f"{m}: held out F1 {total(list(r['held_out'].values()))['f1']:.3f} (best-F1 rule {r['held_out_f1_best_rule']:.3f}), "
              f"chosen in sample {total(list(r['chosen_plots'].values()))['f1']:.3f}, best in sample "
              f"{total(list(r['best_plots'].values()))['f1']:.3f}, chosen {qs[b]}", flush=True)
    RUNS.write_text(json.dumps(res) + "\n")
    for name in names:
        d = load(name)
        for m in "AB":
            np.save(TREE_DIR / f"{name}.{m}.npy", segment(m, d, res["methods"][m]["fold_params"][name]).astype(np.int32))
    print("TREES_OK", flush=True)


if __name__ == "__main__":
    main()
