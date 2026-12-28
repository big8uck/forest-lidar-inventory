"""Step 2a: choose the validation part of dev (about 20 % of the area per collection).

Rules (seed 42; the test split is never opened, only its file headers):
- NIBIO, CULS, SCION: whole plots. Plots whose circles touch share identical points,
  so touching plots form one group and a group is never cut. Of all sets of groups,
  take the one closest to 20 % of the labelled area (seed breaks ties).
- RMIT, TUWIEN: one continuous area per file, so cut one end off along the long axis
  (seed picks the end). Train voxels within BUFFER_M of the cut are not trained on,
  because their neighbourhoods reach into the validation block.
- NIBIO dev points inside a test circle are removed first, from training and validation.

Output: results/split.json. Usage: .venv/bin/python src/split.py
"""

from __future__ import annotations

import itertools
import json

import numpy as np

from inspect_data import disc, occupied_area
from pointio import COLLECTIONS, RESULTS_DIR, find_data_dir, load_points, read_header, read_split

SEED = 42
TARGET = 0.20
TIE = 0.01
BUFFER_M = 1.0           # = largest feature radius
CIRCLE_MARGIN_M = 0.10   # header boxes are rounded and circles are not perfect
SPLIT_PATH = RESULTS_DIR / "split.json"


def outside_circles(x: np.ndarray, y: np.ndarray, circles: list) -> np.ndarray:
    keep = np.ones(len(x), bool)
    for cx, cy, r in circles:
        keep &= np.hypot(x - cx, y - cy) > r + CIRCLE_MARGIN_M
    return keep


def groups_of(circles: dict[str, tuple]) -> list[list[str]]:
    """Connected components of touching circles."""
    left, out = sorted(circles), []
    while left:
        g, todo = [], [left.pop(0)]
        while todo:
            a = todo.pop()
            g.append(a)
            near = [b for b in left if np.hypot(circles[a][0] - circles[b][0], circles[a][1] - circles[b][1])
                    < circles[a][2] + circles[b][2] + 2 * CIRCLE_MARGIN_M]
            todo += near
            left = [b for b in left if b not in near]
        out.append(sorted(g))
    return out


def main() -> None:
    root = find_data_dir()
    s = read_split(root)
    s = s[s.exists]
    rng = np.random.default_rng(SEED)
    res = {"seed": SEED, "buffer_m": BUFFER_M, "collections": {}}
    for col in COLLECTIONS:
        dev = s[(s.folder == col) & (s.split == "dev")].path.tolist()
        test = s[(s.folder == col) & (s.split == "test")].path.tolist()
        circles = [disc(read_header(root / p)) for p in test] if col == "NIBIO" else []
        # One offset per collection; test headers included so test fits the same frame later.
        off = np.floor(np.min([read_header(root / p).mins for p in dev + test], axis=0))
        area, info = {}, {"offset": off.tolist(), "test_circles": circles, "files": {}}
        for p in dev:
            las = load_points(root, p)
            x, y = np.asarray(las.x), np.asarray(las.y)
            keep = outside_circles(x, y, circles) & (np.asarray(las.classification) != 3)
            x, y = x[keep] - off[0], y[keep] - off[1]
            area[p] = occupied_area(x, y)
        total = sum(area.values())
        if col in ("RMIT", "TUWIEN"):
            (p,) = dev
            axis = int(np.ptp(y) > np.ptp(x))
            t, u = (y, x) if axis else (x, y)
            high = bool(rng.integers(2))
            cuts = np.arange(np.ceil(t.min()), t.max(), 0.5)
            frac = [occupied_area(t[m], u[m]) / total for c in cuts for m in [(t >= c) if high else (t < c)]]
            i = int(np.argmin(np.abs(np.array(frac) - TARGET)))
            info["files"][p] = {"role": "block", "axis": "xy"[axis], "cut": float(cuts[i]),
                                "val_side": "high" if high else "low"}
            info["val_fraction"] = frac[i]
            info["groups"] = None
        else:
            gs = groups_of({p: disc(read_header(root / p)) for p in dev})
            sets = [c for n in range(1, len(gs)) for c in itertools.combinations(range(len(gs)), n)]
            fr = np.array([sum(area[p] for g in c for p in gs[g]) / total for c in sets])
            d = np.abs(fr - TARGET)
            pick = sets[rng.choice(np.flatnonzero(d <= d.min() + TIE))]
            val = {p for g in pick for p in gs[g]}
            for p in dev:
                info["files"][p] = {"role": "val" if p in val else "train"}
            info["val_fraction"] = sum(area[p] for p in val) / total
            info["groups"] = gs
        for p in dev:
            info["files"][p]["labelled_area_m2"] = area[p]
        res["collections"][col] = info
        print(col, f"{100 * info['val_fraction']:.1f} %", info["groups"],
              {p: f for p, f in info["files"].items() if f["role"] != "train"})
    SPLIT_PATH.write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
