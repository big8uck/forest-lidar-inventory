"""Step 9b: find the place of a scan on the tree map, from trunk positions only. No GPS, no compass, no labels.

How it works (x, y only: a scanner knows which way is down)
  1. Take three trunks of the new scan. They make a triangle. Its three side lengths do not change when the scan is moved or turned.
  2. Look for triangles with the same sides (within 0.2 m) on the map. Each one suggests a shift and a turn.
  3. Try each suggestion: how many trunks of the scan land on a map trunk (within 0.3 m)? The suggestion with the most wins.
  4. Fine step (ICP on the trunk centres): pair each trunk with the nearest map trunk, calculate the best shift and turn, repeat.
  5. Say "I do not know" if the best answer has fewer than 4 trunks, less than 30 % of the trunks of the scan, or less than
     1.5 times the trunks of the best answer for a different place.
All numbers were chosen before the first result on real plots. The 30 % rule was added after a test on artificial forests.

Experiments (results/localisation.json). Each trial moves the scan by up to 5 m and turns it by up to 180 degrees in both directions.
  visits     scan = visit 2, map = visit 1 (no shared laser points). Also with trees dropped, a smaller view, and fewer points.
  thinned    scan = the same scan with fewer points, all six plots (easier: the points that remain are the same)
  big map    the map holds all plots; then the right plot is removed and the only correct answer is "I do not know"
  GPS only   the scan gets a position error of 2-5 m in a random direction and a PERFECT compass; each tree takes the nearest map tree

Usage: .venv/bin/python src/localise.py
"""

from __future__ import annotations

import json
from itertools import combinations

import numpy as np
from scipy.spatial import cKDTree

from pointio import RESULTS_DIR

OUT, MAPS = RESULTS_DIR / "localisation.json", RESULTS_DIR / "revisit_maps.json"
SIDE = (2.0, 15.0)     # triangle sides, metres
TOL, ON, PAIR = 0.2, 0.3, 0.5   # side length; "lands on a trunk"; "is the same tree"
TRIANGLES, MIN_ON, MIN_SHARE, RATIO = 300, 4, 0.3, 1.5
TRIALS = 200
SHIFT_M, GPS = 5.0, (2.0, 5.0)


def rotation(a: float) -> np.ndarray:
    return np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])


def triangles(P: np.ndarray, limit: int | None = None, rng=None) -> tuple[np.ndarray, np.ndarray]:
    """(corner numbers, side lengths). Corners start at the longest side and run anticlockwise, so equal triangles
    have equal rows, and a mirrored triangle does not."""
    if len(P) < 3:
        return np.zeros((0, 3), int), np.zeros((0, 3))
    if limit and len(P) > 25:
        c = np.array([rng.choice(len(P), 3, replace=False) for _ in range(20 * limit)])
    else:
        c = np.array(list(combinations(range(len(P)), 3)))
    a, b = P[c[:, 1]] - P[c[:, 0]], P[c[:, 2]] - P[c[:, 0]]
    flip = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0] < 0
    c[flip] = c[flip][:, [0, 2, 1]]
    s = np.stack([np.linalg.norm(P[c[:, (i + 1) % 3]] - P[c[:, i]], axis=1) for i in range(3)], axis=1)
    k = (s.argmax(axis=1)[:, None] + np.arange(3)) % 3
    c, s = np.take_along_axis(c, k, 1), np.take_along_axis(s, k, 1)
    ok = (s.min(axis=1) >= SIDE[0]) & (s[:, 0] <= SIDE[1])
    c, s = c[ok], s[ok]
    if limit and len(c) > limit:
        i = rng.choice(len(c), limit, replace=False)
        c, s = c[i], s[i]
    return c, s


def fit(A: np.ndarray, B: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Best turn R and shift t for many point sets at once: R a + t = b (least squares)."""
    ma, mb = A.mean(axis=-2, keepdims=True), B.mean(axis=-2, keepdims=True)
    a, b = A - ma, B - mb
    w = np.arctan2((a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]).sum(-1), (a * b).sum((-1, -2)))
    R = np.stack([np.stack([np.cos(w), -np.sin(w)], -1), np.stack([np.sin(w), np.cos(w)], -1)], -2)
    return R, (mb - ma @ np.swapaxes(R, -1, -2)).squeeze(-2)


class Map:
    def __init__(self, P: np.ndarray):
        self.P, self.tree = P, cKDTree(P)
        self.c, s = triangles(P)
        self.sides = cKDTree(s)


def pairs(Q: np.ndarray, M: Map, limit: float) -> np.ndarray:
    """(scan tree, map tree) that are each other's nearest tree, within `limit`."""
    d, j = M.tree.query(Q)
    i = cKDTree(Q).query(M.P)[1]
    k = np.flatnonzero((d <= limit) & (i[j] == np.arange(len(Q))))
    return np.column_stack([k, j[k]])


def locate(Q: np.ndarray, M: Map, rng) -> dict:
    """{'R', 't', 'on': trunks that fit, 'other': trunks for the best different place, 'sure'}"""
    none = {"R": np.eye(2), "t": np.zeros(2), "on": 0, "other": 0, "sure": False}
    c, s = triangles(Q, TRIANGLES, rng)
    if not len(c):
        return none
    hit = M.sides.query_ball_point(s, TOL)
    q = np.repeat(np.arange(len(c)), [len(h) for h in hit])
    if not len(q):
        return none
    R, t = fit(Q[c[q]], M.P[M.c[np.concatenate(hit).astype(int)]])
    T = Q @ np.swapaxes(R, -1, -2) + t[:, None]
    n = (M.tree.query(T.reshape(-1, 2), distance_upper_bound=ON)[0].reshape(len(T), -1) < ON).sum(axis=1)
    best = []
    for k in np.argsort(-n, kind="stable")[:200]:
        r, v = R[k], t[k]
        for _ in range(5):
            p = pairs(Q @ r.T + v, M, ON)
            if len(p) < 3:
                break
            r, v = fit(Q[p[:, 0]], M.P[p[:, 1]])
        best.append((len(pairs(Q @ r.T + v, M, ON)), r, v))
    on, r, v = max(best, key=lambda b: b[0])
    m = Q.mean(axis=0)
    far = lambda b: np.linalg.norm(m @ b[1].T + b[2] - m @ r.T - v) > 1 or abs(angle(b[1] @ r.T)) > 5
    other = max((b[0] for b in best if far(b)), default=0)
    return {"R": r, "t": v, "on": on, "other": other, "sure": on >= max(MIN_ON, MIN_SHARE * len(Q)) and on >= RATIO * other}


def angle(R: np.ndarray) -> float:
    return float(np.degrees(np.arctan2(R[1, 0], R[0, 0])))


def trial(Q: np.ndarray, M: Map, rng, near: Map | None = None) -> dict:
    """Move and turn the scan, find it again, and compare with the truth. Q is in map coordinates. near: map for the GPS case."""
    c = Q.mean(axis=0)
    a = rng.uniform(-np.pi, np.pi)
    shift = SHIFT_M * np.sqrt(rng.random()) * rotation(rng.uniform(0, 2 * np.pi))[0]
    moved = (Q - c) @ rotation(a).T + c + shift
    r = locate(moved, M, rng)
    back = moved @ r["R"].T + r["t"]
    true = dict(pairs(Q, M, PAIR).tolist())
    found = dict(pairs(back, M, PAIR).tolist()) if r["sure"] else {}
    g = Q + rng.uniform(*GPS) * rotation(rng.uniform(0, 2 * np.pi))[0]
    gps = (near or M).tree.query(g)[1]
    of = (lambda d: [sum(d.get(k) == v for k, v in true.items()), sum(k in d and d[k] != v for k, v in true.items())])
    return {"trees": len(Q), "true": len(true), "sure": bool(r["sure"]), "on": int(r["on"]), "other": int(r["other"]),
            "pos": float(np.linalg.norm(back.mean(axis=0) - c)), "rot": abs(angle(r["R"] @ rotation(a))),
            "right_wrong": of(found), "gps_right_wrong": of(dict(enumerate(gps.tolist())))}


def summary(T: list[dict]) -> dict:
    S = [t for t in T if t["sure"]]
    ok = [t for t in S if t["pos"] < 0.5 and t["rot"] < 2]
    n = max(sum(t["true"] for t in T), 1)
    q = lambda k, p: float(np.percentile([t[k] for t in ok], p)) if ok else None
    return {"trials": len(T), "trees": float(np.mean([t["trees"] for t in T])), "located": 100 * len(ok) / len(T), "wrong_place": 100 * (len(S) - len(ok)) / len(T), "no_answer": 100 * (1 - len(S) / len(T)),
            "pos_median": q("pos", 50), "pos_95": q("pos", 95), "rot_median": q("rot", 50), "rot_95": q("rot", 95),
            **{f"{a}{b}": 100 * sum(t[f"{a}right_wrong"][i] for t in T) / n for a in ("", "gps_") for i, b in enumerate(("right", "wrong"))},
            "on": float(np.median([t["on"] for t in T])), "other": float(np.median([t["other"] for t in T]))}


def run(Q: np.ndarray, M: Map, pick=None, seed: int = 0) -> dict:
    """pick(rng): which trees of the scan are seen in this trial."""
    T = []
    for i in range(TRIALS):
        rng = np.random.default_rng([seed, i])
        k = np.arange(len(Q)) if pick is None else pick(rng)
        T.append(trial(Q[k], M, rng))
    return summary(T)


def main() -> None:
    V = json.loads(MAPS.read_text())
    xy = lambda v, n: np.array([[t["x"], t["y"]] for t in V[v][n]["trees"]]).reshape(-1, 2)
    N, names = list(V["v1_100"]), list(V["full_100"])
    res = {"visits": {}, "drop": {}, "view": {}, "sparse": {}, "thinned": {}, "big": {}, "removed": {}}
    for n in N:
        M, Q = Map(xy("v1_100", n)), xy("v2_100", n)
        res["visits"][n] = run(Q, M)
        res["drop"][n] = {p: run(Q, M, lambda g: np.flatnonzero(g.permutation(len(Q)) < max(3, round(len(Q) * (1 - p / 100))))) for p in (0, 25, 50, 70, 80, 90)}
        def view(g, radius):   # the scanner stands at a random place inside the plot and sees the trunks within a radius
            m = (Q.min(axis=0) + Q.max(axis=0)) / 2
            at = m + 8 * np.sqrt(g.random()) * rotation(g.uniform(0, 2 * np.pi))[0]
            return np.flatnonzero(np.linalg.norm(Q - at, axis=1) <= radius)
        res["view"][n] = {r: run(Q, M, lambda g: view(g, r)) for r in (4, 6, 8, 10)}
        res["sparse"][n] = {p: run(xy(f"v2_{p}", n), M) for p in (100, 50, 25, 10)}
        print(n, "visits done", flush=True)
    for n in names:
        M = Map(xy("full_100", n))
        res["thinned"][n] = {p: run(xy(f"full_{p}", n), M) for p in (50, 25, 10) if len(xy(f"full_{p}", n)) >= 3}
    # One map with all plots, 100 m apart. NIBIO plots: map from visit 1, scan from visit 2. Others: scan with 50 % of the points.
    base = lambda n: "v1_100" if n in N else "full_100"
    place = {n: np.array([100.0 * i, 0.0]) - xy(base(n), n).mean(axis=0) for i, n in enumerate(names)}
    for n in names:
        Q = xy("v2_100" if n in N else "full_50", n) + place[n]
        res["big"][n] = run(Q, Map(np.vstack([xy(base(k), k) + place[k] for k in names])))
        # NIBIO plots 16 and 21 touch and share some trees, so both are removed together.
        rest = [k for k in names if k != n and not (n in N and k in N)]
        M = Map(np.vstack([xy(base(k), k) + place[k] for k in rest]))
        r = run(Q, M)
        res["removed"][n] = {"trees": r["trees"], "no_answer": r["no_answer"], "on": r["on"], "other": r["other"]}
        print(n, "big map done", flush=True)
    OUT.write_text(json.dumps(res) + "\n")
    print("LOCALISE_OK")


if __name__ == "__main__":
    main()
