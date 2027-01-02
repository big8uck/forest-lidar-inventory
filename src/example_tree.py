"""Pictures for docs/ONE_TREE.md: one validation tree from the raw points to the second visit, with the frozen pipeline.

The tree was chosen AFTER the results, as an example and not as a test: in NIBIO plot 16, of all labelled trees with a DBH in both
visits and a field DBH, it is the one whose DBH difference between the visits is closest to the median difference (4.1 cm).
So it is a typical case, not the best one. All numbers are checked against the saved results.

`visits` runs the pipeline on the two visits again (about 5 min, needs .venv-dl) and keeps only the points near the tree.
Writes results/figures/example_tree_*.png and results/example_tree.json.
Usage: .venv/bin/python src/example_tree.py visits && .venv/bin/python src/example_tree.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

if sys.argv[1:2] == ["keep"]:   # started by `visits`
    os.environ["FOREST_PROCESSED"] = f"revisit/{sys.argv[2]}"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from circles import SLAB, dbh
from localise import MAPS, PAIR, Map, locate, pairs, rotation
from pointio import PROJECT_ROOT, RESULTS_DIR
from trees import SEED_H, STEM, seeds

PLOT, KEEP, FIG = "NIBIO__plot_16", PROJECT_ROOT / "data" / "revisit" / "example", RESULTS_DIR / "figures"
INK, SOFT = "#191919", "#666666"
CLASS = ["#9c9c9c", "#257de0", "#00b894", "#f47230"]
OURS, V2 = "#257de0", "#f47230"
CREDIT = "Data: FOR-instance (Puliti et al. 2023), CC BY 4.0.\nNorwegian spruce, validation plot NIBIO 16."
plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "axes.edgecolor": "#cfcfcf", "axes.spines.top": False, "axes.spines.right": False})


def choose() -> dict:
    R = json.loads((RESULTS_DIR / "repeat.json").read_text())
    Q = [q for q in R["pairs"] if q["plot"] == PLOT and q["label"][0] > 0 and q["label"][0] == q["label"][1] and None not in q["dbh"] and q["field"]]
    return min(Q, key=lambda q: abs(100 * abs(q["dbh"][1] - q["dbh"][0]) - R["dbh"]["all"]["median_abs"]))


def keep(variant: str) -> None:
    """Trunk points of the tree in one visit, straight from the pipeline."""
    from split_trunks import load_raw
    from treemap import build
    q = choose()
    k = q["tree"][["v1_100", "v2_100"].index(variant)]
    b = build(PLOT, "ptv3")
    assert json.loads(json.dumps(b["trees"], default=lambda v: v.item())) == json.loads(MAPS.read_text())[variant][PLOT]["trees"], "not the saved result"
    from run_trees import load
    from cross_region import DIR
    raw, pred = load_raw(PLOT), np.load(DIR / "ptv3" / f"{PLOT}.pred.npy")
    m = (b["seg"][raw["row"]] == k) & (raw["h"] >= SLAB[0]) & (raw["h"] <= SLAB[1]) & (pred[raw["row"]] == STEM)
    KEEP.mkdir(exist_ok=True)
    np.savez(KEEP / f"{variant}.npz", xyz=raw["xyz"][m], h=raw["h"][m], k=k)
    print(variant, "kept", int(m.sum()), "trunk points")


def visits() -> None:
    for v in ("v1_100", "v2_100"):
        subprocess.run([sys.executable, PROJECT_ROOT / "src/revisit.py", v], check=True)
        subprocess.run([sys.executable, __file__, "keep", v], check=True)
        shutil.rmtree(PROJECT_ROOT / "data" / "revisit" / v)   # large intermediate files of this script only


def save(fig, name: str, note: str = "") -> None:
    fig.supxlabel(note + CREDIT, fontsize=8, color=SOFT)
    fig.savefig(FIG / f"example_tree_{name}.png", dpi=140, facecolor="white")
    plt.close(fig)


def circle(a, c, color, **kw) -> None:
    a.add_patch(plt.Circle((c[0], c[1]), c[2], fill=False, ec=color, lw=2, **kw))


def main() -> None:
    from cross_region import DIR
    from run_trees import RUNS, SEED, load
    from split_trunks import load_raw, split_seeds
    q = choose()
    T = json.loads((RESULTS_DIR / "tree_map_eval.json").read_text())[PLOT]["trees"]
    t = next(r for r in T if r["matched"] == q["label"][0])
    k, c = t["k"], np.array([t["x"], t["y"]])
    d, raw = load(PLOT), load_raw(PLOT)
    d["pred"], seg = np.load(DIR / "ptv3_local" / f"{PLOT}.pred.npy"), np.load(DIR / "ptv3_local" / f"{PLOT}.seg.npy")
    u, h = raw["xyz"][:, :2] - c, raw["h"]
    cls, tree = d["pred"][raw["row"]], seg[raw["row"]]
    cut = (np.abs(u[:, 0]) < 6) & (np.abs(u[:, 1]) < 1.5)
    res = {"tree_id": f"{PLOT}-{k:03d}", "label": q["label"][0], "plot_points": len(h), "slice_points": int(cut.sum()), "tree_points": int((tree == k).sum()),
           "height": t["height"], "crown": t["crown"], "dbh_cm": 100 * t["dbh"], "field_cm": 100 * q["field"], "trunk_points": t["n"], "arc": t["arc"], "slices": t["slices"], "spread_cm": 100 * t["spread"], "quality": t["quality"]}
    r = np.random.default_rng(0).permutation(np.flatnonzero(cut))

    def side(colors, size=0.5, wide=5.2):
        fig, a = plt.subplots(figsize=(wide, 8), layout="constrained")
        a.scatter(u[r, 0], h[r], c=colors, s=size, lw=0, rasterized=True)
        a.set(aspect="equal", xlabel="Metres from our tree", ylabel="Height above the ground (m)", xlim=(-6, 6), ylim=(-0.7, 31))
        return fig, a

    fig, a = side("#4a4a4a", 0.35)
    a.set_title(f"{cut.sum():,} points, no names, no trees", loc="left", fontsize=11)
    save(fig, "1_raw", "A slice, 3 m thick.\n")

    fig, a = side(np.array(CLASS)[cls[r]])
    a.set_title("Each point gets a class", loc="left", fontsize=11)
    a.legend(handles=[plt.Line2D([], [], marker="o", ls="", color=x, label=n) for x, n in zip(CLASS, ("Ground and low plants", "Trunk", "Live branches", "Bare branches"))], loc="upper left", fontsize=9, frameon=True, framealpha=0.95, edgecolor="none")
    save(fig, "2_classes", "The same slice, classes from the neural network.\n")

    # Seeds: the same calls as treemap.find_trees
    s = json.loads(RUNS.read_text())["methods"]["A"]["chosen"]
    rows, ids = seeds(d["xyz"], d["h"], d["pred"], *(s[x] for x in SEED))
    rows, ids, _ = split_seeds(d["xyz"], rows, ids, raw, d["pred"])
    p = d["xyz"][rows, :2] - c
    near = np.abs(p).max(axis=1) < 5
    mine = ids == k
    assert mine.any() and np.linalg.norm(p[mine].mean(axis=0)) < 0.3
    res |= {"seeds_in_plot": int(ids.max()), "seed_voxels": int(mine.sum()), "seeds_in_picture": len(np.unique(ids[near]))}
    fig, a = plt.subplots(figsize=(6, 6), layout="constrained")
    allstem = (d["pred"] == STEM) & (d["h"] >= SEED_H[0]) & (d["h"] <= SEED_H[1])
    z = d["xyz"][allstem, :2] - c
    a.scatter(z[:, 0], z[:, 1], s=5, c="#d4d4d4", lw=0)
    a.scatter(p[~mine, 0], p[~mine, 1], s=5, c="#8a8a8a", lw=0)
    a.scatter(p[mine, 0], p[mine, 1], s=7, c=OURS, lw=0)
    for i in np.unique(ids[near]):
        m = p[ids == i].mean(axis=0)
        if np.abs(m).max() < 4.6:
            a.annotate("our tree" if i == k else "seed", m, xytext=(0, 11), textcoords="offset points", ha="center", fontsize=10 if i == k else 8, color=OURS if i == k else SOFT, weight="bold" if i == k else None)
    a.set(aspect="equal", xlim=(-5, 5), ylim=(-5, 5), xlabel="Metres east", ylabel="Metres north")
    a.set_title("Trunk points at 1–3 m height, from above", loc="left", fontsize=11)
    save(fig, "3_seed", "Each group of trunk points is the seed of one tree.\n")

    col = np.full(len(r), "#d4d4d4", dtype=object)
    col[tree[r] == 0] = "#efefef"
    col[tree[r] == k] = OURS
    fig, a = side(list(col))
    a.set_title(f"{res['tree_points']:,} points belong to our tree", loc="left", fontsize=11)
    a.annotate("", (2.9, 0), (2.9, t["height"]), arrowprops=dict(arrowstyle="<->", color=INK))
    a.text(3.05, t["height"] / 2, f"{t['height']:.1f} m", fontsize=10, bbox=dict(fc="white", ec="none", pad=1))
    save(fig, "4_tree", "The same slice. Blue = our tree, grey = other trees and ground.\n")

    def trunk(xyz, hh, seed):
        """The frozen circle method, and the picture data."""
        e = dbh(xyz[:, :2], hh, np.random.default_rng(seed))
        return e

    m = (tree == k) & (cls == STEM) & (h >= SLAB[0]) & (h <= SLAB[1])
    e = trunk(raw["xyz"][m], h[m], k)
    assert abs(e["dbh"] - t["dbh"]) < 1e-9 and e["n"] == t["n"]
    fig, a = plt.subplots(figsize=(6, 6), layout="constrained")
    a.scatter(*(100 * u[m]).T, s=22, c=OURS, lw=0, label=f"{m.sum()} laser points")
    circle(a, (100 * (e["x"] - c[0]), 100 * (e["y"] - c[1]), 50 * t["dbh"]), INK)
    a.set(aspect="equal", xlim=(-24, 24), ylim=(-24, 24), xlabel="Centimetres", ylabel="Centimetres")
    a.set_title(f"DBH from the laser: {100 * t['dbh']:.1f} cm. By hand in the field: {100 * q['field']:.1f} cm", loc="left", fontsize=11)
    save(fig, "5_circle", f"The trunk from above, {m.sum()} points at 1.0–1.6 m height. Circle = measured diameter.\n")

    # Visit 2: the same random move and the same call as in repeat.py
    V = json.loads(MAPS.read_text())
    A, B = (V[v][PLOT]["trees"] for v in ("v1_100", "v2_100"))
    a1, b = (np.array([[x["x"], x["y"]] for x in X]) for X in (A, B))
    rng = np.random.default_rng([9, 0])
    cc, w, shift = b.mean(axis=0), rng.uniform(-np.pi, np.pi), rng.uniform(-3.5, 3.5, 2)
    moved = (b - cc) @ rotation(w).T + cc + shift
    L = locate(moved, Map(a1), rng)
    back = moved @ L["R"].T + L["t"]
    P = {int(i): int(j) for i, j in pairs(back, Map(a1), PAIR)}
    i1, i2 = (next(i for i, x in enumerate(X) if x["k"] == n) for X, n in zip((A, B), q["tree"]))
    assert L["sure"] and P[i2] == i1
    res["visit2"] = {"turn_deg": float(np.degrees(w)), "shift_m": float(np.linalg.norm(shift)), "trunks_in_visit_2": len(B), "trunks_that_fit": L["on"], "best_other_place": L["other"], "pairs": len(P),
                     "gap_cm": 100 * q["gap"], "dbh_cm": [100 * x for x in q["dbh"]], "height": q["height"], "crown": q["crown"], "trunk_points": [A[i1]["n"], B[i2]["n"]], "quality": q["quality"]}
    fig, ax = plt.subplots(1, 2, figsize=(11, 5.9), layout="constrained", sharex=True, sharey=True)
    o = a1.mean(axis=0)
    for a, X, i, title in ((ax[0], moved, i2, "Before: visit 2 is moved and turned"), (ax[1], back, i2, f"After: {len(P)} of {len(A)} trunks of visit 1 found again")):
        a.scatter(*(a1 - o).T, s=60, fc="none", ec="#8a8a8a", lw=1.3, label="Trunk in visit 1 (the map)")
        a.scatter(*(X - o).T, s=13, c=V2, lw=0, label="Trunk in visit 2")
        a.scatter(*(X[i] - o), s=75, c=V2, ec=INK, lw=1.3, zorder=4, label="Our tree in visit 2")
        a.scatter(*(a1[i1] - o), s=190, fc="none", ec=OURS, lw=2.5, zorder=5, label="Our tree in visit 1")
        a.set(aspect="equal", xlabel="Metres")
        a.set_title(title, loc="left", fontsize=11)
    ax[0].set_ylabel("Metres")
    fig.legend(*ax[0].get_legend_handles_labels(), loc="outside upper center", ncol=4, frameon=False)
    save(fig, "6_match")

    fig, ax = plt.subplots(1, 2, figsize=(10.5, 5.4), layout="constrained", sharex=True, sharey=True)
    for a, v, color, n, rec in zip(ax, ("v1_100", "v2_100"), (OURS, V2), (1, 2), (A[i1], B[i2])):
        z = np.load(KEEP / f"{v}.npz")
        e = trunk(z["xyz"], z["h"], rec["k"])
        assert abs(e["dbh"] - rec["dbh"]) < 1e-9 and e["n"] == rec["n"]
        g = 100 * (z["xyz"][:, :2] - [rec["x"], rec["y"]])
        a.scatter(*g.T, s=24, c=color, lw=0)
        circle(a, (0, 0, 50 * rec["dbh"]), INK)
        a.set(aspect="equal", xlim=(-24, 24), ylim=(-24, 24), xlabel="Centimetres")
        a.set_title(f"Visit {n}: {100 * rec['dbh']:.1f} cm, from {rec['n']} points", loc="left", fontsize=11)
    ax[0].set_ylabel("Centimetres")
    save(fig, "7_two_visits", "The same trunk from above, on the same day. Nothing grew in between.\n")
    (RESULTS_DIR / "example_tree.json").write_text(json.dumps(res, indent=1, default=lambda v: v.item()) + "\n")
    print(json.dumps(res, default=lambda v: v.item()))


if __name__ == "__main__":
    {"visits": visits, "keep": lambda: keep(sys.argv[2])}.get((sys.argv[1:] or [""])[0], main)()
