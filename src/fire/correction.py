"""Offset that remains after the official datum change: one (dx, dy) per flight line, one dz for all. Ground points only.

dx, dy: ground shape of all squares (a fire does not move hills). dz: flat unburnt ground of squares A and B only.
Writes results/fire/correction.json, which common.correct() uses.
"""
import json

import laspy
import numpy as np
from scipy.ndimage import gaussian_filter

from align import FLAT, at, block_ci
from common import CELL, OUT, SIZE, SQUARES, WORK, files, to_gda2020

rows, parts = [], {}
for q, (s, (e, n)) in enumerate(SQUARES.items()):
    dtm = np.load(WORK / f"dtm_{s}.npy").astype(float)
    gy, gx = np.gradient(gaussian_filter(dtm, 1))
    p = laspy.read(files(s, 2018)[0])
    x, y = np.asarray(p.x), np.asarray(p.y)
    c = np.asarray(p.classification)
    last = np.asarray(p.return_number) == np.asarray(p.number_of_returns)
    m = ((c == 2) | ((c == 12) & last)) & (x > e - 9) & (x < e + 1009) & (y > n - 9) & (y < n + 1009)
    x, y = to_gda2020(x[m], y[m])
    parts[s] = q, x - e, y - n, np.asarray(p.z)[m], np.asarray(p.point_source_id)[m] + 100 * (c[m] == 12), dtm, gx, gy


def system(s, shift=(0, 0)):
    q, x, y, z, line, dtm, gx, gy = parts[s]
    x, y = x - shift[0], y - shift[1]
    m = (x > 5) & (x < SIZE - 5) & (y > 5) & (y < SIZE - 5)
    x, y = x[m], y[m]
    return np.c_[-at(gx, x, y), -at(gy, x, y)], z[m] - at(dtm, x, y), line[m], q * 1000 + (y // 100).astype(int) * 10 + (x // 100).astype(int), x, y


# Class 12 is "overlap": the ground of a second flight line is stored there, without a ground label. Its last returns are
# used for lines 11 and 14 (key 111, 114). Lines 112 and 113 are only a test of this: they must agree with 12 and 13.
lines = {}
for l in (10, 12, 13, 111, 112, 113, 114):
    shift = np.zeros(2)
    for step in range(4):  # the ground is not linear: repeat until the rest is small
        S = [system(s, shift) for s in parts]
        A, v, b, sq = (np.concatenate([a[i][a[2] == l] for a in S]) for i in (0, 1, 3, 3))
        sq = sq // 1000
        A = np.c_[A, *[(sq == q).astype(float) for q in np.unique(sq)]]  # one height per square
        k = np.abs(v - np.median(v)) < 1.5
        for _ in range(3):
            c = np.linalg.lstsq(A[k], v[k], rcond=None)[0]
            r = v - A @ c
            k = np.abs(r) < 3 * 1.4826 * np.median(np.abs(r[k]))
        if step < 3:
            shift += c[:2]
    Ak, vk, bk = A[k], v[k], b[k]
    ci, nb = block_ci(vk, bk, lambda i: np.linalg.lstsq(Ak[i], vk[i], rcond=None)[0][:2], n=200)
    lines[l] = [round(float(i), 3) for i in shift]
    rows.append({"line": l, "points": int(k.sum()), "squares": [list(SQUARES)[int(q)] for q in np.unique(sq)], "dx_dy": lines[l],
                 "ci95": (np.array(ci) + shift).round(3).tolist(), "blocks": nb, "rest_after_last_step": np.round(c[:2], 4).tolist()})
    print(rows[-1])
other = np.mean(list(lines.values()), 0).round(3).tolist()
final = {**{l: v for l, v in lines.items() if l < 100}, 11: lines[111], 14: lines[114]}
V, B = [], []
for s in "AB":
    for l, sh in lines.items():
        if l > 100:
            continue
        A, v, line, b, x, y = system(s, sh)
        m = np.load(WORK / f"masks_{s}.npz")
        ok = (m["usable"] & (m["severity"] == 0))[(y // CELL).astype(int), (x // CELL).astype(int)]
        ok &= (line == l) & (np.degrees(np.arctan(np.hypot(A[:, 0], A[:, 1]))) < FLAT)
        V.append(v[ok]), B.append(b[ok])
V, B = np.concatenate(V), np.concatenate(B)
ci, nb = block_ci(V, B, lambda i: np.median(V[i]))
dz = float(np.median(V))
out = {"lines": final, "other_lines": other, "dz": round(dz, 3) if ci[0] * ci[1] > 0 else 0.0, "dz_median": round(dz, 3), "dz_ci95": ci,
       "dz_blocks": nb, "dz_points": len(V), "detail": rows}
print({k: v for k, v in out.items() if k != "detail"})
(OUT / "correction.json").write_text(json.dumps(out, indent=1))
