"""Shared parts of the fire phase: squares, files, official datum change, reading points."""
import json
from pathlib import Path

import laspy
import numpy as np
import pyproj

RAW, WORK, OUT = Path("data/fire/raw"), Path("data/fire/work"), Path("results/fire")
# South-west corners in metres, GDA2020 / MGA zone 55 (EPSG 7855). Each square is 1 km x 1 km.
SQUARES = {"A": (741000, 5867000), "B": (740000, 5866000), "C": (742000, 5865000), "D": (737000, 5867000)}
PRE = {"A": "7405866", "B": "7405866", "C": "7425864", "D": "7365866"}
SIZE, CELL = 1000, 20
NOISE = (7, 18)  # point classes for low and high noise

pyproj.network.set_network_enabled(False)
_T = pyproj.Transformer.from_crs(28355, 7855, always_xy=True)
assert "GDA94 to GDA2020 (1)" in _T.description, _T.description  # official 7-parameter transformation, EPSG 8048


def to_gda2020(x, y):
    """GDA94 / MGA 55 -> GDA2020 / MGA 55 with the official transformation."""
    return _T.transform(x, y)


def correct(x, y, z, line):
    """Remove the offset that remains after the official datum change (made by correction.py; one shift per flight line)."""
    c = json.loads((OUT / "correction.json").read_text())
    dx, dy = np.full(len(x), c["other_lines"][0]), np.full(len(x), c["other_lines"][1])
    for k, (a, b) in c["lines"].items():
        m = line == int(k)
        dx[m], dy[m] = a, b
    return x - dx, y - dy, z - c["dz"]


def files(square, year):
    if year == 2018:
        return [RAW / f"Eden201803-LID2-C3-AHD_{PRE[square]}_55_0002_0002.laz"]
    e, n = SQUARES[square]
    return [RAW / f"Eden2022-C1-AHD-10ppm_{e + i}-{n + j}_55_500m_500m.laz" for i in (0, 500) for j in (0, 500)]


def points(square, year, chunk=2_000_000, margin=0, corrected=True):
    """Yield chunks of points inside the square: x, y relative to its corner (GDA2020), z, and the laspy record."""
    e0, n0 = SQUARES[square]
    for path in files(square, year):
        with laspy.open(path) as f:
            for p in f.chunk_iterator(chunk):
                x, y, z = np.asarray(p.x), np.asarray(p.y), np.asarray(p.z)
                if year == 2018:
                    m = (x > e0 - 5 - margin) & (x < e0 + SIZE + 5 + margin) & (y > n0 - 5 - margin) & (y < n0 + SIZE + 5 + margin)
                    p, x, y, z = p[m], x[m], y[m], z[m]
                    if not len(x):
                        continue
                    x, y = to_gda2020(x, y)
                    if corrected:
                        x, y, z = correct(x, y, z, np.asarray(p.point_source_id))
                x, y = x - e0, y - n0
                m = (x >= -margin) & (x < SIZE + margin) & (y >= -margin) & (y < SIZE + margin)
                m &= ~np.isin(np.asarray(p.classification), NOISE)
                if m.any():
                    yield x[m], y[m], z[m], p[m]
