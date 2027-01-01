"""Synthetic change, step 1: edit the RAW points of visit 2 and run the whole frozen pipeline on each edited scan.

The two visits are the NIBIO flights of revisit.py (same day, nothing changed in between). Visit 1 stays as it is ("before").
Visit 2 gets ONE known change per run ("after"). Rules and alarm limits: results/change_rules.md (committed before the runs).

Variants
  v1, v2             the two visits without any change
  death<p>_<g>       p = 5, 10, 20 % of the hand-labelled trees removed completely; g = 0-4, five groups without shared trees
  scorch<p>_<g>      p = 30, 60, 90 % of the live-branch points removed at random from one third of the trees; g = 0-2
  burnt_<g>          low vegetation more than 0.3 m above the ground removed in 20 % of the 2 m squares; g = 0-2
  growth<c>_<g>      trunk points scaled outwards, so that the DBH grows by c = 1, 2, 5, 10 cm, in one third of the trees; g = 0-2
The labels are used only to make the change and to know the truth. The pipeline never sees them.

Output: data/change/<variant>.json   (and a few point files for the figures and for the bushes)
Usage: .venv/bin/python src/change.py base     (v1 and v2 only)
       .venv/bin/python src/change.py all      (all variants; continues after an interruption)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

BASE = ["v1", "v2"]
DEATH, SCORCH, GROWTH = (5, 10, 20), (30, 60, 90), (1, 2, 5, 10)
EDITS = ([f"death{p}_{g}" for p in DEATH for g in range(5)] + [f"scorch{p}_{g}" for p in SCORCH for g in range(3)]
         + [f"burnt_{g}" for g in range(3)] + [f"growth{c}_{g}" for c in GROWTH for g in range(3)])
ONE = len(sys.argv) > 2 and sys.argv[1] == "one"
if ONE:   # one variant, started by main()
    os.environ["FOREST_PROCESSED"] = f"change/{sys.argv[2]}"   # before the other modules are imported

import numpy as np

import preprocess as pre
import raw_points
from ground import height_above_ground
from pointio import PROCESSED_DIR, PROJECT_ROOT
from split import SPLIT_PATH

BREAK_S = 129_000.0   # the same break between the flights as in revisit.py
FOLDER = PROJECT_ROOT / "data" / "change"
BUSH_M, SQUARE_M = 0.3, 2.0
MIN_LIVE = 2000       # a tree needs this many live-branch points in visit 2 to be "scorched"
VIEW = {"v1", "v2", "death20_0", "scorch90_0"}   # kept for the figures, plot 16 only
TRUTH = {}
read_all = pre.read_clean


def third(ids, rng, g: int, size: int | None = None):
    """Group g of the shuffled trees: one third, or `size` trees."""
    p = rng.permutation(ids)
    return np.sort(np.array_split(p, 3)[g] if size is None else p[g * size:(g + 1) * size])


def edit(variant: str, name: str, xyz, cls, tree):
    """(rows to keep, new xyz, truth). Every random choice depends only on the plot and the kind of change."""
    kind, g = variant.rstrip("0123456789").rstrip("_"), int(variant.split("_")[1])
    size = int("".join(c for c in kind if c.isdigit()) or 0)
    kind = kind.rstrip("0123456789")
    plot = int(name.split("_")[-1])
    rng = np.random.default_rng([plot, {"death": 1, "scorch": 2, "burnt": 3, "growth": 4}[kind]])   # the same groups for each size
    keep = np.ones(len(xyz), bool)
    ids = np.unique(tree[(tree > 0) & np.isin(cls, (4, 5, 6))])
    if kind == "death":
        chosen = third(ids, rng, g, max(1, round(len(ids) * size / 100)))
        keep = ~np.isin(tree, chosen)
        return keep, xyz, {"trees": chosen.tolist(), "labelled": len(ids)}
    if kind == "scorch":
        live = cls == 5
        n = np.bincount(tree[live], minlength=ids.max() + 1)[ids]
        chosen = third(ids[n >= MIN_LIVE], rng, g)
        m = live & np.isin(tree, chosen)
        keep[m] = np.random.default_rng([plot, 5, size, g]).random(m.sum()) >= size / 100
        return keep, xyz, {"trees": chosen.tolist()}
    if kind == "burnt":
        sq = np.floor(xyz[:, :2] / SQUARE_M).astype(int)
        u, inv = np.unique(sq, axis=0, return_inverse=True)
        inv = inv.ravel()
        h = height_above_ground(xyz)
        u_ok = np.flatnonzero(np.bincount(inv[h < 2.0], minlength=len(u)) >= 500)
        chosen = rng.permutation(u_ok)[g * round(len(u_ok) / 5):(g + 1) * round(len(u_ok) / 5)]
        gone = (cls == 1) & (h > BUSH_M) & np.isin(inv, chosen)
        return ~gone, xyz, {"squares": u[chosen].tolist(), "removed": np.bincount(inv[gone], minlength=len(u))[chosen].tolist(), "low": np.bincount(inv[h < 2.0], minlength=len(u))[chosen].tolist()}
    from tune_circles import field
    f = {k: v for k, v in field(name).items() if np.isfinite(v) and v > 0}
    chosen, new = third(np.array([i for i in ids if i in f]), rng, g), xyz.copy()
    for i in chosen:   # scaling about the middle of the trunk, metre by metre: every circle grows by the same factor
        m = np.flatnonzero((tree == i) & (cls == 4))
        if not len(m):
            continue
        b = np.floor(xyz[m, 2]).astype(int)
        z = np.unique(b)
        mid = np.array([np.median(xyz[m[b == k], :2], axis=0) for k in z])
        c = np.column_stack([np.interp(xyz[m, 2], z + 0.5, mid[:, a]) for a in (0, 1)])
        new[m, :2] = c + (xyz[m, :2] - c) * (1 + size / 100 / f[i])
    return keep, new, {"trees": chosen.tolist()}


def read_part(rel, col, allow_test=False):
    """The same reader as in Step 2, but it keeps one visit and makes the change."""
    assert not allow_test
    v = sys.argv[2]
    las, idx, xyz, info = read_all(rel, col)
    t = np.asarray(las["gps_time"])[idx]
    m = t < BREAK_S if v == "v1" else t >= BREAK_S
    idx, xyz = idx[m], xyz[m]
    if v not in BASE:
        name = pre.out_path(rel).stem
        keep, xyz, TRUTH[name] = edit(v, name, xyz, np.asarray(las.classification)[idx], np.asarray(las["treeID"]).astype(np.int64)[idx])
        idx, xyz = idx[keep], xyz[keep]
    return las, idx, xyz, info


def run_variant(variant: str) -> None:
    from split_trunks import load_raw
    from run_trees import load
    from treemap import build
    from cross_region import DIR
    from tree_input import TREE_DIR
    from trees import STEM
    pre.read_clean = raw_points.read_clean = read_part
    cdf, names = json.loads(pre.CDF_PATH.read_text()), []
    for d in (PROCESSED_DIR, TREE_DIR):
        d.mkdir(parents=True, exist_ok=True)
    col = json.loads(SPLIT_PATH.read_text())["collections"]["NIBIO"]
    for rel, f in col["files"].items():
        if f["role"] == "train":
            continue
        pre.preprocess(rel, col, cdf["NIBIO"])
        raw_points.extract(rel, col)
        p = pre.out_path(rel)
        names.append(p.stem)
        with np.load(p) as d:
            xyz, label, tree, val = (d[k] for k in ("xyz", "label", "tree", "val"))
        np.savez(TREE_DIR / f"{p.stem}.npz", xyz=xyz[val], h=height_above_ground(xyz.astype(np.float64))[val].astype(np.float32), label=label[val], tree=tree[val])
    subprocess.run([PROJECT_ROOT / ".venv-dl/bin/python", PROJECT_ROOT / "src/predict_dl.py", "dir", str(PROCESSED_DIR)], check=True, stderr=subprocess.DEVNULL)
    res = {}
    for n in names:
        b, raw = build(n, "ptv3"), load_raw(n)
        pred = np.load(DIR / "ptv3" / f"{n}.pred.npy")
        live = np.bincount(b["seg"][raw["row"]][pred[raw["row"]] == 2], minlength=b["seg"].max() + 1)   # 2 = live branches
        res[n] = {"truth": TRUTH.get(n), "trees": [{**t, "live": int(live[t["k"]])} for t in b["trees"]]}
        if variant in BASE or variant.startswith("burnt"):
            m = raw["h"] < 2.0
            np.savez(FOLDER / f"{variant}.{n}.low.npz", xy=raw["xyz"][m, :2], bush=(raw["h"][m] > BUSH_M) & (pred[raw["row"][m]] != STEM))
        if variant in VIEW and n.endswith("16"):
            d = load(n)
            np.savez_compressed(FOLDER / f"{variant}.view.npz", xyz=d["xyz"], h=d["h"], pred=pred)
    (FOLDER / f"{variant}.json").write_text(json.dumps(res, default=lambda v: v.item()))


def main() -> None:
    FOLDER.mkdir(exist_ok=True)
    for v in BASE + (EDITS if sys.argv[1] == "all" else []):
        if not (FOLDER / f"{v}.json").exists():
            subprocess.run([sys.executable, __file__, "one", v], check=True)
        shutil.rmtree(FOLDER / v, ignore_errors=True)   # large intermediate files of this script only
        r = json.loads((FOLDER / f"{v}.json").read_text())
        print(v, {n: len(x["trees"]) for n, x in r.items()}, flush=True)
    print("CHANGE_OK")


if __name__ == "__main__":
    run_variant(sys.argv[2]) if ONE else main()
