"""Step 1: explore FOR-instance and write results/data_summary.md.

Test files: only the header is read (point count, bounding box, field names).
Their points, labels and tree IDs are never loaded.

Usage: .venv/bin/python src/inspect_data.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import spearmanr

from pointio import (CLASSES, COLLECTIONS, RESULTS_DIR, TREE_CLASSES, find_data_dir,
                     load_points, read_header, read_split, read_tree_table)
from runinfo import run_isolated

GRID = 0.5        # cell size (m) used to measure the ground area that has points
N_SAMPLE = 5_000  # points per file for the spacing estimate


def plot_id(rel_path: str) -> int | None:
    """'NIBIO/plot_10_annotated.las' -> 10; None for RMIT/TUWIEN (no plot number)."""
    digits = "".join(ch for ch in Path(rel_path).stem if ch.isdigit())
    return int(digits) if digits else None


def disc(h) -> tuple[float, float, float]:
    """Centre and radius of a circular plot, from the header bounding box."""
    (x0, y0, _), (x1, y1, _) = h.mins, h.maxs
    return (x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0) / 2


def occupied_area(x: np.ndarray, y: np.ndarray) -> float:
    cells = np.floor(x / GRID).astype(np.int64) * 10**8 + np.floor(y / GRID).astype(np.int64)
    return len(np.unique(cells)) * GRID**2


def height_above_terrain(x, y, z, cls) -> np.ndarray:
    """Rough height: z minus the median Terrain height of the nearest 1 m cell.

    Uses the labels, so it is for exploration only, never as a model feature.
    """
    cx, cy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    g = cls == 2
    t = pd.DataFrame({"cx": cx[g], "cy": cy[g], "z": z[g]}).groupby(["cx", "cy"]).z.median()
    centres = np.array(t.index.tolist()) + 0.5
    _, j = cKDTree(centres).query(np.column_stack([cx, cy]) + 0.5)
    return z - t.to_numpy()[j]


def inspect_dev(data_dir: Path, rel_path: str, test_discs: list) -> dict:
    las = load_points(data_dir, rel_path)
    names = set(las.point_format.dimension_names)
    x, y, z = (np.asarray(getattr(las, a), dtype=np.float64) for a in "xyz")
    x, y = x - np.floor(x.min()), y - np.floor(y.min())
    ox, oy = np.floor(las.header.mins[:2])
    cls = np.asarray(las.classification).astype(int)
    tree = np.asarray(las["treeID"]).astype(int)
    inten = np.asarray(las.intensity)
    n, labelled, is_tree = len(x), ~np.isin(cls, (0, 3)), np.isin(cls, TREE_CLASSES)
    h = height_above_terrain(x, y, z, cls)

    out = {"path": rel_path, "collection": rel_path.split("/")[0], "points": n,
           "area_m2": occupied_area(x, y), "tree_ids": np.unique(tree[tree > 0]).tolist(),
           "tree_pts_without_id": int((is_tree & (tree == 0)).sum()), "tree_pts": int(is_tree.sum()),
           "id_on_non_tree": int((~is_tree & (tree > 0)).sum()),
           "int_p5": float(np.percentile(inten, 5)), "int_p50": float(np.median(inten)),
           "int_p95": float(np.percentile(inten, 95)),
           "lowveg_h": np.percentile(h[cls == 1], [5, 50, 95]).tolist() if (cls == 1).any() else None,
           "terrain_z_range": float(np.ptp(np.percentile(z[cls == 2], [1, 99])))}
    out |= {f"class_{c}": int((cls == c).sum()) for c in CLASSES}

    # Exact duplicates (same x, y, z in the stored integers).
    xyz_i = np.column_stack([las.X, las.Y, las.Z]).astype(np.int32)
    out["dup_pts"] = n - len(np.unique(xyz_i.view("i4,i4,i4")))

    # Point spacing: distance to the nearest other point, ignoring duplicates.
    pts = np.column_stack([x, y, z])
    q = pts[np.random.default_rng(0).choice(n, N_SAMPLE, replace=False)]
    d = cKDTree(pts, balanced_tree=False, compact_nodes=False).query(q, k=2)[0][:, 1]
    out["nn_cm"] = float(np.median(d[d > 0]) * 100)

    # Is RGB a real colour? If each class has one fixed colour, it is paint.
    out["has_rgb"] = "red" in names
    if out["has_rgb"]:
        code = (np.asarray(las.red).astype(np.int64) << 32) | (np.asarray(las.green).astype(np.int64) << 16) \
            | np.asarray(las.blue)
        df = pd.DataFrame({"cls": cls, "tree": tree, "code": code})
        top = lambda s: s.value_counts().iloc[0]
        out["rgb_class_purity"] = {
            int(c): float(top(s) / len(s)) for c, s in df.groupby("cls").code}

    # Points of this dev plot that lie inside a neighbouring TEST plot (circles).
    inside = np.zeros(n, bool)
    for cx, cy, r in test_discs:
        inside |= np.hypot(x + ox - cx, y + oy - cy) <= r
    out["in_test_disc"] = int(inside.sum())
    out["in_test_disc_labelled"] = int((inside & labelled).sum())

    if "treeSP" in names:
        sp = np.asarray(las["treeSP"]).astype(int)
        s = pd.DataFrame({"t": tree, "s": sp})[tree > 0].groupby("t").s.agg(lambda v: v.mode()[0])
        out["species"] = {int(k): int(v) for k, v in s.value_counts().items()}

    # Per tree: height, and how many stem points sit around breast height (1.3 m).
    tr = pd.DataFrame({"t": tree, "h": h, "bh": (cls == 4) & (np.abs(h - 1.3) <= 0.1)})[tree > 0]
    a = tr.groupby("t").agg(h=("h", "max"), bh=("bh", "sum"))
    out["trees"] = [(int(t), float(r.h), int(r.bh)) for t, r in a.iterrows()]
    return out


def shared_points(data_dir: Path, a: str, b: str) -> dict:
    """Two overlapping DEV plots: are a's points inside b's circle also stored in b?"""
    fr = []
    for p in (a, b):
        las = load_points(data_dir, p)
        xyz = np.round(np.column_stack([las.x, las.y, las.z]) * 1000).astype(np.int64)
        fr.append(pd.DataFrame(xyz, columns=list("xyz")).assign(c=np.asarray(las.classification)))
    cx, cy, r = disc(read_header(data_dir / b))
    A = fr[0]
    A = A[np.hypot(A.x / 1000 - cx, A.y / 1000 - cy) < r - 0.05]
    m = A.merge(fr[1].drop_duplicates(list("xyz")), on=list("xyz"), how="left", suffixes=("", "_b"))
    found = m.c_b.notna()
    return {"n": len(m), "identical": float(found.mean()),
            "label_differs": float((m.c != m.c_b)[found].mean())}


def md(df: pd.DataFrame) -> str:
    def f(v):
        if isinstance(v, (float, np.floating)):
            return "-" if np.isnan(v) else f"{v:,.1f}"
        return f"{v:,}" if isinstance(v, (int, np.integer)) else str(v)
    rows = [df.columns, ["---"] * len(df.columns), *df.itertuples(index=False)]
    return "\n".join("| " + " | ".join(map(f, r)) + " |" for r in rows)


def main() -> int:
    data_dir = find_data_dir()
    split = read_split(data_dir)
    present = split[split.exists].copy()
    heads = {p: read_header(data_dir / p) for p in present.path}
    is_dev = dict(zip(present.path, present.split == "dev"))

    infos = []
    for p in present.path[present.split == "dev"]:
        col = p.split("/")[0]
        # Only NIBIO plots touch each other; its files are circles of ~13.9 m radius.
        discs = [disc(heads[q]) for q in heads if col == "NIBIO" and q.startswith("NIBIO/") and not is_dev[q]]
        i = run_isolated(inspect_dev, (data_dir, p, discs))
        print(f"{p}: {i['points']:,} points, {i['seconds']:.0f} s, {i['peak_mem_mb']:.0f} MB", flush=True)
        infos.append(i)
    share = run_isolated(shared_points, (data_dir, "NIBIO/plot_2_annotated.las", "NIBIO/plot_3_annotated.las"))
    d = pd.DataFrame(infos)
    cols = list(COLLECTIONS)
    T = {}

    # Overview
    T["overview"] = md(pd.DataFrame([{
        "collection": c, "country": COLLECTIONS[c],
        "dev files": int(((present.folder == c) & (present.split == "dev")).sum()),
        "test files": int(((present.folder == c) & (present.split == "test")).sum()),
        "dev points (M)": sum(heads[p].point_count for p in heads if p.startswith(c + "/") and is_dev[p]) / 1e6,
        "test points (M)": sum(heads[p].point_count for p in heads if p.startswith(c + "/") and not is_dev[p]) / 1e6,
        "dev area (m²)": round(d[d.collection == c].area_m2.sum()),
        "dev density (points/m²)": round(d[d.collection == c].points.sum() / d[d.collection == c].area_m2.sum()),
        "point spacing (cm)": d[d.collection == c].nn_cm.median(),
    } for c in cols]))

    # Classes
    rows = []
    for k, name in CLASSES.items():
        r = {"code": k, "class": name}
        for c in cols + ["all"]:
            s = d if c == "all" else d[d.collection == c]
            r[f"{c} %"] = 100 * s[f"class_{k}"].sum() / s.points.sum()
        r["all, without out-points %"] = float("nan") if k == 3 else \
            100 * d[f"class_{k}"].sum() / (d.points.sum() - d.class_3.sum())
        rows.append(r)
    T["classes"] = md(pd.DataFrame(rows))

    # Fields and quirks
    rows = []
    for c in cols:
        s = d[d.collection == c]
        lv = [v for v in s.lowveg_h if v]
        rows.append({"collection": c, "intensity 5 / 50 / 95 %":
                     " / ".join(f"{s[k].median():,.0f}" for k in ("int_p5", "int_p50", "int_p95")),
                     "files with RGB": f"{int(s.has_rgb.sum())} of {len(s)}",
                     "exact duplicate points %": 100 * s.dup_pts.sum() / s.points.sum(),
                     "tree points without tree ID %": 100 * s.tree_pts_without_id.sum() / s.tree_pts.sum(),
                     "low-vegetation height, median (m)": f"{np.median([v[1] for v in lv]):.2f}" if lv else "class absent",
                     "terrain height range (m)": s.terrain_z_range.median()})
    T["quirks"] = md(pd.DataFrame(rows))
    pur = pd.DataFrame([{"path": i["path"], "class": c, "p": v} for i in infos if i["has_rgb"]
                        for c, v in i["rgb_class_purity"].items() if i["class_" + str(c)] > 100])

    # Tree tables
    rows, dbh_rows = [], []
    for c in cols:
        ref = read_tree_table(data_dir, c)
        s = d[d.collection == c]
        n_ids = n_match = 0
        hs, ds, bh = [], [], []
        for i in s.itertuples():
            r = ref if "plotID" not in ref or plot_id(i.path) is None else ref[ref.plotID == plot_id(i.path)]
            lut = r.set_index("treeID").DBH
            n_ids += len(i.tree_ids)
            for t, h, b in i.trees:
                bh.append(b)
                if t in lut.index:
                    n_match += 1
                    hs.append(h)
                    ds.append(lut[t])
        allh = [h for i in s.itertuples() for _, h, _ in i.trees]
        rows.append({"collection": c, "rows in CSV (dev + test)": len(ref), "trees in dev clouds": n_ids,
                     "dev trees with field DBH": n_match, "dev trees without": n_ids - n_match,
                     "height-DBH rank correlation": f"{spearmanr(hs, ds)[0]:.2f}"})
        dbh_rows.append({"collection": c, "DBH median (cm)": float(np.median(ds)), "DBH min": min(ds), "DBH max": max(ds),
                         "height median (m)": float(np.median(allh)), "height min": min(allh), "height max": max(allh),
                         "stem points near 1.3 m, median per tree": int(np.median(bh)),
                         "trees with < 20 such points %": 100 * float(np.mean(np.array(bh) < 20))})
    T["link"], T["dbh"] = md(pd.DataFrame(rows)), md(pd.DataFrame(dbh_rows))

    # Coordinates (headers, all files)
    T["coords"] = md(pd.DataFrame([{
        "collection": c, "x (from)": f"{min(heads[p].mins[0] for p in heads if p.startswith(c + '/')):,.0f}",
        "y (from)": f"{min(heads[p].mins[1] for p in heads if p.startswith(c + '/')):,.0f}",
        "z range (m)": f"{min(heads[p].mins[2] for p in heads if p.startswith(c + '/')):,.0f} to "
                       f"{max(heads[p].maxs[2] for p in heads if p.startswith(c + '/')):,.0f}"} for c in cols]))

    nib = d[(d.collection == "NIBIO")]
    leak = nib[nib.in_test_disc > 0]
    T["leak"] = md(pd.DataFrame({"dev file": leak.path, "points inside a test plot": leak.in_test_disc,
                                 "% of file": 100 * leak.in_test_disc / leak.points,
                                 "of these, labelled (not out-points)": leak.in_test_disc_labelled}))
    sp = {}
    for i in infos:
        if isinstance(i.get("species"), dict):
            for k, v in i["species"].items():
                sp.setdefault(i["collection"], {}).setdefault(k, 0)
                sp[i["collection"]][k] += v

    T["files"] = md(pd.DataFrame([{"file": p, "split": "dev" if is_dev[p] else "test",
                                   "points": heads[p].point_count, "LAS point format": heads[p].point_format.id,
                                   "size x (m)": heads[p].maxs[0] - heads[p].mins[0],
                                   "size y (m)": heads[p].maxs[1] - heads[p].mins[1]} for p in heads]))
    miss = split[~split.exists]
    V = {"n_files": len(heads), "n_dev": sum(is_dev.values()), "n_test": len(heads) - sum(is_dev.values()),
         "total_m": sum(h.point_count for h in heads.values()) / 1e6, "n_split": len(split), "n_miss": len(miss),
         "miss_dev": int((miss.split == "dev").sum()), "miss_test": int((miss.split == "test").sum()),
         "share_n": share["n"], "share_same": 100 * share["identical"], "share_diff": 100 * share["label_differs"],
         "leak_files": len(leak), "leak_pts": int(leak.in_test_disc.sum()),
         "leak_lab": int(leak.in_test_disc_labelled.sum()),
         "pur_tree_cls": 100 * pur[pur["class"].isin([3, 4, 5, 6]) & ~pur.path.str.contains("RMIT|TUWIEN")].p.min(),
         "species": "; ".join(f"{c}: " + ", ".join(f"code {k} = {v} trees" for k, v in sorted(x.items()))
                              for c, x in sp.items()),
         "id_on_non_tree": int(d.id_on_non_tree.sum())}
    template = (Path(__file__).parent / "data_summary_template.md").read_text()
    (RESULTS_DIR / "data_summary.md").write_text(template.format(**T, **V))
    d.drop(columns=["tree_ids", "trees", "species", "rgb_class_purity", "lowveg_h"]).to_csv(
        RESULTS_DIR / "data_summary_per_file.csv", index=False)
    print({k: v for k, v in V.items()})
    print(pur.pivot(index="path", columns="class", values="p").round(2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
