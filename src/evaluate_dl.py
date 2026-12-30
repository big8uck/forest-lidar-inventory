"""Step 7b: compare the deep-learning predictions from Kaggle (PTv3) with the frozen Random Forest. VALIDATION only.

Copied from the rail project (evaluate_dl.py) and adapted. Both models go through the same function, cross_region.evaluate:
the FROZEN Steps 3-4 (Method A with the held-out setting per plot, trunk split, circles) on the unsmoothed classes.
Rule, fixed before any PTv3 result existed: the headline mIoU is the RF with its 0.40 m smoothing (part of the frozen
Step 2) against PTv3 without smoothing. Both models are also shown the other way. Trees and DBH never use smoothing.

The folder holds run_info.json and one <file>.npz per validation file (from kaggle/ptv3_forest.ipynb).
Output: results/dl_comparison.json and .md; data/processed/cross/ptv3*/ (classes and trees)
Usage: .venv/bin/python src/evaluate_dl.py [--pred-dir kaggle_data/dl_predictions] [--no-intensity-dir DIR]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from cross_region import DIR, evaluate
from export_kaggle import OUT_DIR, xyz_crc32
from measure import OUT as MEASURED
from pointio import RESULTS_DIR
from report_measurements import err, fmt, frame
from report_segmentation import table
from rfcommon import COLS, MERGED, metrics, miou
from run_trees import load, plots, total
from runinfo import run_isolated
from split_trunks import OUT as SPLIT
from tune_circles import BAD_FIELD

RF, DL, DL_NI = "Random Forest", "PTv3", "PTv3 without intensity"
FOLDER = {RF: "check", DL: "ptv3", DL_NI: "ptv3_no_intensity"}   # "check" = the frozen RF predictions, written in Step 5


def read_predictions(src: Path, folder: str, unfinished_ok: bool) -> dict:
    info = json.loads((src / "run_info.json").read_text())
    if info["classes"] != MERGED:
        raise SystemExit(f"Other classes: {info['classes']}")
    if (info["quick_test"] or not info["finished"]) and not unfinished_ok:
        raise SystemExit("This is a quick test or an unfinished training, not a result. To look at it anyway: --allow-unfinished")
    if info["use_intensity"] == (folder == FOLDER[DL_NI]):
        raise SystemExit(f"{src}: the intensity setting does not fit this argument")
    (DIR / folder).mkdir(parents=True, exist_ok=True)
    for name in plots():
        xyz = load(name)["xyz"]
        with np.load(src / f"{name}.npz") as d:
            pred, crc = d["pred"], int(d["xyz_crc32"])
        if pred.dtype != np.uint8 or pred.shape != (len(xyz),) or pred.max() >= len(MERGED):
            raise SystemExit(f"{name}: expected {len(xyz):,} uint8 labels below {len(MERGED)}, got {pred.shape} {pred.dtype}, max {pred.max()}")
        if crc != xyz_crc32(xyz):
            raise SystemExit(f"{name}: the predictions belong to other voxels or another order")
        np.save(DIR / folder / f"{name}.pred.npy", pred)
    return info


def run(folder: str) -> dict:
    res = {}
    for n in plots():
        res[n] = json.loads(json.dumps(run_isolated(evaluate, (n, folder)), default=lambda v: v.item()))
        print(folder, n, f"{res[n]['seconds']:.0f} s", flush=True)
    return res


def check_rf(res: dict) -> None:
    """The RF side must be exactly the saved Step 4 result."""
    S, M = json.loads(SPLIT.read_text()), json.loads(MEASURED.read_text())
    for n, r in res.items():
        assert all(r["held_out"][q] == S[n]["held_out"]["after"][q] for q in ("match", "iou", "false")), n
        assert json.dumps(r["measured"]) == json.dumps([m for m in M if m["plot"] == n]), n


def summary(res: dict) -> dict:
    """All numbers of one model. c = '' means all collections pooled."""
    of = lambda c: [r for n, r in res.items() if n.startswith(c)]
    cm = lambda key, c="": sum(np.array(r[key]) for r in of(c))
    D = frame([m for r in res.values() for m in r["measured"]])
    D = D[D.field.notna()]
    out = {"trees": {c or "all": total([r["held_out"] for r in of(c)]) for c in ("", *COLS)},
           "trees_final": total([r["chosen"] for r in of("")]), "D": D}
    for key in ("cm", "cm_raw", "cm_breast"):
        out[key] = {c or "all": metrics(cm(key, c), MERGED) for c in ("", *COLS)}
        out[f"{key}_miou"] = {c or "all": miou(cm(key, c)) for c in ("", *COLS)}
    parts = {**{c: D[D.c == c] for c in COLS}, "headline": D[D.c != BAD_FIELD], "all": D}
    out["dbh"] = {k: [len(g), *err(g["predicted.dbh"], g.field), float((g["predicted.dbh"] - g.field).abs().median())] for k, g in parts.items()}
    return out


def report(R: dict, info: dict, info_ni: dict | None) -> str:
    S = {m: summary(r) for m, r in R.items()}
    models = list(R)
    seg = {m: "cm" if m == RF else "cm_raw" for m in models}   # headline rule, see the module text
    other = {m: "cm_raw" if m == RF else "cm" for m in models}
    row = lambda name, f, d=3: [name, *[fmt(float(f(m)), d) for m in models], f"{f(DL) - f(RF):+.{d}f}"]
    text = lambda name, f: [name, *[f(m) for m in models], ""]
    share = lambda m, k: f"{S[m]['dbh'][k][1]} of {S[m]['dbh'][k][0]} ({100 * S[m]['dbh'][k][1] / S[m]['dbh'][k][0]:.0f} %)" if S[m]["dbh"][k][0] else "–"
    T = lambda m: S[m]["trees"]["all"]
    head = ["metric", *models, "PTv3 − RF"]
    main = table(head, [
        row("**mIoU** (4 classes)", lambda m: S[m][f"{seg[m]}_miou"]["all"]),
        *[row(f"IoU {c}", lambda m: S[m][seg[m]]["all"].IoU[c]) for c in MERGED],
        row("Stem recall at 1.0–1.6 m", lambda m: S[m]["cm_breast"]["all"].recall["Stem"]),
        row("Stem precision at 1.0–1.6 m", lambda m: S[m]["cm_breast"]["all"].precision["Stem"]),
        row("**Tree F1** (held-out)", lambda m: T(m)["f1"]),
        text("Trees found", lambda m: f"{T(m)['tp']} of {T(m)['true']}"), text("False trees", lambda m: str(T(m)["false"])),
        text(f"**DBH measured**, without {BAD_FIELD}", lambda m: share(m, "headline")),
        row(f"**DBH RMSE (cm)**, without {BAD_FIELD}", lambda m: S[m]["dbh"]["headline"][3], 1),
        row("DBH bias (cm)", lambda m: S[m]["dbh"]["headline"][2], 1), row("DBH median error (cm)", lambda m: S[m]["dbh"]["headline"][5], 1),
        text(f"DBH measured, {BAD_FIELD}", lambda m: share(m, BAD_FIELD)), row(f"DBH RMSE (cm), {BAD_FIELD}", lambda m: S[m]["dbh"][BAD_FIELD][3], 1)])
    smooth = table(["", *models], [["mIoU without smoothing", *[S[m]["cm_raw_miou"]["all"] for m in models]], ["mIoU with 0.40 m smoothing", *[S[m]["cm_miou"]["all"] for m in models]],
                                   ["Stem IoU without smoothing", *[float(S[m]["cm_raw"]["all"].IoU["Stem"]) for m in models]], ["Stem IoU with 0.40 m smoothing", *[float(S[m]["cm"]["all"].IoU["Stem"]) for m in models]]])
    per = table(["collection", *[f"{q} {m}" for q in ("mIoU", "stem IoU", "stem recall 1.0–1.6 m", "stem precision 1.0–1.6 m") for m in (RF, DL)]], [
        [c, *[S[m][f"{seg[m]}_miou"][c] for m in (RF, DL)], *[float(S[m][seg[m]][c].IoU["Stem"]) for m in (RF, DL)],
         *[float(S[m]["cm_breast"][c][q]["Stem"]) for q in ("recall", "precision") for m in (RF, DL)]] for c in COLS])
    hits = {m: {(n, i): k > 0 for n, r in R[m].items() for i, k in enumerate(r["held_out"]["match"])} for m in models}
    trees = table(["collection", "true trees", *[f"{q} {m}" for q in ("found", "false", "F1") for m in (RF, DL)], "gained", "lost"], [
        [c if c != "all" else "**Pooled**", S[RF]["trees"][c]["true"], *[S[m]["trees"][c][q] for q in ("tp", "false", "f1") for m in (RF, DL)],
         sum(hits[DL][k] and not hits[RF][k] for k in hits[RF] if c == "all" or k[0].startswith(c)),
         sum(hits[RF][k] and not hits[DL][k] for k in hits[RF] if c == "all" or k[0].startswith(c))] for c in (*COLS, "all")])
    dbh = table(["collection", *[f"{q} {m}" for q in ("measured", "bias (cm)", "RMSE (cm)") for m in (RF, DL)]], [
        [{"headline": f"**Pooled without {BAD_FIELD}**", "all": "**Pooled, all**"}.get(k, k), *[share(m, k) for m in (RF, DL)], *[fmt(S[m]["dbh"][k][i], 1) for i in (2, 3) for m in (RF, DL)]]
        for k in (*COLS, "headline", "all")])
    a, b = (S[m]["D"].set_index(["plot", "id"]) for m in (RF, DL))
    both = a["predicted.dbh"].notna() & b["predicted.dbh"].notna() & (a.c != BAD_FIELD)
    same = {m: err(d.loc[both, "predicted.dbh"], d.loc[both, "field"]) for m, d in ((RF, a), (DL, b))}
    p, best = info["plan"], [h for h in info["history"] if h["val_miou"] is not None]
    ni = "" if info_ni is None else f"\nThe model without intensity: epoch {info_ni['best_epoch']} of {info_ni['epochs_done']}, {info_ni['train_seconds'] / 3600:.1f} h."
    warn = "" if info["finished"] and not info["quick_test"] else "\n**WARNING: quick test or unfinished training. This is not a result.**\n"
    n_rf = json.loads((RESULTS_DIR / "rf_runs.json").read_text())["no_intensity_smooth"]["miou"]
    return f"""# Deep learning against the Random Forest (Step 7, validation)

Written by `src/evaluate_dl.py`. Validation plots only ({T(RF)['true']} trees on {len(plots())} plots). The test files were not used.
{warn}
Both models give each 5 cm voxel one of four classes. Then the **same frozen Steps 3–4** find and measure the trees.

{main}

Trees and DBH use the classes without smoothing, for both models. The TUWIEN field DBH does not fit the scan (see [measurements.md](measurements.md)).

**Smoothing.** The 0.40 m smoothing is a part of the frozen Random Forest step. PTv3 is shown without it in the table above. This rule was fixed before the first PTv3 result.

{smooth}

## By collection

{per}

### Trees (held-out setting, IoU 0.5)

{trees}

"Gained" and "lost" count the true trees that only one of the two models finds. With the final setting for all plots, F1 is {S[RF]['trees_final']['f1']:.3f} (RF) and {S[DL]['trees_final']['f1']:.3f} (PTv3).

### DBH against field DBH

{dbh}

The two models measure different trees. On the {same[RF][0]} trees that both measure (without TUWIEN), the RMSE is {same[RF][2]:.1f} cm (RF) and {same[DL][2]:.1f} cm (PTv3).

## Models

- **Random Forest:** the frozen Step 2 model. 24 hand-made features, 200 trees. Without intensity, its mIoU is {n_rf:.3f}.
- **PTv3:** {info['model_description']}. {info['parameters'] / 1e6:.1f} M parameters. Input: position, height above ground, intensity rank and four return features.
- **Training:** the same training plots, class-weighted loss, rotation, scaling, jitter and random thinning. {info['epochs_done']} of {info['epochs_planned']} epochs of {p['steps_per_epoch']} steps, {info['train_seconds'] / 3600:.1f} h on {info['gpu']}.
- **Chosen epoch:** {info['best_epoch']}, the best of {len(best)} validated epochs by validation mIoU (notebook value {info['best_val_miou']:.4f}, value here {S[DL]['cm_raw_miou']['all']:.4f}).{ni}

## How to read this

- **Both scores are a little too good.** The settings of both models were chosen on these validation plots.
- **Steps 3–4 were tuned with the Random Forest classes.** This is a small advantage for the Random Forest in the tree and DBH rows.
- **The network works on a 10 cm grid.** All 5 cm voxels in one cell get the same class. With perfect predictions, this alone limits the mIoU to about 0.96 in the densest plots.
- At the cut edge of the RMIT and TUWIEN validation blocks, the Random Forest features also use points on the other side of the cut. The network does not see them.
- One training run and one seed. The set is small: a change of one or two trees is not a finding.

## Data credit

FOR-instance, Puliti et al. 2023 (arXiv:2309.01279), Zenodo record 8287792, CC BY 4.0.
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred-dir", type=Path, default=OUT_DIR / "dl_predictions")
    ap.add_argument("--no-intensity-dir", type=Path)
    ap.add_argument("--allow-unfinished", action="store_true")
    ap.add_argument("--out", type=Path, default=RESULTS_DIR, help="folder for dl_comparison.json and .md")
    a = ap.parse_args()
    info = read_predictions(a.pred_dir, FOLDER[DL], a.allow_unfinished)
    info_ni = read_predictions(a.no_intensity_dir, FOLDER[DL_NI], a.allow_unfinished) if a.no_intensity_dir else None
    R = {RF: run(FOLDER[RF])}
    check_rf(R[RF])
    print("RF_OK: same as the saved Step 4 result", flush=True)
    R[DL] = run(FOLDER[DL])
    if info_ni:
        R[DL_NI] = run(FOLDER[DL_NI])
    text = report(R, info, info_ni)
    here = miou(sum(np.array(r["cm_raw"]) for r in R[DL].values()))
    if abs(here - info["best_val_miou"]) > 0.002 and not a.allow_unfinished:
        raise SystemExit(f"mIoU here {here:.4f}, in the notebook {info['best_val_miou']:.4f}: they must agree")
    (a.out / "dl_comparison.json").write_text(json.dumps({"info": info, "info_no_intensity": info_ni, "results": R}) + "\n")
    (a.out / "dl_comparison.md").write_text(text)
    print("DL_OK", a.out / "dl_comparison.md")


if __name__ == "__main__":
    main()
