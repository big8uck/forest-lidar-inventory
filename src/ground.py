"""Ground model from the points alone (labels are never used).

1. Per 1 m cell take a low point (3rd lowest voxel, so one stray point is ignored).
2. Drop cells that stand above their surroundings (a bush or trunk hides the ground
   there) and cells far below them (noise under the ground).
3. Interpolate linearly between the low points that remain.
Height above ground = z minus this surface.
"""

from __future__ import annotations

import numpy as np
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
from scipy.ndimage import distance_transform_edt, grey_opening, median_filter

CELL_M = 1.0
K_LOWEST = 3
OPENING_CELLS = 5
MAX_ABOVE_M = 0.4   # above the morphological opening -> not ground
MAX_BELOW_M = 1.0   # below the local median -> noise


def ground_points(xyz: np.ndarray) -> np.ndarray:
    ij = np.floor(xyz[:, :2] / CELL_M).astype(np.int64)
    ij -= ij.min(axis=0)
    shape = ij.max(axis=0) + 1
    key = ij[:, 0] * shape[1] + ij[:, 1]
    order = np.lexsort((xyz[:, 2], key))
    ks = key[order]
    start = np.flatnonzero(np.r_[True, ks[1:] != ks[:-1]])
    n = np.diff(np.r_[start, len(ks)])
    low = xyz[order[start + np.minimum(K_LOWEST - 1, n - 1)]]

    grid = np.full(shape, np.nan)
    grid.ravel()[ks[start]] = low[:, 2]
    # Empty cells take the nearest value, only so the filters can run.
    near = distance_transform_edt(np.isnan(grid), return_distances=False, return_indices=True)
    grid = grid[tuple(near)]
    med = median_filter(grid, size=5, mode="nearest")
    fixed = np.where(grid < med - MAX_BELOW_M, med, grid)
    opened = grey_opening(fixed, size=(OPENING_CELLS, OPENING_CELLS), mode="nearest")
    ok = (grid - opened <= MAX_ABOVE_M) & (grid >= med - MAX_BELOW_M)
    return low[ok.ravel()[ks[start]]]


def height_above_ground(xyz: np.ndarray) -> np.ndarray:
    g = ground_points(xyz)
    z = LinearNDInterpolator(g[:, :2], g[:, 2])(xyz[:, :2])
    m = np.isnan(z)   # outside the outermost ground points
    if m.any():
        z[m] = NearestNDInterpolator(g[:, :2], g[:, 2])(xyz[m, :2])
    return xyz[:, 2] - z
