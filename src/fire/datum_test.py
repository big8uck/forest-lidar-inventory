"""Is the remaining shift real? Ground-only position test with three versions of the 2018 coordinates, per flight line.

Ground shape only (no canopy), so burnt squares can be used too. Writes results/fire/datum_test.json.
"""
import json

import laspy
import numpy as np
from scipy.ndimage import gaussian_filter

from align import at, block_ci
from common import OUT, SIZE, SQUARES, WORK, files, to_gda2020


def fit(dtm, gx, gy, x, y, z, line):
    m = (x > 5) & (x < SIZE - 5) & (y > 5) & (y < SIZE - 5)
    x, y, z, line = x[m], y[m], z[m], line[m]
    dz, ax, ay = z - at(dtm, x, y), at(gx, x, y), at(gy, x, y)
    k = np.abs(dz - np.median(dz)) < 1.5
    for _ in range(3):  # refit without outliers
        A = np.c_[-ax, -ay, np.ones(len(ax))]
        c = np.linalg.lstsq(A[k], dz[k], rcond=None)[0]
        r = dz - A @ c
        k = np.abs(r) < 3 * 1.4826 * np.median(np.abs(r[k]))
    b = (y // 100).astype(int) * 10 + (x // 100).astype(int)
    A, v, b = A[k], dz[k], b[k]
    ci, _ = block_ci(v, b, lambda i: np.linalg.lstsq(A[i], v[i], rcond=None)[0], n=200)
    return {"n": int(k.sum()), "dx_dy_dz": np.round(c, 3).tolist(), "ci95": ci, "spread_after_fit": round(float(r[k].std()), 3)}


if __name__ == "__main__":
    out = {}
    for s, (e, n) in SQUARES.items():
        dtm = np.load(WORK / f"dtm_{s}.npy").astype(float)
        gy, gx = np.gradient(gaussian_filter(dtm, 1))
        p = laspy.read(files(s, 2018)[0])
        x0, y0 = np.asarray(p.x), np.asarray(p.y)
        m = (np.asarray(p.classification) == 2) & (x0 > e - 9) & (x0 < e + 1009) & (y0 > n - 9) & (y0 < n + 1009)
        x0, y0, z, line = x0[m], y0[m], np.asarray(p.z)[m], np.asarray(p.point_source_id)[m]
        x1, y1 = to_gda2020(x0, y0)
        r = {"stated_GDA94_changed_to_GDA2020": fit(dtm, gx, gy, x1 - e, y1 - n, z, line),
             "no_datum_change": fit(dtm, gx, gy, x0 - e, y0 - n, z, line),
             "test_extra_shift_2_east_minus1_north": fit(dtm, gx, gy, x0 - e + 2, y0 - n - 1, z, line),
             "no_datum_change_by_flight_line": {int(l): fit(dtm, gx, gy, x0[line == l] - e, y0[line == l] - n, z[line == l], line[line == l])
                                                for l in np.unique(line) if (line == l).sum() > 5000}}
        out[s] = r
        print(s); [print("  ", k, v) for k, v in r.items()]
    (OUT / "datum_test.json").write_text(json.dumps(out, indent=1))
