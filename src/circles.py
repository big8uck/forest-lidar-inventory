"""Step 4: fit circles to raw trunk points seen from above. No labels are used here.

find_circles: sequential RANSAC. Take 3 random points, draw the circle through them, count the points
  on its edge. Keep the best circle, refine it with least squares, check it, remove its points, repeat.
dbh: trunk diameter at 1.3 m = median of the circles in five thin slices between 1.0 and 1.6 m.

Quality checks (all must pass): radius 3-70 cm; enough points on the edge; the points cover enough of
the circle (arc); small distance between points and circle; and the circle is hollow. A laser sees only the
bark, so many points INSIDE the circle mean that it is not a trunk, or that it runs around two trunks.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import least_squares

BH = 1.3                      # breast height (m)
SLAB = (1.0, 1.6)
SLICES = (1.1, 1.2, 1.3, 1.4, 1.5)   # centres; each slice is SLICE_M thick
SLICE_M = 0.2
R_MIN, R_MAX = 0.03, 0.70
BAND = 1.5                    # after the refinement, points within BAND * tol are "on the edge"
TRIES, MAX_FIT = 2000, 1500
# Fixed on TRAINING trees with src/tune_circles.py (144 settings), before any validation result was seen.
Q = {"tol": 0.03, "min_points": 10, "min_arc": 90, "max_inside": 0.30, "max_rms": 0.03}   # for the DBH
Q_SPLIT = {**Q, "min_points": 15}                                                         # to separate joined trunks


def _arc(dx, dy) -> float:
    """Degrees of the circle with points: 360 minus empty 10-degree sectors."""
    return 10.0 * len(np.unique((np.degrees(np.arctan2(dy, dx)) // 10).astype(int)))


def _ransac(p, tol, rng):
    s = p if len(p) <= MAX_FIT else p[rng.choice(len(p), MAX_FIT, replace=False)]
    t = s[rng.integers(0, len(s), (TRIES, 3))]
    a, b, c = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    det = 2 * (b[:, 0] * c[:, 1] - b[:, 1] * c[:, 0])
    ok = np.abs(det) > 1e-8
    a, b, c, det = a[ok], b[ok], c[ok], det[ok]
    b2, c2 = (b ** 2).sum(axis=1), (c ** 2).sum(axis=1)
    u = np.column_stack([c[:, 1] * b2 - b[:, 1] * c2, b[:, 0] * c2 - c[:, 0] * b2]) / det[:, None]
    r = np.hypot(*u.T)
    ok = (r >= R_MIN) & (r <= R_MAX)
    if not ok.any():
        return None
    u, r = (a + u)[ok], r[ok]
    d = np.hypot(s[:, 0] - u[:, :1], s[:, 1] - u[:, 1:]) - r[:, None]
    i = int(((np.abs(d) <= tol).sum(axis=1) - (d < -BAND * tol).sum(axis=1)).argmax())   # on the edge minus inside
    return u[i, 0], u[i, 1], r[i]


def fit_one(xy, h, rng, q=Q, tilt=True) -> dict | None:
    """Best circle, refined. tilt: the centre may move with height (a leaning trunk). x, y are at 1.3 m."""
    if len(xy) < q["min_points"]:
        return None
    o = xy.mean(axis=0)
    p, dz = xy - o, h - BH
    c = _ransac(p, q["tol"], rng)
    if c is None:
        return None
    v = np.array([*c, 0.0, 0.0])
    dist = lambda v: np.hypot(p[:, 0] - v[0] - v[3] * dz, p[:, 1] - v[1] - v[4] * dz) - v[2]
    for _ in range(3):
        m = np.abs(dist(v)) <= BAND * q["tol"]
        if m.sum() < q["min_points"]:
            return None
        P, Z = p[m], dz[m]
        n = 5 if tilt and np.ptp(Z) >= 0.3 else 3

        def res(w):
            sx, sy = (w[3], w[4]) if n == 5 else (0.0, 0.0)
            return np.hypot(P[:, 0] - w[0] - sx * Z, P[:, 1] - w[1] - sy * Z) - w[2]
        lim = np.array([np.inf, np.inf, 1.0, 0.4, 0.4])[:n]
        w = least_squares(res, np.clip(v[:n], -lim, lim), loss="soft_l1", f_scale=0.01, bounds=(-lim, lim)).x
        v = np.r_[w, np.zeros(5 - n)]
    d = dist(v)
    on = np.abs(d) <= BAND * q["tol"]
    near = d <= BAND * q["tol"]
    if not on.any():
        return None
    return {"x": v[0] + o[0], "y": v[1] + o[1], "r": abs(v[2]), "sx": v[3], "sy": v[4], "n": int(on.sum()),
            "arc": _arc(p[on, 0] - v[0] - v[3] * dz[on], p[on, 1] - v[1] - v[4] * dz[on]),
            "rms": float(np.sqrt(np.mean(d[on] ** 2))), "inside": float((d < -BAND * q["tol"]).sum() / near.sum()),
            "span": float(np.ptp(h[on])), "near": near}


def good(c: dict | None, q=Q) -> bool:
    return (c is not None and R_MIN <= c["r"] <= R_MAX and c["n"] >= q["min_points"] and c["arc"] >= q["min_arc"]
            and c["rms"] <= q["max_rms"] and c["inside"] <= q["max_inside"])


def find_circles(xy, h, rng, q=Q, k_max=8, min_span=0.3) -> list[dict]:
    """All good circles of one cluster. A trunk also has points over a height of min_span, a branch does not.
    Two trunks cannot stand in the same place, so a circle that overlaps an earlier one is dropped."""
    left, out = np.ones(len(xy), bool), []
    for _ in range(k_max + 4):   # a few bad circles may be thrown away on the way
        i = np.flatnonzero(left)
        c = fit_one(xy[i], h[i], rng, q)
        if c is None:
            break
        free = all(np.hypot(c["x"] - k["x"], c["y"] - k["y"]) >= 0.8 * (c["r"] + k["r"]) for k in out)
        if good(c, q) and c["span"] >= min_span and free:
            out.append(c)
            left[i[c["near"]]] = False
        else:
            left[i[c["near"]]] = False
        if len(out) == k_max:
            break
    return out


def dbh(xy, h, rng, q=Q, min_slices=2) -> dict:
    """{'dbh': metres or nan, 'why': reason if there is no value}. h may hold any heights; only 1.0-1.6 m is used."""
    m = (h >= SLAB[0]) & (h <= SLAB[1])
    xy, h = xy[m].astype(float), h[m].astype(float)
    out = {"dbh": np.nan, "n": len(h), "slices": 0, "lean": np.nan, "x": np.nan, "y": np.nan}
    if len(h) < q["min_points"]:
        return {**out, "why": "too few points"}
    cs = find_circles(xy, h, rng, q, k_max=3)
    if not cs:
        return {**out, "why": "no good circle"}
    c = max(cs, key=lambda k: k["n"])   # the trunk with the most points
    out |= {"x": c["x"], "y": c["y"], "slab": 2 * c["r"], "arc": c["arc"], "lean": float(np.degrees(np.arctan(np.hypot(c["sx"], c["sy"])))),
            "trunks": len(cs)}
    # Slices: only points near this trunk, moved to an upright trunk with the fitted lean.
    p = xy - np.column_stack([c["sx"] * (h - BH), c["sy"] * (h - BH)])
    m = np.hypot(p[:, 0] - c["x"], p[:, 1] - c["y"]) <= 1.5 * c["r"] + 0.05
    d = []
    for z in SLICES:
        s = m & (np.abs(h - z) <= SLICE_M / 2)
        k = fit_one(p[s], h[s], rng, q, tilt=False)
        if good(k, q) and np.hypot(k["x"] - c["x"], k["y"] - c["y"]) <= max(0.05, c["r"]):
            d.append(2 * k["r"])
    out["slices"] = len(d)
    if len(d) >= min_slices:
        out |= {"dbh": float(np.median(d)), "spread": float(np.ptp(d)), "why": "slices"}
    else:
        out |= {"dbh": 2 * c["r"], "why": "slab"}
    return out
