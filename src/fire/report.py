"""Write results/fire/change.md. All numbers in the tables come from the JSON files."""
import json

from common import OUT

J = lambda n: json.loads((OUT / f"{n}.json").read_text())
c, n, h = J("change"), J("noise_check"), J("holdout")
CL = ["unburnt", "low", "moderate", "high", "extreme"]
ME = ["Canopy height", "Canopy cover", "Plants 0.5–4 m", "Plants 4–15 m", "Plants above 15 m"]
sign = lambda v, d: f"{v:+.{d}f}".replace("-", "−") if round(v, d) else f"{0:.{d}f}"
val = lambda v, k: sign(v, 1) if k == 0 else sign(100 * v, 0)


def cell(g, k, star=True):
    a, b = g["ci95"][0][k], g["ci95"][1][k]
    t = f"{val(g['mean'][k], k)} ({val(a, k)} to {val(b, k)})"
    return f"**{t}**" if star and g.get("verdict", [""] * 5)[k] in ("loss", "gain") else t


def rows(groups):
    return "\n".join("| " + " | ".join(r) + " |" for r in groups)


main, sq, seeds = c["main"], c["squares"], c["seeds"]
HEAD = "| {} | Cells | Height (m) | Canopy cover | Plants 0.5–4 m | Plants 4–15 m | Plants above 15 m |\n|---|---|---|---|---|---|---|\n"
by_class = HEAD.format("Severity") + rows([x.capitalize(), f"{g['cells']:,}", *[cell(g, k) for k in range(5)]] for x, g in main["classes"].items())
mv = c["mean_values"]
plain = ("| Severity | Canopy height 2018 → 2022 | Canopy cover | Plants 0.5–4 m |\n|---|---|---|---|\n" +
         rows([x.capitalize(), f"{mv[x]['2018'][0]:.1f} → {mv[x]['2022'][0]:.1f} m", *[f"{100 * mv[x]['2018'][k]:.0f} → {100 * mv[x]['2022'][k]:.0f} %" for k in (1, 2)]] for x in CL))
pct = lambda g, k: f"{g['loss_percent'][k]:.0f} / {g['gain_percent'][k]:.0f}"
changed = ("| Group | Canopy height | Canopy cover | Plants 0.5–4 m | Plants 4–15 m | Plants above 15 m |\n|---|---|---|---|---|---|\n" +
           rows([[f"Square {s}", *[pct(sq[s]["all"], k) for k in range(5)]] for s in "ABCD"] + [[x.capitalize(), *[pct(main["classes"][x], k) for k in range(5)]] for x in CL]))
by_square = HEAD.format("Square") + rows([s, f"{sq[s]['all']['cells']:,}", *[cell(sq[s]["all"], k) for k in range(5)]] for s in "ABCD")
seed = ("| Square | Height (m) | Canopy cover | Plants 0.5–4 m | Cells with cover loss |\n|---|---|---|---|---|\n" +
        rows([s, f"± {seeds[s]['mean']['sd'][0]:.2f}", *[f"± {100 * seeds[s]['mean']['sd'][k]:.1f}" for k in (1, 2)], f"± {seeds[s]['loss_percent']['sd'][1]:.1f} %"] for s in "ABCD"))
inside = HEAD.format("Square, severity") + rows([f"{s}, {x}", f"{g['cells']:,}", *[cell(g, k) for k in range(5)]] for s in "ABCD" for x, g in sq[s]["classes"].items()
                                                if "too few" not in g["verdict"] and not (s == "A" and x == "unburnt"))
rho = "| Measure | Rank correlation, unburnt to extreme | Burnt classes only |\n|---|---|---|\n" + rows(
    [m, *["{} ({} to {})".format(*(sign(v, 2) for v in (r[0], *r[1]))) for r in (main["spearman_unburnt_to_extreme"][q], main["spearman_burnt_only"][q])]] for m, q in zip(ME, c["names"]))
check = "| Measure | Normal change in the control | Limits for one cell | Unburnt cells of B outside |\n|---|---|---|---|\n" + rows(
    [m, val(n["control_raw_median_change"][k], k) + (" m" if k == 0 else ""), f"{val(n['limits'][0][k], k)} to {val(n['limits'][1][k], k)}",
     f"{n['B_outside_percent'][k]} % ({n['B_outside_ci95'][0][k]} to {n['B_outside_ci95'][1][k]})"] for k, m in enumerate(ME))
side = {"Main result": main, "No thinning": c["side"]["no_thinning"], "No overlap strips": c["side"]["no_overlap_strips"],
        "Official datum change only": c["side"]["official_datum_change_only"], "Control cells of similar 2018 height": c["side"]["similar_2018_height"],
        "Without cells that are only from lines 11 or 14": c["without_lines_11_14"],
        "Without cells with half or more pulses from these lines": c["side"]["lines_11_14_below_half"],
        "Without cells with 10 % or more pulses from these lines": c["side"]["lines_11_14_below_tenth"]}
sides = ("| Version | Cover: low | moderate | high | extreme | Plants 0.5–4 m: low | moderate | high | extreme |\n|---|---|---|---|---|---|---|---|---|\n" +
         rows([x, *[val(v["classes"][y]["mean"][k], k) for k in (1, 2) for y in CL[1:]]] for x, v in side.items()))
hold = ("| Flight line | Random halves: gap between the two shifts | 100 m blocks: mean gap (largest) | Height spread in the test half, before → after |\n|---|---|---|---|\n" +
        rows([l, f"{100 * v['random_points']['gap_between_halves_mean_max'][0]:.1f} cm", "{:.0f} cm ({:.0f})".format(*(100 * q for q in v["blocks_100m"]["gap_between_halves_mean_max"])),
              "{:.0f} → {:.0f} cm".format(*(100 * q for q in v["random_points"]["test_half_spread_before_after"]))] for l, v in sorted(h["lines"].items())))
left = {k: sum(c["side"][k]["cells_left_out_by_square"]) for k in ("lines_11_14_below_half", "lines_11_14_below_tenth")}
R = main["spearman_unburnt_to_extreme"]["canopy_cover"]
E = main["classes"]
text = f"""# What did the 2019–20 fire change? (Steps B3 and B4)

Two plane scans of the same forest near Eden, NSW: March 2018 and August 2022. Four squares of 1 km², cells of 20 m.
The rules were written and committed before any change was calculated: [rules.md](rules.md). They were not changed.
How the scans were prepared: [preparation.md](preparation.md).

## Short answer

- **Where the severity map shows a stronger fire, the scans show more loss of tree crowns.** Canopy cover fell by {-100 * E['low']['mean'][1]:.0f} points in low,
  {-100 * E['moderate']['mean'][1]:.0f} in moderate, {-100 * E['high']['mean'][1]:.0f} in high and {-100 * E['extreme']['mean'][1]:.0f} in extreme severity. Rank correlation: {sign(R[0], 2)}.
- **The low plant layer (0.5–4 m) is fuller after a strong fire.** It gained {100 * E['high']['mean'][2]:.0f} points in high and {100 * E['extreme']['mean'][2]:.0f} points in extreme severity.
  This fits regrowth. New plants close to the ground are also fuel for a next fire.
- **The noise test passed.** In unburnt cells that did not set the limits, at most {max(n['B_outside_percent'])} % were outside them. The rule allowed 10 %.
- **The 2022 scan is about 2.5 years after the fire.** All results are damage and regrowth together. The damage right after the fire was probably larger.

![Severity map and change in canopy cover](change_maps.png)

## Words

- **Canopy:** the tree crowns. **Canopy cover:** share of laser pulses whose first echo is higher than 4 m.
- **Canopy height:** 95 % of the first echoes are lower than this height.
- **Plants 0.5–4 m** (and the other layers): of all echoes that reached this layer or went below it, the share that hit something inside it. This is not fuel weight.
- **Points:** percentage points. From 80 % to 60 % is −20 points.
- **Control:** the unburnt cells of square A. Their change is "normal change": growth, and the difference between the two scanners.
  It is subtracted everywhere, except in the table with 2018 → 2022 values.

## 1. Noise limits, tested first

The limits come from {n['control_cells']:,} unburnt cells of square A. They were then tested on {n['B_unburnt']['cells']} unburnt cells of square B.
Values are in points, height in metres. Brackets: 95 % interval.

{check}

- All five measures pass. Single cells can be used.
- Counted over all five measures together, {n['B_any_measure_percent']} % of the unburnt cells in B (and {n['A_any_measure_percent']} % in A) are outside at least one limit.
- Unburnt forest in B still differs a little from A: {sign(n['B_unburnt']['mean'][0], 1)} m in height and {sign(100 * n['B_unburnt']['mean'][1], 0)} points in cover.
  So a group counts as changed only if its mean change is larger than this difference.

## 2. Change by fire severity

**Bold** = passes the rule: the 95 % interval excludes zero, and the change is larger than the difference between two unburnt places.

{by_class}

The same in plain values, without subtracting the normal change:

{plain}

![Change by severity class](change_by_severity.png)

**Does the loss increase with severity?** Yes. −1 would be a perfect order from no loss to most loss.

{rho}

- **Canopy cover** gives the clearest order. Canopy height is weaker: dead trees can keep their height when the leaves are gone.
- **Plants above 15 m** break the order: extreme severity lost less than high. Forest in the extreme class was lower in 2018, so it had less above 15 m to lose.
- **Low layer after moderate fire:** the mean gain is small. Cells go both ways: {E['moderate']['gain_percent'][2]:.0f} % gained and {E['moderate']['loss_percent'][2]:.0f} % lost.
- "Regrowth" is the likely reason for the fuller low layer, but there is no scan from right after the fire. Fallen crowns or young trees from seed look similar in these scans.

## 3. Change by square

All usable cells of a square, with all its severity classes. Square A contains the control cells, so its change is near zero by design.

{by_square}

Share of cells beyond the noise limits, **loss / gain in percent**. By design, about 2.5 / 2.5 is noise.

{changed}

Spread over the 10 random thinning runs (each run calculated alone, standard deviation; cover and plants in points):

{seed}

The random thinning hardly matters. The brackets in the tables above are wider, because they also contain the differences from place to place.

The severity classes inside each square (groups with fewer than 30 cells or 5 blocks are left out):

{inside}

- The order from low to extreme is the same inside C and inside D. So it is not only a difference between squares.
- The same class does not mean the same change everywhere. Moderate fire cost {-100 * sq['B']['classes']['moderate']['mean'][1]:.0f} points of cover in B, {-100 * sq['C']['classes']['moderate']['mean'][1]:.0f} in C and {-100 * sq['D']['classes']['moderate']['mean'][1]:.0f} in D.
- After low fire, the low layer became fuller in B and thinner in C.

## 4. Is the position of the 2018 scan good enough?

**Hold-out test.** The shift of each flight line was calculated on one half of the ground points and tested on the other half, 10 times.
Random halves are easy, because neighbouring points are almost copies. So the test was also made with separate blocks of 100 m.

{hold}

- The shifts of lines 10 to 13 are stable. **Line 14 (only in square C) is not.** Its shift can be wrong by more than half a metre.
- The height correction is stable: the other half differs by {100 * h['height']['rest_in_test_half_sd']:.1f} cm (largest {100 * h['height']['rest_in_test_half_largest']:.1f} cm).
- **No usable cell is covered only by lines 11 or 14** (less than 5 % of the pulses from other lines). So the results with and without such cells are equal.
  As a stricter test, added later, we left out cells where these lines give at least half ({left['lines_11_14_below_half']:,} cells) or at least 10 % ({left['lines_11_14_below_tenth']:,} cells) of the pulses.

## 5. Does the result depend on our choices?

Mean change in points. Side results only; the main result is the first row.

{sides}

The order of the classes and the size of the loss stay almost the same. The last three rows were not in the rules. We added them after the rules were committed.
The comparison with similar height uses only {c['side']['similar_2018_height']['classes']['extreme']['percent_of_class_used']:.0f} % of the extreme cells, because the control has too few low trees.

## 6. What to keep in mind

- **Damage and regrowth are mixed.** The second scan is about 2.5 years after the fire.
- **The 2018 scan is sparse** (about 1 to 2 points per m²). We can describe cells of 20 m, not single trees, trunks or fuel weight.
- **The control is not perfect.** It is one place, and most of it grew back after harvests in 1982 and 1998. Square C has almost no harvest on record.
  Forests of different age grow at different speeds. This can move the results by a small amount, but not by 30 to 50 points.
- **The test was not fully blind.** Before the rules were written, we had seen the share of plant classes in the raw files. It already hinted at fewer tall and more low plants in C and D.
- **Severity map and scans are independent measurements,** but the map is also a model from satellite images, with its own errors. Agreement does not prove that each cell is right.
- **Extreme severity comes almost only from square D** ({sq['D']['classes']['extreme']['cells']} of {E['extreme']['cells']} cells). Four squares near Eden do not speak for all forests.
- **A scan error is visible in the maps:** straight blue lines, one cell wide, in squares A and B. They lie where a 2018 flight line ends. There, the 2018 cover is about 10 to 15 points too low.
  They touch few cells. Some are control cells, so they make the noise limits slightly wider. We found them after the calculation and did not remove them.
- **One map label is probably wrong.** The stated map systems of the two scans do not fit together. We corrected the offset, see [preparation.md](preparation.md).
- **Harvest:** none is on record between the scans, but the record is incomplete.

## Sources

- Scans: NSW Spatial Services (2018) and NSW Natural Resources Commission (2022), from [ELVIS](https://elevation.fsdf.org.au), Creative Commons Attribution.
- Severity: [FESM 2019–20](https://data.nsw.gov.au/data/dataset/fire-extent-and-severity-mapping-fesm-2019-20), State of NSW, Creative Commons Attribution.
- Harvest history: [Forestry Corporation of NSW](https://services2.arcgis.com/iCBB4zKDwkw2iwDD/arcgis/rest/services/HFDHarvestHistory/FeatureServer). We found no licence, so we only cite it and do not copy it here.

## Run again

After the steps in [preparation.md](preparation.md):

```
.venv/bin/python src/fire/holdout.py
.venv/bin/python src/fire/cells.py
.venv/bin/python src/fire/change.py check
.venv/bin/python src/fire/change.py score
.venv/bin/python src/fire/figures.py
.venv/bin/python src/fire/report.py
```
"""
(OUT / "change.md").write_text(text)
