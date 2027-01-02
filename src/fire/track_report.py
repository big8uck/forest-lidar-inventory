"""Write results/fire/tracking.md. All numbers in the tables come from tracking.json and tracking_noise.json."""
import json

from common import OUT, SQUARES

J = lambda n: json.loads((OUT / f"{n}.json").read_text())
r, n, e, p2 = J("tracking"), J("tracking_noise"), J("tracking_example"), J("tracking_pilot2")
CL = ["unburnt", "low", "moderate", "high", "extreme"]
G = r["groups"]
s = lambda v, d=2: f"{v:+.{d}f}".replace("-", "−")
u = lambda v, d=1: f"{v:.{d}f}".replace("-", "−")
rows = lambda R: "\n".join("| " + " | ".join(map(str, x)) + " |" for x in R)
A, B = G["A unburnt"], G["B unburnt"]
Y = r["years"]
place = rows([k, f"{100 * v['east_m']:.0f} cm east, {abs(100 * v['north_m']):.0f} cm north", f"{v['turn_degrees']:.3f}°", f"{100 * v['size_m_mean_max'][0]:.0f} cm", f"{100 * v['holdout_gap_m_mean_max'][0]:.0f} cm ({100 * v['holdout_gap_m_mean_max'][1]:.0f})"] for k, v in r["place"].items())
names = {"A unburnt": "Unburnt, square A (control)", "B unburnt": "Unburnt, square B", "low": "Low", "moderate": "Moderate", "high": "High", "extreme": "Extreme"}
match = rows([names[k], f"{G[k]['tops_per_seed']:,.0f}", f"{G[k]['match']['percent']:.0f} %", f"{n[k]['repeat_percent']:.0f} %", f"{G[k]['luck_percent']:.0f} %", f"{100 * G[k]['luck_percent'] / G[k]['match']['percent']:.0f} %"] for k in names)
msq = rows([f"{k}", f"{r['tops'][k][0]:,.0f} / {r['tops'][k][1]:,.0f}", f"{G['square ' + k]['tops_per_seed']:,.0f}", f"{G['square ' + k]['match']['percent']:.0f} %", f"{G['square ' + k]['luck_percent']:.0f} %", f"{G['square ' + k]['gone']['percent']:.1f} %"] for k in SQUARES)
ci = lambda c, d=1: f"({u(c[0], d)} to {u(c[1], d)})"
lost = rows([x.capitalize(), f"{100 - G[x]['match']['percent']:.0f} %", s(-G[x]["match"]["minus_control"], 0), f"**{G[x]['gone']['percent']:.1f} %** {ci(G[x]['gone']['ci95'])}", f"{s(G[x]['gone']['minus_control'], 1)} {ci(G[x]['gone']['minus_control_ci95'])}", f"{G[x]['height_2018_median']:.0f} m"] for x in CL)
grow = rows([names[k], f"{G[k]['growth']['pairs'] / 10:,.0f}", f"**{s(G[k]['growth']['median'])} m** ({s(G[k]['growth']['ci95'][0])} to {s(G[k]['growth']['ci95'][1])})", f"{s(G[k]['growth']['quartiles'][0], 1)} to {s(G[k]['growth']['quartiles'][1], 1)} m", f"{r['limit'][k]:.1f} m"] for k in names)
inside = rows([k, f"{G[k]['tops_per_seed']:,.0f}", f"{G[k]['match']['percent']:.0f} %", f"{G[k]['gone']['percent']:.1f} %", f"{s(G[k]['growth']['median'])} m ({s(G[k]['growth']['ci95'][0])} to {s(G[k]['growth']['ci95'][1])})"] for k in G if ", " in k)
size = rows([f"{b['from']}–{b['to']} m" if b["to"] < 70 else "above 40 m", f"{b['pairs'] / 10:,.0f}", f"{s(b['median'])} m ({s(b['ci95'][0])} to {s(b['ci95'][1])})", f"{b['median'] / Y:.2f} m", f"{b['grew_above_limit_percent']:.0f} %"] for b in r["by_height"])
noise = rows([names[k], f"{n[k]['robust_sd']:.2f} m", f"{n[k]['sd']:.2f} m", f"{n[k]['p95_abs']:.2f} m", f"{100 * r['alignment_term'][k]:.0f} cm", f"**{r['limit'][k]:.1f} m**", f"{s(n[k]['density_bias_median'], 1)} m (mean {s(n[k]['density_bias_mean'], 1)})"] for k in names)
sl = lambda v: f"{s(v['slope'], 3)} ({s(v['ci95'][0], 3)} to {s(v['ci95'][1], 3)})"
slope = rows([a, sl(v["first_height"]), sl(v["mean_height"])] for a, v in (("2018 → 2022, square A", r["slope_control"]), ("2018 → 2022, square B", r["slope_B_unburnt"]), ("No growth: two copies of 2022, square A", n["slope_no_growth"])))
tot = sum(G["square " + k]["growth"]["pairs"] for k in SQUARES) / 10
yr = [A["growth"]["median"] / Y, *[v / Y for v in A["growth"]["ci95"]]]
new = {k: r["tops"][k][3] - G["square " + k]["growth"]["pairs"] / 10 for k in SQUARES}
text = f"""# The same trees, 4.4 years later (Step B5)

Single tree tops near Eden, NSW, found in the plane scan of March 2018 and searched again in the scan of August 2022.
The rules were written and committed before any 2018 tree was compared with a 2022 tree: [tracking_rules.md](tracking_rules.md). They were not changed.
One tree, step by step: [ONE_TRACKED_TREE.md](../../docs/ONE_TRACKED_TREE.md).

## Short answer

- **Yes, single trees can be found again, but not all of them.** One run finds about {tot:,.0f} trees again in the four squares. In unburnt forest that is {A['match']['percent']:.0f} % of the 2018 tops.
  The limit is the thin scan, not the years: two copies of the *same* scan repeat only {n['A unburnt']['repeat_percent']:.0f} %.
- **Trees in unburnt forest grew about {A['growth']['median']:.1f} m in 4.4 years**, or {yr[0]:.2f} m per year. A second unburnt place gives {B['growth']['median']:.1f} m.
- **Shorter trees grew faster:** {r['by_height'][0]['median']:.1f} m for trees of 10–15 m, and {r['by_height'][-1]['median']:.1f} m for trees above 40 m.
- **After a strong fire, the trees that we found again are shorter, not taller:** {s(G['high']['growth']['median'], 1)} m after high and {s(G['extreme']['growth']['median'], 1)} m after extreme severity.
- **Most crowns are not gone.** At {G['high']['gone']['percent']:.0f} % of the trees in high severity the crown is gone, against {A['gone']['percent']:.0f} % in unburnt forest.
- **For one single tree, a change below {r['limit']['A unburnt']:.1f} m can be noise.** That is about as much as the typical tree grew. So growth is a result for groups of trees.

![Trees found again, not found, and gone](tracking_map.png)

## Words

- **Tree top:** a point that is higher than everything around it. We see tops, not trunks.
- **Match:** a 2018 top and a 2022 top at the same place, at most 1.5 m apart. Each top is used once.
- **Luck rate:** how many tops find a partner after we move one map by 20 m, where no match can be right.
- **Crown gone:** in the dense 2022 scan, the highest echo at the place of the tree is more than 5 m lower than the 2018 top.
  "At the place" = the 3 × 3 pixels of 1 m around it, so about 1.5 m to each side.
- **Middle tree (median):** half of the trees changed more, half changed less.

## 1. Finding the tops

Both scans are thinned to 160 pulses per 20 m cell, as in the [earlier step](preparation.md). Each run uses another random selection. There are 10 runs.

| Square | All tops 2018 / 2022, per run | 2018 tops that count | Found again | By luck | Crown gone |
|---|---|---|---|---|---|
{msq}

"Count" means: the top stands in a cell that the [change report](change.md) used. Only larger canopy trees are found. One pixel in three has a laser pulse, so many tops are missed.
Per run, about {new['A']:,.0f}, {new['B']:,.0f}, {new['C']:,.0f} and {new['D']:,.0f} tops of 2022 (A to D) have no 2018 partner. Most are tops that the thin 2018 scan missed, not new trees.

## 2. Finding the place

The scans were already aligned with the shape of the ground. Then the pattern of the tree tops was matched, as in the [trunk matching](../localisation.md) of the drone scans.

| Square | Extra shift from the tree tops | Turn | Mean size | Hold-out gap, mean (largest) |
|---|---|---|---|---|
{place}

- The ground alignment was already good: the tops move it by 2 to 33 cm. This is small against the 1.5 m gate, so it hardly changes the number of matches.
- Two halves of a square give the same shift to within about 3 cm. In a test with a known artificial shift, the error was 2 to 6 cm.
- The median distance between matched tops is {A['distance_median']:.1f} m. At this density, the highest echo is often not at the exact tip.

## 3. Matching

| Group | 2018 tops per run | Found again | Same test, two copies of 2022 | By luck | Wrong pairs, at most about |
|---|---|---|---|---|---|
{match}

- Between the two years we find almost as many trees again as between two copies of one scan. So 4.4 years cost few matches.
- **Most trees without a partner are missed tops.** They are not dead trees.
- The match rate in the control is {r['failed_rules']['match_over_luck_control']:.0f} times the luck rate. The rule asked for 3 times.

## 4. How exact is a height?

The 2022 scan was thinned twice, with different random pulses. Nothing grew between the two copies.

| Group | Typical height noise | SD | 95 % of the differences are below | Alignment term | **Limit for one tree** | Thinned minus dense scan |
|---|---|---|---|---|---|---|
{noise}

- **Density bias:** a thin scan misses the tip, so it shows trees about 0.4 m too low in unburnt forest. Both years are equally thin, so this mostly cancels.
- After a strong fire the limit is above 3 m, because open and broken crowns give very different heights for different pulses.
- The true limit is probably a little larger. The 2018 scanner is another machine, and we cannot test its noise in the same way.

## 5. Growth in unburnt forest

| Group | Trees per run | Height change of the middle tree (95 % interval) | Middle half of the trees | Limit for one tree |
|---|---|---|---|---|
{grow}

- Square A: **{yr[0]:.2f} m per year** ({yr[1]:.2f} to {yr[2]:.2f}). Square B: {B['growth']['median'] / Y:.2f} m per year. They differ by {abs(r['failed_rules']['median_A_minus_B']):.2f} m in total. The rule allowed 0.5 m.
- {A['growth']['grew_above_limit_percent']:.0f} % of the control trees grew more than the limit for one tree. {A['growth']['fell_below_limit_percent']:.0f} % lost more than that.

**Growth against height**

![Height change against the first height](tracking_growth.png)

| Height in 2018 | Trees per run | Change of the middle tree | Per year | Above the limit |
|---|---|---|---|---|
{size}

There is a trap here. If a 2018 height is too low by chance, the tree looks short *and* fast. So we made two checks before we believed it:

| Slope (metres of change per metre of height) | Against the 2018 height | Against the mean of both heights |
|---|---|---|
{slope}

Both checks pass, so **shorter trees did grow faster**. In this young forest, 10 m more height means about 0.5 m less growth in 4.4 years.

**Compared with published rates**

- Eucalypts in dry, old woodland in Western Australia grew 0.20 m per *decade* on average, and 0.50 m per decade when small [1]. Our trees grew about ten times faster.
  That is plausible, because Eden is wetter and the control forest is young: most of it grew back after harvests in 1982 and 1998.
- The same study also found that growth slows with size, and that a denser second scan makes growth look too large. This is why we thin both scans.
- **We have no published rate for forest like Eden.** A [growth report for the Eden forests](https://www.dpird.nsw.gov.au/__data/assets/pdf_file/0007/389716/TP-53-An-Analysis-of-Growth-Data-from-Eucalypt-Stands-in-the-Coastal-Forests-of-the-Eden-Region.pdf) exists, but its website refused our program, so we did not read it and quote nothing from it.

## 6. Burnt forest

![Loss and height change by fire severity](tracking_severity.png)

| Severity | No partner | Against control (points) | Crown gone (95 % interval) | Against control (points) | Height of the middle tree, 2018 |
|---|---|---|---|---|---|
{lost}

- **No partner** hardly tells us anything about the fire. The dashed line in the picture shows that two copies of one scan give nearly the same rate.
- **Crown gone** rises from unburnt to high severity. It is lower again for extreme severity. A likely reason: trees there were short (about {G['extreme']['height_2018_median']:.0f} m), and a short tree can hardly lose more than 5 m.
- **Height of the trees found again** falls step by step with severity. These trees are the survivors, and the 1.5 m gate does not look at height. So the true loss is probably larger.
  Up to a quarter of the pairs in extreme severity are wrong, so this value is less certain than the one for unburnt forest.
- **How does this fit the loss of 53 points of canopy cover** in the [change report](change.md)? Probably most burnt trees still stand, with thinner crowns and dead or broken tips. That would fit both results. The scans cannot tell if a standing tree is alive.

Inside each square:

| Square, severity | 2018 tops per run | Found again | Crown gone | Height change of the middle tree |
|---|---|---|---|---|
{inside}

The class does not decide everything: after moderate fire, the trees in B kept growing and the trees in D became shorter.

## 7. What to keep in mind

- **Only larger canopy trees.** Small trees and young plants under them are invisible here.
- **Missed tops.** About 6 of 10 trees are not found again even where nothing happened. The trees that we do find may not be a fair sample.
- **"The same tree" means the same place.** There are no tree numbers. We estimate that up to {100 * A['luck_percent'] / A['match']['percent']:.0f} % of the pairs in the control are wrong, and up to {100 * G['extreme']['luck_percent'] / G['extreme']['match']['percent']:.0f} % in extreme severity.
- **No field heights.** Nobody measured these trees by hand.
- **Growth and scanner cannot be separated.** If the 2018 scanner missed more of the tips than the 2022 scanner, part of the "growth" is not real.
  A warning sign: the earlier measure per 20 m cell rose by only 0.5 m in the same forest. The two measures are not the same thing, but the growth rate could be too high.
  The *differences* between groups (short and tall, burnt and unburnt) are safer than the rate itself.
- **The second scan is about 2.5 years after the fire.** Damage and regrowth are mixed.
- **The control is young forest.** Older forest grows more slowly.
- The test was not fully blind: the change per cell was known before.

## Sources

1. Battison et al. 2024, *Tracking tree demography and forest dynamics at scale using remote sensing*, New Phytologist, [doi:10.1111/nph.20199](https://doi.org/10.1111/nph.20199) (42,213 trees, two plane scans 9 years apart).

Scans: NSW Spatial Services (2018) and NSW Natural Resources Commission (2022), from [ELVIS](https://elevation.fsdf.org.au), Creative Commons Attribution.
Severity: [FESM 2019–20](https://data.nsw.gov.au/data/dataset/fire-extent-and-severity-mapping-fesm-2019-20), State of NSW, Creative Commons Attribution.

## Run again

After the steps in [change.md](change.md) (about 15 minutes):

```
.venv/bin/python src/fire/track_prep.py
.venv/bin/python src/fire/track_pilot.py
.venv/bin/python src/fire/track_pilot2.py
.venv/bin/python src/fire/track.py noise
.venv/bin/python src/fire/track.py score
.venv/bin/python src/fire/track_figures.py
.venv/bin/python src/fire/track_report.py
```
"""
(OUT / "tracking.md").write_text(text)
