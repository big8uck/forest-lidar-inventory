"""Step 9a: the tree map. One record per PREDICTED tree: where it stands, how big it is, and how sure we are.

Nothing is trained or tuned. Classes: the frozen PTv3 (src/predict_dl.py). Trees: Method A with the final setting and the
trunk split. DBH, height and crown: the same functions as in Step 4. Only train/validation files.

Columns of results/tree_map.csv
  tree_id              plot + number, for example NIBIO__plot_16-007. It stays with the tree: a later visit is matched to it
  x, y                 trunk centre at 1.3 m height, metres, in the map system of the collection (epsg; empty = local system)
  position_from        circle = centre of the fitted trunk circle; trunk points = median of the trunk points (less exact)
  height_m, dbh_cm, crown_m
  trunk_points         laser points on the trunk between 1.0 and 1.6 m
  circle_arc_deg       how much of the way round the trunk the laser saw (360 = all sides)
  circle_slices        in how many of the 5 thin slices a good circle was found
  dbh_spread_cm        largest minus smallest slice diameter
  near_edge            trunk less than 1 m from the edge of the scan: the tree may be cut off
  quality              good: at least 50 trunk points, 3 slices, and a spread of at most 20 % of the DBH
                       weak: a DBH exists, but one of these conditions fails.   none: no DBH
The limits for "quality" were written down before any repeat-visit result was seen. 50 points: see results/measurements.md.

Usage: .venv/bin/python src/treemap.py
"""

from __future__ import annotations

import csv
import json

import numpy as np
from scipy.spatial import ConvexHull

from circles import SLAB, dbh
from cross_region import DIR
from measure import groups, shape
from pointio import RESULTS_DIR
from run_trees import PATH, RUNS, SEED, load, plots
from runinfo import run_isolated
from split import SPLIT_PATH
from split_trunks import load_raw, split_seeds
from tree_eval import score, truth
from trees import SEED_H, STEM, Graph, seeds

EPSG = {"NIBIO": 25832, "CULS": 25833, "SCION": 2193}   # not stated for RMIT and TUWIEN
OUT, EVAL = RESULTS_DIR / "tree_map.csv", RESULTS_DIR / "tree_map_eval.json"
EDGE_M = 1.0


def find_trees(d: dict, raw: dict) -> np.ndarray:
    """Frozen Step 3 and 4a: tree number per voxel (same calls as cross_region.evaluate with the final setting)."""
    q = json.loads(RUNS.read_text())["methods"]["A"]["chosen"]
    rows, ids = seeds(d["xyz"], d["h"], d["pred"], *(q[c] for c in SEED))
    if len(ids):
        rows, ids, _ = split_seeds(d["xyz"], rows, ids, raw, d["pred"])
    return Graph(d["xyz"], d["pred"]).paths(rows, ids, *(q[c] for c in PATH))


def quality(r: dict) -> str:
    if r["dbh"] is None:
        return "none"
    return "good" if r["n"] >= 50 and r["slices"] >= 3 and r["spread"] <= 0.2 * r["dbh"] else "weak"


def records(d: dict, raw: dict, seg: np.ndarray) -> list[dict]:
    """One record per predicted tree, metres. label_tree = the labelled tree of most of its trunk points (only for checks)."""
    xyz, h = raw["xyz"], raw["h"]
    stem = d["pred"][raw["row"]] == STEM
    low, wide = (h >= SLAB[0]) & (h <= SLAB[1]), (h >= SEED_H[0]) & (h <= SEED_H[1])
    edge = ConvexHull(d["xyz"][:, :2].astype(float)).equations   # distance to the nearest side of the scan
    out = []
    for k, r in enumerate(groups(seg[raw["row"]], seg.max()), 1):
        if not len(r):
            continue
        t = r[low[r] & stem[r]]
        c, s = dbh(xyz[t, :2], h[t], np.random.default_rng(k)), shape(xyz[r], h[r])
        circle = np.isfinite(c["x"])
        if not circle:
            t = t if len(t) else r[wide[r] & stem[r]]
            if not len(t):
                continue
            c["x"], c["y"] = np.median(xyz[t, :2], axis=0)
        u, n = np.unique(np.where(raw["cls"][t] == 4, raw["tree"][t], 0), return_counts=True)   # 4 = labelled stem
        e = {"k": k, "x": float(c["x"]), "y": float(c["y"]), "position_from": "circle" if circle else "trunk points", "height": s["height"], "crown": s["crown"],
             "dbh": float(c["dbh"]) if np.isfinite(c["dbh"]) else None, "n": int(c["n"]), "arc": float(c.get("arc", 0)), "slices": int(c["slices"]),
             "spread": float(c.get("spread", 0)), "near_edge": bool(-(edge[:, :2] @ [c["x"], c["y"]] + edge[:, 2]).max() < EDGE_M), "label_tree": int(u[n.argmax()])}
        out.append({**e, "quality": quality(e)})
    return out


def build(name: str, folder: str) -> dict:
    d, raw = load(name), load_raw(name)
    d["pred"] = np.load(DIR / folder / f"{name}.pred.npy")
    seg = find_trees(d, raw)
    return {"trees": records(d, raw, seg), "seg": seg}


def one(name: str) -> dict:
    """A validation plot, with a check against the labels."""
    b = build(name, "ptv3_local")
    assert np.array_equal(b["seg"], np.load(DIR / "ptv3_local" / f"{name}.seg.npy")), "not the same trees as the frozen evaluation"
    d, raw, R = load(name), load_raw(name), b["trees"]
    t, ids, *_ = truth(name, d["label"], d["tree"], d["h"])
    s = score(t, b["seg"])
    of = {int(m): int(i) for i, m in zip(ids, s["match"]) if m}   # predicted number -> labelled tree
    low = (raw["h"] >= SLAB[0]) & (raw["h"] <= SLAB[1]) & (raw["cls"] == 4)
    for r in R:
        r["matched"], r["false"] = of.get(r["k"]), r["k"] in set(s["false"].tolist())
        if r["matched"] is not None and (low & (raw["tree"] == r["matched"])).sum() >= 10:
            m = low & (raw["tree"] == r["matched"])   # reference: circle on the LABELLED trunk points
            c = dbh(raw["xyz"][m, :2], raw["h"][m], np.random.default_rng(0))
            r["position_error"] = float(np.hypot(r["x"] - c["x"], r["y"] - c["y"])) if np.isfinite(c["x"]) else None
    return {"trees": R, "labelled": len(ids), "found": len(of), "false": len(s["false"])}


def main() -> None:
    C = json.loads(SPLIT_PATH.read_text())["collections"]
    res = {n: run_isolated(one, (n,)) for n in plots()}
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tree_id", "plot", "x", "y", "epsg", "position_from", "height_m", "dbh_cm", "crown_m", "trunk_points", "circle_arc_deg", "circle_slices", "dbh_spread_cm", "near_edge", "quality"])
        for n, v in res.items():
            c = n.split("__")[0]
            ox, oy, _ = C[c]["offset"]
            for r in v["trees"]:
                w.writerow([f"{n}-{r['k']:03d}", n, f"{r['x'] + ox:.2f}", f"{r['y'] + oy:.2f}", EPSG.get(c, ""), r["position_from"], f"{r['height']:.1f}", "" if r["dbh"] is None else f"{100 * r['dbh']:.1f}",
                            f"{r['crown']:.1f}", r["n"], f"{r['arc']:.0f}", r["slices"], f"{100 * r['spread']:.1f}", "yes" if r["near_edge"] else "no", r["quality"]])
    EVAL.write_text(json.dumps(res, default=lambda v: v.item()) + "\n")
    for n, v in res.items():
        q = [r["quality"] for r in v["trees"]]
        e = [r["position_error"] for r in v["trees"] if r.get("position_error") is not None]
        print(n, len(q), "trees in the map;", {k: q.count(k) for k in ("good", "weak", "none")}, f"found {v['found']} of {v['labelled']} labelled, {v['false']} false; position error median {100 * np.median(e):.1f} cm, max {100 * max(e):.0f} cm ({len(e)})")
    print("TREEMAP_OK")


if __name__ == "__main__":
    main()
