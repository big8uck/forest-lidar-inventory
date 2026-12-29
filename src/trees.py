"""Step 3b: two ways to split a forest into single trees. No labels are used here.

A. Stem-seeded. Predicted stem voxels 1-3 m above the ground are clustered in x,y: one cluster =
   one trunk = one seed. Then every tree voxel goes to the seed with the "cheapest" path
   through the cloud (graph of near neighbours, Dijkstra). The cost makes a path climb the own trunk
   first and makes it expensive to cross into the crown of a neighbour (see Graph.paths).
B. Canopy height model (CHM). A map of the highest point per cell. Local maxima = tree tops.
   A watershed grows each top downhill until it meets its neighbour. The method sees only the
   top surface, so it cannot see a small tree below a big one.

Both methods split the same voxels: those that the Step 2 model does not call ground.
Result: one tree number per voxel, 0 = no tree.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from skimage.feature import peak_local_max
from skimage.segmentation import watershed
from sklearn.cluster import DBSCAN

GROUND, STEM = 0, 1
SEED_H = (1.0, 3.0)
NODE_M = 0.10     # the graph uses 10 cm cells: fast, and still finer than a branch gap
KNN = 10
MAX_STEP_M = 1.0  # a longer gap is not bridged


def seeds(xyz, h, pred, eps, min_samples, min_extent) -> tuple[np.ndarray, np.ndarray]:
    """(row numbers of seed voxels, seed number from 1). Clusters with a small height extent are dropped."""
    i = np.flatnonzero((pred == STEM) & (h >= SEED_H[0]) & (h <= SEED_H[1]))
    if len(i) == 0:
        return i, i
    c = DBSCAN(eps=eps, min_samples=min_samples).fit_predict(xyz[i, :2].astype(float))
    out, n = np.zeros(len(i), int), 0
    for k in range(c.max() + 1):
        m = c == k
        if np.ptp(h[i[m]]) >= min_extent:
            n += 1
            out[m] = n
    return i[out > 0], out[out > 0]


class Graph:
    """Neighbour graph of the tree voxels. Built once per plot, then used for all settings."""

    def __init__(self, xyz, pred):
        self.rows = np.flatnonzero(pred != GROUND)
        p = xyz[self.rows].astype(float)
        ijk = np.floor(p / NODE_M).astype(np.int64)
        ijk -= ijk.min(axis=0)
        d = ijk.max(axis=0) + 1
        _, self.inv, n = np.unique((ijk[:, 0] * d[1] + ijk[:, 1]) * d[2] + ijk[:, 2], return_inverse=True,
                                   return_counts=True)
        self.xyz = np.column_stack([np.bincount(self.inv, weights=p[:, k]) / n for k in range(3)])
        self.stem = np.bincount(self.inv, weights=pred[self.rows] == STEM) / n >= 0.5
        dist, nb = cKDTree(self.xyz).query(self.xyz, k=KNN + 1, distance_upper_bound=MAX_STEP_M, workers=-1)
        a = np.repeat(np.arange(len(self.xyz)), KNN)
        b, w = nb[:, 1:].ravel(), dist[:, 1:].ravel()
        ok = np.isfinite(w)
        self.a, self.b = a[ok], b[ok]
        d = self.xyz[self.a] - self.xyz[self.b]
        self.dxy2, self.dz2 = (d[:, :2] ** 2).sum(axis=1), d[:, 2] ** 2
        self.node_of = np.full(len(xyz), -1)
        self.node_of[self.rows] = self.inv

    def paths(self, rows, ids, power, side_cost, stem_cost) -> np.ndarray:
        """Tree number per voxel. Cost of a step = length ** power.

        power: a high value punishes gaps. side_cost > 1 stretches the horizontal part of a step,
        so to climb the own trunk is cheaper than to cross into a neighbour's crown.
        stem_cost < 1 makes a step between two stem cells cheaper.
        """
        n = len(self.xyz)
        out = np.zeros(len(self.node_of), int)
        if len(rows) == 0:
            return out
        w = (side_cost ** 2 * self.dxy2 + self.dz2) ** (power / 2) * np.where(self.stem[self.a] & self.stem[self.b], stem_cost, 1.0) + 1e-9
        g = coo_matrix((w, (self.a, self.b)), shape=(n, n)).tocsr()
        g = g.maximum(g.T)
        src, first = np.unique(self.node_of[rows], return_index=True)
        seed = np.zeros(n, int)
        seed[src] = ids[first]
        _, _, s = dijkstra(g, directed=False, indices=src, min_only=True, return_predecessors=True)
        lab = np.where(s >= 0, seed[np.maximum(s, 0)], 0)
        out[self.rows] = lab[self.inv]
        return out


def nearest_stem(xyz, pred, rows, ids) -> np.ndarray:
    """Simple alternative to the paths: the nearest trunk in x,y."""
    out = np.zeros(len(xyz), int)
    if len(rows) == 0:
        return out
    c = np.array([xyz[rows[ids == k], :2].mean(axis=0) for k in range(1, ids.max() + 1)])
    t = np.flatnonzero(pred != GROUND)
    out[t] = cKDTree(c).query(xyz[t, :2])[1] + 1
    return out


def chm_watershed(xyz, h, pred, cell, sigma_m, min_dist_m, min_height=2.0) -> np.ndarray:
    ij = np.floor(xyz[:, :2] / cell).astype(int)
    ij -= ij.min(axis=0)
    chm = np.full(ij.max(axis=0) + 1, -np.inf)
    np.maximum.at(chm, (ij[:, 0], ij[:, 1]), h)
    # An empty cell gets the nearest value, but only within 1 m (outside the plot stays empty).
    empty = np.isinf(chm)
    d, near = distance_transform_edt(empty, return_indices=True)
    chm = np.where(d * cell <= 1.0, chm[tuple(near)], 0.0)
    s = gaussian_filter(chm, sigma_m / cell)
    top = peak_local_max(s, min_distance=max(1, round(min_dist_m / cell)), threshold_abs=min_height, exclude_border=False)
    marks = np.zeros(s.shape, int)
    marks[tuple(top.T)] = np.arange(1, len(top) + 1)
    crown = watershed(-s, marks, mask=chm >= min_height)
    out = np.zeros(len(xyz), int)
    t = pred != GROUND
    out[t] = crown[ij[t, 0], ij[t, 1]]
    return out
