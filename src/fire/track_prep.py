"""Step B5, input: first returns of both years, thinned exactly as in B2 (160 pulses per 20 m cell, same function, same seeds).

data/fire/work/tops_<square>.npz:
  p2018_<seed>, p2022_<seed>   x, y, height above the 2022 ground (seeds 0-9 = the seeds of B2; 2022 also 10-19 for the noise test)
  full2018, full2022           highest first return per 1 m pixel, all pulses (NaN = no pulse)
  line                         2018 flight line with the most pulses in each 20 m cell
Prints no change between the years.
"""
import sys

import numpy as np

from align import at
from common import CELL, SIZE, SQUARES, WORK, points
from metrics import K, PULSES, thin

SEEDS = 10


def first_returns(square, year):
    dtm, out, count = np.load(WORK / f"dtm_{square}.npy").astype(float), [], 0
    for x, y, z, p in points(square, year):
        key, r = np.asarray(p.gps_time), np.asarray(p.return_number)
        if year == 2018:   # pulse numbers as in metrics.load
            n = np.asarray(p.number_of_returns)
            new = np.ones(len(r), bool)
            new[1:] = (np.diff(r.astype(int)) != 1) | (np.diff(key) != 0) | (n[1:] != n[:-1])
            key = (count + np.cumsum(new)).astype(float)
            count = key[-1]
        f = r == 1
        out.append((x[f].astype(np.float32), y[f].astype(np.float32), (z - at(dtm, x, y))[f].astype(np.float32), key[f],
                    np.asarray(p.point_source_id)[f].astype(np.int16)))
    return [np.concatenate([o[i] for o in out]) for i in range(5)]


def main():
    for s in sys.argv[1:] or SQUARES:
        out = {}
        for year in (2018, 2022):
            x, y, h, key, line = first_returns(s, year)
            cell = (np.minimum(y, SIZE - 1e-3) // CELL).astype(np.int32) * K + (np.minimum(x, SIZE - 1e-3) // CELL).astype(np.int32)
            first = np.ones(len(x), bool)
            for seed in range(SEEDS if year == 2018 else 2 * SEEDS):
                k = thin(cell, first, key, PULSES, seed)
                out[f"p{year}_{seed}"] = np.c_[x[k], y[k], h[k]]
            top = np.full(SIZE * SIZE, -np.inf, np.float32)
            np.maximum.at(top, np.minimum(y.astype(int), SIZE - 1) * SIZE + np.minimum(x.astype(int), SIZE - 1), h)
            out[f"full{year}"] = np.where(np.isfinite(top), top, np.nan).reshape(SIZE, SIZE)
            if year == 2018:
                ids = np.unique(line)
                out["line"] = ids[np.argmax([np.bincount(cell[line == i], minlength=K * K) for i in ids], axis=0)]
            del x, y, h, key, line, cell, first
        np.savez_compressed(WORK / f"tops_{s}.npz", **out)
        print(s, "saved", len(out), "arrays", flush=True)


if __name__ == "__main__":
    main()
