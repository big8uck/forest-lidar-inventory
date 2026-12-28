"""Step 2f: fill src/segmentation_template.md with the saved results. Writes results/segmentation.md.

Usage: .venv/bin/python src/report_segmentation.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from pointio import RESULTS_DIR
from rfcommon import COLS, MERGED, UNMERGED, metrics, miou
from train_rf import GRID, GROUPS, RUNS, SMOOTH_RADII


def table(head: list[str], rows: list[list]) -> str:
    f = lambda v: "–" if isinstance(v, float) and np.isnan(v) else f"{v:.3f}" if isinstance(v, float) else str(v)
    lines = [head, ["---"] + ["---:"] * (len(head) - 1), *[[f(v) for v in r] for r in rows]]
    return "\n".join("| " + " | ".join(r) + " |" for r in lines)


def iou_table(run: dict, names: list[str]) -> str:
    cms = {c: np.array(run["cm"][c]) for c in COLS}
    row = lambda n, cm: [n, *map(float, metrics(cm, names).IoU), miou(cm)]
    rows = [row(c, cms[c]) for c in COLS]
    mean = np.nanmean(np.array([r[1:] for r in rows], float), axis=0)
    rows += [["**Pooled**", *row("", sum(cms.values()))[1:]], ["Mean of collections", *map(float, mean)]]
    return table(["collection", *names, "mIoU"], rows)


def main() -> None:
    R = json.loads(RUNS.read_text())
    D = json.loads((RESULTS_DIR / "rf_diagnosis.json").read_text())
    S = json.loads((RESULTS_DIR / "split.json").read_text())["collections"]
    P = pd.read_csv(RESULTS_DIR / "preprocess.csv")
    sel = R["selected"]
    final = R[f"smooth_{sel['radius']:.2f}"]
    pooled = lambda r: sum(np.array(c) for c in r["cm"].values())
    iou = lambda r: list(map(float, metrics(pooled(r), MERGED).IoU))
    cm, m = pooled(final), metrics(pooled(final), MERGED)
    high = np.array(D["cm"]["all"][-1])
    V = dict(zip(("ground", "stem", "live", "woody"), m.IoU))
    V |= {"miou": miou(cm), "abl": final["miou"] - R["no_intensity_smooth"]["miou"], "radius": sel["radius"],
          "nibio_share": 100 * np.sum(final["cm"]["NIBIO"]) / cm.sum(),
          "stem_r": m.recall["Stem"], "stem_p": m.precision["Stem"],
          "woody_r": m.recall["Woody branches"], "woody_p": m.precision["Woody branches"],
          "fs_live": 100 * cm[2, 1] / cm[:, 1].sum(), "fs_high": 100 * high[2, 1] / cm[2, 1],
          "fw_live": 100 * cm[2, 3] / cm[:, 3].sum(),
          "sw": 100 * cm[1, 3] / cm[1].sum(), "ws": 100 * cm[3, 1] / cm[3].sum(),
          "miou5": R["unmerged_smooth"]["miou"], "miou6": R["unmerged_smooth"]["miou"] * 5 / 6,
          "imp_base": R["importance"]["base"]}
    how = {"NIBIO": "plots 16 and 21 (one touching group)", "CULS": "plot 1", "SCION": "plot 39",
           "TUWIEN": f"block x < {S['TUWIEN']['files']['TUWIEN/train.las']['cut']:.0f} m",
           "RMIT": f"block y ≥ {S['RMIT']['files']['RMIT/train.las']['cut']:.0f} m"}
    split = []
    for c in COLS:
        q = P[P.file.str.startswith(c)]
        n = [int(q[[f"{s}_{k}" for k in ("ground", "stem", "live", "woody")]].to_numpy().sum()) for s in ("train", "val")]
        split.append([c, how[c], f"{100 * S[c]['val_fraction']:.0f} %", *[f"{x:,}" for x in n]])
    pct = 100 * cm / cm.sum(axis=1, keepdims=True)
    drop = R["importance"]["drop"]
    by = lambda keys: sorted(keys, key=lambda k: -drop[k][0])
    bins = [("below 2" if a < 0 else f"{a}–{b}" if b < 50 else f"above {a}") + " m" for a, b in D["bins"]]
    heights = []
    for name, c in zip(bins, map(np.array, D["cm"]["all"])):
        t = c[1].sum()
        heights.append([name, f"{t:,}", *[f"{100 * c[1, j] / t:.0f} %" for j in (1, 0, 2, 3)]])
    breast = []
    for c in COLS:
        b = np.array(D["breast"][c])
        k = metrics(b, MERGED).loc["Stem"]
        breast.append([c, f"{b[1].sum():,}", float(k.precision), float(k.recall)])
    grid = [[f"sampling: {'random over all collections' if s == 'natural' else 'equal per collection'}",
             R[f"sampling_{s}"]["miou"]] for s in ("natural", "by_collection")]
    grid += [[f"max_features {g['max_features']}, min_samples_leaf {g['min_samples_leaf']}"
              + (" (selected)" if i == sel["grid"] else ""), R[f"grid_{i}"]["miou"]] for i, g in enumerate(GRID)]
    T = {"split": table(["collection", "validation part", "share of area", "train voxels", "validation voxels"], split),
         "merged": iou_table(final, MERGED), "unmerged": iou_table(R["unmerged_smooth"], UNMERGED),
         "pr": table(["class", "IoU", "precision", "recall"], [[n, *map(float, m.loc[n])] for n in MERGED]),
         "cm": table(["truth ↓ / prediction →", *MERGED, "voxels"],
                     [[n, *[f"{x:.1f}" for x in pct[i]], f"{cm[i].sum():,}"] for i, n in enumerate(MERGED)]),
         "breast": table(["collection", "true stem voxels", "precision", "recall"], breast),
         "height": table(["height", "true stem voxels", "called stem", "ground", "live", "woody"], heights),
         "imp": table(["feature group", "drop in mIoU"], [[g, drop[f"group: {g}"][0]] for g in
                                                          sorted(GROUPS, key=lambda g: -drop[f"group: {g}"][0])]),
         "imp1": table(["feature", "drop in mIoU"],
                       [[f"`{k}`", drop[k][0]] for k in by(k for k in drop if not k.startswith("group"))[:5]]),
         "ablation": table(["model", *MERGED, "mIoU"], [[n, *iou(R[r]), R[r]["miou"]] for n, r in (
             ("with intensity", sel["tag"]), ("without intensity", "no_intensity"),
             ("with intensity, smoothed", f"smooth_{sel['radius']:.2f}"),
             ("without intensity, smoothed", "no_intensity_smooth"))]),
         "tuning": table(["setting (before smoothing)", "mIoU"], grid),
         "smooth": table(["radius", *MERGED, "mIoU"], [["none", *iou(R[sel["tag"]]), R[sel["tag"]]["miou"]]] +
                         [[f"{r:.2f} m", *iou(R[f"smooth_{r:.2f}"]), R[f"smooth_{r:.2f}"]["miou"]] for r in SMOOTH_RADII])}
    text = (Path(__file__).parent / "segmentation_template.md").read_text()
    (RESULTS_DIR / "segmentation.md").write_text(text.format(**T, **V))


if __name__ == "__main__":
    main()
