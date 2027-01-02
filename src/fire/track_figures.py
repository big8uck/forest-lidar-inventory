"""Figures of results/fire/tracking.md, and the example tree of docs/ONE_TRACKED_TREE.md.

The example was chosen AFTER the result: an unburnt tree in square A whose 2018 top was found and matched in all 10 seeds.
Only one tree passes this. (With more, the code takes the one whose change is closest to the median of the control.)
"""
import json

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch

from change import CLASSES
from common import OUT, SQUARES, WORK, points
from figures import INK, SEVERITY, SOFT
from align import at
from tops import height_map
from track import NOISE, RES, TRACKS

BLUE, RED, ORANGE, GREY = "#257de0", "#d62f2f", "#f4a92f", "#9c9c9c"
SCANS = "Scans: NSW Spatial Services (2018), NSW Natural Resources Commission (2022), from ELVIS, CC BY. Changed by this project."
FESM = " Severity: FESM 2019–20, State of NSW, CC BY."
WIN = (300, 300, 400)   # part of each square that the map shows: corner and size


def clean(a):
    a.spines[["top", "right"]].set_visible(False)


def save(fig, name, note, credit=SCANS):
    fig.supxlabel(note + "\n" + credit, fontsize=8, color=SOFT)
    fig.savefig(OUT / f"{name}.png", dpi=150, facecolor="white")
    plt.close(fig)


def tree_map(T):
    fig, ax = plt.subplots(1, 2, figsize=(12.5, 7.1), layout="constrained")
    gone = T["full22"] < T["h18"] - 5
    for a, s, text in zip(ax, (0, 3), ("Square A: mostly unburnt", "Square D: high and extreme fire")):
        m = (T["square"] == s) & (T["seed"] == 0)
        hit = np.isfinite(T["h22"])
        size = lambda h: 4 + 1.1 * h
        n = T["new"][(T["new"][:, 0] == s) & (T["new"][:, 1] == 0)]
        a.scatter(n[:, 2], n[:, 3], s=size(n[:, 4]), marker="^", c=ORANGE, lw=0, alpha=0.75)
        for k, c, f in ((m & ~hit & ~gone, GREY, "none"), (m & hit & ~gone, BLUE, BLUE), (m & gone, RED, "none")):
            if c == RED:
                a.scatter(T["x"][k], T["y"][k], s=size(T["h18"][k]), marker="x", c=c, lw=1.6, zorder=4)
            else:
                a.scatter(T["x"][k], T["y"][k], s=size(T["h18"][k]), fc=f, ec=c, lw=1)
        a.set(xlim=(WIN[0], WIN[0] + WIN[2]), ylim=(WIN[1], WIN[1] + WIN[2]), aspect="equal", xlabel="Metres east")
        a.set_title(text, loc="left", fontsize=11, color=INK)
    ax[0].set_ylabel("Metres north")
    L = lambda **k: plt.Line2D([], [], ls="", ms=8, **k)
    fig.legend(handles=[L(marker="o", color=BLUE, label="2018 tree, found again"), L(marker="o", mfc="none", color=GREY, label="2018 tree, no partner (often a missed top)"),
                        L(marker="x", color=RED, mew=2, label="2018 tree, crown gone"), L(marker="^", color=ORANGE, label="2022 top without a 2018 partner")], loc="outside upper center", ncol=4, frameon=False, fontsize=9.5)
    save(fig, "tracking_map", "A part of 400 m × 400 m of each square, one of 10 runs. Larger mark = taller tree.")


def growth(T, r):
    A = (T["square"] == 0) & (T["cls"] == 0) & np.isfinite(T["h22"])
    k = A & (T["seed"] == 0)
    lim = r["limit"]["A unburnt"]
    fig, a = plt.subplots(figsize=(8.6, 5.6), layout="constrained")
    a.axhspan(-lim, lim, color=BLUE, alpha=0.12, lw=0)
    a.axhline(0, color=GREY, lw=1)
    a.scatter(T["h18"][k], (T["h22"] - T["h18"])[k], s=7, c="#8a8a8a", alpha=0.6, lw=0)
    b = r["by_height"]
    x = [min((v["from"] + v["to"]) / 2, 45) for v in b]
    y = np.array([v["median"] for v in b])
    ci = np.array([v["ci95"] for v in b])
    a.plot(x, [v["no_growth_copies_median"] for v in b], "--", color=INK, lw=1.5, label="Same test where nothing grew (two copies of 2022)")
    a.errorbar(x, y, yerr=[y - ci[:, 0], ci[:, 1] - y], color=RED, lw=2, marker="o", ms=7, capsize=3, label="Middle tree of each height group, 2018 to 2022")
    a.set(ylim=(-5, 5), xlim=(8, 52), xlabel="Height of the tree in 2018 (m)", ylabel="Height change in 4.4 years (m)")
    a.legend(loc="lower left", frameon=False, fontsize=9.5)
    clean(a)
    out = int((np.abs((T["h22"] - T["h18"])[k]) > 5).sum())
    save(fig, "tracking_growth", f"Unburnt forest, square A. Grey dots = single trees of one run ({k.sum():,}; {out} lie outside the picture). Blue band = limit for one tree, ±{lim:.1f} m.")


def burnt(r, n):
    G = [r["groups"][c] for c in CLASSES]
    x = np.arange(5)
    fig, ax = plt.subplots(1, 3, figsize=(13, 4.9), layout="constrained")
    bars = lambda a, v, ci: (a.bar(x, v, color=SEVERITY, width=0.65), a.errorbar(x, v, yerr=np.abs(np.array(ci).T - v), fmt="none", ecolor=INK, capsize=3, lw=1.3))
    bars(ax[0], [g["gone"]["percent"] for g in G], [g["gone"]["ci95"] for g in G])
    ax[0].set_title("Crown gone", loc="left", fontsize=11, color=INK)
    ax[0].set_ylabel("Share of the 2018 trees (%)")
    bars(ax[1], [100 - g["match"]["percent"] for g in G], np.array([100 - np.array(g["match"]["ci95"])[::-1] for g in G]))
    ax[1].plot(x, [100 - n[c]["repeat_percent"] for c in CLASSES], "o--", color=INK, ms=5, lw=1.2, label="Two copies of the 2022 scan")
    ax[1].set(ylim=(0, 100))
    ax[1].legend(frameon=False, fontsize=9, loc="lower right", bbox_to_anchor=(1, 0.98))
    ax[1].set_title("No partner", loc="left", fontsize=11, color=INK)
    for i, g in enumerate(G):
        v = g["growth"]
        ax[2].plot([i, i], v["quartiles"], color=SEVERITY[i], lw=16, solid_capstyle="butt")
        ax[2].plot(i, v["median"], "o", color="white", mec=INK, ms=8)
        ax[2].annotate(f"{v['median']:+.1f}".replace("-", "−"), (i, v["median"]), xytext=(13, 0), textcoords="offset points", va="center", fontsize=9)
    ax[2].axhline(0, color=GREY, lw=1)
    ax[2].set_xlim(-0.5, 4.8)
    ax[2].set_title("Height change of trees found again (m)", loc="left", fontsize=11, color=INK)
    for a in ax:
        a.set_xticks(x, [c.capitalize() for c in CLASSES], rotation=30, ha="right")
        clean(a)
    save(fig, "tracking_severity", "Lines on bars = 95 % interval. Right: dot = middle tree, bar = middle half of the trees.", SCANS + FESM)


def example(T, r):
    A = (T["square"] == 0) & (T["cls"] == 0) & np.isfinite(T["h22"])
    key = np.round(T["x"] * 1000).astype(np.int64) * 10_000_000 + np.round(T["y"] * 1000).astype(np.int64)
    ids, inv, cnt = np.unique(key[A], return_inverse=True, return_counts=True)
    i = np.flatnonzero(A)
    d = (T["h22"] - T["h18"])[i]
    med = np.array([np.median(d[inv == k]) if cnt[k] == 10 else np.inf for k in range(len(ids))])
    k = int(np.abs(med - r["groups"]["A unburnt"]["growth"]["median"]).argmin())
    row = i[inv == k]
    row = row[np.argsort(T["seed"][row])]
    j = row[0]
    x0, y0 = T["x"][j], T["y"][j]
    m = json.loads(RES.read_text())["place"]["A"]
    res = {"square": "A", "metres_east_north_of_corner": [float(x0), float(y0)], "candidates_in_all_10_runs": int((cnt == 10).sum()), "height_2018": float(T["h18"][j]), "heights_2022": T["h22"][row].tolist(),
           "changes": (T["h22"] - T["h18"])[row].tolist(), "median_change": float(np.median(d[inv == k])), "distances": T["dist"][row].tolist(), "highest_2022_full_scan": float(T["full22"][j]),
           "limit_one_tree": r["limit"]["A unburnt"], "ground_slope_degrees": float(np.degrees(np.arctan(T["slope"][j]))), "refinement_m": m["size_m_mean_max"][0]}
    z, dtm = np.load(WORK / "tops_A.npz"), np.load(WORK / "dtm_A.npy").astype(float)
    P = {2018: z["p2018_0"].copy(), 2022: z["p2022_0"]}
    from tops import move
    mv = (m["east_m"], m["north_m"], np.radians(m["turn_degrees"]))
    P[2018][:, :2] = move(P[2018], mv)
    full = []
    for x, y, h, p in points("A", 2022):
        q = (np.abs(x - x0) < 9) & (np.abs(y - y0) < 9)
        full.append(np.c_[x, y, h - at(dtm, x, y)][q])
    full = np.concatenate(full)
    W, tall = 9, 5 * np.ceil((res["height_2018"] + 4) / 5)
    cmap = LinearSegmentedColormap.from_list("g", ["#eef5ef", "#7dbb93", "#1f5c3a"])
    fig, ax = plt.subplots(2, 2, figsize=(10.5, 11), layout="constrained", height_ratios=(1, 1.25))
    top = {2018: (x0, y0, res["height_2018"]), 2022: (T["x22"][j], T["y22"][j], T["h22"][j])}
    for c, y in enumerate((2018, 2022)):
        q = P[y][(np.abs(P[y][:, 0] - x0) < W) & (np.abs(P[y][:, 1] - y0) < W)]
        g = height_map(P[y])
        px, py = int(x0), int(y0)
        a = ax[0, c]
        im = a.imshow(g[py - W:py + W, px - W:px + W], origin="lower", extent=(px - W - x0, px + W - x0, py - W - y0, py + W - y0), cmap=cmap, vmin=0, vmax=tall, interpolation="nearest")
        col = BLUE if y == 2018 else "#f47230"
        if y == 2022:
            a.add_patch(plt.Circle((0, 0), 1.5, fill=False, ec=BLUE, lw=1.5, ls="--"))
            a.plot(0, 0, "o", mfc="none", mec=BLUE, ms=9, mew=2)
        a.plot(top[y][0] - x0, top[y][1] - y0, "*", color=col, mec=INK, ms=17)
        a.set(xlim=(-W, W), ylim=(-W, W), xlabel="Metres east of the 2018 top", aspect="equal")
        a.set_title(f"{y}: height map from above", loc="left", fontsize=11, color=INK)
        a = ax[1, c]
        near = np.abs(q[:, 1] - y0) < 5
        if y == 2022:
            f = full[np.abs(full[:, 1] - y0) < 5]
            a.scatter(f[:, 0] - x0, f[:, 2], s=0.8, c="#d2d2d2", lw=0, rasterized=True)
        a.scatter(q[near, 0] - x0, q[near, 2], s=20, c=col, lw=0)
        a.plot(top[y][0] - x0, top[y][2], "*", color=col, mec=INK, ms=17, zorder=5)
        a.axhline(top[2018][2], color=BLUE, lw=1, ls="--")
        a.annotate(f"{top[y][2]:.1f} m", (top[y][0] - x0, top[y][2]), xytext=(12, 6), textcoords="offset points", fontsize=11, bbox=dict(fc="white", ec="none", pad=1))
        a.set(xlim=(-W, W), ylim=(-1, tall), xlabel="Metres east of the 2018 top")
        a.set_title(f"{y}: from the side", loc="left", fontsize=11, color=INK)
        clean(a)
    ax[0, 0].set_ylabel("Metres north")
    ax[1, 0].set_ylabel("Height above the ground (m)")
    fig.colorbar(im, ax=ax[0, :], shrink=0.8, label="Height (m)").outline.set_visible(False)
    save(fig, "tracking_example", "Star = the tree top. Dashed circle = 1.5 m around the 2018 top. White pixels = no laser pulse.\nColoured points = first echoes after thinning. Grey points (2022) = all echoes of the dense scan, only to show the tree.")
    (OUT / "tracking_example.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


if __name__ == "__main__":
    r, n = json.loads(RES.read_text()), json.loads(NOISE.read_text())
    T = dict(np.load(TRACKS))
    tree_map(T)
    growth(T, r)
    burnt(r, n)
    example(T, r)
