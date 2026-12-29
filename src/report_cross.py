"""Step 5: fill src/cross_region_template.md and draw the figure. Writes results/cross_region.md.

Usage: .venv/bin/python src/report_cross.py
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

from circles import SLAB
from collection_facts import OUT as FACTS
from cross_region import OUT as CROSS
from measure import OUT as MEASURED
from pointio import RESULTS_DIR
from render_trees import FIG, INK, INK2
from report_measurements import COLS, fmt
from report_segmentation import table
from rfcommon import IGNORE, MERGED, collection, files, metrics, miou, rows_of
from run_trees import load, total
from split_trunks import OUT as SPLIT
from train_rf import RUNS as RF_RUNS
from tune_circles import BAD_FIELD

BLUE, ORANGE = "#257de0", "#f47230"
FOREST = {"NIBIO": "Norway, spruce", "CULS": "Czech Republic, Scots pine, all of one age", "SCION": "New Zealand, planted radiata pine",
          "RMIT": "Australia, dry eucalypt", "TUWIEN": "Austria, mixed river forest, scanned without leaves"}


def breast_recall(name: str) -> np.ndarray:
    """(correct stem voxels, true stem voxels) at 1.0-1.6 m with the in-region model, not smoothed."""
    d = load(name)
    m = (d["label"] == 1) & (d["h"] >= SLAB[0]) & (d["h"] < SLAB[1])
    return np.array([(d["pred"][m] == 1).sum(), m.sum()])


def dbh_row(L: list[dict], ref: str, only=None) -> list:
    """share measured, bias, RMSE (cm) against 'field' or the DBH from true labels."""
    r = np.array([x["field"] if ref == "field" else x["labelled"]["dbh"] for x in L], float)
    p = np.array([x["predicted"]["dbh"] if x["predicted"] else np.nan for x in L], float)
    if only is not None:
        p = np.where(only, p, np.nan)
    has = np.isfinite(r)
    e = 100 * (p - r)[has & np.isfinite(p)]
    if not has.any():
        return ["–", "–", "–"]
    n = has.sum()
    return [f"{len(e)} of {n} ({100 * len(e) / n:.0f} %)", fmt(float(e.mean())), fmt(float(np.sqrt((e ** 2).mean())))]


def training_share() -> dict:
    """Share of each collection in the training voxels, mean over the 4 classes (= share of the balanced sample)."""
    n = {c: np.zeros(4) for c in COLS}
    for p in files():
        r = rows_of(p)
        y = r["y4"][~(r["val"] | r["buffer"]) & (r["y4"] != IGNORE)]
        n[collection(p)] += np.bincount(y, minlength=4)
    t = sum(n.values())
    return {c: float((v / t).mean()) for c, v in n.items()}


def figure(D: dict) -> None:
    fig, ax = plt.subplots(1, 3, figsize=(13, 4.2), sharey=True)
    y = np.arange(len(COLS))[::-1]
    for a, (key, name) in zip(ax, (("miou", "Classes: mIoU"), ("stem", "Classes: stem IoU"), ("f1", "Trees: F1"))):
        i, x = (np.array([D[c][w][key] for c in COLS]) for w in ("in", "cross"))
        a.hlines(y, np.minimum(i, x), np.maximum(i, x), color="#cccccc", lw=3, zorder=1)
        a.plot(i, y, "o", ms=10, mfc="white", mec=BLUE, mew=2, zorder=3)
        a.plot(x, y, "o", ms=7, mfc=ORANGE, mec="white", mew=0.8, zorder=4)
        for k in range(len(COLS)):
            a.text(1.03, y[k], f"{i[k]:.2f} → {x[k]:.2f}", va="center", fontsize=9.5, color=INK, transform=a.get_yaxis_transform())
        a.set(xlim=(0, 1.03), ylim=(-0.5, 4.5), xticks=(0, 0.25, 0.5, 0.75, 1), yticks=y)
        a.set_yticklabels(COLS)
        a.set_title(name, loc="left", fontsize=11, color=INK)
        a.tick_params(colors=INK2, length=0)
        a.grid(axis="x", color="#eeeeee", lw=0.8)
        a.set_axisbelow(True)
        for s in a.spines.values():
            s.set_visible(False)
    fig.suptitle("Scores with and without training plots from the same collection (validation)", x=0.02, ha="left", fontsize=13, color=INK)
    fig.legend(handles=[Line2D([], [], ls="", marker="o", ms=10, mfc="white", mec=BLUE, mew=2, label="In-region: the collection is in the training data"),
                        Line2D([], [], ls="", marker="o", ms=8, mfc=ORANGE, mec="white", label="Cross-region: trained on the other four collections")],
               ncol=2, frameon=False, loc="lower left", bbox_to_anchor=(0.02, 0), labelcolor=INK)
    fig.tight_layout(rect=(0, 0.08, 1, 1), w_pad=2.5)
    fig.savefig(FIG / "cross_region.png", dpi=120)


def main() -> None:
    X, S, F = (json.loads(p.read_text()) for p in (CROSS, SPLIT, FACTS))
    old = json.loads(RF_RUNS.read_text())
    old = old[f"smooth_{old['selected']['radius']:.2f}"]["cm"]
    M = {}
    for r in json.loads(MEASURED.read_text()):
        M.setdefault(r["plot"], []).append(r)
    D, L = {}, {}
    for c in COLS:
        P = X[c]["plots"]
        cm = {"in": np.array(old[c]), "cross": sum(np.array(p["cm"]) for p in P.values())}
        t = {"in": total([S[n]["held_out"]["after"] for n in P]), "cross": total([p["held_out"] for p in P.values()])}
        L[c] = {"in": [r for n in P for r in M[n]], "cross": [r for p in P.values() for r in p["measured"]]}
        a, b = (np.array([r["predicted"] is not None for r in L[c][w]]) for w in ("in", "cross"))
        bi = sum(breast_recall(n) for n in P)
        bx = sum(np.array(p["cm_breast"]) for p in P.values())
        D[c] = {w: {"cm": cm[w], "miou": miou(cm[w]), "iou": metrics(cm[w], MERGED).IoU.tolist(), "stem": float(metrics(cm[w], MERGED).IoU["Stem"]), **t[w]} for w in cm}
        D[c] |= {"gained": int((~a & b).sum()), "lost": int((a & ~b).sum()), "breast": (bi[0] / bi[1], bx[1, 1] / bx[1].sum()),
                 "final": (total([S[n]["chosen"]["after"] for n in P])["f1"], total([p["chosen"] for p in P.values()])["f1"])}
    pool = {w: {"cm": sum(D[c][w]["cm"] for c in COLS), **total([{"match": [1 if r["predicted"] else 0 for r in L[c][w]], "iou": [r["iou"] for r in L[c][w]],
                                                                 "false": D[c][w]["false"]} for c in COLS])} for w in ("in", "cross")}
    pair = lambda f, d=3: [f("in"), f("cross")] + [f"{f('cross') - f('in'):+.{d}f}"]
    seg = [[c, *pair(lambda w: D[c][w]["miou"]), *pair(lambda w: D[c][w]["stem"])] for c in COLS]
    pst = lambda w: float(metrics(pool[w]["cm"], MERGED).IoU["Stem"])
    seg.append(["**Pooled**", *pair(lambda w: miou(pool[w]["cm"])), *pair(pst)])
    cls = [[c, *[f"{D[c]['in']['iou'][k]:.2f} → {D[c]['cross']['iou'][k]:.2f}" for k in range(4)]] for c in COLS]
    row = lambda n, a, b, g, l: [n, a["true"], *[v for k in ("precision", "recall", "f1") for v in (a[k], b[k])], g, l]
    trees = [row(c, D[c]["in"], D[c]["cross"], D[c]["gained"], D[c]["lost"]) for c in COLS]
    trees.append(row("**Pooled**", pool["in"], pool["cross"], sum(D[c]["gained"] for c in COLS), sum(D[c]["lost"] for c in COLS)))
    join = lambda cs, w: [r for c in cs for r in L[c][w]]
    G = [*[(c, [c]) for c in COLS if c not in ("RMIT", BAD_FIELD)], (f"**Pooled without {BAD_FIELD}** (headline)", [c for c in COLS if c != BAD_FIELD]), (BAD_FIELD, [BAD_FIELD])]
    dbh = [[n, *[v for w in ("in", "cross") for v in dbh_row(join(cs, w), "field")]] for n, cs in G]
    ok = lambda r: r["predicted"] is not None and np.isfinite(r["predicted"]["dbh"])
    same = []
    for n, cs in G:
        both = np.array([ok(a) and ok(b) for a, b in zip(join(cs, "in"), join(cs, "cross"))])
        a, b = (dbh_row(join(cs, w), "field", both) for w in ("in", "cross"))
        same.append([n, a[0].split(" ")[0], *a[1:], *b[1:]])
    share = training_share()
    facts = [[c, FOREST[c], f"{F[c]['density']:,.0f}", f"{100 * share[c]:.0f} %", F[c]["trees"], f"{F[c]['height_median']:.0f}", f"{F[c]['trunk_points_median']:.0f}",
              f"{100 * D[c]['breast'][0]:.0f} % → {100 * D[c]['breast'][1]:.0f} %"] for c in COLS]
    lw = {c: [100 * D[c][w]["cm"][2, 3] / D[c][w]["cm"][2].sum() for w in ("in", "cross")] for c in COLS}
    fd = lambda w: dbh_row(join([c for c in COLS if c != BAD_FIELD], w), "field")
    V = {"mi": miou(pool["in"]["cm"]), "mx": miou(pool["cross"]["cm"]), "fi": pool["in"]["f1"], "fx": pool["cross"]["f1"], "tp_i": pool["in"]["tp"], "tp_x": pool["cross"]["tp"],
         "n": pool["in"]["true"], "di": fd("in"), "dx": fd("cross"), "nib": 100 * share["NIBIO"], "D": D, "lw": lw,
         "lo": min(D[c]["in"]["miou"] for c in COLS), "hi": max(D[c]["in"]["miou"] for c in COLS), "drop": max(D[c]["in"]["miou"] - D[c]["cross"]["miou"] for c in COLS)}
    T = {"facts": table(["collection", "forest", "points per m²", "share of the normal training sample", "scored trees", "median height (m)", "trunk points per tree at 1.0–1.6 m (median)",
                         "stem recall at 1.0–1.6 m: in → cross"], facts),
         "seg": table(["collection", "mIoU in-region", "cross-region", "change", "stem IoU in-region", "cross-region", "change"], seg),
         "cls": table(["collection", *[f"{m} IoU" for m in MERGED]], cls),
         "trees": table(["collection", "trees", "precision in", "cross", "recall in", "cross", "F1 in", "cross", "trees gained", "trees lost"], trees),
         "dbh": table(["collection", "in-region: measured", "bias (cm)", "RMSE (cm)", "cross-region: measured", "bias (cm)", "RMSE (cm)"], dbh),
         "same": table(["collection", "trees measured both times", "in-region: bias (cm)", "RMSE (cm)", "cross-region: bias (cm)", "RMSE (cm)"], same)}
    figure(D)
    text = (Path(__file__).parent / "cross_region_template.md").read_text()
    (RESULTS_DIR / "cross_region.md").write_text(text.format(**T, **V))


if __name__ == "__main__":
    main()
