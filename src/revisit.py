"""Step 9b: make new "scans" of the validation plots and run the whole frozen pipeline on each of them, from the raw points.

Two visits (NIBIO plots 16 and 21 only). These plots were scanned in several flights within 4.5 hours. There is a break of about
40 minutes near the middle. Visit 1 = every laser pulse before the break, visit 2 = every pulse after it. So the two visits
share no laser point, and each has about half of the points. The rule uses only the time of the flights, and it was fixed
before any result was seen. The trees did not grow in between: every difference between the visits is a measurement error.

Sparser scans: a random 50, 25 or 10 % of the points.

Each scan gets its own voxels, ground model, classes (PTv3), trees and trunk circles. Nothing is shared except the frozen models.
Output: results/revisit_maps.json   {variant: {plot: {"points": n, "trees": [records of treemap.py]}}}
Usage: .venv/bin/python src/revisit.py      (about 22 min; continues after an interruption)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

VARIANTS = ["full_100", "v1_100", "v2_100", "full_50", "full_25", "full_10", "v2_50", "v2_25", "v2_10"]
if len(sys.argv) > 1:   # one variant, started by main()
    os.environ["FOREST_PROCESSED"] = f"revisit/{sys.argv[1]}"   # before the other modules are imported

import numpy as np

import preprocess as pre
import raw_points
from ground import height_above_ground
from pointio import PROCESSED_DIR, PROJECT_ROOT, RESULTS_DIR
from split import SPLIT_PATH

BREAK_S = 129_000.0   # gps_time (seconds of the week) inside the break between the flights
OUT = RESULTS_DIR / "revisit_maps.json"
COUNT = {}
read_all = pre.read_clean


def read_part(rel, col, allow_test=False):
    """The same reader as in Step 2, but it keeps only one visit and a random share of the points."""
    assert not allow_test
    base, pct = sys.argv[1].split("_")
    las, idx, xyz, info = read_all(rel, col)
    m = np.ones(len(idx), bool)
    if base != "full":
        t = np.asarray(las["gps_time"])[idx]
        m = t < BREAK_S if base == "v1" else t >= BREAK_S
    if pct != "100":
        m &= np.random.default_rng(42).random(len(m)) < int(pct) / 100
    COUNT[pre.out_path(rel).stem] = int(m.sum())
    return las, idx[m], xyz[m], info


def run_variant(variant: str) -> None:
    from treemap import build
    from tree_input import TREE_DIR
    pre.read_clean = raw_points.read_clean = read_part
    cdf = json.loads(pre.CDF_PATH.read_text())
    for d in (PROCESSED_DIR, TREE_DIR):
        d.mkdir(parents=True, exist_ok=True)
    for c, col in json.loads(SPLIT_PATH.read_text())["collections"].items():
        for rel, f in col["files"].items():
            if f["role"] == "train" or (c != "NIBIO" and not variant.startswith("full")):
                continue
            pre.preprocess(rel, col, cdf[c])
            raw_points.extract(rel, col)
            p = pre.out_path(rel)
            with np.load(p) as d:
                xyz, label, tree, val = (d[k] for k in ("xyz", "label", "tree", "val"))
            np.savez(TREE_DIR / f"{p.stem}.npz", xyz=xyz[val], h=height_above_ground(xyz.astype(np.float64))[val].astype(np.float32), label=label[val], tree=tree[val])
    subprocess.run([PROJECT_ROOT / ".venv-dl/bin/python", PROJECT_ROOT / "src/predict_dl.py", "dir", str(PROCESSED_DIR)], check=True, stderr=subprocess.DEVNULL)
    res = {n: {"points": k, "trees": build(n, "ptv3")["trees"]} for n, k in COUNT.items()}
    (PROJECT_ROOT / "data" / "revisit" / f"{variant}.json").write_text(json.dumps(res, default=lambda v: v.item()))


def main() -> None:
    folder = PROJECT_ROOT / "data" / "revisit"
    folder.mkdir(exist_ok=True)
    for v in VARIANTS:
        if not (folder / f"{v}.json").exists():
            subprocess.run([sys.executable, __file__, v], check=True)
        shutil.rmtree(folder / v, ignore_errors=True)   # large intermediate files of this script only
        r = json.loads((folder / f"{v}.json").read_text())
        print(v, {n: (x["points"], len(x["trees"])) for n, x in r.items()}, flush=True)
    res = {v: json.loads((folder / f"{v}.json").read_text()) for v in VARIANTS}
    M = json.loads((RESULTS_DIR / "tree_map_eval.json").read_text())   # all points: must be the tree map
    for n, x in res["full_100"].items():
        a, b = ([[t["k"], t["x"], t["y"], t["dbh"]] for t in y["trees"]] for y in (x, M[n]))
        assert a == b, n
    OUT.write_text(json.dumps(res) + "\n")
    print("REVISIT_OK")


if __name__ == "__main__":
    run_variant(sys.argv[1]) if len(sys.argv) > 1 else main()
