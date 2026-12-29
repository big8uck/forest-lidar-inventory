"""Step 4c: fill src/measurements_template.md and draw the figures. Writes results/measurements.md.

Usage: .venv/bin/python src/report_measurements.py
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from circles import SLAB, dbh
from measure import OUT as MEASURED
from pointio import RESULTS_DIR
from report_segmentation import table
from render_trees import INK, INK2, FIG, bare
from run_trees import total
from split_trunks import OUT as SPLIT, load_raw
from tune_circles import BAD_FIELD, train_trees

COLS = ["NIBIO", "CULS", "SCION", "RMIT", "TUWIEN"]
BLUE, RED = "#257de0", "#ec4647"
KIND = {"predicted": "predicted", "true_tree": "true tree, predicted stem class", "labelled": "best case (all labels true)"}


def frame(records: list[dict] | None = None) -> pd.DataFrame:
    rows = []
    for r in json.loads(MEASURED.read_text()) if records is None else records:
        row = {"c": r["plot"].split("__")[0], "plot": r["plot"], "id": r["id"], "field": 100 * r["field"], "found": r["predicted"] is not None}
        for k in KIND:
            for q, v in (r[k] or {}).items():
                row[f"{k}.{q}"] = 100 * v if q == "dbh" else v
        rows.append(row)
    return pd.DataFrame(rows)


def err(a, b) -> list[float]:
    """n, bias, RMSE, relative RMSE in % of the mean reference value."""
    e = (a - b).dropna()
    if len(e) == 0:
        return [0, np.nan, np.nan, np.nan]
    rmse = float(np.sqrt((e ** 2).mean()))
    return [len(e), float(e.mean()), rmse, 100 * rmse / float(b[e.index].mean())]


def fmt(v, d=1):
    return "–" if isinstance(v, float) and np.isnan(v) else f"{v:.{d}f}" if isinstance(v, float) else str(v)


def parts(D):
    """(name, rows): every collection, then pooled without and with TUWIEN."""
    return [*[(c, D[D.c == c]) for c in COLS], (f"**Pooled without {BAD_FIELD}**", D[D.c != BAD_FIELD]), ("**Pooled, all**", D)]


def scatter(D, part="validation", file="dbh_scatter.png") -> None:
    cols = [c for c in COLS if D[(D.c == c)].field.notna().any()]
    fig, ax = plt.subplots(2, len(cols), figsize=(13, 8.2), sharex=True, sharey=True)
    for a, k, name in zip(ax, ("predicted", "labelled"), ("Predicted trees", "Best case: true labels")):
        for b, c in zip(a, cols):
            G = D[(D.c == c) & D.field.notna()]
            b.plot([0, 90], [0, 90], color=INK2, lw=1)
            for why, face in (("slices", BLUE), ("slab", "white")):
                g = G[G[f"{k}.why"] == why]
                for x, v in g.loc[g[f"{k}.dbh"] > 90, ["field", f"{k}.dbh"]].to_numpy():   # outside the axes: arrow with the value
                    b.annotate(f"{v:.0f} cm", (x, 90), (x + 5, 78), fontsize=8, color=INK, arrowprops={"arrowstyle": "->", "color": BLUE})
                b.plot(g.field, g[f"{k}.dbh"], "o", ms=6.5, mfc=face, mec=BLUE if face == "white" else "white", mew=1.2 if face == "white" else 0.8)
            n, bias, rmse, _ = err(G[f"{k}.dbh"], G.field)
            b.set_title(f"{c}: {n} of {len(G)} trees\n" + (f"bias {bias:+.1f} cm, RMSE {rmse:.1f} cm" if n else "no DBH measured"), loc="left", fontsize=10, color=INK)
            bare(b, "", "")
            b.grid(color="#eeeeee", lw=0.8)
            b.set_axisbelow(True)
            b.set_aspect("equal")
            b.set(xlim=(0, 90), ylim=(0, 90), xticks=range(0, 91, 30), yticks=range(0, 91, 30))
        a[0].set_ylabel(f"{name}\nDBH from the scan (cm)", color=INK2)
    for b in ax[1]:
        b.set_xlabel("field DBH (cm)", color=INK2)
    fig.suptitle(f"DBH from the scan against field DBH, {part} trees", x=0.06, ha="left", fontsize=13, color=INK)
    fig.legend(handles=[Line2D([], [], ls="", marker="o", mfc=BLUE, mec="white", ms=8, label="Median of 2 or more slices"),
                        Line2D([], [], ls="", marker="o", mfc="white", mec=BLUE, ms=7, label="Only one circle for the whole 1.0–1.6 m (weaker)"),
                        Line2D([], [], color=INK2, lw=1, label="1:1 line (perfect)")], ncol=3, frameon=False, loc="lower left",
               bbox_to_anchor=(0.05, 0), labelcolor=INK)
    fig.tight_layout(rect=(0, 0.05, 1, 0.98), h_pad=2.5)
    fig.savefig(FIG / file, dpi=120)


def sections(D) -> None:
    """Three trunks from above: raw points with true stem label, fitted circle, field DBH."""
    pick = [("NIBIO__plot_16", None, "Many points: good"), ("SCION__plot_39", 33, "Few, scattered points: too thick"), ("TUWIEN__train", 106, "Clear circle, larger field value")]
    fig, ax = plt.subplots(1, 3, figsize=(13, 5.2))
    th = np.linspace(0, 2 * np.pi, 100)
    for a, (plot, tid, text) in zip(ax, pick):
        G = D[(D["plot"] == plot) & D.field.notna()]
        if tid is None:   # the NIBIO tree with the most trunk points among those with an error below 5 %
            G = G[(G["labelled.dbh"] - G.field).abs() < 0.05 * G.field]
            tid = int(G.loc[G["labelled.n"].idxmax(), "id"])
        g = G[G.id == tid].iloc[0]
        raw = load_raw(plot)
        m = (raw["tree"] == tid) & (raw["cls"] == 4) & (raw["h"] >= SLAB[0]) & (raw["h"] <= SLAB[1])
        o = np.array([g["labelled.x"], g["labelled.y"]])
        a.plot(*(100 * (raw["xyz"][m, :2] - o)).T, "o", ms=4, color=INK2, mec="white", mew=0.4)
        for r, c, ls in ((g["labelled.dbh"] / 2, BLUE, "-"), (g.field / 2, RED, "--")):
            a.plot(r * np.cos(th), r * np.sin(th), color=c, lw=2, ls=ls)
        a.set_aspect("equal")
        a.set(xlim=(-50, 50), ylim=(-50, 50))
        a.set_title(f"{plot.split('__')[0]} tree {tid}: {text}\nscan {g['labelled.dbh']:.0f} cm, field {g.field:.0f} cm, {int(m.sum())} points", loc="left", fontsize=10, color=INK)
        bare(a, "cm", "")
    fig.legend(handles=[Line2D([], [], ls="", marker="o", color=INK2, ms=5, label="Raw trunk points, 1.0–1.6 m"), Line2D([], [], color=BLUE, lw=2, label="Fitted DBH"),
                        Line2D([], [], color=RED, lw=2, ls="--", label="Field DBH (drawn around the same centre)")], ncol=3, frameon=False, loc="lower left", bbox_to_anchor=(0.04, 0), labelcolor=INK)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(FIG / "trunk_sections.png", dpi=120)


def tuwien_ratio(D) -> tuple[int, float, float, int, float]:
    """Scan DBH / field DBH for clear circles only (arc >= 180 degrees, 4 or more slices). Training trees, then validation."""
    r = []
    for t in train_trees():
        if t["plot"].startswith(BAD_FIELD) and np.isfinite(t["field"]):
            k = dbh(t["xy"], t["h"], np.random.default_rng(t["id"]))
            if k["slices"] >= 4 and k["arc"] >= 180:
                r.append(k["dbh"] / t["field"])
    v = D[(D.c == BAD_FIELD) & (D["labelled.slices"] >= 4) & (D["labelled.arc"] >= 180)]
    return len(r), float(np.median(r)), float(np.std(r)), len(v), float((v["labelled.dbh"] / v.field).median())


def main() -> None:
    D, S = frame(), json.loads(SPLIT.read_text())
    T_ = json.loads((RESULTS_DIR / "circle_tuning.json").read_text())
    names = list(S)
    tot = lambda key, b, c="": total([S[n][key][b] for n in names if n.startswith(c)])
    ab = [[c, tot("held_out", "before", c)["true"], *[tot("held_out", b, c)[k] for b in ("before", "after") for k in ("tp", "false", "f1")]] for c in COLS]
    ab.append(["**Pooled**", tot("held_out", "before")["true"], *[tot("held_out", b)[k] for b in ("before", "after") for k in ("tp", "false", "f1")]])

    F = D[D.field.notna()]
    field = [[n, len(g), len(g[g.found]), f"{g['predicted.dbh'].notna().sum()} ({100 * g['predicted.dbh'].notna().mean():.0f} %)" if len(g) else "–",
              *[fmt(v) for v in err(g["predicted.dbh"], g.field)[1:]]] for n, g in parts(F)]
    best = [[n, f"{g['labelled.dbh'].notna().sum()} ({100 * g['labelled.dbh'].notna().mean():.0f} %)" if len(g) else "–",
             *[fmt(v) for v in err(g["labelled.dbh"], g.field)[1:]]] for n, g in parts(F)]
    both = lambda g: g[g["predicted.dbh"].notna() & g["labelled.dbh"].notna()]
    same = [[n, len(both(g)), *[fmt(err(both(g)[f"{k}.dbh"], both(g).field)[i]) for k in ("predicted", "labelled") for i in (1, 2)]] for n, g in parts(F)]
    dp = [[n, *[fmt(v) for v in err(g["predicted.dbh"], g["labelled.dbh"])]] for n, g in parts(D)]
    shp = lambda q: [[n, *[fmt(v, 2) for v in err(g[f"predicted.{q}"], g[f"labelled.{q}"])]] for n, g in parts(D)]

    def reason(g):
        w = g["predicted.why"]
        return [len(g), int((~g.found).sum()), *[int((w == k).sum()) for k in ("too few points", "no good circle", "slab", "slices")]]
    N = F[F.c != BAD_FIELD]
    ok = lambda g, k: float(((g[f"{k}.dbh"] - g.field).abs() <= 0.1 * g.field).mean())
    pts = []
    for a, b, name in ((0, 20, "below 20"), (20, 50, "20–49"), (50, 1e9, "50 or more")):
        g = N[(N["labelled.n"] >= a) & (N["labelled.n"] < b)]
        n, bias, rmse, rel = err(g["labelled.dbh"], g.field)
        pts.append([name, len(g), f"{n} ({100 * n / len(g):.0f} %)", fmt(bias), fmt(rmse), fmt(rel), f"{100 * ok(g, 'labelled'):.0f} %"])
    lean = []
    for a, b, name in ((0, 5, "below 5°"), (5, 10, "5–10°"), (10, 90, "10° or more")):
        g = N[(N["labelled.lean"] >= a) & (N["labelled.lean"] < b) & (N["labelled.dbh"].notna())]
        lean.append([name, len(g), f"{g['labelled.n'].median():.0f}", *[fmt(v) for v in err(g["labelled.dbh"], g.field)[1:]]])
    kind = [[n, *[fmt(v) for v in err(N[N["predicted.why"] == k]["predicted.dbh"], N[N["predicted.why"] == k].field)]]
            for k, n in (("slices", "median of 2 or more slices"), ("slab", "one circle for 1.0–1.6 m"))]
    diff = (D["predicted.dbh"] - D["labelled.dbh"]).abs()
    tr = tuwien_ratio(D)
    P, L = err(N["predicted.dbh"], N.field), err(N["labelled.dbh"], N.field)
    c1 = T_["best"]["dbh"]["dbh"]
    nib, cul, sci = (err(F[F.c == c]["predicted.dbh"], F[F.c == c].field) for c in ("NIBIO", "CULS", "SCION"))
    v, w = both(N), both(F)
    V = {"n": len(D), "f0": tot("held_out", "before")["f1"], "f1": tot("held_out", "after")["f1"], "c0": tot("chosen", "before")["f1"], "c1": tot("chosen", "after")["f1"],
         "tp0": tot("held_out", "before")["tp"], "tp1": tot("held_out", "after")["tp"], "fp0": tot("held_out", "before")["false"], "fp1": tot("held_out", "after")["false"],
         "splits": sum(len(S[n]["held_out"]["splits"]) for n in names),
         "nf": len(F), "nn": len(N), "nm": P[0], "pm": 100 * P[0] / len(N), "bias": P[1], "rmse": P[2], "rel": P[3], "lrmse": L[2], "nl": L[0],
         "nib_rmse": nib[2], "nib_rel": nib[3], "cul_rmse": cul[2], "sci_rmse": sci[2], "sci_bias": sci[1], "sci_m": sci[0], "sci_n": len(F[F.c == "SCION"]),
         "same_p": err(v["predicted.dbh"], v.field)[2], "same_l": err(v["labelled.dbh"], v.field)[2], "same_n": len(v), "ndiff": int((diff > 2).sum()), "nboth": int(diff.notna().sum()),
         "tr_n": tr[0], "tr_r": tr[1], "tr_s": tr[2], "tv_n": tr[3], "tv_r": tr[4],
         "h_rmse": err(D["predicted.height"], D["labelled.height"])[2], "h_med": float((D["predicted.height"] - D["labelled.height"]).abs().median()),
         "cr_rmse": err(D["predicted.crown"], D["labelled.crown"])[2], "cr_rel": err(D["predicted.crown"], D["labelled.crown"])[3],
         "h_big": int(((D["predicted.height"] - D["labelled.height"]).abs() > 1).sum()), "nfound": int(D.found.sum()),
         "top": float((D["labelled.top"] - D["labelled.height"]).median()), "ext": err(D["predicted.crown_extent"], D["labelled.crown_extent"])[2],
         "tn": T_["trees"], "tg": len(T_["grid"]), "tm": 100 * c1["mean"]["measured"], "tr1": c1["mean"]["rmse_cm"],
         "pf": 100 * T_["best"]["split"]["pairs_found"], "fs": 100 * T_["best"]["split"]["false_split"]}
    X = {"ab": table(["collection", "true trees", "before: found", "false", "F1", "after: found", "false", "F1"], ab),
         "field": table(["collection", "trees with field DBH", "found", "found and DBH measured", "bias (cm)", "RMSE (cm)", "relative RMSE (%)"], field),
         "best": table(["collection", "DBH measured", "bias (cm)", "RMSE (cm)", "relative RMSE (%)"], best),
         "same": table(["collection", "trees with both", "predicted: bias (cm)", "RMSE (cm)", "best case: bias (cm)", "RMSE (cm)"], same),
         "dp": table(["collection", "trees", "bias (cm)", "RMSE (cm)", "relative RMSE (%)"], dp),
         "height": table(["collection", "trees", "bias (m)", "RMSE (m)", "relative RMSE (%)"], shp("height")),
         "crown": table(["collection", "trees", "bias (m)", "RMSE (m)", "relative RMSE (%)"], shp("crown")),
         "why": table(["collection", "true trees", "tree not found", "too few trunk points", "no good circle", "DBH from one circle", "DBH from slices"],
                      [[n, *reason(g)] for n, g in parts(D)]),
         "pts": table(["true trunk points at 1.0–1.6 m", "trees", "DBH measured", "bias (cm)", "RMSE (cm)", "relative RMSE (%)", "within 10 % of field"], pts),
         "lean": table(["fitted lean", "trees", "trunk points (median)", "bias (cm)", "RMSE (cm)", "relative RMSE (%)"], lean),
         "kind": table(["how the DBH was made", "trees", "bias (cm)", "RMSE (cm)", "relative RMSE (%)"], kind)}
    scatter(D)
    sections(D)
    text = (Path(__file__).parent / "measurements_template.md").read_text()
    (RESULTS_DIR / "measurements.md").write_text(text.format(**X, **V))


if __name__ == "__main__":
    main()
