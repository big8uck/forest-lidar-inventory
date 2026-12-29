"""Step 4b: DBH, height and crown diameter of single trees (validation only).

Three sources for the same scored trees:
  predicted   predicted tree (trees/<file>.A2.npy) + predicted stem class; only trees matched at IoU >= 0.5
  true_tree   true tree + predicted stem class (shows the effect of the class errors alone)
  labelled    true tree + true stem class = best case: only the measurement itself can go wrong
Height = 99.9th percentile of the height of the raw points above the ground model.
Crown diameter = circle with the area of the convex hull, seen from above; second version = mean of the two main extents.

Output: results/measurements.json     Usage: .venv/bin/python src/measure.py
"""

from __future__ import annotations

import json

import numpy as np
from scipy.spatial import ConvexHull

from circles import SLAB, dbh
from pointio import RESULTS_DIR
from run_trees import load, plots
from split_trunks import load_raw
from tree_eval import score, truth
from tree_input import TREE_DIR
from trees import STEM
from tune_circles import field

OUT = RESULTS_DIR / "measurements.json"
TOP = 99.9


def shape(xyz, h) -> dict:
    if len(h) < 10:
        return {"height": np.nan, "top": np.nan, "crown": np.nan, "crown_extent": np.nan}
    p = xyz[:, :2].astype(float)
    p -= p.mean(axis=0)
    e = p @ np.linalg.svd(p[:: max(1, len(p) // 20000)], full_matrices=False)[2].T
    return {"height": float(np.percentile(h, TOP)), "top": float(h.max()), "crown": float(2 * np.sqrt(ConvexHull(p).volume / np.pi)),
            "crown_extent": float(np.ptp(e, axis=0).mean())}   # in 2-D, "volume" is the area


def groups(key, n) -> list[np.ndarray]:
    """Rows per tree number 1..n."""
    o = np.argsort(key, kind="stable")
    c = np.searchsorted(key[o], np.arange(1, n + 2))
    return [o[c[i]:c[i + 1]] for i in range(n)]


def measure(name: str, d: dict | None = None, seg: np.ndarray | None = None) -> list[dict]:
    """d and seg: other predicted classes and trees than the saved ones (Step 5)."""
    d, raw = d or load(name), load_raw(name)
    t, ids, _, _ = truth(name, d["label"], d["tree"], d["h"])
    seg = np.load(TREE_DIR / f"{name}.A2.npy") if seg is None else seg
    s = score(t, seg)
    f = field(name)
    xyz, h = raw["xyz"], raw["h"]
    stem_p, stem_t = d["pred"][raw["row"]] == STEM, raw["cls"] == 4
    is_tree = np.isin(raw["cls"], (4, 5, 6))
    pos = np.searchsorted(ids, raw["tree"]).clip(0, len(ids) - 1)
    true = groups(np.where(is_tree & (ids[pos] == raw["tree"]), pos + 1, 0), len(ids))
    pred = groups(seg[raw["row"]], seg.max())
    low = (h >= SLAB[0]) & (h <= SLAB[1])
    rng = lambda i: np.random.default_rng(int(i))
    trunk = lambda r, stem, i: (lambda k: dbh(xyz[k, :2], h[k], rng(i)))(r[low[r] & stem[r]])
    out = []
    for i, (tid, m) in enumerate(zip(ids, s["match"])):
        a = true[i]
        rec = {"plot": name, "id": int(tid), "field": f.get(int(tid), np.nan), "iou": float(s["iou"][i]),
               "labelled": {**trunk(a, stem_t, tid), **shape(xyz[a], h[a])}, "true_tree": trunk(a, stem_p, tid), "predicted": None}
        if m:
            b = pred[m - 1]
            rec["predicted"] = {**trunk(b, stem_p, tid), **shape(xyz[b], h[b])}
        out.append(rec)
    return out


def main() -> None:
    R = []
    for name in plots():
        r = measure(name)
        R += r
        print(name, len(r), "trees,", sum(x["predicted"] is not None and np.isfinite(x["predicted"]["dbh"]) for x in r), "with a predicted DBH", flush=True)
    OUT.write_text(json.dumps(R, default=lambda v: v.item()) + "\n")
    print("MEASURE_OK")


if __name__ == "__main__":
    main()
