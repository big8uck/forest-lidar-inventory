"""Step 6d: what are the false trees of Method A on the test files? Description only, made after the test run.

Nothing is changed or scored again. Output: results/final_false_trees.json
Usage: .venv/bin/python src/false_trees.py
"""

from __future__ import annotations

import json
import os

os.environ["FOREST_PROCESSED"] = "processed_test"         # before the other modules are imported

import numpy as np

from pointio import RESULTS_DIR
from run_trees import load
from tree_eval import score, truth
from tree_input import TREE_DIR


def main() -> None:
    F, res = json.loads((RESULTS_DIR / "final_test.json").read_text()), {}
    for name, r in F.items():
        d = load(name)
        t, *_ = truth(name, d["label"], d["tree"], d["h"])
        s = score(t, np.load(TREE_DIR / f"{name}.A.npy"))
        assert len(s["false"]) == r["A"]["false"], name
        I = s["inter"][:, s["false"]] / np.maximum(s["inter"][:, s["false"]].sum(axis=0), 1)
        one = I[1:].max(axis=0) > 0.5
        res[name] = {"false": len(s["false"]), "no_tree": int((I[0] > 0.5).sum()), "one_tree": int(one.sum()),
                     "one_tree_also_found": int((one & (s["match"][I[1:].argmax(axis=0)] > 0)).sum())}
    (RESULTS_DIR / "final_false_trees.json").write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
