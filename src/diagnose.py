"""Step 2e: where do the errors sit? Validation only. Writes results/rf_diagnosis.json.

Confusion by height above ground, and stem scores near breast height (1.0-1.6 m, needed for DBH).
"""

from __future__ import annotations

import json

import numpy as np

from features import NAMES
from pointio import RESULTS_DIR
from render import final_prediction
from rfcommon import MERGED, collection, confusion, features
from train_rf import val_files

BINS = [(-5, 2), (2, 5), (5, 10), (10, 15), (15, 20), (20, 50)]
BREAST = (1.0, 1.6)


def main() -> None:
    out, breast = {}, {}
    for p, v, r in val_files():
        h = np.asarray(features(p)[:, NAMES.index("height_above_ground")])[v]
        y, pred = r["y4"][v], final_prediction(p)
        for name in (collection(p), "all"):
            cms = out.setdefault(name, [np.zeros((4, 4), int) for _ in BINS])
            for i, (a, b) in enumerate(BINS):
                m = (h >= a) & (h < b)
                cms[i] += confusion(y[m], pred[m], len(MERGED))
            m = (h >= BREAST[0]) & (h < BREAST[1])
            breast[name] = breast.get(name, 0) + confusion(y[m], pred[m], len(MERGED))
    (RESULTS_DIR / "rf_diagnosis.json").write_text(json.dumps(
        {"bins": BINS, "cm": {k: [c.tolist() for c in v] for k, v in out.items()},
         "breast": {k: c.tolist() for k, c in breast.items()}}) + "\n")


if __name__ == "__main__":
    main()
