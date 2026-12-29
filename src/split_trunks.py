"""Step 4a: separate joined trunks with circles, then run Method A again with the FROZEN Step 3 settings.

For each seed cluster: take the raw points predicted as stem, 1.0-1.6 m above the ground model, and
look for circles (circles.find_circles). Two or more good circles = two or more trunks: each circle becomes a
seed. Cluster voxels more than NEAR_M outside every circle (for example a false bridge between two trunks) lose their
seed; the path method then gives them to a tree. A cluster with 0 or 1 circle stays as it is.

Held out as in Step 3: each plot uses the settings chosen on the other plots. The circle settings come from training trees.
Output: results/trunk_split.json, data/processed/trees/<file>.A2.npy (new segmentation, 0 = no tree)
Usage: .venv/bin/python src/split_trunks.py
"""

from __future__ import annotations

import json

import numpy as np

from circles import Q_SPLIT, SLAB, find_circles
from pointio import RESULTS_DIR
from raw_points import RAW_DIR
from run_trees import PATH, RUNS, SEED, load, plots, short, total
from tree_eval import score, truth
from tree_input import TREE_DIR
from trees import STEM, Graph, seeds

NEAR_M = 0.10
OUT = RESULTS_DIR / "trunk_split.json"


def load_raw(name: str) -> dict:
    with np.load(RAW_DIR / f"{name}.val.npz") as f:
        return {k: f[k] for k in f.files}


def split_seeds(xyz, rows, ids, raw, pred):
    """New (rows, ids) and one record per split cluster."""
    of_row = np.zeros(len(xyz), int)
    of_row[rows] = ids
    m = (raw["h"] >= SLAB[0]) & (raw["h"] <= SLAB[1]) & (pred[raw["row"]] == STEM)
    p, h, k = raw["xyz"][m, :2].astype(float), raw["h"][m].astype(float), of_row[raw["row"][m]]
    new, n, log = np.zeros(len(rows), int), 0, []
    for j in range(1, ids.max() + 1):
        a = k == j
        cs = find_circles(p[a], h[a], np.random.default_rng(j), Q_SPLIT)
        v = np.flatnonzero(ids == j)
        if len(cs) < 2:
            n += 1
            new[v] = n
            continue
        gap = np.column_stack([np.hypot(xyz[rows[v], 0] - c["x"], xyz[rows[v], 1] - c["y"]) - c["r"] for c in cs])
        near = gap.argmin(axis=1)
        for i in range(len(cs)):
            new[v[(near == i) & (gap[:, i] <= NEAR_M)]] = n + 1 + i
        n += len(cs)
        log.append({"circles": [{q: round(float(c[q]), 3) for q in ("x", "y", "r", "n", "arc", "rms")} for c in cs]})
    keep = new > 0
    return rows[keep], new[keep], log


def check(log, raw, name) -> None:
    """Diagnosis only (labels): which true tree does each circle stand on?"""
    m = (raw["h"] >= SLAB[0]) & (raw["h"] <= SLAB[1])
    p, tree = raw["xyz"][m, :2], np.where(raw["cls"][m] == 3, -raw["tree"][m] - 1, raw["tree"][m])
    for s in log:
        own = []
        for c in s["circles"]:
            t = tree[np.abs(np.hypot(p[:, 0] - c["x"], p[:, 1] - c["y"]) - c["r"]) <= 0.05]
            u, k = np.unique(t, return_counts=True)
            own.append(int(u[k.argmax()]))
        s["true_trees"] = own


def main() -> None:
    M = json.loads(RUNS.read_text())["methods"]["A"]
    res = {}
    for name in plots():
        d, raw = load(name), load_raw(name)
        t, *_ = truth(name, d["label"], d["tree"], d["h"])
        g = Graph(d["xyz"], d["pred"])
        res[name] = {}
        for key, q in (("held_out", M["fold_params"][name]), ("chosen", M["chosen"])):
            r, k = seeds(d["xyz"], d["h"], d["pred"], *(q[c] for c in SEED))
            before = short(score(t, g.paths(r, k, *(q[c] for c in PATH))))
            if key == "held_out":
                assert before["match"] == M["held_out"][name]["match"]   # same as Step 3
            r2, k2, log = split_seeds(d["xyz"], r, k, raw, d["pred"])
            seg = g.paths(r2, k2, *(q[c] for c in PATH))
            check(log, raw, name)
            res[name][key] = {"before": before, "after": short(score(t, seg)), "seeds": [int(k.max()), int(k2.max())], "splits": log}
            if key == "held_out":
                np.save(TREE_DIR / f"{name}.A2.npy", seg.astype(np.int32))
        r = res[name]["held_out"]
        print(name, "seeds", r["seeds"], *(f"{b}: {total([r[b]])['tp']} found, {r[b]['false']} false, F1 {total([r[b]])['f1']:.3f};" for b in ("before", "after")),
              [s["true_trees"] for s in r["splits"]], flush=True)
    OUT.write_text(json.dumps(res) + "\n")
    for key in ("held_out", "chosen"):
        print(key, *(f"{b} {total([res[n][key][b] for n in res])}" for b in ("before", "after")), sep="\n  ")
    print("SPLIT_OK")


if __name__ == "__main__":
    main()
