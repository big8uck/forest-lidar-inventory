"""Step 9c: how much does a measurement change when the tree did NOT change? NIBIO plots 16 and 21, visit 1 against visit 2.

Visit 2 is moved and turned by a random amount, then localise.py finds its place on the map of visit 1. Trees that stand
within 0.5 m of each other are the same tree. The differences (visit 2 - visit 1) of these pairs give:
  bias                       the average difference (should be near 0)
  SD                         the typical size of a difference
  95 % limits                bias +- 1.96 SD: about 95 % of the differences should lie here if nothing changed
  smallest detectable change 1.96 SD for one tree; 1.96 SD / sqrt(N) for the mean of N trees. A smaller change can be noise.
The group rule needs independent errors. A test with random groups (bootstrap) checks it.
"good" and "weak": see treemap.py. Labels are used only to check that a pair really is the same tree.

Output: results/repeat.json     Usage: .venv/bin/python src/repeat.py
"""

from __future__ import annotations

import json

import numpy as np

from localise import MAPS, PAIR, Map, angle, locate, pairs, rotation
from pointio import RESULTS_DIR
from tune_circles import field

OUT = RESULTS_DIR / "repeat.json"
GROUPS = (1, 5, 10, 20, 50)


def stats(d: np.ndarray, unit: float = 1.0) -> dict:
    d = np.asarray(d, float) * unit
    if len(d) < 3:
        return {"n": len(d)}
    sd, rng = float(d.std(ddof=1)), np.random.default_rng(0)
    boot = lambda n: float(np.percentile(np.abs(rng.choice(d - d.mean(), (20000, n)).mean(axis=1)), 95))
    return {"n": len(d), "bias": float(d.mean()), "sd": sd, "low": float(d.mean() - 1.96 * sd), "high": float(d.mean() + 1.96 * sd), "median_abs": float(np.median(np.abs(d))),
            "robust_sd": float(1.4826 * np.median(np.abs(d - np.median(d)))), "max_abs": float(np.abs(d).max()),
            "group": {n: 1.96 * sd / n ** 0.5 for n in GROUPS}, "group_boot": {n: boot(n) for n in GROUPS}}


def main() -> None:
    V, P, where, count = json.loads(MAPS.read_text()), [], {}, {}
    for i, n in enumerate(V["v1_100"]):
        A, B = (V[v][n]["trees"] for v in ("v1_100", "v2_100"))
        a, b = (np.array([[t["x"], t["y"]] for t in X]) for X in (A, B))
        rng = np.random.default_rng([9, i])
        c, w, shift = b.mean(axis=0), rng.uniform(-np.pi, np.pi), rng.uniform(-3.5, 3.5, 2)
        moved = (b - c) @ rotation(w).T + c + shift
        r = locate(moved, Map(a), rng)
        assert r["sure"], n
        back = moved @ r["R"].T + r["t"]
        where[n] = {"shift": float(np.linalg.norm(shift)), "turn": float(np.degrees(w)), "pos_error": float(np.linalg.norm(back.mean(axis=0) - c)), "turn_error": abs(angle(r["R"] @ rotation(w))), "on": r["on"], "other": r["other"]}
        p, f = pairs(back, Map(a), PAIR), field(n)
        known = [{t["label_tree"] for t in X if t["label_tree"] > 0} for X in (A, B)]
        count[n] = {"points": [V[v][n]["points"] for v in ("v1_100", "v2_100")], "trees": [len(A), len(B)], "pairs": len(p), "labelled": [len(known[0]), len(known[1]), len(known[0] & known[1])],
                    "missing_quality": {q: [sum(t["quality"] == q and k not in set(p[:, 1]) for k, t in enumerate(A)), sum(t["quality"] == q for t in A)] for q in ("good", "weak", "none")}}
        for k, j in p:
            s, t = A[j], B[k]
            P.append({"plot": n, "x": s["x"], "y": s["y"], "tree": [s["k"], t["k"]], "label": [s["label_tree"], t["label_tree"]], "gap": float(np.linalg.norm(back[k] - a[j])), "dbh": [s["dbh"], t["dbh"]],
                      "height": [s["height"], t["height"]], "crown": [s["crown"], t["crown"]], "quality": [s["quality"], t["quality"]], "trunk_points": min(s["n"], t["n"]), "near_edge": s["near_edge"] or t["near_edge"],
                      "circle": s["position_from"] == t["position_from"] == "circle", "field": f.get(s["label_tree"]) if s["label_tree"] == t["label_tree"] else None})
    # The two plots touch. A tree in both is counted once: in the first plot.
    first = np.array([[q["x"], q["y"]] for q in P if q["plot"].endswith("16")])
    twice = [q for q in P if q["plot"].endswith("21") and np.linalg.norm(first - [q["x"], q["y"]], axis=1).min() < PAIR]
    P = [q for q in P if q not in twice]
    diff = lambda Q, k: [q[k][1] - q[k][0] for q in Q if None not in q[k]]
    real = [q for q in P if q["label"][0] > 0 and q["label"][0] == q["label"][1]]
    good = [q for q in P if q["quality"] == ["good", "good"]]
    both = [q for q in P if min(q["label"]) > 0]
    sets = {"all": P, "good": good, "labelled": real, "labelled_good": [q for q in real if q in good]}
    res = {"where": where, "count": count, "counted_twice": len(twice), "pairs": P, "same_label": [sum(q["label"][0] == q["label"][1] for q in both), len(both)],
           "gap": stats([q["gap"] for q in P if q["circle"]], 100), "dbh": {k: stats(diff(Q, "dbh"), 100) for k, Q in sets.items()}, "height": {k: stats(diff(Q, "height")) for k, Q in sets.items()},
           "crown": {k: stats(diff(Q, "crown")) for k, Q in sets.items()}}
    # Made after the result, to explain it: fewest trunk points of the two visits; share of small differences.
    res["dbh_by_points"] = {k: stats(diff([q for q in P if a <= q["trunk_points"] < b], "dbh"), 100) for k, a, b in (("10-19", 10, 20), ("20-29", 20, 30), ("30 or more", 30, 1e9))}
    res["dbh_by_plot"] = {n: stats(diff([q for q in P if q["plot"] == n], "dbh"), 100) for n in where}
    res["within"] = {"height_25cm": float(np.mean(np.abs(diff(P, "height")) <= 0.25)), "height_over_1m": int((np.abs(diff(P, "height")) > 1).sum()), "dbh_2cm": float(np.mean(np.abs(diff(P, "dbh")) <= 0.02)), "dbh_5cm": float(np.mean(np.abs(diff(P, "dbh")) <= 0.05))}
    F = [q for q in P if q["field"] and np.isfinite(q["field"]) and None not in q["dbh"]]
    e = np.array([[100 * (q["dbh"][v] - q["field"]) for v in (0, 1)] for q in F])
    res["field"] = {"n": len(F), "rmse": np.sqrt((e ** 2).mean(axis=0)).tolist(), "bias": e.mean(axis=0).tolist(), "median_abs": np.median(np.abs(e), axis=0).tolist(), "error_correlation": float(np.corrcoef(e.T)[0, 1])}
    OUT.write_text(json.dumps(res, default=lambda v: v.item()) + "\n")
    for k in ("all", "good", "labelled"):
        print("DBH", k, {a: round(res["dbh"][k][a], 2) for a in ("n", "bias", "sd", "median_abs")}, "smallest change", {n: round(v, 1) for n, v in res["dbh"][k]["group"].items()})
    print("REPEAT_OK")


if __name__ == "__main__":
    main()
