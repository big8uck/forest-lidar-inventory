"""Step 6c: fill src/final_test_template.md and draw the test figures. Writes results/final_test.md.

Usage: .venv/bin/python src/report_final.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from dev_test_overlap import OUT as OVERLAP
from pointio import RESULTS_DIR
from report_measurements import COLS, err, fmt, frame, scatter
from report_segmentation import table
from rfcommon import MERGED, UNMERGED, metrics, miou
from run_trees import RUNS as TREE_RUNS, total
from split_trunks import OUT as SPLIT
from train_rf import RUNS as RF_RUNS

FINAL = RESULTS_DIR / "final_test.json"
LEAK, BAD = "RMIT", "TUWIEN"


def main() -> None:
    F, O = json.loads(FINAL.read_text()), json.loads(OVERLAP.read_text())
    R, S, M = json.loads(RF_RUNS.read_text()), json.loads(SPLIT.read_text()), json.loads(TREE_RUNS.read_text())["methods"]
    rad = f"smooth_{R['selected']['radius']:.2f}"
    of = lambda c: [r for n, r in F.items() if n.startswith(c)]

    # Classes. "clean" = RMIT without the voxels closer than 1 m to a training point.
    val = {k: {c: np.array(R[r]["cm"][c]) for c in COLS} for k, r in (("main", rad), ("no_intensity", "no_intensity_smooth"), ("unmerged", "unmerged_smooth"))}
    test = {k: {c: sum(np.array(r[k]["cm"]) for r in of(c)) for c in COLS} for k in val}
    clean = {c: np.array(of(c)[0]["main"]["cm_far"]) if c == LEAK else test["main"][c] for c in COLS}
    iou = lambda cm, names: [float(v) for v in metrics(cm, names).IoU]
    def class_table(names, key):
        rows = []
        for c in COLS:
            rows.append([c + (" (official file)" if c == LEAK else ""), *iou(test[key][c], names), miou(test[key][c]), miou(val[key][c])])
            if c == LEAK and key == "main":
                rows.append([f"{c} (leak-free part)", *iou(clean[c], names), miou(clean[c]), miou(val[key][c])])
        P, V = sum(test[key].values()), sum(val[key].values())
        rows.append(["**Pooled, official files**" if key == "main" else "**Pooled**", *iou(P, names), miou(P), miou(V)])
        if key == "main":
            Q = sum(clean.values())
            rows.append(["**Pooled, leak-free**", *iou(Q, names), miou(Q), miou(V)])
        rows.append(["Pooled, validation", *iou(V, names), miou(V), "–"])
        return table(["collection", *names, "**mIoU test**", "mIoU validation"], rows)

    # Trees.
    vt = {"A": {n: S[n]["held_out"]["after"] for n in S}, "B": M["B"]["held_out"]}
    def tree_rows(m):
        rows, k = [], ("true", "tp", "false", "precision", "recall", "f1")
        v = lambda c="": total([r for n, r in vt[m].items() if n.startswith(c)])
        for c in COLS:
            t = total([r[m] for r in of(c)])
            rows.append([c + (" (official file)" if c == LEAK else ""), *[t[x] for x in k], v(c)["true"], v(c)["f1"]])
            if c == LEAK:
                t = total([r[f"{m}_clean"] for r in of(c)])
                rows.append([f"{c} (leak-free trees)", *[t[x] for x in k], v(c)["true"], v(c)["f1"]])
        a, b = tree_total(m), tree_total(m, True)
        rows.append(["**Pooled, official files**", *[a[x] for x in k], v()["true"], v()["f1"]])
        rows.append(["**Pooled, leak-free**", *[b[x] for x in k], v()["true"], v()["f1"]])
        return table(["collection", "true trees", "found", "false trees", "precision", "recall", "**F1 test**", "trees in validation", "F1 validation"], rows)
    tree_total = lambda m, cl=False: total([r[f"{m}_clean" if cl and n.startswith(LEAK) else m] for n, r in F.items()])

    # Measurements.
    D, V = frame([x for r in F.values() for x in r["measured"]]), frame()
    ids = {(n, i) for n, r in F.items() if n.startswith(LEAK) for i in r["clean_ids"]}
    D["clean"] = [c != LEAK or (p, i) in ids for c, p, i in zip(D["c"], D["plot"], D["id"])]
    def groups(X, clean=False):
        out = []
        for c in COLS:
            out.append((c + (" (official file)" if c == LEAK else ""), X[X.c == c], c))
            if c == LEAK:
                out.append((f"{c} (leak-free trees)", X[(X.c == c) & X.clean], c))
        out += [(f"**Headline: pooled without {BAD}, leak-free**", X[(X.c != BAD) & X.clean], "no"), (f"Pooled without {BAD}, official files", X[X.c != BAD], "no"),
                (f"Pooled with {BAD}, official files", X, "all")]
        return out
    vg = lambda c: V if c == "all" else V[V.c != BAD] if c == "no" else V[V.c == c]
    share = lambda g, k="predicted": f"{g[f'{k}.dbh'].notna().sum()} of {len(g)} ({100 * g[f'{k}.dbh'].notna().mean():.0f} %)" if len(g) else "–"
    has = lambda g: g[g.field.notna()]
    def dbh(k):
        rows = []
        for n, g, c in groups(D):
            g, v = has(g), has(vg(c))
            rows.append([n, share(g, k), *[fmt(x) for x in err(g[f"{k}.dbh"], g.field)[1:]], share(v, k), fmt(err(v[f"{k}.dbh"], v.field)[1]), fmt(err(v[f"{k}.dbh"], v.field)[2])])
        return table(["collection", "measured", "bias (cm)", "RMSE (cm)", "relative RMSE (%)", "validation: measured", "bias (cm)", "RMSE (cm)"], rows)
    def shape(q):
        rows = []
        for n, g, c in groups(D):
            if "Pooled without" in n or "Headline" in n:
                continue
            e, v = (err(x[f"predicted.{q}"], x[f"labelled.{q}"]) for x in (g, vg(c)))
            rows.append([n, e[0], *[fmt(x, 2) for x in e[1:]], v[0], fmt(v[2], 2)])
        return table(["collection", "found trees", "bias (m)", "RMSE (m)", "relative RMSE (%)", "validation: trees", "RMSE (m)"], rows)
    N = has(D[(D.c != BAD) & D.clean])
    why = [[n, len(g), int((~g.found).sum()), *[int((g["predicted.why"] == k).sum()) for k in ("too few points", "no good circle", "slab", "slices")]] for n, g, c in groups(D) if n.startswith(tuple(COLS))]
    pts = []
    for a, b, name in ((0, 20, "below 20"), (20, 50, "20–49"), (50, 1e9, "50 or more")):
        g = N[(N["labelled.n"] >= a) & (N["labelled.n"] < b)]
        e = err(g["labelled.dbh"], g.field)
        pts.append([name, len(g), f"{e[0]} ({100 * e[0] / max(len(g), 1):.0f} %)", *[fmt(x) for x in e[1:]]])
    H = np.concatenate([r["height"] for r in F.values()])
    hit = {m: np.concatenate([r[m]["match"] for r in F.values()]) > 0 for m in "AB"}
    height = [[name, int(s.sum()), *[f"{hit[m][s].sum()} ({100 * hit[m][s].mean():.0f} %)" if s.any() else "–" for m in "AB"]]
              for a, b, name in ((0, 10, "below 10 m"), (10, 15, "10–15 m"), (15, 20, "15–20 m"), (20, 25, "20–25 m"), (25, 99, "above 25 m")) for s in [(H >= a) & (H < b)]]
    breast = []
    for c in COLS:
        b = sum(np.array(r["cm_breast"]) for r in of(c))
        breast.append([c, f"{100 * b[1, 1] / b[1].sum():.0f} %", f"{100 * b[1, 1] / b[:, 1].sum():.0f} %"])
    over = [[t.removesuffix("_annotated.las").removesuffix(".las"), f"{o['test_points']:,}", f"{100 * o['scored_identical'] / o['scored_points']:.1f} %", f"{100 * o['within']['1.0']:.1f} %",
             f"{100 * o['identical_to_validation'] / o['test_points']:.1f} %"] for t, o in O.items()]
    h, hv = err(N["predicted.dbh"], N.field), err(has(V[V.c != BAD])["predicted.dbh"], has(V[V.c != BAD]).field)
    best = err(N["labelled.dbh"], N.field)
    # Description made after the run (not part of the rules): results per file, large DBH errors, false trees.
    E = (N["predicted.dbh"] - N.field).dropna()
    bad = N.loc[E.index[E.abs() > 20]]
    FT = json.loads((RESULTS_DIR / "final_false_trees.json").read_text())
    files = []
    for n, r in F.items():
        g, q = has(D[D["plot"] == n]), total([r["A"]])
        e = err(g["predicted.dbh"], g.field)
        files.append([n.replace("__", " ").replace("_", " "), q["true"], q["tp"], q["false"], FT[n]["one_tree"], FT[n]["no_tree"], q["f1"], f"{e[0]} of {len(g)}", fmt(e[1]), fmt(e[2]),
                      fmt(float((g["predicted.dbh"] - g.field).abs().median()))])
    large = [[p.replace("__", " ").replace("_", " "), i, *[fmt(float(v)) for v in (f, a, b)]] for p, i, f, a, b in zip(bad["plot"], bad["id"], bad.field, bad["predicted.dbh"], bad["labelled.dbh"])]
    X = {"files": table(["test file", "true trees", "found", "false trees", "of these: piece of one true tree", "of these: mostly ground or bushes", "F1", "DBH measured", "bias (cm)", "RMSE (cm)", "median error (cm)"], files),
         "large": table(["test file", "tree", "field DBH (cm)", "measured (cm)", "with true labels (cm)"], large), "over": table(["test file", "points", "scored points that are also training points", "points within 1 m of a training point", "points that are also validation points"], over),
         "merged": class_table(MERGED, "main"), "unmerged": class_table(UNMERGED, "unmerged"), "A": tree_rows("A"), "B": tree_rows("B"),
         "dbh": dbh("predicted"), "best": dbh("labelled"), "height": shape("height"), "crown": shape("crown"),
         "why": table(["collection", "true trees", "not found", "too few trunk points", "no good circle", "DBH from one circle", "DBH from slices"], why),
         "pts": table(["true trunk points at 1.0–1.6 m", "trees", "DBH measured", "bias (cm)", "RMSE (cm)", "relative RMSE (%)"], pts),
         "size": table(["tree height", "true trees", "found by A", "found by B"], height), "breast": table(["collection", "recall", "precision"], breast)}
    tm, vm = miou(sum(clean.values())), miou(sum(val["main"].values()))
    a = {(m, cl): tree_total(m, cl) for m in "AB" for cl in (False, True)}
    v = {m: total(list(vt[m].values())) for m in "AB"}
    W = {"miou": tm, "miou_off": miou(sum(test["main"].values())), "vmiou": vm, "noint": miou(sum(test["no_intensity"].values())), "vnoint": miou(sum(val["no_intensity"].values())),
         "fa": a["A", True]["f1"], "fa_off": a["A", False]["f1"], "fb": a["B", True]["f1"], "vfa": v["A"]["f1"], "vfb": v["B"]["f1"], "a": a["A", True], "a_off": a["A", False],
         "n": a["A", False]["true"], "nclean": a["A", True]["true"], "hd": h, "hv": hv, "hbest": best, "nf": len(N), "pm": 100 * h[0] / len(N), "rm": F[f"{LEAK}__test"],
         "med": float(E.abs().median()), "ten": 100 * float((E.abs() <= 0.1 * N.field[E.index]).mean()), "nbad": len(bad), "rest": float(np.sqrt((E[E.abs() <= 20] ** 2).mean())),
         "rmfar": 100 * F[f"{LEAK}__test"]["main"]["far_share"], "rmclean": len(ids), "rmall": len(F[f"{LEAK}__test"]["A"]["match"])}
    scatter(D[D.clean], "test", "final_dbh_scatter.png")
    text = (Path(__file__).parent / "final_test_template.md").read_text()
    (RESULTS_DIR / "final_test.md").write_text(text.format(**X, **W))


if __name__ == "__main__":
    main()
