"""Step 9d: write results/localisation.md and its figures from the results of steps 9a (tree map), 9b (localisation) and 9c (repeat visits).

Usage: .venv/bin/python src/report_localisation.py
"""

from __future__ import annotations

import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from localise import MAPS, Map, locate, rotation
from pointio import RESULTS_DIR
from render_trees import FIG, GOOD, INK, INK2, MISSED, bare

BLUE, ORANGE = "#257de0", "#f47230"
GROWTH = (0.16, 0.56)   # cm per year: Prior and Bowman 2014, Table 1, lowest and highest class mean of eucalypt growth
N16, N21 = "NIBIO__plot_16", "NIBIO__plot_21"
NICE = {N16: "NIBIO plot 16", N21: "NIBIO plot 21", "CULS__plot_1": "CULS plot 1", "TUWIEN__train": "TUWIEN", "RMIT__train": "RMIT", "SCION__plot_39": "SCION plot 39"}
load = lambda n: json.loads((RESULTS_DIR / f"{n}.json").read_text())


def table(head, rows) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|---|" + "---:|" * (len(head) - 1)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def figure_match(V) -> tuple[float, float]:
    """One example: plot 16, visit 2 is moved by 3.5 m and turned by 40 degrees, then found again."""
    A, B = (V[v][N16]["trees"] for v in ("v1_100", "v2_100"))
    a, b = (np.array([[t["x"], t["y"]] for t in X]) for X in (A, B))
    c, m = b.mean(axis=0), a.mean(axis=0)
    moved = (b - c) @ rotation(np.radians(40)).T + c + [3.0, 1.8]
    r = locate(moved, Map(a), np.random.default_rng(0))
    back = moved @ r["R"].T + r["t"]
    fig, ax = plt.subplots(1, 2, figsize=(11, 5.9), sharex=True, sharey=True)
    for x, Q, title in zip(ax, (moved, back), ("Before: the scan is in the wrong place", "After: matched by the trunk pattern")):
        x.scatter(*(a - m).T, s=95, facecolor="none", edgecolor=BLUE, lw=1.5, label="Trunk on the map (visit 1)")
        x.scatter(*(Q - m).T, s=20, color=ORANGE, label="Trunk in the new scan (visit 2)")
        x.set_title(title, loc="left", color=INK, fontsize=12)
        x.set_aspect("equal")
        bare(x, "metres", "")
    fig.legend(*ax[0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(FIG / "localisation_match.png", dpi=130)
    plt.close(fig)


def figure_limits(L) -> None:
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
    for x, key, name in ((ax[0], "drop", "Trees removed from the scan (%)"), (ax[1], "view", "How far the scanner sees trunks (m)")):
        for n, ls in ((N16, "-"), (N21, "--")):
            k = list(L[key][n])
            for v, colour, who in (("right", BLUE, "trunk pattern"), ("gps_right", MISSED, "GPS only")):
                x.plot([float(i) for i in k], [L[key][n][i][v] for i in k], ls, color=colour, marker="o", ms=4, label=f"{who}, {NICE[n][6:]}")
        x.set_ylim(0, 105)
        x.grid(axis="y", color="#eeeeee")
        bare(x, name, "")
    ax[0].set_title("Trees matched to the right tree (%)", loc="left", color=INK, fontsize=12)
    ax[0].legend(frameon=False, loc="center left", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG / "localisation_limits.png", dpi=130)
    plt.close(fig)


def figure_repeat(R) -> None:
    d = np.array([q["dbh"] for q in R["pairs"] if None not in q["dbh"]]) * 100
    s = R["dbh"]["all"]
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.6))
    x = ax[0]
    x.axhspan(s["low"], s["high"], color=GOOD, alpha=0.35, lw=0)
    x.axhline(s["bias"], color=BLUE, lw=1.5)
    x.scatter(d.mean(axis=1), d[:, 1] - d[:, 0], s=18, color=INK, alpha=0.7, lw=0)
    x.set_title("The same trees measured twice, nothing changed", loc="left", color=INK, fontsize=12)
    x.text(0.99, s["high"] + 0.4, f"95 % limits: {s['low']:+.0f} to {s['high']:+.0f} cm", color=INK2, ha="right", fontsize=9, transform=x.get_yaxis_transform())
    bare(x, "Trunk diameter, mean of both visits (cm)", "Visit 2 minus visit 1 (cm)")
    x = ax[1]
    n = np.arange(1, 101)
    x.plot(n, 1.96 * s["sd"] / np.sqrt(n), color=BLUE, lw=2)
    for k in (1, 10, 50):
        x.plot(k, s["group"][str(k)], "o", color=BLUE, ms=5)
        x.annotate(f"{k} tree{'s' * (k > 1)}: {s['group'][str(k)]:.1f} cm", (k, s["group"][str(k)]), xytext=(7, 5), textcoords="offset points", color=INK, fontsize=9)
    x.axhspan(*[5 * g for g in GROWTH], color=ORANGE, alpha=0.3, lw=0)
    x.text(100, 5 * GROWTH[1] + 0.15, "eucalypt growth in 5 years", color=INK2, ha="right", fontsize=9)
    x.set_ylim(0, 13.5)
    x.set_title("Smallest change above random noise", loc="left", color=INK, fontsize=12)
    bare(x, "Trees in the group", "Mean diameter change (cm)")
    fig.tight_layout()
    fig.savefig(FIG / "repeat_dbh.png", dpi=130)
    plt.close(fig)


def main() -> None:
    V, L, R, E = json.loads(MAPS.read_text()), load("localisation"), load("repeat"), load("tree_map_eval")
    T = list(csv.DictReader((RESULTS_DIR / "tree_map.csv").open()))
    figure_match(V)
    figure_limits(L)
    figure_repeat(R)
    plots = list(V["full_100"])
    pct = lambda v: f"{v:.0f} %" if abs(v - round(v)) < 0.05 else f"{v:.1f} %"
    cm = lambda v: f"{100 * v:.1f} cm" if v is not None else "–"
    deg = lambda v: f"{v:.2f}°" if v is not None else "–"
    LOC = ["", "Trees in the scan", "Place found", "Wrong place", "No answer", "Position error, median", "Turn error, median", "Trees matched right", "GPS only: matched to the wrong tree"]
    row = lambda name, r: [name, f"{r['trees']:.0f}", pct(r["located"]), pct(r["wrong_place"]), pct(r["no_answer"]), cm(r["pos_median"]), deg(r["rot_median"]), pct(r["right"]), pct(r["gps_wrong"])]
    allrows = [r for k in ("drop", "view", "sparse", "thinned") for d in L[k].values() for r in d.values()] + list(L["visits"].values()) + list(L["big"].values())
    trials, wrong = sum(r["trials"] for r in allrows), sum(round(r["wrong_place"] * r["trials"] / 100) for r in allrows)

    kinds = []
    for n in plots:
        t = [x for x in T if x["plot"] == n]
        q = [sum(x["quality"] == k for x in t) for k in ("good", "weak", "none")]
        kinds.append([NICE[n], len(t), *q, sum(bool(x["false"]) for x in E[n]["trees"])])
    kinds.append(["**All**", *[sum(r[i] for r in kinds) for i in range(1, 6)]])

    S, H, C = (R[k] for k in ("dbh", "height", "crown"))
    def rep(s, u, k):
        f = lambda v: f"{v:+.{k}f}"
        return [s["n"], f"{f(s['bias'])} {u}", f"{s['sd']:.{k}f} {u}", f"{f(s['low'])} to {f(s['high'])} {u}", f"{s['median_abs']:.{k}f} {u}"]
    rows = [["Trunk diameter (DBH), all pairs", *rep(S["all"], "cm", 1)], ["DBH, checked trees (hand-labelled)", *rep(S["labelled"], "cm", 1)], ["DBH, quality \"good\" in both visits", *rep(S["good"], "cm", 1)],
            ["Height, all pairs", *rep(H["all"], "m", 2)], ["Crown width, all pairs", *rep(C["all"], "m", 2)]]
    g = lambda s, k: [f"{s['group'][str(i)]:.{k}f}" for i in (1, 5, 10, 20, 50)]
    sdc = [["DBH, all pairs (cm)", *g(S["all"], 1)], ["DBH, checked trees (cm)", *g(S["labelled"], 1)], ["DBH, \"good\" in both (cm), only 6 trees", *g(S["good"], 1)], ["Height (m)", *g(H["all"], 2)], ["Crown width (m)", *g(C["all"], 2)]]
    boot = max(abs(S["all"]["group_boot"][k] - S["all"]["group"][k]) for k in S["all"]["group"])
    years = lambda v: f"{v / GROWTH[1]:.0f} to {v / GROWTH[0]:.0f} years"
    cnt, wh = R["count"], R["where"]
    pairs, both = sum(c["pairs"] for c in cnt.values()), sum(c["trees"][0] for c in cnt.values())
    F, W = R["field"], R["within"]
    by = R["dbh_by_points"]

    text = f"""# Finding the same trees again: tree map, localisation and repeat visits

*Validation plots only. The test files stayed closed. All models and settings of the earlier steps are frozen. Written by `src/report_localisation.py`.*

## Short answer

1. **The trees can be the landmarks.** From trunk positions alone, the program found the right place of a second scan in every trial with a full scan.
   The position error was about 4 cm. It matched {pairs} of the {both} trees of visit 1 to a tree of visit 2.
2. **A GPS error of 2–5 m is not good enough in a dense forest.** It matched {pct(L['visits'][N16]['gps_wrong'])} and {pct(L['visits'][N21]['gps_wrong'])} of the trees to the wrong tree in the two spruce plots.
   In the open pine plot it was wrong for only {pct(L['big']['CULS__plot_1']['gps_wrong'])}.
3. **To find a tree again is not the same as to measure its growth.** When nothing changed, the trunk diameter of 95 in 100 trees differed by up to about
   {S['all']['group']['1']:.0f} cm between two visits. For the mean of 50 trees, random errors alone give a limit of {S['all']['group']['50']:.1f} cm. Smaller changes can be noise.

**What this data is not.** FOR-instance shows healthy forest, not burnt forest. It has no real repeat visits. The two "visits" here are flights of the **same day**.
So this work tests the method. It does not show fire recovery or growth.

## Words used here

- **DBH:** trunk thickness at 1.3 m above the ground.
- **GNSS (often called GPS):** satellite positioning.
- **Localisation:** finding where a scan was made, here on a map of trees.
- **Landmark:** a fixed thing that helps to find a place. Here: a tree trunk.
- **Bias:** the average difference. **SD:** the typical size of the differences around that average.
- **95 % limits:** about 95 of 100 differences should lie between these two values when nothing changed.
- **Smallest detectable change:** a smaller difference can be noise, so it is not reported as a change.

## 1. The tree map

[`tree_map.csv`](tree_map.csv) has one row for each tree that the program found ({len(T)} trees in six plots). It uses the PTv3 classes and the frozen tree finder.
Each row has: an ID, the trunk position x and y, height, DBH, crown width, and signs of how far to trust the DBH.

| Quality | Meaning |
|---|---|
| good | 50 or more trunk points at 1.0–1.6 m, circles in 3 or more slices, and the slices differ by 20 % of the DBH or less |
| weak | there is a DBH, but one of these conditions fails |
| none | no DBH: too few trunk points, or no clear circle |

{table(["Plot", "Trees on the map", "Good", "Weak", "None", "Known false trees"], kinds)}

Only {kinds[-1][2]} of {len(T)} trees are "good". Most trunks have fewer than 50 laser points at breast height.
These rules were fixed before the repeat-visit result. "Known false" trees do not match a hand-labelled tree. Trees in places without labels cannot be checked.

## 2. Localisation

### How it works

1. Take three trunks in the new scan. They form a triangle. Its side lengths stay the same when the scan is moved or turned.
2. Look for the same triangle on the map. Each hit suggests a shift and a turn.
3. Try each suggestion on all trunks. The one where most trunks land on a map trunk wins.
4. Improve it: pair each trunk with the nearest map trunk, calculate the best shift and turn, and repeat (this is called ICP).
5. Say **"I do not know"** if too few trunks fit, or if another place fits almost as well.

It uses no satellite position, no compass, no tree size and no labels. The fine step uses the trunk centres, not the single laser points.
Each test has 200 trials. Each trial moves the scan by up to 5 m and turns it by up to 180° in both directions.
"Place found" means less than 0.5 m and less than 2° from the truth. Because the method uses only distances between trunks, the size of the shift and the turn does not change the difficulty.

**GPS only** is the comparison: the scan gets a position error of 2–5 m in a random direction. Its compass is perfect, which is kind to GPS. Each tree then takes the nearest tree on the map.
The range is literature background, not a measurement of this project: [Lopatin et al. 2025](https://doi.org/10.5194/isprs-annals-X-2-W2-2025-117-2025) report errors of often 2–5 m under dense canopy, citing Kaartinen et al. 2015.
The harvesters in that paper had a smaller mean error, 1.52 m. This simulation uses the 2–5 m range.

![The trunks of a new scan before and after the match](figures/localisation_match.png)

### Visit 2 on the map of visit 1

The visits share no laser point (section 3 explains the split).

{table(LOC, [row(NICE[n], L["visits"][n]) for n in (N16, N21)])}

The error is about the same in each trial. It is the real difference between the trunk positions of the two visits.
"Trees matched right" counts the trees that stand in both scans within 0.5 m.

### When trees are missing

Trees were removed from the scan at random.

{table(LOC, [row(f"{NICE[n]}, {p} % removed", L["drop"][n][p]) for n in (N16, N21) for p in ("0", "50", "80", "90")])}

### When the scanner sees only a small circle

{table(LOC, [row(f"{NICE[n]}, sees {p} m", L["view"][n][p]) for n in (N16, N21) for p in ("4", "6", "8", "10")])}

![Share of trees matched right when trees are missing or the view is small](figures/localisation_limits.png)

**About 10 trunks were enough here.** With 5 to 8 trunks the program sometimes says "I do not know". It did not choose a wrong place.

### When the scan has fewer points

Here the whole pipeline ran again on fewer laser points. First: visit 2 on the map of visit 1.

{table(LOC, [row(f"{NICE[n]}, {p} % of the points", L["sparse"][n][p]) for n in (N16, N21) for p in ("100", "50", "25", "10")])}

Second: all six plots, each on its own full map. This is an **easier** test, because the points that remain are the same points.

{table(LOC, [row(f"{NICE[n]}, {p} %", r) for n in plots for p, r in L["thinned"][n].items()])}

RMIT (Australian eucalypt, already a sparse scan) fails at 10 %: too few trunks are left, and the program says so.
GPS alone works well in CULS, because few trees stand there and they are far apart.

### One map with all six plots

The plots were put on one map, 100 m apart. Every scan was found in the right plot in every trial.
Then the right plot was taken off the map. The correct answer is now "I do not know", and the program gave it in **100 %** of the trials for all six plots.

In all trials of this report together ({trials:,}), the program chose a wrong place {wrong} times. Many trials repeat the same scan, so this is not proof for other forests.

## 3. Repeat visits: how much does a measurement change when the tree does not?

**The split.** The two NIBIO validation plots were scanned in several flights in about 4.5 hours, with a break of about 40 minutes near the middle.
Visit 1 is every laser pulse before the break (GPS time 129,000 s). Visit 2 is every pulse after it. This rule was fixed before any result.
Each visit has about half of the points ({cnt[N16]["points"][0]:,} and {cnt[N16]["points"][1]:,} in plot 16; {cnt[N21]["points"][0]:,} and {cnt[N21]["points"][1]:,} in plot 21).
The full frozen pipeline ran on each visit alone. Then visit 2 was moved and turned by a random amount, found again, and its trees were matched.

**Same trees.** {cnt[N16]["pairs"]} of {cnt[N16]["trees"][0]} trees (plot 16) and {cnt[N21]["pairs"]} of {cnt[N21]["trees"][0]} trees (plot 21) of visit 1 were found again.
Where both trees have a hand label, it is the same tree in {R["same_label"][0]} of {R["same_label"][1]} pairs.
The plots touch, so {R["counted_twice"]} trees are in both. They count once. This leaves {len(R["pairs"])} pairs, {S["all"]["n"]} of them with a DBH in both visits.

**The trees did not change, so every difference below is a measurement error.**

{table(["Visit 2 − visit 1", "Pairs", "Bias", "SD", "95 % limits", "Median size"], rows)}

![Differences in trunk diameter, and the smallest change that can be seen for a group of trees](figures/repeat_dbh.png)

- **DBH:** {100 * W["dbh_2cm"]:.0f} % of the pairs agree within 2 cm and {100 * W["dbh_5cm"]:.0f} % within 5 cm. Few laser points are one reason: with 20–29 trunk points the SD is {by["20-29"]["sd"]:.1f} cm,
  with 30 or more it is {by["30 or more"]["sd"]:.1f} cm (this look at the points was made after the result).
- **Height:** half of the trees agree within {100 * H["all"]["median_abs"]:.0f} cm. But {W["height_over_1m"]} of {H["all"]["n"]} differ by more than 1 m, and these trees cause most of the SD.
  The likely cause is a treetop that the program gave to a neighbour tree in one of the visits. I did not check each tree.
- **Against the tape:** {F["n"]} pairs have a field DBH. The RMSE (typical error) is {F["rmse"][0]:.1f} cm in visit 1 and {F["rmse"][1]:.1f} cm in visit 2.

### Smallest detectable change

For one tree it is 1.96 × SD. For the mean of N trees it is 1.96 × SD / √N, because random errors partly cancel in a group.

{table(["Number of trees", "1", "5", "10", "20", "50"], sdc)}

A check with 20,000 random groups gave the same DBH limits within {boot:.1f} cm.
The group rule removes random errors only. An error that all trees share stays, also in a large group. Here the bias was {S["all"]["bias"]:+.1f} cm for all pairs.
With this bias added, the careful limit for 50 trees is **{abs(S["all"]["bias"]) + S["all"]["group"]["50"]:.1f} cm**, not {S["all"]["group"]["50"]:.1f} cm. Each visit has only half of the laser points, so a full scan may do better (not tested).

**What this means for growth.** Eucalypts in 2,409 Australian plots grew {GROWTH[0]}–{GROWTH[1]} cm per year on average, from the least to the most productive climates
([Prior and Bowman 2014](https://www.frontiersin.org/articles/10.3389/fpls.2014.00260/full)). **Estimates** from these growth rates and the repeatability measured here, **not tested over years**:

- One tree needs about {years(S["all"]["group"]["1"])} before its growth is larger than the noise.
- A group of 50 trees needs about {years(S["all"]["group"]["50"])}, or {years(abs(S["all"]["bias"]) + S["all"]["group"]["50"])} with the bias added.

So this scan and this method can follow **groups over several years**, or large changes such as a fallen tree. They cannot show the yearly growth of one tree.
The repeatability comes from one day of data.

## Limits

- **Same day, same scanner, same processing.** Real visits also have another season, wind, another scanner, and real growth. The differences will be larger.
- **No fire.** Burnt trunks can lose bark, fall or grow new shoots. The pattern then changes. Removing trees at random is only a simple stand-in for this.
- **Spruce in Norway, two small plots** (about 14 m radius) for the repeat test. The Australian plot is used only in the localisation tests with fewer points.
- **The position in the files is already good.** The shift and the turn were added by the program.
- **Flat matching.** It uses x and y only. It trusts the scanner for "down".
- **Regular plantations** can look the same in many places. Here only one planted plot was tested.
- PTv3 was chosen on these same validation plots, so the trees here can be a little better than on new data.
"""
    (RESULTS_DIR / "localisation.md").write_text(text)
    print("REPORT_OK", trials, wrong)


if __name__ == "__main__":
    main()
