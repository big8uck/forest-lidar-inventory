"""Step B5, pilot 2, 2022 points ONLY: the distance gate, and can the constellation matching find a known artificial shift?

Writes results/fire/tracking_pilot2.json.
"""
import json

import numpy as np

from common import OUT, SQUARES, WORK
from tops import assign, locate, move, tops
from track_pilot import chance

res = {}
for s in SQUARES:
    with np.load(WORK / f"tops_{s}.npz") as z:
        a, b = tops(z["p2022_0"]), tops(z["p2022_10"])
    res[s] = {"gate": {g: [round(len(assign(a, b, g)) / len(a), 3), round(chance(a, b, g), 3)] for g in (0.5, 1.0, 1.5, 2.0, 2.5)}, "known_shift": []}
    for k in range(5):
        rng = np.random.default_rng([5, k])
        true = np.r_[rng.uniform(-2, 2, 2), np.radians(rng.uniform(-0.2, 0.2))]
        moved = np.c_[move(a, true), a[:, 2]]
        r = locate(moved, b, rng)
        left = move(np.c_[move(moved, r["move"]), a[:, 2]], (0, 0, 0)) - a[:, :2]
        res[s]["known_shift"].append({"true_m_deg": [*true[:2].round(2).tolist(), round(float(np.degrees(true[2])), 3)], "error_m_mean_max": [round(float(np.linalg.norm(left, axis=1).mean()), 3), round(float(np.linalg.norm(left, axis=1).max()), 3)], "on": round(r["on"], 3)})
    print(s, json.dumps(res[s]), flush=True)
(OUT / "tracking_pilot2.json").write_text(json.dumps(res, indent=1))
