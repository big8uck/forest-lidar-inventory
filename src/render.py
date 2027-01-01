"""Side view of one validation plot: truth, prediction, errors (raster idea adapted from an earlier point-cloud pipeline).

Usage: .venv/bin/python src/render.py [--plot NIBIO__plot_16] [--slab 3]
"""

from __future__ import annotations

import argparse
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.patches import Patch

from pointio import PROCESSED_DIR, RESULTS_DIR
from rfcommon import IGNORE, MERGED, PRED_DIR, rows_of
from train_rf import RUNS

INK, INK2 = "#191919", "#666666"
COLOURS = dict(zip(MERGED, ["#9c9c9c", "#257de0", "#00b894", "#f47230"]))   # ground = neutral context
RIGHT, WRONG = "#dcdcdc", "#ec4647"
PX = 0.05


def final_prediction(p) -> np.ndarray:
    s = json.loads(RUNS.read_text())["selected"]
    if s["radius"]:
        return np.load(PRED_DIR / f"{s['tag']}_smooth" / f"{p.stem}_{s['radius']:.2f}.npy")
    return np.load(PRED_DIR / s["tag"] / f"{p.stem}.npy")


def raster(a, b, depth, rgb):
    """One pixel per 5 cm; the voxel nearest to the viewer wins."""
    i, j = (np.floor((v - v.min()) / PX).astype(int) for v in (a, b))
    img = np.ones((j.max() + 1, i.max() + 1, 3))
    o = np.argsort(-depth)
    img[j[o], i[o]] = rgb[o]
    return img, (0, np.ptp(a), 0, np.ptp(b))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plot", default="NIBIO__plot_16")
    ap.add_argument("--slab", type=float, default=3.0, help="slab thickness in m")
    a = ap.parse_args()
    p = PROCESSED_DIR / f"{a.plot}.npz"
    r = rows_of(p)
    v = np.flatnonzero(r["val"])
    xyz, y, pred = r["xyz"][v].astype(float), r["y4"][v], final_prediction(p)
    mid = (xyz[:, 1].min() + xyz[:, 1].max()) / 2
    m = (np.abs(xyz[:, 1] - mid) <= a.slab / 2) & (y != IGNORE)
    x, d, z, y, pred = xyz[m, 0], xyz[m, 1], xyz[m, 2], y[m], pred[m]
    pal = np.array([to_rgb(COLOURS[n]) for n in MERGED])
    ok = pred == y
    panels = [("Truth (labels)", pal[y]), ("Prediction", pal[pred]),
              (f"Errors ({100 * np.mean(~ok):.0f} % of the voxels shown)",
               np.where(ok[:, None], to_rgb(RIGHT), to_rgb(WRONG)))]
    h = 13.5 / 3 * np.ptp(z) / np.ptp(x)
    fig, ax = plt.subplots(1, 3, figsize=(14, h + 1.7), sharey=True)
    for k, (t, rgb) in enumerate(panels):
        depth = d if k < 2 else np.where(ok, d + 100, d)   # errors are drawn in front
        img, ext = raster(x, z, depth, rgb)
        ax[k].imshow(img, origin="lower", extent=ext, interpolation="nearest", aspect="equal")
        ax[k].set_title(t, loc="left", fontsize=11, color=INK)
        ax[k].set_xlabel("distance (m)", color=INK2)
        ax[k].tick_params(colors=INK2, length=0)
        for s in ax[k].spines.values():
            s.set_visible(False)
    ax[0].set_ylabel("height (m)", color=INK2)
    col, plot = a.plot.split("__")
    fig.suptitle(f"Side view of validation plot {col} {plot}: a {a.slab:.0f} m thick slice", x=0.05, y=0.985, ha="left",
                 fontsize=13, color=INK)
    fig.legend(handles=[Patch(color=COLOURS[n], label=n) for n in MERGED] +
               [Patch(color=RIGHT, label="Correct"), Patch(color=WRONG, label="Wrong")],
               ncol=6, frameon=False, loc="lower left", bbox_to_anchor=(0.04, 0.0), labelcolor=INK)
    fig.tight_layout(rect=(0, 0.05, 1, 0.97))
    out = RESULTS_DIR / "figures"
    out.mkdir(exist_ok=True)
    fig.savefig(out / f"side_view_{a.plot}.png", dpi=130)


if __name__ == "__main__":
    main()
