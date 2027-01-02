"""Step B5: tree tops from thinned first returns. Settings in `T` were chosen with 2022 points only (track_pilot.py)."""
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from common import SIZE

T = {"min_height": 5.0, "r0": 3.5, "slope": 0.1}   # window radius 6 m for a tree of 25 m
GATE = 1.5          # metres, for the one-to-one matching
SEARCH = 4.0        # metres around the ground alignment


def pixel(p):
    return np.clip(p[:, 1].astype(int), 0, SIZE - 1) * SIZE + np.clip(p[:, 0].astype(int), 0, SIZE - 1)


def height_map(p):
    """1 m canopy height map: the highest first return per pixel. NaN = no pulse in this pixel."""
    top = np.full(SIZE * SIZE, -np.inf, np.float32)
    np.maximum.at(top, pixel(p), p[:, 2])
    return np.where(np.isfinite(top), top, np.nan).reshape(SIZE, SIZE)


def tops(p, t=T):
    """Tree tops (x, y, height): pixels of the height map that no other pixel in their window exceeds.

    The window grows with the height: radius = r0 + slope * height (a tall tree has a wide crown).
    Position and height are those of the real laser point in the pixel. Empty pixels are ignored, not filled.
    """
    m = height_map(p).ravel()
    return local_max(p[(p[:, 2] >= t["min_height"]) & (p[:, 2] >= m[pixel(p)])].astype(float), t)


def local_max(q, t=T):
    q = q[np.argsort(-q[:, 2], kind="stable")]
    tree, r, keep = cKDTree(q[:, :2]), t["r0"] + t["slope"] * q[:, 2], []
    for i in range(0, len(q), 20_000):   # in parts: needs little memory
        near = tree.query_ball_point(q[i:i + 20_000, :2], r[i:i + 20_000])
        keep += [min(n) == i + k for k, n in enumerate(near)]   # rows are sorted by height: the first row is the highest
    return q[np.array(keep, bool)]


def assign(a, b, gate):
    """One-to-one pairs (row of a, row of b), Hungarian: as many pairs as possible within `gate`, then the smallest total distance."""
    near = cKDTree(a[:, :2]).sparse_distance_matrix(cKDTree(b[:, :2]), gate, output_type="coo_matrix")
    if not near.nnz:
        return np.zeros((0, 2), int)
    n = len(a) + len(b)   # separate groups are solved one by one: same answer, much faster
    lab = connected_components(coo_matrix((np.ones(near.nnz), (near.row, near.col + len(a))), shape=(n, n)), directed=False)[1]
    out, order = [], np.argsort(lab[near.row], kind="stable")
    r, c, d = near.row[order], near.col[order], near.data[order]
    for e in np.split(np.arange(len(r)), np.flatnonzero(np.diff(lab[r])) + 1):
        ur, ir = np.unique(r[e], return_inverse=True)
        uc, ic = np.unique(c[e], return_inverse=True)
        m = np.full((len(ur), len(uc)), 1000.0)
        m[ir, ic] = d[e]
        i, j = linear_sum_assignment(m)
        ok = m[i, j] < 1000
        out.append(np.c_[ur[i[ok]], uc[j[ok]]])
    return np.concatenate(out)


def mutual(a, b, limit):
    """Pairs that are each other's nearest top, within `limit` metres. Returns pairs and distances."""
    d, j = cKDTree(b[:, :2]).query(a[:, :2])
    k = np.flatnonzero((d <= limit) & (cKDTree(a[:, :2]).query(b[:, :2])[1][j] == np.arange(len(a))))
    return np.c_[k, j[k]], d[k]


def move(p, m, c=SIZE / 2):
    """Turn by m[2] (radians) around the middle of the square, then shift by m[0], m[1]."""
    s, k = np.sin(m[2]), np.cos(m[2])
    u, v = p[:, 0] - c, p[:, 1] - c
    return np.c_[c + k * u - s * v + m[0], c + s * u + k * v + m[1]]


def rigid(a, b, c=SIZE / 2):
    """Best small turn and shift from a to b (least squares)."""
    u, v = a - a.mean(0), b - b.mean(0)
    w = np.arctan2((u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]).sum(), (u * v).sum())
    q = move(a, (0, 0, w))
    return np.r_[(b - q).mean(0), w]


def locate(a, b, rng, tries=3000, on=1.0):
    """Shift and turn that put the tops `a` on the tops `b`, from the pattern of the tops only.

    RANSAC: take two far-apart tops of `a` and, for each, one top of `b` within SEARCH metres. If the distance between the two is
    the same (within 1 m), they give one shift and turn. The one that puts the most tops within `on` metres of a top wins.
    Then ICP: pair mutual nearest tops within GATE, calculate the best shift and turn, repeat.
    """
    tree, xy = cKDTree(b[:, :2]), a[:, :2]
    near = tree.query_ball_point(xy, SEARCH)
    able = np.array([i for i, n in enumerate(near) if n])
    best, test = (-1, None), xy[rng.choice(len(xy), min(1500, len(xy)), replace=False)]
    for _ in range(tries):
        i, j = rng.choice(able, 2, replace=False)
        d = np.linalg.norm(xy[i] - xy[j])
        if d < 200:
            continue
        p, q = b[rng.choice(near[i]), :2], b[rng.choice(near[j]), :2]
        if abs(np.linalg.norm(p - q) - d) > 1:
            continue
        m = rigid(xy[[i, j]], np.array([p, q]))
        n = (tree.query(move(test, m), distance_upper_bound=on)[0] < on).sum()
        if n > best[0]:
            best = (n, m)
    m = best[1]
    for _ in range(50):
        k, _ = mutual(move(xy, m), b, GATE)
        new = rigid(xy[k[:, 0]], b[k[:, 1], :2])
        done = np.abs(new - m).max() < 1e-5
        m = new
        if done:
            break
    return {"move": m, "ransac": best[1], "on": best[0] / len(test)}
