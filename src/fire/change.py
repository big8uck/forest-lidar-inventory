"""Steps B3 and B4, exactly as in results/fire/rules.md (committed before any change was computed).

  .venv/bin/python src/fire/change.py check   noise limits from square A, tested on the unburnt cells of square B
  .venv/bin/python src/fire/change.py score   everything else; refuses to run before `check`

Writes results/fire/noise_check.json and results/fire/change.json.
"""
import json
import sys

import numpy as np
from scipy.stats import rankdata

from common import OUT, SQUARES, WORK
from metrics import K, NAMES, PULSES

CLASSES = ["unburnt", "low", "moderate", "high", "extreme"]
BOOT, MIN_CELLS, MIN_BLOCKS = 2000, 30, 5
ONLY = 0.05  # a cell counts as "covered only by lines 11 or 14" if fewer than 5 % of its 2018 pulses are from other lines


def table(pre="thin2018", post="thin2022", seed=None, n_pre="n2018"):
    """One row per cell that the rules allow: change of the five measures, severity class, square, 100 m block."""
    rows = {k: [] for k in ("d", "pre", "cls", "sq", "block", "strip", "unsure", "sure", "index")}
    for i, s in enumerate(SQUARES):
        c, m = np.load(WORK / f"cells_{s}.npz"), np.load(WORK / f"masks_{s}.npz")
        a, b = c[pre], c[post]
        if a.ndim == 3:
            a, b = (a.mean(0), b.mean(0)) if seed is None else (a[seed], b[seed])
        ok = m["usable"].ravel() & (c[n_pre] >= PULSES) & (c["n2022"] >= PULSES) & (m["severity"].ravel() >= 0)
        j = np.flatnonzero(ok)
        rows["d"].append((b - a)[:, j].T.astype(float)), rows["pre"].append(a[0, j])
        rows["cls"].append(m["severity"].ravel()[j]), rows["sq"].append(np.full(len(j), i))
        rows["block"].append(i * 1000 + j // K // 5 * 10 + j % K // 5)
        rows["strip"].append(c["n2018"][j] / 400 > 0.8), rows["unsure"].append(c["sure_share"][j] < ONLY), rows["sure"].append(c["sure_share"][j]), rows["index"].append(j)
    return {k: np.concatenate(v) for k, v in rows.items()}


def noise(t, keep=None):
    """Median raw change and the 2.5 / 97.5 % limits of the corrected change in the control cells (unburnt, square A)."""
    c = (t["sq"] == 0) & (t["cls"] == 0)
    if keep is not None:
        c &= keep
    mid = np.nanmedian(t["d"][c], 0)
    return c, mid, np.nanpercentile(t["d"][c] - mid, (2.5, 97.5), axis=0)


def sampler(block, rng):
    ids, inv = np.unique(block, return_inverse=True)
    order = np.argsort(inv, kind="stable")
    parts = np.split(order, np.cumsum(np.bincount(inv))[:-1])
    return lambda: np.concatenate([parts[i] for i in rng.integers(0, len(ids), len(ids))]), len(ids)


def group(t, mask, control, mid, lim, boot=BOOT, seed=0):
    """Mean corrected change with a 95 % interval (blocks of cells and of control cells), share of cells beyond the limits."""
    d, c = t["d"][mask], t["d"][control]
    e = d - mid
    out = {"cells": int(mask.sum()), "mean": np.nanmean(e, 0).round(4).tolist(),
           "loss_percent": (100 * np.nanmean(np.where(np.isnan(e), np.nan, e < lim[0]), 0)).round(1).tolist(),
           "gain_percent": (100 * np.nanmean(np.where(np.isnan(e), np.nan, e > lim[1]), 0)).round(1).tolist()}
    rng = np.random.default_rng(seed)
    one, nb = sampler(t["block"][mask], rng)
    two, _ = sampler(t["block"][control], rng)
    out["blocks"] = nb
    if boot:
        r = np.array([np.nanmean(d[one()], 0) - np.nanmedian(c[two()], 0) for _ in range(boot)])
        out["ci95"] = np.percentile(r, (2.5, 97.5), axis=0).round(4).tolist()
    return out


def spearman(x, y):
    return float(np.corrcoef(rankdata(x), rankdata(y))[0, 1])


def correlation(t, mask, boot=BOOT):
    cls, d = t["cls"][mask], t["d"][mask]
    draw, nb = sampler(t["block"][mask], np.random.default_rng(0))
    idx = [draw() for _ in range(boot)]
    out = {"cells": int(mask.sum()), "blocks": nb}
    for k, name in enumerate(NAMES):
        v = np.nan_to_num(d[:, k], nan=np.nanmedian(d[:, k]))
        out[name] = [round(spearman(cls, v), 3), np.percentile([spearman(cls[i], v[i]) for i in idx], (2.5, 97.5)).round(3).tolist()]
    return out


def check():
    t = table()
    c, mid, lim = noise(t)
    b = (t["sq"] == 1) & (t["cls"] == 0)
    e = t["d"][b] - mid
    outside = (e < lim[0]) | (e > lim[1])
    g = group(t, b, c, mid, lim)
    draw, _ = sampler(t["block"][b], np.random.default_rng(1))
    ci = np.percentile([outside[draw()].mean(0) for _ in range(BOOT)], (2.5, 97.5), axis=0)
    out = {"names": NAMES, "control_cells": int(c.sum()), "control_raw_median_change": mid.round(4).tolist(), "limits": lim.round(4).tolist(),
           "B_unburnt": g, "B_outside_percent": (100 * outside.mean(0)).round(1).tolist(), "B_outside_ci95": (100 * ci).round(1).tolist(),
           "B_any_measure_percent": round(100 * float(outside.any(1).mean()), 1),
           "A_any_measure_percent": round(100 * float((((t["d"][c] - mid) < lim[0]) | ((t["d"][c] - mid) > lim[1])).any(1).mean()), 1),
           "single_cells_reliable": [bool(v <= 0.10) for v in outside.mean(0)], "group_noise": np.abs(g["mean"]).tolist()}
    per = []
    for s in range(10):
        q = table(seed=s)
        _, m, l = noise(q)
        x = q["d"][(q["sq"] == 1) & (q["cls"] == 0)] - m
        per.append(100 * ((x < l[0]) | (x > l[1])).mean(0))
    out["B_outside_percent_single_seeds_min_max"] = [np.min(per, 0).round(1).tolist(), np.max(per, 0).round(1).tolist()]
    (OUT / "noise_check.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, v)


def verdicts(g, noise_b):
    """Rule: the interval excludes zero AND the mean is larger than the difference between two unburnt places."""
    if g["cells"] < MIN_CELLS or g["blocks"] < MIN_BLOCKS:
        return ["too few"] * 5
    lo, hi = g["ci95"]
    return [("gain" if m > 0 else "loss") if lo[k] * hi[k] > 0 and abs(m) > noise_b[k] else "no clear change" for k, m in enumerate(g["mean"])]


def classes(t, keep=None, control_keep=None, boot=BOOT):
    keep = np.ones(len(t["cls"]), bool) if keep is None else keep
    c, mid, lim = noise(t, control_keep)
    b = (t["sq"] == 1) & (t["cls"] == 0) & keep
    nb = np.abs(np.nanmean(t["d"][b] - mid, 0)) if b.sum() >= MIN_CELLS else None
    out = {"control_cells": int(c.sum()), "control_raw_median_change": mid.round(4).tolist(), "limits": lim.round(4).tolist(), "classes": {}}
    for i, name in enumerate(CLASSES):
        m = (t["cls"] == i) & keep
        if m.any():
            out["classes"][name] = group(t, m, c, mid, lim, boot)
            if nb is not None:
                out["classes"][name]["verdict"] = verdicts(out["classes"][name], nb)
    out["spearman_unburnt_to_extreme"] = correlation(t, keep, boot)
    out["spearman_burnt_only"] = correlation(t, keep & (t["cls"] > 0), boot)
    return out


def matched(t, boot=BOOT):
    """Side result: compare only with control cells of a similar 2018 canopy height (groups of 5 m, at least 30 control cells)."""
    c, _, _ = noise(t)
    bins = (t["pre"] // 5).astype(int)
    good = [b for b in np.unique(bins) if (c & (bins == b)).sum() >= MIN_CELLS]
    out = {"height_groups": {f"{b * 5}-{b * 5 + 5} m": int((c & (bins == b)).sum()) for b in good}, "classes": {}}
    rng = np.random.default_rng(0)
    for i, name in enumerate(CLASSES):
        m = (t["cls"] == i) & np.isin(bins, good)
        if m.sum() < MIN_CELLS:
            continue

        def value(a, b):  # indices of class cells and control cells
            mid = np.full((max(good) + 1, 5), np.nan)
            for g in good:
                v = b[bins[b] == g]
                if len(v):
                    mid[g] = np.nanmedian(t["d"][v], 0)
            return np.nanmean(t["d"][a] - mid[bins[a]], 0)
        mi, ci = np.flatnonzero(m), np.flatnonzero(c)
        one, _ = sampler(t["block"][mi], rng)
        two, _ = sampler(t["block"][ci], rng)
        r = np.array([value(mi[one()], ci[two()]) for _ in range(boot)])
        out["classes"][name] = {"cells": int(m.sum()), "percent_of_class_used": round(100 * float(m.sum() / (t["cls"] == i).sum()), 1),
                                "mean": value(mi, ci).round(4).tolist(), "ci95": np.percentile(r, (2.5, 97.5), axis=0).round(4).tolist()}
    return out


def squares(t, keep=None, boot=BOOT):
    keep = np.ones(len(t["cls"]), bool) if keep is None else keep
    c, mid, lim = noise(t)
    out = {}
    for i, s in enumerate(SQUARES):
        m = (t["sq"] == i) & keep
        if m.any():
            out[s] = {"all": group(t, m, c, mid, lim, boot), "classes": {CLASSES[j]: group(t, m & (t["cls"] == j), c, mid, lim, boot)
                                                                       for j in range(5) if (m & (t["cls"] == j)).any()}}
    return out


def score():
    check_result = json.loads((OUT / "noise_check.json").read_text())
    t = table()
    unsure = t["unsure"]
    out = {"names": NAMES, "group_noise": check_result["group_noise"], "main": classes(t), "squares": squares(t)}
    for s in out["squares"].values():
        for g in (s["all"], *s["classes"].values()):
            g["verdict"] = verdicts(g, out["group_noise"])
    # Spread over the 10 thinning seeds: the whole calculation again with each seed alone.
    runs = {s: {k: [] for k in ("mean", "loss_percent", "gain_percent")} for s in (*SQUARES, *CLASSES)}
    rho = []
    for seed in range(10):
        q = table(seed=seed)
        c, mid, lim = noise(q)
        for i, s in enumerate((*SQUARES, *CLASSES)):
            g = group(q, q["sq"] == i if i < 4 else q["cls"] == i - 4, c, mid, lim, boot=0)
            for k in runs[s]:
                runs[s][k].append(g[k])
        rho.append([spearman(q["cls"], np.nan_to_num(q["d"][:, k], nan=np.nanmedian(q["d"][:, k]))) for k in range(5)])
    out["seeds"] = {s: {k: {"mean": np.mean(v, 0).round(4).tolist(), "sd": np.std(v, 0, ddof=1).round(4).tolist()} for k, v in r.items()} for s, r in runs.items()}
    out["seeds"]["spearman"] = {"mean": np.mean(rho, 0).round(3).tolist(), "sd": np.std(rho, 0, ddof=1).round(4).tolist()}
    # Without cells covered only by flight lines 11 or 14.
    out["lines_11_14_only"] = {s: {CLASSES[j]: int((unsure & (t["sq"] == i) & (t["cls"] == j)).sum()) for j in range(5)} for i, s in enumerate(SQUARES)}
    out["without_lines_11_14"] = {**classes(t, ~unsure), "squares": squares(t, ~unsure)}
    out["side"] = {"no_thinning": classes(table("full2018", "full2022")),
                   "no_overlap_strips": classes(t, ~t["strip"], ~t["strip"]),
                   "official_datum_change_only": classes(table("thin2018_official_only", "thin2022", n_pre="n2018_official_only")),
                   "similar_2018_height": matched(t)}
    # Added after the first run, because no cell is covered ONLY by these lines: a stricter cut. Not in rules.md.
    for name, cut in (("lines_11_14_below_half", 0.5), ("lines_11_14_below_tenth", 0.9)):
        k = t["sure"] > cut
        out["side"][name] = {**classes(t, k), "cells_left_out_by_square": [int(((t["sq"] == i) & ~k).sum()) for i in range(4)]}
    lev = {k: np.concatenate([np.load(WORK / f"cells_{s}.npz")[k].mean(0).T[t["index"][t["sq"] == i]] for i, s in enumerate(SQUARES)])
           for k in ("thin2018", "thin2022")}
    out["mean_values"] = {n: {k[-4:]: np.nanmean(v[t["cls"] == j], 0).round(3).tolist() for k, v in lev.items()} for j, n in enumerate(CLASSES)}
    (OUT / "change.json").write_text(json.dumps(out, indent=1))
    show = lambda g: " ".join(f"{m:+.3f}[{a:+.3f},{b:+.3f}]" for m, a, b in zip(g["mean"], *g["ci95"]))
    print(NAMES, "group noise", out["group_noise"])
    for n, g in out["main"]["classes"].items():
        print(n, g["cells"], g["blocks"], show(g), "loss", g["loss_percent"], "gain", g["gain_percent"], g["verdict"])
    for s, v in out["squares"].items():
        print(s, v["all"]["cells"], show(v["all"]), "loss", v["all"]["loss_percent"], "gain", v["all"]["gain_percent"], v["all"]["verdict"], "seed sd", out["seeds"][s]["mean"]["sd"], out["seeds"][s]["loss_percent"]["sd"])
        for n, g in v["classes"].items():
            print("   ", n, g["cells"], g["blocks"], show(g), "loss", g["loss_percent"], "gain", g["gain_percent"], g["verdict"])
    print("rho", out["main"]["spearman_unburnt_to_extreme"], "\nburnt only", out["main"]["spearman_burnt_only"], out["seeds"]["spearman"])
    print("only 11/14", out["lines_11_14_only"])
    for k, v in {"without_lines_11_14": out["without_lines_11_14"], **out["side"]}.items():
        print("##", k, v.get("control_cells"), v.get("height_groups"), v.get("cells_left_out_by_square"))
        for n, g in v["classes"].items():
            print("   ", n, g["cells"], g.get("percent_of_class_used"), show(g))
        if "spearman_unburnt_to_extreme" in v: print("   rho", {a: b for a, b in v["spearman_unburnt_to_extreme"].items()})


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        check()
    elif sys.argv[1:] == ["score"] and (OUT / "noise_check.json").exists():
        score()
    else:
        raise SystemExit("run `check` first, then `score`")
