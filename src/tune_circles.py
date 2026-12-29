"""Step 4: fix the circle settings on TRAINING trees only. Validation is not touched.

Per training tree: true stem points + true tree number -> DBH, compared with the field DBH.
Per pair of real trunks moved close together: count the circles (must be 2).
Per single trunk: count the circles (must be 1).
Usage: .venv/bin/python src/tune_circles.py      Output: results/circle_tuning.json
"""

from __future__ import annotations

import itertools
import json

import numpy as np
from joblib import Parallel, delayed

from circles import Q, SLAB, dbh, find_circles
from pointio import RESULTS_DIR, find_data_dir, read_tree_table
from raw_points import RAW_DIR

# TUWIEN: the field DBH is about 1.6 times the scanned trunk, also for perfect circles. Not used here.
BAD_FIELD = "TUWIEN"
GRID = [dict(tol=t, min_points=n, min_arc=a, max_inside=i, max_rms=m) for t, n, a, i, m in
        itertools.product((0.02, 0.03, 0.04, 0.05), (10, 15, 25), (90, 120, 180), (0.15, 0.30), (0.02, 0.03))]


def field(name: str) -> dict[int, float]:
    """treeID -> field DBH in metres for one file, e.g. NIBIO__plot_16."""
    col, plot = name.split("__")
    t = read_tree_table(find_data_dir(), col)
    if "plotID" in t and plot.startswith("plot_"):
        t = t[t.plotID == int(plot.split("_")[1])]
    t = t[(t.treeID > 0) & (t.DBH > 0)]
    assert t.treeID.is_unique
    return dict(zip(t.treeID.astype(int), t.DBH / 100))


def train_trees() -> list[dict]:
    out = []
    for f in sorted(RAW_DIR.glob("*.train.npz")):
        name = f.name.removesuffix(".train.npz")
        dbh_f = field(name)
        with np.load(f) as d:
            m = (d["cls"] == 4) & (d["tree"] > 0) & (d["h"] >= SLAB[0]) & (d["h"] <= SLAB[1])
            xy, h, tree = d["xyz"][m, :2].astype(float), d["h"][m].astype(float), d["tree"][m]
        for i in np.unique(tree):
            k = tree == i
            out.append({"plot": name, "id": int(i), "xy": xy[k], "h": h[k], "field": dbh_f.get(int(i), np.nan)})
    return out


def make_pairs(T: list[dict], n=150) -> list[tuple[np.ndarray, np.ndarray]]:
    """Two real trunks of the same collection, moved until 10-30 cm of air is between them.
    (Only a few real trunks stand that close in the training plots.)"""
    rng, out = np.random.default_rng(0), []
    ok = [t for t in T if len(t["h"]) >= 25 and np.isfinite(t["field"]) and not t["plot"].startswith(BAD_FIELD)]
    while len(out) < n:
        a = ok[rng.integers(len(ok))]
        b = ok[rng.integers(len(ok))]
        if a is b or a["plot"][:4] != b["plot"][:4]:
            continue
        w = rng.uniform(0, 2 * np.pi)
        step = (a["field"] / 2 + b["field"] / 2 + rng.uniform(0.1, 0.3)) * np.array([np.cos(w), np.sin(w)])
        out.append((np.vstack([a["xy"] - np.median(a["xy"], axis=0), b["xy"] - np.median(b["xy"], axis=0) + step]), np.r_[a["h"], b["h"]]))
    return out


def run(q: dict, T: list[dict], P) -> dict:
    est = [dbh(t["xy"], t["h"], np.random.default_rng(0), q) for t in T]
    n1 = [len(find_circles(t["xy"], t["h"], np.random.default_rng(0), q)) for t in T]
    n2 = [len(find_circles(xy, h, np.random.default_rng(0), q)) for xy, h in P]
    return {"q": q, "dbh": [e["dbh"] for e in est], "why": [e["why"] for e in est], "slab": [e.get("slab", np.nan) for e in est],
            "single": n1, "pair": n2}


def summary(r: dict, T: list[dict]) -> dict:
    f, d = np.array([t["field"] for t in T]), np.array(r["dbh"])
    col = np.array([t["plot"].split("__")[0] for t in T])
    has = np.isfinite(f)
    s = {}
    for c in [*np.unique(col), "all"]:
        m = has & ((col == c) | (c == "all"))
        e = (d - f)[m]
        e = e[np.isfinite(e)]
        s[c] = {"trees": int(m.sum()), "measured": len(e) / m.sum(), "bias_cm": 100 * e.mean(), "rmse_cm": 100 * np.sqrt((e ** 2).mean()),
                "within_10pct": float((np.abs(d - f)[m] <= 0.1 * f[m]).mean())}   # an unmeasured tree counts as not good
    one, two = np.array(r["single"]), np.array(r["pair"])
    s["mean"] = {k: float(np.mean([v[k] for c, v in s.items() if c not in ("all", BAD_FIELD)])) for k in s["all"]}
    return {**r["q"], "false_split": float((one >= 2).mean()), "pairs_found": float((two == 2).mean()), "pairs_over": float((two > 2).mean()), "dbh": s}


def main() -> None:
    T = train_trees()
    P = make_pairs(T)
    print(len(T), "trees with stem points at breast height;", sum(np.isfinite(t["field"]) for t in T), "with field DBH", flush=True)
    S = [summary(r, T) for r in Parallel(n_jobs=6)(delayed(run)(q, T, P) for q in GRID)]
    # Rules fixed before the scores were seen. DBH: most trees within 10 % of the field value (a tree without a DBH counts
    # as wrong), mean over the four collections. Split: pairs separated minus single trunks split by mistake.
    best = {"dbh": max(S, key=lambda s: s["dbh"]["mean"]["within_10pct"]), "split": max(S, key=lambda s: s["pairs_found"] - s["pairs_over"] - s["false_split"])}
    (RESULTS_DIR / "circle_tuning.json").write_text(json.dumps(
        {"trees": len(T), "pairs": len(P), "chosen": {k: {n: v[n] for n in Q} for k, v in best.items()}, "best": best, "grid": S}) + "\n")
    for k in best:
        print(k, "best 8:")
        for s in sorted(S, key=lambda s: -(s["dbh"]["mean"]["within_10pct"] if k == "dbh" else s["pairs_found"] - s["pairs_over"] - s["false_split"]))[:8]:
            a = s["dbh"]["mean"]
            print("  ", *(s[n] for n in Q), f"| measured {a['measured']:.2f} bias {a['bias_cm']:.1f} rmse {a['rmse_cm']:.1f} "
                  f"ok10 {a['within_10pct']:.2f} | false split {s['false_split']:.3f} pairs {s['pairs_found']:.2f} over {s['pairs_over']:.2f}")
    print(json.dumps(best["dbh"]["dbh"], indent=0))
    print("CIRCLES_OK")


if __name__ == "__main__":
    main()
