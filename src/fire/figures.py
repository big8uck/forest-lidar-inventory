"""Figures of results/fire/change.md: maps next to the severity map, and change by severity class."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.patches import Patch

from change import CLASSES, noise, table
from common import OUT, SQUARES, WORK
from metrics import K, PULSES

INK, SOFT, NONE = "#191919", "#666666", "#ffffff"
SEVERITY = ["#dcdcdc", "#f2a06f", "#dd6a28", "#a84610", "#6a2805"]
CREDIT = ("Scans: NSW Spatial Services (2018), NSW Natural Resources Commission (2022), from ELVIS. "
          "Severity: FESM 2019–20, State of NSW. Both CC BY. Changed by this project.")
plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT,
                     "ytick.color": SOFT, "axes.edgecolor": "#cfcfcf", "hatch.linewidth": 0.5, "hatch.color": "#b5b5b5"})


def maps(t, mid):
    change = LinearSegmentedColormap.from_list("c", ["#8f1f20", "#ec4647", "#efefef", "#257de0", "#0e3d7e"])
    fig, ax = plt.subplots(2, 4, figsize=(13, 7.6), layout="constrained")
    for i, s in enumerate(SQUARES):
        c, m = np.load(WORK / f"cells_{s}.npz"), np.load(WORK / f"masks_{s}.npz")
        ok = m["usable"] & ((c["n2018"] >= PULSES) & (c["n2022"] >= PULSES)).reshape(K, K)
        sev = np.where(ok & (m["severity"] >= 0), m["severity"], np.nan)
        d = 100 * ((c["thin2022"].mean(0) - c["thin2018"].mean(0))[1] - mid[1]).reshape(K, K)
        d = np.where(ok & (m["severity"] >= 0), d, np.nan)
        for r in (0, 1):
            a = ax[r, i]
            a.add_patch(plt.Rectangle((0, 0), 1000, 1000, facecolor=NONE, hatch="////", edgecolor="#b5b5b5", lw=0, zorder=0))
            a.set(xticks=[], yticks=[], xlim=(0, 1000), ylim=(0, 1000), aspect="equal")
        ax[0, i].imshow(sev, origin="lower", extent=(0, 1000, 0, 1000), cmap=ListedColormap(SEVERITY), vmin=-0.5, vmax=4.5, interpolation="nearest", zorder=2)
        im = ax[1, i].imshow(d, origin="lower", extent=(0, 1000, 0, 1000), cmap=change, vmin=-80, vmax=80, interpolation="nearest", zorder=2)
        ax[0, i].set_title(f"Square {s}" + (" (holds the control cells)" if s == "A" else ""), loc="left", fontsize=11, color=INK)
    ax[0, 0].set_ylabel("Fire severity (satellite map)", color=INK, fontsize=11)
    ax[1, 0].set_ylabel("Change in canopy cover, 2018 to 2022", color=INK, fontsize=11)
    ax[1, 0].add_patch(plt.Rectangle((40, 25), 240, 90, facecolor="white", lw=0, zorder=3))
    ax[1, 0].plot([60, 260], [45, 45], color=INK, lw=3, solid_capstyle="butt", zorder=4)
    ax[1, 0].text(160, 62, "200 m", ha="center", fontsize=9, zorder=4)
    fig.legend(handles=[Patch(facecolor=c, label=n.capitalize()) for c, n in zip(SEVERITY, CLASSES)] +
               [Patch(facecolor=NONE, edgecolor="#b5b5b5", hatch="////", label="Not used (edge, mask or mixed severity)")],
               loc="outside upper center", ncol=6, frameon=False, fontsize=10)
    bar = fig.colorbar(im, ax=ax[1, :], orientation="horizontal", shrink=0.5, aspect=45, pad=0.03)
    bar.set_label("Percentage points, after subtracting the normal change of the unburnt control cells.  Red = loss, blue = gain")
    bar.outline.set_visible(False)
    fig.supxlabel(CREDIT + " 1 cell = 20 m.", fontsize=8, color=SOFT)
    fig.savefig(OUT / "change_maps.png", dpi=150, facecolor="white")
    plt.close(fig)


def boxes(t, mid, lim):
    titles = ["Canopy height (m)", "Canopy cover", "Plants 0.5–4 m", "Plants 4–15 m", "Plants above 15 m"]
    fig, ax = plt.subplots(1, 5, figsize=(14, 5), layout="constrained")
    for k, a in enumerate(ax):
        f = 1 if k == 0 else 100
        v = [f * (t["d"][t["cls"] == i, k] - mid[k]) for i in range(5)]
        v = [x[~np.isnan(x)] for x in v]
        a.axhspan(f * lim[0, k], f * lim[1, k], color="#257de0", alpha=0.12, lw=0)
        a.axhline(0, color="#9c9c9c", lw=1)
        b = a.boxplot(v, whis=(5, 95), showfliers=False, widths=0.55, patch_artist=True, medianprops=dict(color=INK, lw=2),
                      whiskerprops=dict(color=SOFT), capprops=dict(color=SOFT), boxprops=dict(edgecolor="white", lw=1))
        for p, c in zip(b["boxes"], SEVERITY):
            p.set_facecolor(c)
        for i, c in enumerate(SEVERITY):  # the middle line must stay visible on dark boxes
            if i >= 3:
                b["medians"][i].set_color("white")
        a.set_xticks(range(1, 6), [n.capitalize() for n in CLASSES], rotation=40, ha="right")
        a.set_title(titles[k], loc="left", fontsize=11, color=INK)
        a.spines[["top", "right"]].set_visible(False)
        a.grid(axis="y", color="#ececec", lw=0.8)
        a.set_axisbelow(True)
        if k:
            a.set_ylim(-92, 92)
    ax[0].set_ylabel("Change 2018 to 2022 (metres)")
    ax[1].set_ylabel("Change 2018 to 2022 (percentage points)")
    n = [int((t["cls"] == i).sum()) for i in range(5)]
    fig.supxlabel("Blue band = noise limits for one cell, from the unburnt control cells. Box = middle half of the cells, line = median, whiskers = 5 to 95 %.\n"
                  "Cells: " + ", ".join(f"{c} {m:,}" for c, m in zip(CLASSES, n)) + ".\n" + CREDIT, fontsize=8.5, color=SOFT)
    fig.savefig(OUT / "change_by_severity.png", dpi=150, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    t = table()
    _, mid, lim = noise(t)
    maps(t, mid)
    boxes(t, mid, lim)
