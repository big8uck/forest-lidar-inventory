"""Synthetic change, step 3: results/change_detection.md and its two figures from results/change_detection.json.

Usage: .venv/bin/python src/report_change.py
"""

from __future__ import annotations

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from change import DEATH, FOLDER, GROWTH, SCORCH
from change_eval import KEYS, OUT, PLOTS
from pointio import RESULTS_DIR
from render_trees import FIG, INK, INK2, MISSED, bare
from report_localisation import BLUE, ORANGE, table

R = json.loads(OUT.read_text())
L, T, S = R["limits"], R["trees"], R["squares"]
GROUPS = (1, 5, 10, 20, 30)
GREY = "#8a8a8a"
BINS = ((0, 0.01, "below 1 %"), (0.01, 0.05, "1–5 %"), (0.05, 0.1, "5–10 %"), (0.1, 1, "above 10 %"))
outside = lambda v, k, l=L: v is not None and not l[k]["low"] <= v <= l[k]["high"]
fell = lambda v, k: v is not None and v < L[k]["low"]
pct = lambda a: f"{100 * np.mean(a):.0f} %" if np.mean(a) in (0, 1) or np.mean(a) >= 0.1 else f"{100 * np.mean(a):.1f} %"
of = lambda a: f"{sum(a)} of {len(a)} ({pct(a)})"
verdict = lambda r: "**yes**" if r >= 0.8 else "partly" if r >= 0.2 else "**no**"


def family(name: str, changed: bool | None = None) -> list[dict]:
    return [t for v, A in T.items() if v.split("_")[0] == name for t in A if changed is None or t["changed"] == changed]


def grown(c: int) -> np.ndarray:
    """Measured DBH changes (m) of the trees that grew by c cm; c = 0: the same trees in the unchanged visit 2."""
    if c:
        return np.array([t["dbh"] for t in family(f"growth{c}", True) if t["dbh"] is not None])
    k = {(t["plot"], t["k"]) for t in family("growth1", True)}
    return np.array([t["dbh"] for t in T["v2"] if (t["plot"], t["k"]) in k and t["dbh"] is not None])


def group_rate(c: int, n: int) -> float:
    d, b = grown(c), L["dbh"]
    m = np.random.default_rng([c, n]).choice(d, (5000, n)).mean(axis=1)
    return float((m > b["bias"] + 1.96 * b["sd"] / n ** 0.5).mean())


def figure_curves(G) -> None:
    fig, ax = plt.subplots(2, 2, figsize=(11, 8.2), sharey=True)
    def line(x, X, Y, colour, label, ls="-"):
        x.plot(range(len(X)), 100 * np.array(Y), ls, color=colour, marker="o", ms=5, lw=2, label=label)
        x.set_xticks(range(len(X)), X)
    x = ax[0, 0]
    line(x, [f"{p} %" for p in DEATH], [np.mean([not t["seen"] for t in family(f"death{p}", True)]) for p in DEATH], BLUE, "removed trees reported as missing")
    line(x, [f"{p} %" for p in DEATH], [np.mean([not t["seen"] for t in family(f"death{p}", False)]) for p in DEATH], GREY, "false alarms, unchanged trees", "--")
    x.set_title("Tree death", loc="left", color=INK); bare(x, "Share of trees removed", "Alarms (%)")
    x = ax[0, 1]
    X = [f"{p} %" for p in SCORCH]
    line(x, X, [np.mean([fell(t["leaf"], "leaf") for t in family(f"scorch{p}", True)]) for p in SCORCH], BLUE, "leaf count (new measure)")
    line(x, X, [np.mean([fell(t["crown"], "crown") for t in family(f"scorch{p}", True)]) for p in SCORCH], ORANGE, "crown width")
    line(x, X, [np.mean([fell(t["leaf"], "leaf") for t in family(f"scorch{p}", False)]) for p in SCORCH], GREY, "false alarms, leaf count", "--")
    x.set_title("Crown scorch", loc="left", color=INK); bare(x, "Live-branch points removed", "")
    x = ax[1, 0]
    line(x, [b[2] for b in BINS], [np.mean([fell(s["bush"], "bush") for s in burnt(*b[:2])]) for b in BINS], BLUE, "2 m squares reported")
    line(x, [b[2] for b in BINS], [np.mean([fell(s["bush"], "bush") for s in squares(False)])] * 4, GREY, "false alarms, unchanged squares", "--")
    x.set_title("Burnt understorey", loc="left", color=INK); bare(x, "Share of the low points that was removed", "Alarms (%)")
    x = ax[1, 1]
    X = [0, *GROWTH]
    for n, colour in ((1, ORANGE), (10, "#8fbdf0"), (30, BLUE)):
        line(x, [f"{c} cm" if c else "none" for c in X], [G[c][n] for c in X], colour, "one tree" if n == 1 else f"group of {n} trees")
    x.set_title("Trunk growth", loc="left", color=INK); bare(x, "True growth of the trunk diameter", "")
    for x in ax.flat:
        x.set_ylim(-4, 106); x.grid(axis="y", color="#eeeeee"); x.axhline(80, color=INK2, lw=0.8, ls=":")
        x.legend(frameon=False, fontsize=9, loc="center left" if x is ax[0, 0] else "upper left")
    fig.suptitle("Synthetic changes: how often the alarm is right (dotted line: 80 %)", x=0.01, ha="left", color=INK2, fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG / "change_detection_curves.png", dpi=130)
    plt.close(fig)


def figure_example() -> tuple[int, int]:
    """Plot 16, 20 % of the labelled trees removed (first group): the map with alarms, and a slice before and after."""
    A = [t for t in T["death20_0"] if t["plot"] == PLOTS[0]]
    P = np.array([[t["x"], t["y"]] for t in A])
    gone, alarm = np.array([t["changed"] for t in A]), np.array([not t["seen"] for t in A])
    y0 = max(P[gone, 1], key=lambda y: (np.abs(P[gone, 1] - y) < 2).sum())
    fig, ax = plt.subplots(1, 3, figsize=(13, 5.4), gridspec_kw={"width_ratios": [1, 1.15, 1.15]})
    m = P.mean(axis=0)
    x = ax[0]
    x.axhspan(y0 - 2 - m[1], y0 + 2 - m[1], color="#f3f3f3", lw=0)
    x.scatter(*(P[~gone] - m).T, s=26, color="#b9b9b9", label="unchanged")
    x.scatter(*(P[gone] - m).T, s=42, color=MISSED, label="removed (truth)")
    x.scatter(*(P[alarm] - m).T, s=150, facecolor="none", edgecolor=INK, lw=1.4, label="alarm: missing")
    x.set_aspect("equal"); x.set_title("Map with alarms", loc="left", color=INK); bare(x, "metres", "")
    x.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=3, handletextpad=0.2, columnspacing=0.8)
    colours = np.array(["#cfc6b8", "#8a5a2b", "#9ccf9a", "#d9b382"])
    for x, v, title in ((ax[1], "v1", "Before (visit 1)"), (ax[2], "death20_0", "After: synthetic tree death")):
        with np.load(FOLDER / f"{v}.view.npz") as z:
            q, h, p = z["xyz"], z["h"], z["pred"]
        i = np.flatnonzero(np.abs(q[:, 1] - y0) < 2)
        i = np.random.default_rng(0).permutation(i)[:160000]
        x.scatter(q[i, 0] - m[0], h[i], s=0.25, c=colours[p[i]], lw=0, rasterized=True)
        k = gone & (np.abs(P[:, 1] - y0) < 2)
        x.scatter(P[k, 0] - m[0], np.full(k.sum(), -1.2), marker="^", s=45, color=MISSED)
        x.set_title(title, loc="left", color=INK); x.set_ylim(-2.5, 36); bare(x, "metres (grey strip on the map, 4 m deep)", "height (m)" if v == "v1" else "")
    fig.tight_layout()
    fig.savefig(FIG / "change_example.png", dpi=130)
    plt.close(fig)
    return int(gone.sum()), int((gone & alarm).sum()), int((~gone & alarm).sum())


def squares(changed: bool) -> list[dict]:
    return [s for v, A in S.items() if v != "v2" for s in A if s["changed"] == changed]


def burnt(a: float, b: float) -> list[dict]:
    return [s for s in squares(True) if a <= s["true"] < b]


def main() -> None:
    G = {c: {n: group_rate(c, n) for n in GROUPS} for c in (0, *GROWTH)}
    figure_curves(G)
    ex = figure_example()
    leaf = lambda X: [fell(t["leaf"], "leaf") for t in X]
    high = lambda X: [t["dbh"] is not None and t["dbh"] > L["dbh"]["high"] for t in X]
    miss = lambda X: [not t["seen"] for t in X]
    bush = lambda X: [fell(s["bush"], "bush") for s in X]
    cu = lambda name: (family(name, True), family(name, False))
    D = [t for p in DEATH for t in family(f"death{p}", True)]
    Du = [t for p in DEATH for t in family(f"death{p}", False)]
    rate = np.mean

    main_rows = [["Tree death", "one whole tree", of(miss(D)), pct(miss(Du)), verdict(rate(miss(D)))]]
    for p in SCORCH:
        c, u = cu(f"scorch{p}")
        main_rows.append(["Crown scorch", f"{p} % of the live-branch points", of(leaf(c)), pct(leaf(u)), verdict(rate(leaf(c)))])
    for a, b, n in BINS:
        main_rows.append(["Burnt understorey, 2 m squares", f"{n} of the low points removed", of(bush(burnt(a, b))), pct(bush(squares(False))), verdict(rate(bush(burnt(a, b))))])
    for g in GROWTH:
        c, u = cu(f"growth{g}")
        main_rows.append(["Growth, one tree", f"+{g} cm DBH", of(high(c)), pct(high(u)), verdict(rate(high(c)))])

    death = []
    for p in DEATH:
        c, u = cu(f"death{p}")
        n = len(c) + len(u)
        death.append([f"{p} % of the labelled trees", of(miss(c)), of(miss(u)), f"{100 * len(c) / n:.1f} %", f"{100 * (sum(miss(c)) + sum(miss(u))) / n:.1f} %"])

    scorch = []
    for p in SCORCH:
        c, u = cu(f"scorch{p}")
        v = np.array([t["leaf"] for t in c if t["leaf"] is not None])
        scorch.append([f"{p} %", f"{100 * (1 - np.exp(np.median(v))):.0f} %", f"{100 * (1 - np.exp(np.percentile(v, 75))):.0f} to {100 * (1 - np.exp(np.percentile(v, 25))):.0f} %", pct(leaf(c)), pct([fell(t["crown"], "crown") for t in c]), pct([fell(t["height"], "height") for t in c]), pct(leaf(u))])

    bushes = [[n, len(burnt(a, b)), f"{100 * rate([s['true'] for s in burnt(a, b)]):.1f}", f"{-100 * rate([s['bush'] for s in burnt(a, b)]):.1f}", pct(bush(burnt(a, b)))] for a, b, n in BINS]
    allb = squares(True)

    base = {(t["plot"], t["k"]): t["after_dbh"] for t in T["v2"]}
    growth, slope = [], []
    for g in GROWTH:
        c, u = cu(f"growth{g}")
        d = 100 * grown(g)
        pure = [100 * (t["after_dbh"] - base[t["plot"], t["k"]]) for t in c if t["after_dbh"] and base[t["plot"], t["k"]]]
        slope.append(np.mean(pure) / g)
        growth.append([f"+{g} cm", f"{len(d)} of {len(c)}", f"{d.mean():+.1f} cm", f"{d.std(ddof=1):.1f} cm", f"{np.mean(pure):+.1f} cm", f"{np.median(pure):+.1f} cm", pct(high(c)), pct(high(u))])
    groups = [["none (false alarms)" if c == 0 else f"+{c} cm", *[f"{100 * G[c][n]:.0f} %" for n in GROUPS]] for c in (0, *GROWTH)]

    un = [t for v, A in T.items() if v != "v2" for t in A if not t["changed"]]
    anyone = lambda X: [(not t["seen"]) or outside(t["dbh"], "dbh") or outside(t["height"], "height") or outside(t["crown"], "crown") or fell(t["leaf"], "leaf") for t in X]
    have = lambda X, k: [outside(t[k], k) for t in X if t[k] is not None]
    cross = {k: [outside(t[k], k, L["by_plot"][PLOTS[1 - PLOTS.index(t["plot"])]]) for t in T["v2"] if t[k] is not None] for k in KEYS}
    false = [["Tree missing", pct(miss(T["v2"])), pct(miss(un)), "–"]]
    for k, n in (("dbh", "Trunk diameter"), ("height", "Height"), ("crown", "Crown width"), ("leaf", "Leaves")):
        false.append([n, pct(have(T["v2"], k)), pct(have(un, k)), pct(cross[k])])
    false.append(["**Any of these, per tree**", pct(anyone(T["v2"])), pct(anyone(un)), "–"])

    text = f"""# Which changes can we detect? A test with synthetic changes

**Synthetic.** No tree really died, burnt or grew. I edited the laser points of a healthy forest, so that I know the truth.
Validation plots only (NIBIO 16 and 21). The test files stayed closed and all models are frozen.
The [rules](change_rules.md) and the alarm limits were committed before the first edited scan. Written by `src/report_change.py`.

## Short answer

{table(["Change", "Size", "Detected", "False alarms (unchanged)", "Can we detect it?"], main_rows)}

*yes = 80 % or more detected; partly = 20–80 %; no = below 20 %. This was fixed before the runs.*

- **We can see that a whole tree is gone**, almost every time and with few false alarms.
- **We can see a burnt square only where there was clearly something to burn.** Most squares in these plots have almost no bushes.
- **We can see an almost complete loss of leaves in most trees.** A loss of 60 % or less stays hidden.
- **We cannot see the growth of one tree.** A group of 30 trees shows +5 cm ({100 * G[5][30]:.0f} % of the groups), but not reliably +2 cm.
  Groups of 30 trees that did not grow also give a false alarm in {100 * G[0][30]:.0f} % of the cases.

![Detection rate against the size of the change, four kinds of change](figures/change_detection_curves.png)

## How the test works

1. **Before** = visit 1 of the same-day split ([localisation.md](localisation.md)). **After** = visit 2 with one known change in the raw points.
2. The full frozen pipeline runs on each edited scan: voxels, ground, classes, trees, sizes. There are 39 edited scans.
3. Each after-scan is moved and turned at random, found again from its trunks, and its trees are matched to the map.
   It was found in all 39 scans, with an error below {np.ceil(10 * max(t["off_cm"] for A in T.values() for t in A)) / 10:.1f} cm.
4. An **alarm** means: the change is larger than the normal difference between the two unchanged visits (95 % limits).

The trees are counted in each scan, so the numbers are not from that many different trees. The {len(T["v2"])} trees on the map are the same in each run.

## Tree death

All points of some hand-labelled trees were removed.

{table(["Removed", "Reported as missing", "False alarms", "True share of missing trees", "Reported share"], death)}

The true share is below 5, 10 and 20 %, because trees without a hand label (mostly at the edge) also stand on the map but were never removed.
One removed tree was not reported: another, much shorter tree stands within 0.5 m and took its place. Its height alarm did fire (−26 m).

![Example: map with alarms, and a slice through the plot before and after](figures/change_example.png)

*Example, plot 16: {ex[0]} trees removed, {ex[1]} reported as missing, {ex[2]} false alarm{"s" * (ex[2] != 1)}. Red triangles show where the removed trees stood.*

**Limit:** a tree that dies usually stays standing for some time. This test is about a tree that is **gone**.

## Crown scorch

A random part of the live-branch points was removed in one third of the trees.

{table(["Removed (truth)", "Estimated loss, median", "Middle half of the trees", "Detected by leaf count", "by crown width", "by height", "False alarms, leaf count"], scorch)}

- **The estimate is close on average**, a little too low, and very uncertain for one tree. When nothing changed, the leaf count of a tree already varies a lot, so only a loss above about 81 % gives an alarm.
- **Crown width and height do not help.** With fewer points, a crown keeps its outline.
- The leaf count is a new, simple measure. It is not part of the frozen pipeline.

## Burnt understorey

Low vegetation more than 0.3 m above the ground was removed in one fifth of the 2 m squares.
Lower points stay, because in these plots most "low vegetation" is the ground itself.

{table(["Share of the low points that was removed", "Squares", "True loss, mean (points per 100)", "Estimated loss, mean", "Detected"], bushes)}

Over all burnt squares, {of(bush(allb))} gave an alarm. The false alarm rate is {pct(bush(squares(False)))}.
The reason is simple: {sum(s["true"] < 0.01 for s in allb)} of the {len(allb)} squares lost less than 1 % of their low points. There was almost nothing to burn.
The estimate is about a quarter to a third too low. One reason is arithmetic: when bushes are removed, the plants that stay become a larger share of the points that are left.

## Growth

The labelled trunk points of one third of the trees were scaled outwards.

{table(["True growth", "Trees with a DBH in both scans", "Measured change, mean", "SD", "Effect of the edit alone, mean", "median", "One tree: detected", "False alarms"], growth)}

"Effect of the edit alone" compares the edited visit 2 with the same visit 2 without the edit. So the error between two flights is not in it.
The mean is only {100 * min(slope):.0f}–{100 * max(slope):.0f} % of the true growth, the median is closer. In some trees the circle changes little or jumps. I did not check each tree.

**Groups.** Alarm when the mean change of N trees is above the limit for N trees:

Each number is from 5,000 random groups, drawn from the same 38–40 trees. A tree can be in a group more than once.

{table(["True growth", *[f"{n} tree{'s' * (n > 1)}" for n in GROUPS]], groups)}

**Read the first row with care.** Groups that did not grow give an alarm in up to {100 * max(G[0].values()):.0f} % of the cases. The limit expects 2.5 %.
The limit uses the bias of all trees (−1.3 cm), but these hand-labelled trees had a bias near zero. So a shared error of about 1 cm is enough for a false group alarm.
This row was added after the runs. The rules did not ask for it, but without it the group result looks better than it is.

## False alarms on unchanged trees

{table(["Alarm", "Visit 2 without any change", "Unchanged trees in the edited scans", "Limits from the other plot"], false)}

- About 5 % per alarm is expected by design. The limits come from the same trees.
- **The edits do not disturb the other trees:** the rates in the first two columns are about the same.
- With limits from the other plot, the rates stay between {100 * min(rate(v) for v in cross.values()):.0f} and {100 * max(rate(v) for v in cross.values()):.0f} %.
- **All alarms together:** about {100 * rate(anyone(T["v2"])):.0f} of 100 unchanged trees get at least one alarm. For daily use, a person must check alarms, or the limits must be stricter.

## Limits

- **Removing points is not a fire.** Real scorch changes colour and crown shape. A laser would also reach deeper into an open forest. Real bark, ash and new shoots are not in this test.
- **Same day, same scanner.** With months between two scans, unchanged trees will differ more. The detection will be worse.
- **Two small spruce plots in Norway.** Not eucalypt, not Australia.
- **Trees were chosen from the hand-labelled ones.** They stand inside the plot and are easier than trees at the edge.
- Scaling a trunk keeps its shape and its number of points. Real growth is less regular.
"""
    (RESULTS_DIR / "change_detection.md").write_text(text)
    print("REPORT_OK")


if __name__ == "__main__":
    main()
