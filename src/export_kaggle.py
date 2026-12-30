"""Step 7a: export the 5 cm voxels of TRAIN and VALIDATION for the deep-learning notebook on Kaggle.

Copied from the rail project (export_colab.py) and adapted. Only dev files: the test split is never read.
The voxels come from data/processed/ (Step 2), so the collection offset is applied and duplicates are removed.
RMIT and TUWIEN are one dev file each: it is cut into a train part and a validation part. The 1 m buffer stays in the
train part as context, without a label.

One flat file per plot and part, kaggle_data/<train|val>__<file>.npz (git-ignored), and kaggle_data/meta.json:
  xyz            float32, metres
  label          uint8: 0 ground, 1 stem, 2 live branches, 3 woody branches; 255 = never in the loss or in a score
                 (out-points, unclassified, buffer)
  is_out, is_buffer   why a voxel has no label. Not a network input: a real scan has no such flag.
  h              float16, height above the ground model (from the points, not from labels)
  intensity_rank, return_number, n_returns, return_ratio, last_return   float16, voxel means
No RGB: in this dataset it shows the labels.

The rows of a val file are exactly the rows of data/processed/trees/<file>.npz, so a prediction can be used in Steps 3-4.
`xyz_crc32` is a short fingerprint of the coordinates. The notebook copies it, and evaluate_dl.py checks it.

Usage: .venv/bin/python src/export_kaggle.py
"""

from __future__ import annotations

import json
import shutil
import zlib

import numpy as np

from ground import height_above_ground
from pointio import PROJECT_ROOT, find_data_dir, read_split
from preprocess import OUT, UNCLASSIFIED, VOXEL_M, out_path
from rfcommon import IGNORE, MERGED
from runinfo import run_isolated
from split import SPLIT_PATH
from tree_input import TREE_DIR

OUT_DIR = PROJECT_ROOT / "kaggle_data"
RETURNS = ("intensity_rank", "return_number", "n_returns", "return_ratio", "last_return")


def xyz_crc32(xyz: np.ndarray) -> int:
    return zlib.crc32(np.ascontiguousarray(xyz, dtype="<f4").tobytes())


def export(rel: str) -> dict:
    p = out_path(rel)
    with np.load(p) as f:
        d = {k: f[k] for k in ("xyz", "label", "val", "buffer", *RETURNS)}
    d["h"] = height_above_ground(d["xyz"].astype(np.float64))
    res = {}
    for part, m in (("train", ~d["val"]), ("val", d["val"])):
        if not m.any():
            continue
        lab, buf = d["label"][m], d["buffer"][m]
        a = {"xyz": d["xyz"][m], "label": np.where((lab == OUT) | (lab == UNCLASSIFIED) | buf, IGNORE, lab).astype(np.uint8),
             "is_out": lab == OUT, "is_buffer": buf, **{k: d[k][m].astype(np.float16) for k in ("h", *RETURNS)}}
        assert all(np.isfinite(a[k]).all() for k in ("xyz", "h", *RETURNS))
        if part == "val":   # same rows as the input of Steps 3-4
            with np.load(TREE_DIR / f"{p.stem}.npz") as t:
                assert np.array_equal(t["xyz"], a["xyz"]) and np.array_equal(t["label"] == OUT, a["is_out"])
        crc, out = xyz_crc32(a["xyz"]), OUT_DIR / f"{part}__{p.stem}.npz"
        np.savez_compressed(out, **a, xyz_crc32=np.uint32(crc))
        with np.load(out) as t:
            assert xyz_crc32(t["xyz"]) == crc and np.array_equal(t["label"], a["label"])
        area = 0.25 * len(np.unique(np.floor(a["xyz"][:, :2] / 0.5).astype(np.int64), axis=0))
        res[out.stem] = {"part": part, "collection": rel.split("/")[0], "file": p.stem, "voxels": int(m.sum()), "xyz_crc32": crc,
                         "bytes": out.stat().st_size, "out_points": int(a["is_out"].sum()), "buffer": int(buf.sum()),
                         "voxels_per_m2": round(len(lab) / area, 1),
                         "class_counts": np.bincount(a["label"][a["label"] != IGNORE], minlength=len(MERGED)).tolist()}
    return {"files": res}


def main() -> None:
    if shutil.disk_usage(PROJECT_ROOT).free < 5e9:
        raise SystemExit("Less than 5 GB of free disk space. Stopped before writing.")
    split = read_split(find_data_dir()).set_index("path")["split"]
    OUT_DIR.mkdir(exist_ok=True)
    meta = {"class_names": MERGED, "ignore": IGNORE, "voxel_size_m": VOXEL_M, "files": {}}
    for col in json.loads(SPLIT_PATH.read_text())["collections"].values():
        for rel in col["files"]:
            assert split[rel] == "dev", rel
            meta["files"] |= run_isolated(export, (rel,))["files"]
    (OUT_DIR / "meta.json").write_text(json.dumps(meta, indent=1) + "\n")
    for part in ("train", "val"):
        F = [f for f in meta["files"].values() if f["part"] == part]
        n = np.sum([f["class_counts"] for f in F], axis=0)
        print(f"{part}: {len(F)} files, {sum(f['voxels'] for f in F):,} voxels, {sum(f['out_points'] for f in F):,} out-points, "
              f"{sum(f['bytes'] for f in F) / 1e6:.0f} MB, labelled voxels {dict(zip(MERGED, n.tolist()))}")
        for c in dict.fromkeys(f["collection"] for f in F):
            G = [f for f in F if f["collection"] == c]
            print(f"  {c:7s} {len(G):2d} files, {sum(f['voxels'] for f in G):>10,} voxels, {min(f['voxels_per_m2'] for f in G):,.0f}-{max(f['voxels_per_m2'] for f in G):,.0f} voxels per m2")
    print("EXPORT_OK")


if __name__ == "__main__":
    main()
