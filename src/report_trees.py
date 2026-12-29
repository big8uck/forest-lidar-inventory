"""Step 3f: fill src/tree_segmentation_template.md with the saved results. Writes results/tree_segmentation.md.

Usage: .venv/bin/python src/report_trees.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from pointio import RESULTS_DIR
from report_segmentation import table
from run_trees import RUNS, SEED, load, plots, total
from tree_eval import truth
from trees import SEED_H, STEM, seeds

BINS = [(0, 10, "below 10 m"), (10, 15, "10–15 m"), (15, 20, "15–20 m"), (20, 25, "20–25 m"), (25, 99, "above 25 m")]
LABEL = {"A": "A: trunk seeds + paths", "B": "B: height map + watershed", "A_nearest": "A variant: nearest trunk",
         "A_before": "A with the first path cost"}
FEW = 30   # fewer true stem voxels at seed height = the trunk was hardly scanned


def seed_check(M: dict) -> dict:
    """Why does Method A miss a tree? Labels are used here for the diagnosis only."""
    out = {}
    for n in plots():
        d = load(n)
        t, ids, _, _ = truth(n, d["label"], d["tree"], d["h"])
        r, k = seeds(d["xyz"], d["h"], d["pred"], *(M["A"]["fold_params"][n][c] for c in SEED))
        own = set()
        for j in range(1, k.max() + 1):
            c = np.bincount(np.maximum(t[r[k == j]], 0), minlength=len(ids) + 1)[1:]
            if c.any():
                own.add(int(c.argmax()) + 1)
        stem = (d["label"] == STEM) & (d["h"] >= SEED_H[0]) & (d["h"] <= SEED_H[1])
        n_stem = np.bincount(t[stem & (t > 0)], minlength=len(ids) + 1)
        c = out.setdefault(n.split("__")[0], [0, 0, 0])
        for i, m in enumerate(M["A"]["held_out"][n]["match"], 1):
            if m == 0:
                c[2 if i in own else 1 if n_stem[i] < FEW else 0] += 1
    return out


def main() -> None:
    R = json.loads(RUNS.read_text())
    I, M = R["plots"], R["methods"]
    names = list(I)
    cols = list(dict.fromkeys(n.split("__")[0] for n in names))
    held = lambda m, c="": [M[m]["held_out"][n] for n in names if n.startswith(c)]
    row = lambda t: [t["true"], t["tp"], t["false"], t["precision"], t["recall"], t["f1"], t["matched_iou"]]
    head = ["collection", "true trees", "found", "false trees", "precision", "recall", "F1", "IoU of matched trees"]
    scores = lambda m: table(head, [[c, *row(total(held(m, c)))] for c in cols] + [["**Pooled**", *row(total(held(m)))]])
    order = ["A", "A_before", "A_nearest", "B"]
    f = lambda m, key: total(list(M[m][key].values()))["f1"]
    H = np.concatenate([I[n]["height"] for n in names])
    hit = {m: np.concatenate([M[m]["held_out"][n]["match"] for n in names]) > 0 for m in order}
    height = []
    for a, b, name in BINS:
        s = (H >= a) & (H < b)
        height.append([name, int(s.sum()), *[f"{hit[m][s].sum()} ({100 * hit[m][s].mean():.0f} %)" for m in ("A", "B")]])
    wins = []
    for c in cols:
        a, b = (np.concatenate([M[m]["held_out"][n]["match"] for n in names if n.startswith(c)]) > 0 for m in ("A", "B"))
        wins.append([c, int((a & b).sum()), int((a & ~b).sum()), int((~a & b).sum()), int((~a & ~b).sum())])
    wins.append(["**Pooled**", *map(int, np.sum([w[1:] for w in wins], axis=0))])
    why = seed_check(M)
    whys = [[c, *why[c], sum(why[c])] for c in cols]
    whys.append(["**Pooled**", *map(int, np.sum([w[1:] for w in whys], axis=0))])
    ab = [[c, *[total(held(m, c))[k] for m in ("A_before", "A") for k in ("tp", "false", "f1")]] for c in cols]
    ab.append(["**Pooled**", *[total(held(m))[k] for m in ("A_before", "A") for k in ("tp", "false", "f1")]])
    g = {m: [x["pooled_f1"] for x in M[m]["grid"]] for m in order}
    fmt = lambda q: ", ".join(f"{k} {v:g}" for k, v in q.items())
    V = {"fa": f("A", "held_out"), "fb": f("B", "held_out"), "fbefore": f("A_before", "held_out"),
         "ia": f("A", "best_plots"), "ib": f("B", "best_plots"), "na": M["A"]["settings"], "nb": M["B"]["settings"],
         "ra": M["A"]["held_out_f1_best_rule"], "rb": M["B"]["held_out_f1_best_rule"],
         "lowa": min(g["A"]), "highb": max(g["B"]), "n": len(H), "cut": sum(I[n]["cut_trees"] for n in names),
         "small_n": int((H < 20).sum()), "small_a": int(hit["A"][H < 20].sum()), "small_b": int(hit["B"][H < 20].sum()),
         "same": sum(M["A"]["fold_params"][n] == M["A"]["chosen"] for n in names),
         "tu_in": total([M["A"]["chosen_plots"]["TUWIEN__train"]])["f1"], "tu_out": total(held("A", "TUWIEN"))["f1"],
         "rm_in": total([M["B"]["chosen_plots"]["RMIT__train"]])["f1"], "rm_out": total(held("B", "RMIT"))["f1"],
         "rb_trees": total(held("B", "RMIT"))["true"], "few": FEW, "nbefore": M["A_before"]["settings"],
         "set_a": fmt(M["A"]["chosen"]), "set_b": fmt(M["B"]["chosen"])}
    T = {"headline": table(["method", "**held-out F1**", "precision", "recall", "IoU of matched trees", "settings tried",
                            "best in-sample F1 (too optimistic)"],
                           [[LABEL[m], f"**{f(m, 'held_out'):.3f}**", *[total(held(m))[k] for k in
                             ("precision", "recall", "matched_iou")], M[m]["settings"], f(m, "best_plots")] for m in order]),
         "table_a": scores("A"), "table_b": scores("B"),
         "height": table(["tree height", "true trees", "found by A", "found by B"], height),
         "wins": table(["collection", "both find it", "only A", "only B", "neither"], wins),
         "why": table(["collection", "no seed: trunk joined to a neighbour", "no seed: trunk hardly scanned",
                       "has a seed, but the crown is wrong", "missed by A"], whys),
         "ab": table(["collection", "before: found", "false", "F1", "after: found", "false", "F1"], ab)}
    text = (Path(__file__).parent / "tree_segmentation_template.md").read_text()
    (RESULTS_DIR / "tree_segmentation.md").write_text(text.format(**T, **V))


if __name__ == "__main__":
    main()
