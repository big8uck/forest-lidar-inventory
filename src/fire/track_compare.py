"""Compare the tracked growth of unburnt trees with the height-age model in Forestry Commission of NSW Technical Paper 53
(Bruskin and Horne 1990). Added after the growth was known. It reads tracks.npz and changes no earlier result.

Writes results/fire/tracking_reference.json and tracking_reference.png.
"""
import json
from datetime import date

import matplotlib.pyplot as plt
import numpy as np

from common import OUT, WORK
from track import RES, TRACKS, growth
from track_figures import BLUE, GREY, INK, ORANGE, clean, save

# Appendix 1, page 18: mean height of the 100 tallest trees per hectare = a + b ln(age).
# Classes 1 and 2 are left out: the paper found them only in Mumbulla State Forest (page 8).
SITE = {"3": (-9.005351, 9.478198), "4": (-15.119574, 10.429544)}
MAX_AGE = 41          # oldest usable plot in the paper, page 3
SCAN1 = date(2018, 3, 15)
STANDS = {"A, harvested 1982": (0, 1982, date(1982, 9, 30)), "A, harvested 1998": (0, 1998, date(1998, 6, 30)),
          "B, harvested 1983": (1, 1983, date(1983, 11, 30)), "B, harvested 1996": (1, 1996, date(1996, 4, 30)), "A, no harvest on record": (0, 0, None)}

height = lambda q, t: SITE[q][0] + SITE[q][1] * np.log(t)
age = lambda q, h: np.exp((h - SITE[q][0]) / SITE[q][1])


def model(q, t, years):
    return {"age_2018": float(t), "height_2018": float(height(q, t)), "growth": float(height(q, t + years) - height(q, t)), "inside_data": bool(t + years <= MAX_AGE + 0.5)}


def main():
    T, r = np.load(TRACKS), json.loads(RES.read_text())
    Y, lim = r["years"], r["limit"]["A unburnt"]
    sq, hit, d = T["square"], np.isfinite(T["h22"]), T["h22"] - T["h18"]
    blk = T["block"] + 1000 * sq
    ok = (T["cls"] == 0) & (T["sure"] == 1) & hit
    year = np.zeros(len(sq), int)
    for i, s in enumerate("AB"):
        m = sq == i
        year[m] = np.load(WORK / f"masks_{s}.npz")["last_harvest"].ravel()[T["cell"][m].astype(int)]
    out = {"years": Y, "max_age_in_paper": MAX_AGE, "by_height": [], "by_stand": {}}
    for b in r["by_height"]:
        m = (sq == 0) & (T["cls"] == 0) & hit & (T["h18"] >= b["from"]) & (T["h18"] < b["to"])
        assert m.sum() == b["pairs"]
        h = float(np.median(T["h18"][m]))
        out["by_height"].append({**{k: b[k] for k in ("from", "to", "pairs", "median", "ci95")}, "height_2018": h, "model": {q: model(q, age(q, h), Y) for q in SITE}})
    for n, (i, y, when) in STANDS.items():
        m = ok & (sq == i) & (year == y)
        g = {"height_2018": float(np.median(T["h18"][m])), **growth(d[m], blk[m], lim)}
        if when:
            t = (SCAN1 - when).days / 365.25
            g["model"] = {q: model(q, t, Y) for q in SITE}
            low = m & (T["h18"] < height("3", t) + 5)     # leaves out most trees that are too tall for the age, so probably kept at the harvest
            g["without_tall_trees"] = {"below_m": float(height("3", t) + 5), **growth(d[low], blk[low], lim)}
        out["by_stand"][n] = g
    (OUT / "tracking_reference.json").write_text(json.dumps(out, indent=1))
    for b in out["by_height"]:
        print(b["from"], b["pairs"], round(b["height_2018"], 1), round(b["median"], 2), {q: [round(float(x), 2) for x in v.values()] for q, v in b["model"].items()})
    for n, g in out["by_stand"].items():
        print(n, g["pairs"], g["blocks"], round(g["height_2018"], 1), round(g["median"], 2), np.round(g["ci95"], 2), {q: [round(float(x), 2) for x in v.values()] for q, v in g.get("model", {}).items()},
              [(w["pairs"], round(w["median"], 2), np.round(w["ci95"], 2)) for w in [g.get("without_tall_trees")] if w])

    fig, a = plt.subplots(figsize=(8.6, 5.4), layout="constrained")
    for q, c in (("3", ORANGE), ("4", GREY)):
        end = height(q, MAX_AGE - Y)
        for h, ls in ((np.linspace(11, end, 100), "-"), (np.linspace(end, 46, 100), (0, (4, 3)))):
            a.plot(h, SITE[q][1] * np.log((age(q, h) + Y) / age(q, h)), c=c, lw=2, ls=ls, label=f"Eden report, site class {q}" if ls == "-" else None)
    a.plot([], [], c=INK, lw=1.5, ls=(0, (4, 3)), label="older than the report's data (41 years)")
    B = out["by_height"]
    y, ci = np.array([b["median"] for b in B]), np.array([b["ci95"] for b in B])
    a.errorbar([b["height_2018"] for b in B], y, yerr=[y - ci[:, 0], ci[:, 1] - y], fmt="o", ms=8, c=BLUE, capsize=3, lw=1.5, zorder=4, label="This project, unburnt square A (95 % interval)")
    a.set(xlim=(10, 47), ylim=(0, 4.5), xlabel="Height in 2018 (m)", ylabel="Height growth in 4.35 years (m)")
    a.set_title("Growth near the report's curves from about 20 m, and slower for short trees", loc="left", fontsize=11, color=INK)
    a.legend(frameon=False, fontsize=9.5)
    clean(a)
    save(fig, "tracking_reference", "Curves: mean height of the 100 tallest trees per hectare, Bruskin and Horne 1990. Points: middle tree of each height class.")


if __name__ == "__main__":
    main()
