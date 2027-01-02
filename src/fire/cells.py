"""Five measures per 20 m cell for both years, 10 thinning seeds, plus the side versions named in rules.md. Prints no change.

Writes data/fire/work/cells_<square>.npz.
"""
import numpy as np

import common
from common import SQUARES, WORK
from metrics import K, PULSES, load, metrics, thin

SEEDS = 10
SURE = (10, 12, 13)  # flight lines whose shift comes from labelled ground points


def seeds(cell, h, first, key):
    out = []
    for s in range(SEEDS):
        k = thin(cell, first, key, PULSES, s)
        out.append(metrics(cell[k], h[k], first[k]))
    return np.array(out, np.float32)


def main():
    for s in SQUARES:
        out = {}
        for year in (2018, 2022):
            cell, h, first, key = load(s, year)
            out[f"n{year}"] = np.bincount(cell[first], minlength=K * K)
            out[f"thin{year}"] = seeds(cell, h, first, key)
            out[f"full{year}"] = metrics(cell, h, first).astype(np.float32)
            del cell, h, first, key
        # Side version: official datum change only (rules.md).
        original = common.correct
        common.correct = lambda x, y, z, line: (x, y, z)
        d = load(s, 2018)
        out["n2018_official_only"] = np.bincount(d[0][d[2]], minlength=K * K)
        out["thin2018_official_only"] = seeds(*d)
        common.correct = original
        # Share of 2018 pulses from the flight lines with a sure shift.
        sure = np.zeros(K * K)
        for x, y, z, p in common.points(s, 2018):
            m = (np.asarray(p.return_number) == 1) & np.isin(np.asarray(p.point_source_id), SURE)
            sure += np.bincount((y[m] // 20).astype(int) * K + (x[m] // 20).astype(int), minlength=K * K)
        out["sure_share"] = sure / np.maximum(out["n2018"], 1)
        np.savez_compressed(WORK / f"cells_{s}.npz", **out)
        print(s, "saved", {k: v.shape for k, v in out.items()}, flush=True)


if __name__ == "__main__":
    main()
