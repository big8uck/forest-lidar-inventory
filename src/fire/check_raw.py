"""Check the ELVIS files of the fire phase (read only): density, classes, returns, dates, map system.

Run from the project root: .venv/bin/python src/fire/check_raw.py
Writes results/fire/raw_check.json.
"""
import json
from datetime import datetime, timedelta
from pathlib import Path

import laspy
import numpy as np

RAW = Path("data/fire/raw")
OUT = Path("results/fire/raw_check.json")
# South-west corners in metres, MGA zone 55. Each square is 1 km x 1 km.
# The 1.8 m shift between GDA94 (2018) and GDA2020 (2022) is ignored here: it does not matter for counts.
SQUARES = {"A": (741000, 5867000), "B": (740000, 5866000), "C": (742000, 5865000), "D": (737000, 5867000)}
PRE = {"A": "7405866", "B": "7405866", "C": "7425864", "D": "7365866"}
CELL = 10  # metres, for the share of empty cells


def files(square, year):
    if year == 2018:
        return [RAW / f"Eden201803-LID2-C3-AHD_{PRE[square]}_55_0002_0002.laz"]
    e, n = SQUARES[square]
    return [RAW / f"Eden2022-C1-AHD-10ppm_{e + i}-{n + j}_55_500m_500m.laz" for i in (0, 500) for j in (0, 500)]


def check(square, year):
    e0, n0 = SQUARES[square]
    k = 1000 // CELL
    grid, classes, returns = np.zeros((k, k), int), np.zeros(256, int), np.zeros(16, int)
    first = total = withheld = 0
    zmin, zmax, tmin, tmax = np.inf, -np.inf, np.inf, -np.inf
    meta = []
    for path in files(square, year):
        with laspy.open(path) as f:
            h = f.header
            crs = [v.string.strip("\0")[:90] for v in h.vlrs if hasattr(v, "string")]
            keys = [[g.id, g.value_offset] for v in h.vlrs if hasattr(v, "geo_keys") for g in v.geo_keys if g.id in (3072, 4096)]
            meta.append({"version": str(h.version), "format": h.point_format.id, "created": str(h.creation_date),
                         "points": h.point_count, "gps_standard": int(h.global_encoding.gps_time_type),
                         "crs": crs, "geo_keys": keys})
            for p in f.chunk_iterator(2_000_000):
                x, y, z = np.asarray(p.x), np.asarray(p.y), np.asarray(p.z)
                m = (x >= e0) & (x < e0 + 1000) & (y >= n0) & (y < n0 + 1000)
                if not m.any():
                    continue
                total += int(m.sum())
                np.add.at(grid, (((y[m] - n0) // CELL).astype(int), ((x[m] - e0) // CELL).astype(int)), 1)
                classes += np.bincount(np.asarray(p.classification)[m], minlength=256)
                returns += np.bincount(np.asarray(p.number_of_returns)[m], minlength=16)
                first += int((np.asarray(p.return_number)[m] == 1).sum())
                withheld += int(np.asarray(p.withheld)[m].sum())
                t = np.asarray(p.gps_time)[m]
                zmin, zmax = min(zmin, z[m].min()), max(zmax, z[m].max())
                tmin, tmax = min(tmin, t.min()), max(tmax, t.max())
    day = lambda t: str(datetime(1980, 1, 6) + timedelta(seconds=float(t) + 1e9)) if meta[0]["gps_standard"] else None
    return {"points": total, "points_per_m2": round(total / 1e6, 2), "first_returns_per_m2": round(first / 1e6, 2),
            "points_per_m2_p5_p50_p95": [round(float(v), 2) for v in np.percentile(grid / CELL**2, (5, 50, 95))],
            "empty_cells_percent": round(float((grid == 0).mean() * 100), 2),
            "classes_percent": {int(c): round(100 * classes[c] / total, 2) for c in np.flatnonzero(classes)},
            "pulse_returns_percent": {int(c): round(100 * returns[c] / total, 1) for c in np.flatnonzero(returns)},
            "withheld": withheld, "z": [round(float(zmin), 1), round(float(zmax), 1)],
            "gps_time": [float(tmin), float(tmax)], "utc_about": [day(tmin), day(tmax)], "files": meta}


if __name__ == "__main__":
    res = {s: {y: check(s, y) for y in (2018, 2022)} for s in SQUARES}
    OUT.write_text(json.dumps(res, indent=1))
    for s, r in res.items():
        for y, v in r.items():
            print(s, y, {k: w for k, w in v.items() if k != "files"})
            print("    ", v["files"][0])
