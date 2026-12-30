"""Step 8c: fill src/final_test_dl_template.md from results/dl_final_test.json (PTv3 next to the Random Forest, test files).

Writes results/dl_final_test.md.     Usage: .venv/bin/python src/report_final_dl.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from pointio import RESULTS_DIR
from report_measurements import COLS, err, fmt, frame
from report_segmentation import table
from rfcommon import MERGED, metrics, miou
from run_trees import total

RF, DL = "Random Forest", "PTv3"
MODELS = (RF, DL)
LEAK, BAD = "RMIT", "TUWIEN"
HEAD = {RF: "cm", DL: "cm_raw"}   # rule 4: RF with its smoothing, PTv3 without
BIG = 20   # cm


def field(records) -> "pd.DataFrame":
    """Trees with a field DBH, one row per (plot, tree)."""
    D = frame([x for r in records for x in r["measured"]])
    return D[D.field.notna()].set_index(["plot", "id"])


def dbh(D) -> list:
    """trees, measured, bias, RMSE, relative RMSE, median error"""
    return [len(D), *err(D["predicted.dbh"], D.field), float((D["predicted.dbh"] - D.field).abs().median())]


def same_trees(T: dict, mask) -> dict:
    """The DBH results of both models on the trees that both measure."""
    k = T[RF]["predicted.dbh"].notna() & T[DL]["predicted.dbh"].notna() & mask
    return {m: dbh(T[m][k]) for m in MODELS}


def main(src: Path = RESULTS_DIR / "dl_final_test.json", out: Path = RESULTS_DIR / "dl_final_test.md") -> None:
    J = json.loads(src.read_text())
    R = J["models"]
    V = json.loads((RESULTS_DIR / "dl_comparison.json").read_text())
    info, val = V["info"], V["results"]
    q = lambda M, i, k: float(metrics(M, MERGED)[k].iloc[i])
    nice = lambda n: n.replace("__", " ").replace("_", " ")
    share = lambda x: f"{x[1]} of {x[0]} ({100 * x[1] / x[0]:.0f} %)" if x[0] else "–"

    def cm(m, key, c="", clean=True):
        return sum(np.array(r[f"{key}_far" if clean and n.startswith(LEAK) else key]) for n, r in R[m].items() if n.startswith(c))

    def tree(m, c="", clean=True):
        return total([r["A_clean" if clean and n.startswith(LEAK) else "A"] for n, r in R[m].items() if n.startswith(c)])

    # DBH.
    ids = {(n, i) for n, r in R[RF].items() for i in r.get("clean_ids", [])}
    T, TV = ({m: field(X[m].values()) for m in MODELS} for X in (R, val))
    assert T[RF].index.equals(T[DL].index) and TV[RF].index.equals(TV[DL].index)
    c, clean = T[RF].c, np.array([k[0].split("__")[0] != LEAK or k in ids for k in T[RF].index])
    groups = {"NIBIO": c == "NIBIO", "CULS": c == "CULS", "SCION": c == "SCION", f"{LEAK} (official file)": c == LEAK, f"{LEAK} (leak-free trees)": (c == LEAK) & clean,
              BAD: c == BAD, f"**Headline: without {BAD}, leak-free**": (c != BAD) & clean, f"Without {BAD}, official files": c != BAD, f"With {BAD}, official files": c != ""}
    hd, off, vhd = (c != BAD) & clean, c != BAD, TV[RF].c != BAD

    # The main table. k = clean (headline), official, val.
    KINDS = ("clean", "official", "val")
    D = {"clean": {m: dbh(T[m][hd]) for m in MODELS}, "official": {m: dbh(T[m][off]) for m in MODELS}, "val": {m: dbh(TV[m][vhd]) for m in MODELS}}
    S = {"clean": same_trees(T, hd), "official": same_trees(T, off), "val": same_trees(TV, vhd)}
    F = {k: {m: total([r["held_out"] for r in val[m].values()]) if k == "val" else tree(m, clean=k == "clean") for m in MODELS} for k in KINDS}
    M = lambda m, k, key: sum(np.array(r[key]) for r in val[m].values()) if k == "val" else cm(m, key, clean=k == "clean")

    def num(name, f, d=3):
        x = {k: [float(f(m, k)) for m in MODELS] for k in KINDS}
        return [name, *[fmt(v, d) for v in x["clean"]], f"{x['clean'][1] - x['clean'][0]:+.{d}f}", *[fmt(v, d) for k in KINDS[1:] for v in x[k]]]
    text = lambda name, f: [name, *[f(m, "clean") for m in MODELS], "", *[f(m, k) for k in KINDS[1:] for m in MODELS]]
    main_t = table(["metric", "**test, RF**", "**test, PTv3**", "PTv3 − RF", "official files, RF", "official files, PTv3", "validation, RF", "validation, PTv3"], [
        num("**mIoU** (4 classes)", lambda m, k: miou(M(m, k, HEAD[m]))),
        *[num(f"IoU {n}", lambda m, k, i=i: q(M(m, k, HEAD[m]), i, "IoU")) for i, n in enumerate(MERGED)],
        num("Stem recall at 1.0–1.6 m", lambda m, k: q(M(m, k, "cm_breast"), 1, "recall")),
        num("Stem precision at 1.0–1.6 m", lambda m, k: q(M(m, k, "cm_breast"), 1, "precision")),
        num("**Tree F1**", lambda m, k: F[k][m]["f1"]),
        text("Trees found", lambda m, k: f"{F[k][m]['tp']} of {F[k][m]['true']}"), text("False trees", lambda m, k: str(F[k][m]["false"])),
        text("**DBH measured**", lambda m, k: share(D[k][m])),
        num("**DBH RMSE (cm)**", lambda m, k: D[k][m][3], 1), num("DBH bias (cm)", lambda m, k: D[k][m][2], 1), num("DBH median error (cm)", lambda m, k: D[k][m][5], 1),
        text("Trees that both models measure", lambda m, k: str(S[k][m][1])), num("**DBH RMSE (cm), the same trees**", lambda m, k: S[k][m][3], 1),
        num("DBH median error (cm), the same trees", lambda m, k: S[k][m][5], 1)])
    smooth = table(["test, leak-free", *MODELS], [[f"{n}, {t}", *[f(cm(m, key)) for m in MODELS]] for n, f in (("mIoU", miou), ("Stem IoU", lambda A: q(A, 1, "IoU")))
                                                  for t, key in (("no smoothing", "cm_raw"), ("0.40 m smoothing", "cm"))])

    # By collection.
    def lines(fn):
        res = []
        for x in COLS:
            res.append((x + (" (official file)" if x == LEAK else ""), x, False))
            if x == LEAK:
                res.append((f"{x} (leak-free part)", x, True))
        return [(n, [fn(m, x, k) for m in MODELS]) for n, x, k in (*res, ("**Pooled, leak-free**", "", True), ("Pooled, official files", "", False))]
    classes = [[n, *[miou(a) for a in A], *[q(a, i, "IoU") for i in (1, 2, 3) for a in A]] for n, A in lines(lambda m, x, k: cm(m, HEAD[m], x, k))]
    breast = [[n, *[q(a, 1, k) for k in ("recall", "precision") for a in A]] for n, A in lines(lambda m, x, k: cm(m, "cm_breast", x, k))]
    tree_row = lambda n, A: [n, A[0]["true"], *[a[k] for k in ("tp", "false", "f1") for a in A]]
    trees = [tree_row(n, A) for n, A in lines(tree)]
    plots = [tree_row(nice(n), [total([R[m][n]["A"]]) for m in MODELS]) for n in R[RF]]
    hit = {m: np.concatenate([np.array(r["A_clean" if n.startswith(LEAK) else "A"]["match"]) > 0 for n, r in R[m].items()]) for m in MODELS}
    d = [[n, *[share(a) for a in A], *[fmt(a[i], 1) for i in (2, 3, 5) for a in A]] for n, g in groups.items() for A in [[dbh(T[m][g]) for m in MODELS]]]
    E = {m: (T[m]["predicted.dbh"] - T[m].field)[hd] for m in MODELS}
    big = [[nice(k[0]), k[1], fmt(float(T[RF].field[k]), 1), *[fmt(float(T[m]["predicted.dbh"][k]), 1) for m in MODELS]] for k in E[RF].index[(E[RF].abs() > BIG) | (E[DL].abs() > BIG)]]
    three = ["RF", "PTv3"]
    cols = lambda *names: [f"{n} {m}" for n in names for m in three]
    W = {"main": main_t, "smooth": smooth, "classes": table(["collection", *cols("mIoU", "stem", "live branches", "woody branches")], classes),
         "breast": table(["collection", *cols("recall", "precision")], breast), "trees": table(["collection", "true trees", *cols("found", "false", "F1")], trees),
         "plots": table(["test file", "true trees", *cols("found", "false", "F1")], plots),
         "dbh": table(["collection", *cols("measured", "bias (cm)", "RMSE (cm)", "median error (cm)")], d),
         "big": table(["test file", "tree", "field DBH (cm)", "RF (cm)", "PTv3 (cm)"], big) if big else "No tree.",
         "gained": int((hit[DL] & ~hit[RF]).sum()), "lost": int((hit[RF] & ~hit[DL]).sum()), "n": len(hit[RF]), "nbig": {m: int((E[m].abs() > BIG).sum()) for m in MODELS},
         "S": S["clean"], "hours": info["train_seconds"] / 3600, "gpu": info["gpu"], "params": info["parameters"] / 1e6, "cpu_min": J["predict"]["seconds"] / 60,
         "rf_fit": json.loads((RESULTS_DIR / "rf_runs.json").read_text())["grid_2"]["fit_s"] / 60}
    out.write_text((Path(__file__).parent / "final_test_dl_template.md").read_text().format(**W))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
