"""Synthetic change, step 2: the alarm limits (before the edited scans run), then the score of every edited scan.

  limits   results/change_limits.json from the two UNCHANGED visits. DBH, height and crown width: the 95 % limits of results/repeat.json.
           Two measures are new here, because the pipeline has no number for them. They only count points and change nothing in the pipeline:
             leaf   live-branch points of a tree, after / before (logarithm), minus the median of the plot (the scans differ in density)
             bush   share of the points below 2 m that are 0.3-2 m high and not trunk, per 2 m square; after minus before
  score    results/change_detection.json. Every edited visit 2 is moved and turned at random and found again with localise.py.

Usage: .venv/bin/python src/change_eval.py limits | score
"""

from __future__ import annotations

import json
import sys

import numpy as np

from change import BASE, EDITS, FOLDER, SQUARE_M
from localise import PAIR, Map, locate, pairs, rotation
from pointio import RESULTS_DIR

LIMITS, OUT = RESULTS_DIR / "change_limits.json", RESULTS_DIR / "change_detection.json"
PLOTS = ("NIBIO__plot_16", "NIBIO__plot_21")
MIN_LEAF, MIN_LOW = 1000, 500   # points needed in the "before" scan to judge leaves / bushes
KEYS = ("dbh", "height", "crown", "leaf")
xy = lambda T: np.array([[t["x"], t["y"]] for t in T])


def compare(variant: str) -> list[dict]:
    """One row per tree of the map (visit 1): what the edited scan says about it."""
    A, B, rows = (json.loads((FOLDER / f"{v}.json").read_text()) for v in ("v1", variant)), None, []
    A, B = A
    first = xy(A[PLOTS[0]]["trees"])
    for i, n in enumerate(PLOTS):
        a, b, truth = A[n]["trees"], B[n]["trees"], B[n]["truth"] or {}
        rng = np.random.default_rng([11, i])
        P, Q, M = xy(a), xy(b), Map(xy(a))
        c, w = Q.mean(axis=0), rng.uniform(-np.pi, np.pi)
        moved = (Q - c) @ rotation(w).T + c + rng.uniform(-3.5, 3.5, 2)
        r = locate(moved, M, rng)
        assert r["sure"], (variant, n)
        back = moved @ r["R"].T + r["t"]
        of = {int(j): int(k) for k, j in pairs(back, M, PAIR)}
        ratio = {j: np.log((b[k]["live"] + 1) / a[j]["live"]) for j, k in of.items() if a[j]["live"] >= MIN_LEAF}
        middle = np.median(list(ratio.values()))
        for j, s in enumerate(a):
            if i and np.linalg.norm(first - P[j], axis=1).min() < PAIR:
                continue   # the plots touch: a tree in both counts once
            t = b[of[j]] if j in of else None
            d = lambda k: None if t is None or s[k] is None or t[k] is None else t[k] - s[k]
            rows.append({"plot": n, "k": s["k"], "x": s["x"], "y": s["y"], "label": s["label_tree"], "changed": s["label_tree"] in truth.get("trees", []), "seen": t is not None,
                         "dbh": d("dbh"), "height": d("height"), "crown": d("crown"), "leaf": float(ratio[j] - middle) if j in ratio else None,
                         "after_k": t["k"] if t else None, "after_dbh": t["dbh"] if t else None, "off_cm": 100 * float(np.linalg.norm(back.mean(axis=0) - c))})
    return rows


def squares(variant: str) -> list[dict]:
    """One row per 2 m square with enough low points in both scans. Same coordinates: the place error of 4 cm is small here."""
    B = json.loads((FOLDER / f"{variant}.json").read_text())
    rows = []
    for n in PLOTS:
        S = []
        for v in ("v1", variant):
            with np.load(FOLDER / f"{v}.{n}.low.npz") as z:
                u, inv = np.unique(np.floor(z["xy"] / SQUARE_M).astype(int), axis=0, return_inverse=True)
                c = np.bincount(inv.ravel())
                S.append({tuple(k): (int(m), float(b / m)) for k, m, b in zip(u.tolist(), c, np.bincount(inv.ravel(), weights=z["bush"]))})
        t = B[n]["truth"] or {"squares": [], "removed": [], "low": []}
        T = {tuple(k): r / m for k, r, m in zip(t["squares"], t["removed"], t["low"])}
        for k in S[0].keys() & S[1].keys():
            if S[0][k][0] >= MIN_LOW and S[1][k][0] >= MIN_LOW:
                rows.append({"plot": n, "square": k, "before": S[0][k][1], "bush": S[1][k][1] - S[0][k][1], "true": T.get(k, 0.0), "changed": k in T})
    return rows


def limit(d) -> dict:
    d = np.array([v for v in d if v is not None])
    b, s = float(d.mean()), float(d.std(ddof=1))
    return {"n": len(d), "bias": b, "sd": s, "low": b - 1.96 * s, "high": b + 1.96 * s}


def limits() -> None:
    R, T, S = json.loads((RESULTS_DIR / "repeat.json").read_text()), compare("v2"), squares("v2")
    L = {k: {a: v / (100 if k == "dbh" else 1) for a, v in R[k]["all"].items() if a in ("bias", "sd", "low", "high")} | {"n": R[k]["all"]["n"]} for k in ("dbh", "height", "crown")}
    for k in L:   # the same pairs as in step 8c must give the same numbers
        assert abs(limit([t[k] for t in T])["sd"] - L[k]["sd"]) < 1e-9 and sum(t[k] is not None for t in T) == L[k]["n"], k
    L["leaf"], L["bush"] = limit([t["leaf"] for t in T]), limit([s["bush"] for s in S])
    # A harder check of the false alarms: limits from one plot, used on the other plot.
    L["by_plot"] = {n: {**{k: limit([t[k] for t in T if t["plot"] == n]) for k in KEYS}, "bush": limit([s["bush"] for s in S if s["plot"] == n])} for n in PLOTS}
    LIMITS.write_text(json.dumps(L, indent=1) + "\n")
    for k in (*KEYS, "bush"):
        print(k, {a: round(v, 4) for a, v in L[k].items()})
    print("trees", len(T), "not seen again", sum(not t["seen"] for t in T), "squares", len(S), "share before, percentiles", np.percentile([s["before"] for s in S], [10, 50, 90]).round(3))


def score() -> None:
    L = json.loads(LIMITS.read_text())
    res = {"limits": L, "trees": {v: compare(v) for v in ["v2"] + EDITS}, "squares": {v: squares(v) for v in ["v2"] + [e for e in EDITS if e.startswith("burnt")]}}
    OUT.write_text(json.dumps(res) + "\n")
    print("SCORE_OK")


if __name__ == "__main__":
    {"limits": limits, "score": score}[sys.argv[1]]()
