"""Step 5: facts per collection that can explain a drop. Validation parts, dev files only.

Density = raw points (without out-points) per m2 of labelled ground area (0.5 m cells). Trunk points = true stem points
per scored tree at 1.0-1.6 m. Labels are used for the description only.
Output: results/collection_facts.json     Usage: .venv/bin/python src/collection_facts.py
"""

from __future__ import annotations

import json

import numpy as np

from circles import SLAB
from pointio import RESULTS_DIR
from rfcommon import COLS
from run_trees import load, plots
from split_trunks import load_raw
from tree_eval import truth

OUT = RESULTS_DIR / "collection_facts.json"


def main() -> None:
    res = {}
    for c in COLS:
        n = area = stem = 0
        trunk, height, share = [], [], np.zeros(4)
        for name in (p for p in plots() if p.startswith(c)):
            d, raw = load(name), load_raw(name)
            _, ids, h, _ = truth(name, d["label"], d["tree"], d["h"])
            m = raw["cls"] != 3
            n += int(m.sum())
            area += 0.25 * len(np.unique(np.floor(raw["xyz"][m, :2] / 0.5).astype(int), axis=0))
            low = (raw["cls"] == 4) & (raw["h"] >= SLAB[0]) & (raw["h"] <= SLAB[1])
            trunk += [int((low & (raw["tree"] == i)).sum()) for i in ids]
            height += h.tolist()
            share += np.bincount(d["label"][d["label"] < 4], minlength=4)
        res[c] = {"area_m2": area, "density": n / area, "trees": len(trunk), "trees_per_ha": 1e4 * len(trunk) / area,
                  "trunk_points_median": float(np.median(trunk)), "trunk_points_50": float(np.mean(np.array(trunk) >= 50)),
                  "height_median": float(np.median(height)), "class_share": (share / share.sum()).round(4).tolist()}
        print(c, res[c], flush=True)
    OUT.write_text(json.dumps(res) + "\n")


if __name__ == "__main__":
    main()
