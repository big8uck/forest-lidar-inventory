"""Pictures for docs/ONE_CELL.md: one 20 m cell, step by step, with the same functions as the real calculation.

The cell was chosen AFTER the result, as an example and not as a test: of all "high severity" cells in square D, it is the one
closest to the class mean in all five measures. The numbers are checked against the saved result (cells_D.npz).
Writes results/fire/example_cell_*.png and results/fire/example_cell.json.   Usage: .venv/bin/python src/fire/example_cell.py
"""
import json

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from scipy.ndimage import gaussian_filter

from align import at
from change import CLASSES, noise, table
from common import CELL, OUT, WORK, points
from figures import CREDIT, INK, SEVERITY, SOFT
from metrics import K, PULSES, metrics, thin

S, HIGH = "D", 3
YEARS, COL = (2018, 2022), {2018: "#257de0", 2022: "#f47230"}
LABEL = ["Canopy height", "Canopy cover", "Plants 0.5–4 m", "Plants 4–15 m", "Plants above 15 m"]
SHORT = "Data: NSW Spatial Services (2018), NSW Natural Resources Commission (2022), from ELVIS, CC BY. Changed by this project."
NEAR = 150   # metres around the cell for the alignment picture


def choose(t, mid, lim):
    m = (t["sq"] == 3) & (t["cls"] == HIGH)
    e = (t["d"] - mid) / (lim[1] - lim[0])
    d = np.where(m, np.sqrt(((e - e[m].mean(0)) ** 2).sum(1)), np.inf)
    return int(d.argmin())


def read(year, cell, dtm):
    """Points of one cell: x, y, z, height above ground, first-return flag, pulse key (as in metrics.load)."""
    out, count = [], 0
    for x, y, z, p in points(S, year):
        key, r = np.asarray(p.gps_time), np.asarray(p.return_number)
        if year == 2018:
            n = np.asarray(p.number_of_returns)
            new = np.ones(len(r), bool)
            new[1:] = (np.diff(r.astype(int)) != 1) | (np.diff(key) != 0) | (n[1:] != n[:-1])
            key = (count + np.cumsum(new)).astype(float)
            count = key[-1]
        m = (y // CELL).astype(int) * K + (x // CELL).astype(int) == cell
        out.append(np.c_[x, y, z, z - at(dtm, x, y), r == 1, key][m])
    return np.concatenate(out)


def clean(a):
    a.spines[["top", "right"]].set_visible(False)


def save(fig, name):
    fig.savefig(OUT / f"example_cell_{name}.png", dpi=140, facecolor="white")
    plt.close(fig)


def main():
    t = table()
    _, mid, lim = noise(t)
    i = choose(t, mid, lim)
    cell = int(t["index"][i])
    row, col = divmod(cell, K)
    x0, y0 = col * CELL, row * CELL
    dtm, C = np.load(WORK / f"dtm_{S}.npy").astype(float), np.load(WORK / f"cells_{S}.npz")
    P = {y: read(y, cell, dtm) for y in YEARS}
    res = {"square": S, "row": row, "column": col, "metres_east_north_of_corner": [x0, y0], "severity": CLASSES[HIGH], "measures": LABEL}
    keep = {}
    for y in YEARS:   # the same numbers as in the real calculation?
        p = P[y]
        c, h, first, key = np.full(len(p), cell), p[:, 3].astype(np.float32), p[:, 4] > 0, p[:, 5].copy()
        runs = []
        for s in range(10):
            k = thin(c, first, key, PULSES, s)
            runs.append(metrics(c[k], h[k], first[k])[:, cell])
            keep.setdefault(y, k)
        assert np.allclose(np.mean(runs, 0), C[f"thin{y}"][:, :, cell].mean(0), atol=1e-4), y
        res[str(y)] = {"points": len(p), "points_per_m2": len(p) / 400, "pulses": int(first.sum()), "points_kept_seed_0": int(keep[y].sum()), "pulses_kept": int((keep[y] & first).sum()),
                       "all_points": metrics(c, h, first)[:, cell].tolist(), "mean_of_10": np.mean(runs, 0).tolist(), "sd_of_10": np.std(runs, 0, ddof=1).tolist()}
    raw = t["d"][i]
    res |= {"raw_change": raw.tolist(), "normal_change": mid.tolist(), "corrected_change": (raw - mid).tolist(), "limits": lim.tolist(), "outside": ((raw - mid < lim[0]) | (raw - mid > lim[1])).tolist()}

    # 1. The points as they come
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True, sharex=True, layout="constrained")
    for a, y in zip(ax, YEARS):
        a.scatter(P[y][:, 0] - x0, P[y][:, 2], s=7 if y == 2018 else 0.6, c=COL[y], lw=0)
        a.set_title(f"{'March 2018, before the fire' if y == 2018 else 'August 2022, after the fire'}: {len(P[y]):,} points", loc="left", fontsize=11, color=INK)
        a.set_xlabel("Metres from west to east")
        clean(a)
    ax[0].set_ylabel("Height above sea level (m)")
    fig.supxlabel(SHORT, fontsize=8, color=SOFT)
    save(fig, "1_points")

    # 2. Alignment: 2018 ground points against the 2022 ground, around the cell
    fig, ax = plt.subplots(1, 2, figsize=(10.5, 5), layout="constrained")
    cx, cy = x0 + CELL / 2, y0 + CELL / 2
    gy, gx = np.gradient(gaussian_filter(dtm, 2))
    for a, corrected in zip(ax, (False, True)):
        G = []
        for x, y, z, p in points(S, 2018, corrected=corrected):
            m = (np.asarray(p.classification) == 2) & (np.abs(x - cx) < NEAR) & (np.abs(y - cy) < NEAR)
            G.append(np.c_[x, y, z - at(dtm, x, y), np.asarray(p.point_source_id)][m])
        G = np.concatenate(G)
        d = 100 * G[:, 2]
        k = np.abs(d) < 100
        sd = float(1.4826 * np.median(np.abs(d - np.median(d))))
        res["aligned" if corrected else "official_only"] = {"ground_points": len(d), "median_cm": float(np.median(d)), "typical_spread_cm": sd, "lines": np.unique(G[:, 3]).astype(int).tolist()}
        im = a.scatter(G[k, 0] - cx, G[k, 1] - cy, c=d[k], s=3, lw=0, cmap=LinearSegmentedColormap.from_list("c", ["#8f1f20", "#ec4647", "#efefef", "#257de0", "#0e3d7e"]), vmin=-40, vmax=40)
        a.add_patch(plt.Rectangle((-10, -10), 20, 20, fill=False, ec=INK, lw=2))
        a.set(aspect="equal", xlabel="Metres east of the cell")
        a.set_title(f"{'After our correction' if corrected else 'Official map change only'}: typical spread {sd:.0f} cm", loc="left", fontsize=11, color=INK)
    ax[0].set_ylabel("Metres north of the cell")
    fig.colorbar(im, ax=ax, shrink=0.8, label="2018 ground minus 2022 ground (cm)").outline.set_visible(False)
    fig.supxlabel("Black square = the example cell. " + SHORT, fontsize=8, color=SOFT)
    save(fig, "2_alignment")
    k = np.s_[y0:y0 + CELL, x0:x0 + CELL]
    res["slope_degrees"] = float(np.degrees(np.arctan(np.hypot(gx, gy)))[k].mean())
    res["shift_removed_m"] = json.loads((OUT / "correction.json").read_text())["lines"]["10"]

    # 3. Thinned
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True, sharex=True, layout="constrained")
    for a, y in zip(ax, YEARS):
        p = P[y][keep[y]]
        for lo, hi, c in ((0.5, 4, "#e4f2ea"), (4, 15, "#f1f1f1"), (15, 45, "#e7eefa")):
            a.axhspan(lo, hi, color=c, lw=0)
        a.scatter(p[:, 0] - x0, p[:, 3], s=9, c=COL[y], lw=0)
        a.axhline(res[str(y)]["mean_of_10"][0], color=INK, lw=1.2, ls="--")
        a.text(0.1, res[str(y)]["mean_of_10"][0] + 0.5, f"canopy height {res[str(y)]['mean_of_10'][0]:.1f} m", fontsize=9)
        a.set_title(f"{y}: {PULSES} pulses, {len(p)} points", loc="left", fontsize=11, color=INK)
        a.set(xlabel="Metres from west to east", xlim=(0, 20), ylim=(-1, 36))
        clean(a)
    ax[0].set_ylabel("Height above the ground (m)")
    for z, s in ((2.2, "0.5–4 m"), (9.5, "4–15 m"), (33, "above 15 m")):
        ax[1].text(20.2, z, s, fontsize=9, color=SOFT, va="center")
    fig.supxlabel("One of the 10 random selections. " + SHORT, fontsize=8, color=SOFT)
    save(fig, "3_thinned")

    # 4. Change against the noise limits
    e = raw - mid
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.9), width_ratios=(1, 2.6), layout="constrained")
    for a, ks, f in ((ax[0], [0], 1), (ax[1], [1, 2, 3, 4], 100)):
        for n, k in enumerate(ks):
            a.barh(n, f * (lim[1, k] - lim[0, k]), left=f * lim[0, k], height=0.62, color="#257de0", alpha=0.16, lw=0)
            a.plot([0, f * e[k]], [n, n], color=INK, lw=1.5)
            a.plot(f * e[k], n, "o", ms=9, color="#ec4647")
            a.annotate((f"{f * e[k]:+.1f} m" if k == 0 else f"{f * e[k]:+.0f}").replace("-", "−"), (f * e[k], n), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=10)
        a.axvline(0, color="#9c9c9c", lw=1)
        a.set_yticks(range(len(ks)), [LABEL[k] for k in ks], color=INK)
        a.set_ylim(len(ks) - 0.4, -0.75)
        a.spines[["top", "right", "left"]].set_visible(False)
        a.tick_params(axis="y", length=0)
    ax[0].set(xlabel="Change (metres)", xlim=(-6, 3))
    ax[1].set(xlabel="Change (percentage points)", xlim=(-50, 50))
    fig.supxlabel("Red dot = this cell, after subtracting the normal change. Blue band = noise limits for one cell.\n" + SHORT, fontsize=8, color=SOFT)
    save(fig, "4_change")

    # 5. Severity
    m = np.load(WORK / f"masks_{S}.npz")
    fig, a = plt.subplots(figsize=(6.6, 5.6), layout="constrained")
    ok = m["usable"] & (m["severity"] >= 0)
    a.imshow(np.where(ok, m["severity"], np.nan), origin="lower", extent=(0, 1000, 0, 1000), cmap=ListedColormap(SEVERITY), vmin=-0.5, vmax=4.5, interpolation="nearest")
    a.add_patch(plt.Rectangle((x0 - 6, y0 - 6), 32, 32, fill=False, ec="white", lw=4))
    a.add_patch(plt.Rectangle((x0 - 6, y0 - 6), 32, 32, fill=False, ec="#257de0", lw=2))
    a.annotate("our cell", (x0 + 10, y0 - 8), xytext=(x0 + 10, y0 - 95), ha="center", fontsize=10, bbox=dict(fc="white", ec="none", pad=2), arrowprops=dict(arrowstyle="-", color="white", lw=2))
    a.set(xlabel="Metres east", ylabel="Metres north")
    a.set_title("Square D: official fire severity", loc="left", fontsize=11, color=INK)
    a.legend(handles=[plt.Rectangle((0, 0), 1, 1, fc=c, label=n.capitalize()) for c, n in list(zip(SEVERITY, CLASSES))[1:]], loc="center left", bbox_to_anchor=(1, 0.5), frameon=False)
    fig.supxlabel("White = not used. Severity: FESM 2019–20, State of NSW, CC BY. Averaged to 20 m cells by this project.", fontsize=8, color=SOFT)
    save(fig, "5_severity")
    (OUT / "example_cell.json").write_text(json.dumps(res, indent=1, default=lambda v: v.item()))
    print(json.dumps(res, default=lambda v: v.item()))


if __name__ == "__main__":
    main()
