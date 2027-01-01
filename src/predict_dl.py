"""Step 8a: predict classes with the frozen PTv3 (epoch 80) on this computer, without Kaggle.

The network, the features and the 6 m windows are copied from kaggle/ptv3_forest.ipynb (cells 8, 10 and 14). Nothing is trained.
Kaggle predicted in fp16 with fp32 as the fallback; this script uses fp32 only. `check` measures if that changes anything.
The voxels are those of the frozen Steps 2-4 (same rows as <processed>/trees/<file>.npz), and the features are rounded to
float16 like in export_kaggle.py. Labels are not read.

It needs PyTorch, which the rest of the project does not use, so it has its own environment (see README):
  .venv-dl/bin/python src/predict_dl.py check     validation files -> data/processed/cross/ptv3_local/
  .venv-dl/bin/python src/predict_dl.py test      the 11 test files -> data/processed_test/cross/ptv3/ (resumes per file)
  .venv-dl/bin/python src/predict_dl.py dir <folder>     all plots of another processed folder (src/revisit.py; never test files)
  .venv-dl/bin/python src/predict_dl.py time <validation file> cpu mps     only the three fullest windows, for the speed
"""

from __future__ import annotations

import json
import sys
import time
import zlib
from pathlib import Path

import numpy as np
import point_transformer_v3 as ptv3
import torch
import torch.nn as nn
from torch.torch_version import TorchVersion

from ground import height_above_ground

ROOT = Path(__file__).resolve().parent.parent
WEIGHTS = ROOT / "kaggle_data" / "ptv3_best.pt"
NET_VOXEL, CORE, MARGIN, K = 0.10, 6.0, 1.5, 4
FEATURES = ("h", "intensity_rank", "return_number", "n_returns", "return_ratio", "last_return")
FEATURE_SCALE = np.array([1 / 20, 1, 1 / 5, 1 / 5, 1, 1], np.float32)


class PTv3Seg(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = ptv3.PointTransformerV3(config=ptv3.Config(
            in_channels=len(FEATURES),
            enc_channels=(32, 64, 128, 192, 256), enc_num_heads=(2, 4, 8, 12, 16), enc_patch_sizes=(512,) * 5,
            dec_channels=(64, 64, 96, 128), dec_num_heads=(4, 4, 6, 8), dec_patch_sizes=(512,) * 4,
            drop_path=0.2), precision="fp32")
        self.head = nn.Linear(64, K)

    def forward(self, b):
        return self.head(self.net({"coord": b["coord"], "grid_coord": b["grid"], "feat": b["feat"], "offset": b["offset"]}).feat)


def load_model(device: str) -> nn.Module:
    torch.serialization.add_safe_globals([TorchVersion])   # a version text; everything else stays in the safe mode
    c = torch.load(WEIGHTS, map_location="cpu", weights_only=True)
    i = c["info"]
    assert c["epoch"] == 80 and i["finished"] and not i["quick_test"] and tuple(i["features"]) == FEATURES and i["plan"]["net_voxel"] == NET_VOXEL
    model = PTv3Seg()
    model.load_state_dict(c["model"], strict=True)
    return model.to(device).eval()


def load_voxels(folder: Path, name: str) -> tuple[np.ndarray, np.ndarray]:
    """Coordinates and features in the row order of Steps 3-4."""
    with np.load(folder / f"{name}.npz") as d, np.load(folder / "trees" / f"{name}.npz") as t:
        v, xyz = d["val"], t["xyz"]
        assert np.array_equal(d["xyz"][v], xyz), name
        h = height_above_ground(d["xyz"].astype(np.float64))[v]   # calculated and rounded exactly like in export_kaggle.py
        f = [h, *(d[k][v] for k in FEATURES[1:])]
    return xyz, np.column_stack([a.astype(np.float16) for a in f])


def to_sample(xyz: np.ndarray, feat: np.ndarray, idx: np.ndarray) -> tuple[dict, np.ndarray]:
    p = xyz[idx].astype(np.float64)
    p -= np.array([*p[:, :2].mean(0), p[:, 2].min()])
    g = np.floor(p / NET_VOXEL).astype(np.int64)
    g -= g.min(0)
    s = g.max(0) + 1
    _, first, inverse = np.unique((g[:, 0] * s[1] + g[:, 1]) * s[2] + g[:, 2], return_index=True, return_inverse=True)
    b = {"coord": p[first].astype(np.float32), "grid": (g[first] - g[first].min(0)).astype(np.int32),
         "feat": feat[idx[first]].astype(np.float32) * FEATURE_SCALE, "offset": np.array([len(first)])}
    return {k: torch.from_numpy(a) for k, a in b.items()}, inverse.reshape(-1)


def windows(xyz: np.ndarray):
    """(rows with margin, mask of the rows in the core) for each 6 m square that is not empty."""
    xy = xyz[:, :2]
    start = xy.min(0).astype(np.float64)
    nx, ny = np.floor((xy.max(0) - start) / CORE).astype(int) + 1
    for i in range(nx):
        for j in range(ny):
            lo = start + CORE * np.array([i, j])
            idx = np.flatnonzero(((xy >= lo - MARGIN) & (xy < lo + CORE + MARGIN)).all(1))
            core = ((xy[idx] >= lo) & (xy[idx] < lo + CORE)).all(1)
            if core.any():
                yield idx, core


@torch.no_grad()
def predict(model: nn.Module, xyz: np.ndarray, feat: np.ndarray, device: str, limit: int | None = None) -> np.ndarray:
    pred, W = np.full(len(xyz), 255, np.uint8), windows(xyz)
    if limit:   # the fullest windows, for a careful time estimate
        W = sorted(W, key=lambda w: -len(w[0]))[:limit]
    for idx, core in W:
        b, inverse = to_sample(xyz, feat, idx)
        t0 = time.time()
        logits = model({k: v.to(device) for k, v in b.items()}).float().cpu()
        if not torch.isfinite(logits).all():
            raise RuntimeError("The model gives NaN values")
        pred[idx[core]] = logits.argmax(1).numpy().astype(np.uint8)[inverse][core]
        if limit:
            print(f"  {device}: {len(idx):,} voxels, {len(b['coord']):,} network points, {time.time() - t0:.1f} s", flush=True)
    assert limit or (pred < K).all()
    return pred


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "time":
        name = sys.argv[2]
        xyz, feat = load_voxels(ROOT / "data" / "processed", name)
        for device in sys.argv[3:]:
            p = predict(load_model(device), xyz, feat, device, limit=3)
            with np.load(ROOT / "kaggle_data" / "dl_predictions" / f"{name}.npz") as k:
                m = p < 255
                print(f"  {device}: same class as Kaggle for {100 * (p[m] == k['pred'][m]).mean():.3f} % of {m.sum():,} voxels", flush=True)
        return
    if mode == "dir":
        base = Path(sys.argv[2]).resolve()
        if "processed_test" in base.parts:
            sys.exit("This mode is not for the test files.")
        out, model = base / "cross" / "ptv3", load_model("cpu")
        out.mkdir(parents=True, exist_ok=True)
        for f in sorted((base / "trees").glob("*.npz")):
            np.save(out / f"{f.stem}.pred.npy", predict(model, *load_voxels(base, f.stem), "cpu"))
        return
    if mode not in ("check", "test"):
        sys.exit(__doc__)
    device = sys.argv[2] if len(sys.argv) > 2 else "cpu"
    base = ROOT / "data" / ("processed" if mode == "check" else "processed_test")
    out = base / "cross" / ("ptv3_local" if mode == "check" else "ptv3")
    if mode == "check":
        names = sorted(p.stem.removeprefix("val__") for p in (ROOT / "kaggle_data").glob("val__*.npz"))
    else:
        names = sorted(p.name.removesuffix(".pred.npy") for p in (base / "cross" / "main").glob("*.pred.npy"))
        if (ROOT / "results" / "dl_final_test.json").exists():
            sys.exit("The PTv3 test run was already done. It is done only once.")
    assert len(names) == (6 if mode == "check" else 11)
    out.mkdir(parents=True, exist_ok=True)
    model, total = load_model(device), 0.0
    for n in names:
        f = out / f"{n}.pred.npy"
        if f.exists():   # written in one step (rename), so an existing file is complete
            print(n, "exists", flush=True)
            continue
        xyz, feat = load_voxels(base, n)
        if mode == "check":   # the features must be those that Kaggle got
            with np.load(ROOT / "kaggle_data" / f"val__{n}.npz") as d:
                assert zlib.crc32(xyz.tobytes()) == int(d["xyz_crc32"]) and all(np.array_equal(feat[:, i], d[k]) for i, k in enumerate(FEATURES)), n
        t0 = time.time()
        p = predict(model, xyz, feat, device)
        np.save(out / "part.npy", p)
        (out / "part.npy").rename(f)
        total += time.time() - t0
        same = ""
        if mode == "check":
            with np.load(ROOT / "kaggle_data" / "dl_predictions" / f"{n}.npz") as k:
                same = f", same class as Kaggle: {100 * (p == k['pred']).mean():.3f} %"
        print(f"{n} {len(p):,} voxels, {time.time() - t0:.0f} s{same}", flush=True)
    (out / "run.json").write_text(json.dumps({"device": device, "torch": str(torch.__version__), "seconds": total}) + "\n")
    print("PREDICT_OK", f"{total / 60:.1f} min on {device}")


if __name__ == "__main__":
    main()
