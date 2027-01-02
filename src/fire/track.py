"""Step B5: track single tree tops from 2018 to 2022, exactly as in results/fire/tracking_rules.md (committed first).

  .venv/bin/python src/fire/track.py noise   height noise and density bias, 2022 points only
  .venv/bin/python src/fire/track.py score   place, matching, lost trees, growth; refuses to run before `noise`

Writes results/fire/tracking_noise.json, results/fire/tracking.json and data/fire/work/tracks.npz (one row per 2018 top and seed).
"""
import json
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter

from change import CLASSES, sampler
from common import CELL, OUT, SIZE, SQUARES, WORK
from metrics import K, PULSES
from tops import GATE, assign, locate, move, mutual, rigid, tops

SEEDS, BOOT, YEARS, GONE = 10, 1000, 4.35, 5.0
NOISE, RES, TRACKS = OUT / "tracking_noise.json", OUT / "tracking.json", WORK / "tracks.npz"


class Square:
    def __init__(self, s):
        c, m = np.load(WORK / f"cells_{s}.npz"), np.load(WORK / f"masks_{s}.npz")
        ok = m["usable"].ravel() & (c["n2018"] >= PULSES) & (c["n2022"] >= PULSES) & (m["severity"].ravel() >= 0)
        self.cls = np.where(ok, m["severity"].ravel(), -1)   # -1 = not scored
        self.sure = c["sure_share"]
        z = np.load(WORK / f"tops_{s}.npz")
        self.p = {k: tops(z[k]) for k in z.files if k.startswith("p20")}
        g = z["full2022"]
        self.near = maximum_filter(np.where(np.isfinite(g), g, -np.inf), 3)   # highest return in 3 x 3 pixels: about GATE metres
        gy, gx = np.gradient(gaussian_filter(np.load(WORK / f"dtm_{s}.npy").astype(float), 2))
        self.slope = np.hypot(gx, gy)

    def cell(self, p):
        return np.clip(p[:, 1] // CELL, 0, K - 1).astype(int) * K + np.clip(p[:, 0] // CELL, 0, K - 1).astype(int)

    def full(self, p, a=None):
        i = np.clip(p[:, 1].astype(int), 0, SIZE - 1), np.clip(p[:, 0].astype(int), 0, SIZE - 1)
        return (self.near if a is None else a)[i]


def block(cell, i):
    return i * 1000 + cell // K // 5 * 10 + cell % K // 5


def luck(a, b, ok):
    """Match rate of the scored tops after a move of 20 m in four directions."""
    r = [np.isin(np.flatnonzero(ok), assign(np.c_[a[:, :2] + d, a[:, 2]], b, GATE)[:, 0]).mean() for d in ((20, 0), (-20, 0), (0, 20), (0, -20))]
    return float(np.mean(r))


def spread(d):
    e = d - np.median(d)
    return {"pairs": len(d), "median": float(np.median(d)), "sd": float(d.std()), "robust_sd": float(1.4826 * np.median(np.abs(e))), "p95_abs": float(np.percentile(np.abs(e), 95))}


def noise():
    rows = []
    for i, s in enumerate(SQUARES):
        q = Square(s)
        for k in range(SEEDS):
            a, b = q.p[f"p2022_{k}"], q.p[f"p2022_{k + SEEDS}"]
            c, m = q.cell(a), assign(a, b, GATE)
            h = np.full(len(a), np.nan)
            h[m[:, 0]] = b[m[:, 1], 2]
            ok = q.cls[c] >= 0
            rows.append(np.c_[np.full(ok.sum(), i), np.full(ok.sum(), k), a[ok, 2], h[ok], q.full(a)[ok], q.cls[c][ok], block(c, i)[ok], np.full(ok.sum(), luck(a, b, ok))])
    R = np.concatenate(rows)
    np.save(WORK / "tracks_noise.npy", R)
    d = R[:, 3] - R[:, 2]
    hit = np.isfinite(d)
    groups = {"A unburnt": (R[:, 0] == 0) & (R[:, 5] == 0), "B unburnt": (R[:, 0] == 1) & (R[:, 5] == 0), **{n: R[:, 5] == i for i, n in enumerate(CLASSES)}}
    res = {n: {"repeat_percent": 100 * float(hit[g].mean()), **spread(d[g & hit]), "density_bias_mean": float((R[g, 2] - R[g, 4]).mean()), "density_bias_median": float(np.median(R[g, 2] - R[g, 4]))} for n, g in groups.items()}
    res["luck_percent_by_square"] = {s: 100 * float(R[R[:, 0] == i, 7].mean()) for i, s in enumerate(SQUARES)}
    g = groups["A unburnt"] & hit
    res["slope_no_growth"] = slopes(R[g, 2], R[g, 3], R[g, 6])
    NOISE.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def theil(x, y, rng, n=100_000):
    """Theil-Sen slope from n random pairs of trees."""
    i, j = rng.integers(0, len(x), (2, n))
    d = x[i] - x[j]
    m = np.abs(d) > 0.01
    return float(np.median((y[i] - y[j])[m] / d[m]))


def slopes(h1, h2, blk):
    """Slope of the change against the first height, and against the mean height (metres of change per metre of height)."""
    rng = np.random.default_rng(0)
    draw, _ = sampler(blk, rng)
    d, mid = h2 - h1, (h1 + h2) / 2
    idx = [draw() for _ in range(BOOT)]
    f = lambda x: {"slope": theil(x, d, rng, 1_000_000), "ci95": np.percentile([theil(x[k], d[k], rng, 30_000) for k in idx], (2.5, 97.5)).tolist()}
    return {"first_height": f(h1), "mean_height": f(mid)}


def place(q, i):
    """One shift and turn per square: mean over the seeds. Hold-out test on halves of the 100 m blocks."""
    M, A, B = [], [], []
    for k in range(SEEDS):
        a, b = q.p[f"p2018_{k}"], q.p[f"p2022_{k}"]
        M.append(locate(a, b, np.random.default_rng([11, i, k]))["move"])
        n, _ = mutual(move(a, M[-1]), b, GATE)
        A.append(a[n[:, 0], :2]), B.append(b[n[:, 1], :2])
    m = np.mean(M, 0)
    blk = [(p[:, 1] // 100).astype(int) * 10 + (p[:, 0] // 100).astype(int) for p in A]
    grid = np.array([[x, y] for x in range(50, 1000, 100) for y in range(50, 1000, 100)], float)
    gaps = []
    for r in range(10):
        half = np.random.default_rng([12, r]).permutation(100) < 50
        f = [np.mean([rigid(a[half[g] == v], b[half[g] == v]) for a, b, g in zip(A, B, blk)], 0) for v in (True, False)]
        gaps.append(np.linalg.norm(move(grid, f[0]) - move(grid, f[1]), axis=1).mean())
    size = np.linalg.norm(move(grid, m) - grid, axis=1)
    return m, {"east_m": m[0], "north_m": m[1], "turn_degrees": float(np.degrees(m[2])), "size_m_mean_max": [float(size.mean()), float(size.max())],
               "seed_sd_m": np.std(M, 0)[:2].tolist(), "holdout_gap_m_mean_max": [float(np.mean(gaps)), float(np.max(gaps))]}


def rate(v, c, b, bc):
    """Percent in a group, and the difference to the control group, with block intervals."""
    rng = np.random.default_rng(0)
    one, two = sampler(b, rng)[0], sampler(bc, rng)[0]
    r = np.array([(v[one()].mean(), c[two()].mean()) for _ in range(BOOT)]) * 100
    return {"percent": 100 * float(v.mean()), "ci95": np.percentile(r[:, 0], (2.5, 97.5)).tolist(), "minus_control": 100 * float(v.mean() - c.mean()), "minus_control_ci95": np.percentile(r[:, 0] - r[:, 1], (2.5, 97.5)).tolist()}


def growth(d, b, limit):
    draw, n = sampler(b, np.random.default_rng(0))
    r = np.array([np.median(d[draw()]) for _ in range(BOOT)])
    return {"pairs": len(d), "blocks": n, "median": float(np.median(d)), "ci95": np.percentile(r, (2.5, 97.5)).tolist(), "mean": float(d.mean()), "quartiles": np.percentile(d, (25, 75)).tolist(),
            "grew_above_limit_percent": 100 * float((d > limit).mean()), "fell_below_limit_percent": 100 * float((d < -limit).mean())}


def score():
    N = json.loads(NOISE.read_text())
    res, rows, new = {"years": YEARS, "gate": GATE, "place": {}, "tops": {}}, [], []
    for i, s in enumerate(SQUARES):
        q = Square(s)
        m, res["place"][s] = place(q, i)
        residual = []
        for k in range(SEEDS):
            a, b = q.p[f"p2018_{k}"], q.p[f"p2022_{k}"]
            c = q.cell(a)
            w = np.c_[move(a, m), a[:, 2]]
            ok = q.cls[c] >= 0
            out = {}
            for name, t in (("main", w), ("unrefined", a)):
                n = assign(t, b, GATE)
                out[name] = np.full(len(a), np.nan), np.full(len(a), np.nan)
                out[name][0][n[:, 0]], out[name][1][n[:, 0]] = b[n[:, 1], 2], np.hypot(*(t[n[:, 0], :2] - b[n[:, 1], :2]).T)
                if name == "main":
                    pair = np.full(len(a), -1)
                    pair[n[:, 0]] = n[:, 1]
                    residual.append((b[n[:, 1], :2] - t[n[:, 0], :2]).mean(0))
            u = np.setdiff1d(np.arange(len(b)), pair)
            cb = q.cell(b)
            u = u[q.cls[cb[u]] >= 0]
            new.append(np.c_[np.full(len(u), i), np.full(len(u), k), b[u], q.cls[cb[u]]])
            r = np.c_[np.full(len(a), i), np.full(len(a), k), w, *out["main"], q.full(w), q.cls[c], block(c, i), np.full(len(a), luck(w, b, ok)), out["unrefined"][0], q.full(w, q.slope), c, q.sure[c]]
            xb = np.full((len(a), 2), np.nan)
            xb[pair >= 0] = b[pair[pair >= 0], :2]
            rows.append(np.c_[r, xb][ok])
            res["tops"].setdefault(s, []).append([len(a), len(b), int(ok.sum()), int((q.cls[cb] >= 0).sum())])
        res["tops"][s] = np.mean(res["tops"][s], 0).round().tolist()
        res["place"][s]["mean_pair_offset_after_m"] = np.mean(residual, 0).tolist()
    R, W = np.concatenate(rows), np.concatenate(new)
    names = ["square", "seed", "x", "y", "h18", "h22", "dist", "full22", "cls", "block", "luck", "h22_unrefined", "slope", "cell", "sure", "x22", "y22"]
    T = {n: R[:, j] for j, n in enumerate(names)}
    np.savez_compressed(TRACKS, **T, new=W)
    d, hit, gone = T["h22"] - T["h18"], np.isfinite(T["h22"]), T["full22"] < T["h18"] - GONE
    sq, cls, blk = T["square"], T["cls"], T["block"]
    A = (sq == 0) & (cls == 0)
    groups = {"A unburnt": A, "B unburnt": (sq == 1) & (cls == 0), **{n: cls == i for i, n in enumerate(CLASSES)}}
    for j, s in enumerate(SQUARES):
        groups[f"square {s}"] = sq == j
        for i, n in enumerate(CLASSES):
            g = (sq == j) & (cls == i)
            if g.sum() >= 300 and len(np.unique(blk[g])) >= 5:   # 30 trees per seed
                groups[f"{s}, {n}"] = g
    res["alignment_term"], res["limit"] = {}, {}
    for n, g in groups.items():
        e = float(np.average([res["place"][s]["holdout_gap_m_mean_max"][0] for s in SQUARES], weights=[(sq[g] == j).sum() for j in range(4)]))
        res["alignment_term"][n] = 1.96 * e * float(np.median(T["slope"][g]))
        key = n if n in N else (n.split(", ")[1] if ", " in n else None)
        if key:
            res["limit"][n] = float(np.hypot(N[key]["p95_abs"], res["alignment_term"][n]))
    res["groups"] = {}
    for n, g in groups.items():
        lim = res["limit"].get(n, res["limit"]["A unburnt"])
        r = rate(hit[g], hit[A], blk[g], blk[A])
        res["groups"][n] = {"tops_per_seed": int(g.sum()) / SEEDS, "match": r, "match_seed_sd": float(np.std([100 * hit[g & (T["seed"] == k)].mean() for k in range(SEEDS)], ddof=1)), "luck_percent": 100 * float(T["luck"][g].mean()),
                            "match_unrefined_percent": 100 * float(np.isfinite(T["h22_unrefined"][g]).mean()), "distance_median": float(np.nanmedian(T["dist"][g])),
                            "gone": rate(gone[g], gone[A], blk[g], blk[A]), "height_2018_median": float(np.median(T["h18"][g])), "growth": growth(d[g & hit], blk[g & hit], lim),
                            "growth_seed_sd": float(np.std([np.median(d[g & hit & (T["seed"] == k)]) for k in range(SEEDS)], ddof=1))}
    g = A & hit
    res["slope_control"] = slopes(T["h18"][g], T["h22"][g], blk[g])
    b = (sq == 1) & (cls == 0) & hit
    res["slope_B_unburnt"] = slopes(T["h18"][b], T["h22"][b], blk[b])
    bins = [5, 10, 15, 20, 25, 30, 35, 40, 70]
    null = np.load(WORK / "tracks_noise.npy")
    null = null[(null[:, 0] == 0) & (null[:, 5] == 0) & np.isfinite(null[:, 3])]
    res["by_height"] = []
    for lo, hi in zip(bins, bins[1:]):
        m, k = g & (T["h18"] >= lo) & (T["h18"] < hi), (null[:, 2] >= lo) & (null[:, 2] < hi)
        if m.sum() >= 100:
            res["by_height"].append({"from": lo, "to": hi, **growth(d[m], blk[m], res["limit"]["A unburnt"]), "no_growth_copies_median": float(np.median(null[k, 3] - null[k, 2]))})
    G = res["groups"]
    res["failed_rules"] = {"match_over_luck_control": G["A unburnt"]["match"]["percent"] / G["A unburnt"]["luck_percent"], "median_A_minus_B": G["A unburnt"]["growth"]["median"] - G["B unburnt"]["growth"]["median"]}
    RES.write_text(json.dumps(res, indent=1))
    for k in ("place", "tops", "limit", "alignment_term", "slope_control", "slope_B_unburnt", "by_height", "failed_rules"):
        print(k, json.dumps(res[k]))
    for n, v in G.items():
        x = v["growth"]
        print(f"{n:13s} tops {v['tops_per_seed']:.0f} match {v['match']['percent']:.1f} luck {v['luck_percent']:.1f} unref {v['match_unrefined_percent']:.1f} gone {v['gone']['percent']:.1f} ({v['gone']['minus_control']:+.1f} {np.round(v['gone']['minus_control_ci95'], 1)}) h {v['height_2018_median']:.1f} "
              f"growth {x['median']:+.2f} {np.round(x['ci95'], 2)} mean {x['mean']:+.2f} q {np.round(x['quartiles'], 2)} up {x['grew_above_limit_percent']:.0f} down {x['fell_below_limit_percent']:.0f}")


if __name__ == "__main__":
    {"noise": noise, "score": score}[sys.argv[1]]()
