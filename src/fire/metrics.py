"""Metrics per 20 m cell, and thinning to one uniform number of laser pulses per cell.

A pulse is kept or dropped as a whole, with all its returns: that is how a sparser scan would look.
"""
import numpy as np

from align import at
from common import CELL, SIZE, SQUARES, WORK, points

PULSES = 160      # per 20 m cell = 0.4 per m2, chosen from the pulse counts below, before any change was computed
NAMES = ["height_p95", "canopy_cover", "fuel_0.5_4", "fuel_4_15", "fuel_15_up"]
K = SIZE // CELL
MIN_RETURNS = 10


def load(square, year):
    """All points of the square: cell number, height above the 2022 ground model, first-return flag, pulse number.

    2022: the time stamp is unique for each pulse. 2018: it is not (two beams at once), but the returns of one pulse
    follow each other in the file, so a new pulse starts where that order breaks.
    """
    dtm = np.load(WORK / f"dtm_{square}.npy").astype(float)
    out, count = [], 0
    for x, y, z, p in points(square, year):
        key, r = np.asarray(p.gps_time), np.asarray(p.return_number)
        if year == 2018:
            n = np.asarray(p.number_of_returns)
            new = np.ones(len(r), bool)
            new[1:] = (np.diff(r.astype(int)) != 1) | (np.diff(key) != 0) | (n[1:] != n[:-1])
            key = (count + np.cumsum(new)).astype(float)
            count = key[-1]
        cell = (y // CELL).astype(np.int32) * K + (x // CELL).astype(np.int32)
        out.append((cell.astype(np.int16), (z - at(dtm, x, y)).astype(np.float32), r == 1, key))
    return [np.concatenate([o[i] for o in out]) for i in range(4)]


def noise(t, seed):
    """A random number in [0, 1) for each pulse: the same for all returns of one pulse."""
    h = t.view(np.uint64) ^ np.uint64((seed * 0x9E3779B97F4A7C15 + 0x1234567) % 2**64)
    for shift, mul in ((30, 0xBF58476D1CE4E5B9), (27, 0x94D049BB133111EB)):
        h = (h ^ (h >> np.uint64(shift))) * np.uint64(mul)
    return ((h ^ (h >> np.uint64(31))) >> np.uint64(11)).astype(float) / 2**53


def thin(cell, first, t, per_cell, seed):
    """Keep exactly `per_cell` pulses in each cell (cells with fewer keep all). Returns a mask for all returns."""
    u = noise(t, seed)
    n = np.bincount(cell[first], minlength=K * K)
    guess = np.minimum(1, 2 * per_cell / np.maximum(n, 1) + 20 / np.maximum(n, 1))  # first a rough cut, for speed
    i = np.flatnonzero(first & (u < guess[cell]))
    i = i[np.lexsort((u[i], cell[i]))]
    c = cell[i]
    start = np.searchsorted(c, np.arange(K * K))
    last = start + per_cell - 1
    limit = np.full(K * K, 1.0)
    ok = (last < len(c)) & (n >= per_cell)
    ok[ok] = c[last[ok]] == np.flatnonzero(ok)
    limit[ok] = u[i[last[ok]]]
    return u <= limit[cell]


def metrics(cell, h, first):
    """Array (5, 2500). NaN where there are too few returns."""
    c1, h1 = cell[first], h[first]
    n1 = np.bincount(c1, minlength=K * K)
    i = np.lexsort((h1, c1))
    end = np.cumsum(n1)
    pos = np.clip(end - n1 + np.ceil(0.95 * n1).astype(int) - 1, 0, len(h1) - 1)
    some = n1 >= MIN_RETURNS
    p95 = np.where(some, h1[i][pos], np.nan)
    cnt = lambda m: np.bincount(cell[m], minlength=K * K).astype(float)
    share = lambda a, b: np.where(b >= MIN_RETURNS, a / np.maximum(b, 1), np.nan)
    low, mid = cnt(h <= 4), cnt(h <= 15)
    return np.stack([p95, share(np.bincount(c1[h1 > 4], minlength=K * K).astype(float), np.where(some, n1, 0)),
                     share(cnt((h > 0.5) & (h <= 4)), low), share(cnt((h > 4) & (h <= 15)), mid), share(cnt(h > 15), cnt(h > -np.inf))])


if __name__ == "__main__":
    for s in SQUARES:
        ok = np.load(WORK / f"masks_{s}.npz")["usable"].ravel()
        for year in (2018, 2022):
            cell, h, first, t = load(s, year)
            d = np.bincount(cell[first], minlength=K * K)[ok] / CELL**2
            same = len(np.unique(t[first])) / first.sum()
            print(s, year, "pulses per m2 in usable cells, percentiles 0.5 1 2 5 10 50 95:", np.percentile(d, (0.5, 1, 2, 5, 10, 50, 95)).round(2),
                  "| points per pulse %.2f | unique pulse times %.3f" % (len(h) / first.sum(), same),
                  "| cells below 0.3 0.4 0.5 0.6 1.0: ", [round(100 * float((d < v).mean()), 1) for v in (.3, .4, .5, .6, 1)], flush=True)
