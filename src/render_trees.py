"""Step 3e: figures for the tree segmentation (validation plots only).

They show the HELD-OUT segmentation of each plot (see run_trees.py).

Usage: .venv/bin/python src/render_trees.py map  NIBIO__plot_16
       .venv/bin/python src/render_trees.py side SCION__plot_39 A 2,14,15,48     (true treeIDs, at most 4)
"""

from __future__ import annotations

import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator

from pointio import RESULTS_DIR
from run_trees import load
from tree_eval import score, truth
from tree_input import TREE_DIR

INK, INK2 = "#191919", "#666666"
GOOD, MISSED, FALSE, SKIP = "#b9cfe6", "#ec4647", "#f4a92f", "#ececec"
FOCUS = ["#257de0", "#f47230", "#00b894", "#8a4fd0"]
OTHER, GROUND = "#d4d4d4", "#eeeeee"
NAME = {"A": "Method A (trunk seeds)", "B": "Method B (height map)"}
FIG = RESULTS_DIR / "figures"
PX = 0.10


def data(plot: str, method: str):
    d = load(plot)
    t, ids, height, _ = truth(plot, d["label"], d["tree"], d["h"])
    seg = np.load(TREE_DIR / f"{plot}.{method}.npy")
    return d, t, ids, height, seg, score(t, seg)


def bare(ax, xl, yl):
    ax.set_xlabel(xl, color=INK2)
    ax.set_ylabel(yl, color=INK2)
    ax.tick_params(colors=INK2, length=0)
    for s in ax.spines.values():
        s.set_visible(False)


def trunk(xyz, h, m):
    """x,y of the lowest part of a tree."""
    i = np.flatnonzero(m)
    return np.median(xyz[i[h[i] <= max(np.percentile(h[i], 2), 3.0)], :2], axis=0)


def crown_map(ax, xyz, owner, colour, ext):
    """Seen from above: the highest voxel wins. Thin white lines separate two trees."""
    n = np.ceil((ext[1] - ext[0]) / PX).astype(int)
    m = owner != 0
    ij = np.floor((xyz[m, :2] - ext[0]) / PX).astype(int).clip(0, n - 1)
    o = np.argsort(xyz[m, 2])
    own = np.zeros(n, int)
    own[ij[o, 0], ij[o, 1]] = owner[m][o]
    img = np.ones((*n, 3))
    img[own != 0] = colour[own[own != 0]]
    edge = np.zeros(n, bool)
    edge[1:] |= (own[1:] != own[:-1]) & (own[1:] != 0) & (own[:-1] != 0)
    edge[:, 1:] |= (own[:, 1:] != own[:, :-1]) & (own[:, 1:] != 0) & (own[:, :-1] != 0)
    img[edge] = 1
    ax.imshow(img.transpose(1, 0, 2), origin="lower", extent=(0, n[0] * PX, 0, n[1] * PX), interpolation="nearest")


def tree_map(plot: str) -> None:
    fig, ax = plt.subplots(2, 2, figsize=(11.5, 12.6), sharex=True, sharey=True)
    for row, method in enumerate("AB"):
        d, t, ids, height, seg, s = data(plot, method)
        xyz, h = d["xyz"], d["h"]
        m = (t > 0) | (seg > 0)
        ext = np.array([xyz[m, :2].min(axis=0), xyz[m, :2].max(axis=0)])
        true = np.where(t > 0, t, 0)
        col = np.array([to_rgb("white")] + [to_rgb(GOOD if k else MISSED) for k in s["match"]])
        crown_map(ax[row, 0], xyz, true, col, ext)
        for i, k in enumerate(s["match"]):
            x, y = trunk(xyz, h, t == i + 1) - ext[0]
            ax[row, 0].plot(x, y, **({"marker": "o", "ms": 5, "mfc": INK} if k else
                                    {"marker": "X", "ms": 10, "mfc": MISSED}), mec="white", mew=1)
        found = np.count_nonzero(s["match"])
        ax[row, 0].set_title(f"{NAME[method]}: {found} of {len(ids)} true trees found", loc="left", fontsize=11, color=INK)
        good = set(s["match"][s["match"] > 0].tolist())
        bad = set(s["false"].tolist())
        col = np.array([to_rgb("white")] + [to_rgb(GOOD if j in good else FALSE if j in bad else SKIP)
                                            for j in range(1, seg.max() + 1)])
        crown_map(ax[row, 1], xyz, seg, col, ext)
        for j in sorted(good | bad):
            x, y = trunk(xyz, h, seg == j) - ext[0]
            ax[row, 1].plot(x, y, **({"marker": "o", "ms": 5, "mfc": INK} if j in good else
                                    {"marker": "D", "ms": 8, "mfc": FALSE}), mec=("white" if j in good else INK), mew=1)
        ax[row, 1].set_title(f"{NAME[method]}: {len(bad)} false tree{'s' if len(bad) != 1 else ''}", loc="left", fontsize=11, color=INK)
    for a in ax.ravel():
        bare(a, "", "")
    for a in ax[:, 0]:
        a.set_ylabel("distance (m)", color=INK2)
    for a in ax[1]:
        a.set_xlabel("distance (m)", color=INK2)
    col, name = plot.split("__")
    fig.suptitle(f"{col} {name.replace('_', ' ')} from above. Left: true trees. Right: predicted trees.", x=0.06, ha="left",
                 fontsize=13, color=INK)
    mk = lambda **k: Line2D([], [], ls="", **k)
    fig.legend(handles=[mk(marker="o", mfc=INK, mec="white", ms=7, label="Trunk of a matched tree"),
                        mk(marker="X", mfc=MISSED, mec="white", ms=11, label="Missed true tree"),
                        mk(marker="D", mfc=FALSE, mec=INK, ms=8, label="False predicted tree"),
                        Patch(color=GOOD, label="Matched crown"), Patch(color=MISSED, label="Missed crown"),
                        Patch(color=FALSE, label="False crown"),
                        Patch(color=SKIP, label="Not scored (tree at the plot edge)")],
               ncol=4, frameon=False, loc="lower left", bbox_to_anchor=(0.05, 0.0), labelcolor=INK)
    fig.tight_layout(rect=(0, 0.055, 1, 0.985))
    fig.savefig(FIG / f"tree_map_{plot}.png", dpi=120)


def side_view(plot: str, method: str, focus: list[int]) -> None:
    """The given true trees (treeIDs, at most 4) and what the method makes of them, seen along their thin side."""
    d, t, ids, height, seg, s = data(plot, method)
    xyz = d["xyz"].astype(float)
    k = [int(np.flatnonzero(ids == i)[0]) + 1 for i in focus]
    m = np.isin(t, k)
    base = np.array([trunk(xyz, d["h"], t == i) for i in k])
    # View direction: at right angles to the line through the trunks, so they stand side by side.
    e = np.linalg.svd(base - base.mean(axis=0))[2][0] if len(k) > 1 else np.array([1.0, 0.0])
    e = e if e[0] >= 0 else -e
    u, z = xyz[:, :2] @ e, xyz[:, 2]
    order = np.argsort(base @ e)
    # A predicted tree takes the colour of the true tree that gives it the most voxels.
    X = s["inter"]
    tcol = {k[o]: FOCUS[c] for c, o in enumerate(order)}
    pcol, spare = {}, [c for c in FOCUS if c not in tcol.values()]
    parts = sorted((j for j in range(1, X.shape[1]) if X[k, j].sum() >= 0.05 * min(X[i].sum() for i in k)),
                   key=lambda j: -X[k, j].sum())
    for j in parts:
        own = max(k, key=lambda i: X[i, j])
        c = tcol[own]
        if c in pcol.values() or X[own, j] < 0.05 * X[own].sum():
            c = spare.pop(0) if spare else INK2
        pcol[j] = c
    show = m
    un, zn = u[show] - u[show].min(), z[show] - z[show].min()
    fig, ax = plt.subplots(1, 2, figsize=(8.4, 8.2), sharey=True, sharex=True)
    for a, own, colour in ((ax[0], t, tcol), (ax[1], seg, pcol)):
        rgb = np.full((len(own), 3), to_rgb(OTHER))
        for j, c in colour.items():
            rgb[own == j] = to_rgb(c)
        rgb = rgb[show]
        i, j = (np.floor(v / 0.05).astype(int) for v in (un, zn))
        img = np.ones((j.max() + 1, i.max() + 1, 3))
        o = np.random.default_rng(0).permutation(len(i))   # no tree hides another one completely
        img[j[o], i[o]] = rgb[o]
        a.imshow(img, origin="lower", extent=(0, un.max(), 0, zn.max()), interpolation="nearest")
        bare(a, "distance (m)", "")
        a.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
    ax[0].set_ylabel("height (m)", color=INK2)
    ax[0].set_title("Truth", loc="left", fontsize=11, color=INK)
    ax[1].set_title(NAME[method], loc="left", fontsize=11, color=INK)
    ax[0].legend(handles=[Patch(color=tcol[k[o]], label=f"True tree {focus[o]}: "
                                + ("found" if s["match"][k[o] - 1] else "missed")) for o in order],
                 frameon=False, loc="upper left", bbox_to_anchor=(0, -0.08), labelcolor=INK)
    bad = set(s["false"].tolist())
    ax[1].legend(handles=[Patch(color=c, label=f"Predicted tree {j}: " + ("false" if j in bad else "matched")) for j, c in pcol.items()]
                 + [Patch(color=OTHER, label="Other predicted trees, or ground")],
                 frameon=False, loc="upper left", bbox_to_anchor=(0, -0.08), labelcolor=INK)
    col, name = plot.split("__")
    fig.suptitle(f"{col} {name.replace('_', ' ')}, side view of {len(k)} true trees", x=0.06, ha="left", fontsize=13, color=INK)
    fig.tight_layout(rect=(0, 0.0, 1, 0.98))
    fig.savefig(FIG / f"tree_side_{plot}_{method}_{'_'.join(map(str, focus))}.png", dpi=120, bbox_inches="tight")


if __name__ == "__main__":
    if sys.argv[1] == "map":
        tree_map(sys.argv[2])
    else:
        side_view(sys.argv[2], sys.argv[3], [int(i) for i in sys.argv[4].split(",")])
