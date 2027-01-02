# The same trees, 4.4 years later (Step B5)

Single tree tops near Eden, NSW, found in the plane scan of March 2018 and searched again in the scan of August 2022.
The rules were written and committed before any 2018 tree was compared with a 2022 tree: [tracking_rules.md](tracking_rules.md). They were not changed.
One tree, step by step: [ONE_TRACKED_TREE.md](../../docs/ONE_TRACKED_TREE.md).

## Short answer

- **Yes, single trees can be found again, but not all of them.** One run finds about 5,427 trees again in the four squares. In unburnt forest that is 37 % of the 2018 tops.
  The limit is the thin scan, not the years: two copies of the *same* scan repeat only 41 %.
- **Trees in unburnt forest grew about 0.9 m in 4.4 years**, or 0.22 m per year. A second unburnt place gives 1.1 m.
  At a stand age of about 35 years this is close to a growth report for the Eden forests. At about 20 years our trees grew more slowly than the report says.
- **Shorter trees grew faster:** 1.9 m for trees of 10–15 m, and 0.2 m for trees above 40 m.
- **After a strong fire, the trees that we found again are shorter, not taller:** −0.6 m after high and −1.1 m after extreme severity.
- **Most crowns are not gone.** At 8 % of the trees in high severity the crown is gone, against 1 % in unburnt forest.
- **For one single tree, a change below 1.0 m can be noise.** That is about as much as the typical tree grew. So growth is a result for groups of trees.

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
| A | 4,762 / 4,952 | 3,736 | 36 % | 4 % | 1.9 % |
| B | 4,657 / 4,932 | 3,841 | 39 % | 3 % | 1.9 % |
| C | 5,088 / 6,305 | 3,225 | 34 % | 5 % | 6.7 % |
| D | 6,824 / 9,517 | 5,145 | 29 % | 7 % | 7.3 % |

"Count" means: the top stands in a cell that the [change report](change.md) used. Only larger canopy trees are found. One pixel in three has a laser pulse, so many tops are missed.
Per run, about 2,493, 2,577, 2,877 and 5,748 tops of 2022 (A to D) have no 2018 partner. Most are tops that the thin 2018 scan missed, not new trees.

## 2. Finding the place

The scans were already aligned with the shape of the ground. Then the pattern of the tree tops was matched, as in the [trunk matching](../localisation.md) of the drone scans.

| Square | Extra shift from the tree tops | Turn | Mean size | Hold-out gap, mean (largest) |
|---|---|---|---|---|
| A | 11 cm east, 1 cm north | 0.006° | 11 cm | 3 cm (4) |
| B | 2 cm east, 0 cm north | 0.002° | 2 cm | 2 cm (4) |
| C | 30 cm east, 8 cm north | 0.003° | 31 cm | 3 cm (6) |
| D | 19 cm east, 27 cm north | 0.007° | 33 cm | 3 cm (5) |

- The ground alignment was already good: the tops move it by 2 to 33 cm. This is small against the 1.5 m gate, so it hardly changes the number of matches.
- Two halves of a square give the same shift to within about 3 cm. In a test with a known artificial shift, the error was 2 to 6 cm.
- The median distance between matched tops is 0.9 m. At this density, the highest echo is often not at the exact tip.

## 3. Matching

| Group | 2018 tops per run | Found again | Same test, two copies of 2022 | By luck | Wrong pairs, at most about |
|---|---|---|---|---|---|
| Unburnt, square A (control) | 3,086 | 37 % | 41 % | 4 % | 10 % |
| Unburnt, square B | 749 | 41 % | 41 % | 3 % | 8 % |
| Low | 3,931 | 37 % | 41 % | 4 % | 10 % |
| Moderate | 2,023 | 36 % | 39 % | 5 % | 14 % |
| High | 3,800 | 30 % | 33 % | 7 % | 22 % |
| Extreme | 2,350 | 27 % | 30 % | 7 % | 26 % |

- Between the two years we find almost as many trees again as between two copies of one scan. So 4.4 years cost few matches.
- **Most trees without a partner are missed tops.** They are not dead trees.
- The match rate in the control is 10 times the luck rate. The rule asked for 3 times.

## 4. How exact is a height?

The 2022 scan was thinned twice, with different random pulses. Nothing grew between the two copies.

| Group | Typical height noise | SD | 95 % of the differences are below | Alignment term | **Limit for one tree** | Thinned minus dense scan |
|---|---|---|---|---|---|---|
| Unburnt, square A (control) | 0.31 m | 0.55 m | 1.04 m | 2 cm | **1.0 m** | −0.4 m (mean −0.6) |
| Unburnt, square B | 0.28 m | 0.36 m | 0.71 m | 1 cm | **0.7 m** | −0.4 m (mean −0.4) |
| Low | 0.29 m | 0.52 m | 0.91 m | 1 cm | **0.9 m** | −0.4 m (mean −0.5) |
| Moderate | 0.39 m | 0.99 m | 1.86 m | 1 cm | **1.9 m** | −0.5 m (mean −0.9) |
| High | 0.64 m | 1.57 m | 3.24 m | 1 cm | **3.2 m** | −0.9 m (mean −1.5) |
| Extreme | 0.74 m | 1.55 m | 3.31 m | 1 cm | **3.3 m** | −1.0 m (mean −1.6) |

- **Density bias:** a thin scan misses the tip, so it shows trees about 0.4 m too low in unburnt forest. Both years are equally thin, so this mostly cancels.
- After a strong fire the limit is above 3 m, because open and broken crowns give very different heights for different pulses.
- The true limit is probably a little larger. The 2018 scanner is another machine, and we cannot test its noise in the same way.

## 5. Growth in unburnt forest

| Group | Trees per run | Height change of the middle tree (95 % interval) | Middle half of the trees | Limit for one tree |
|---|---|---|---|---|
| Unburnt, square A (control) | 1,144 | **+0.94 m** (+0.83 to +1.05) | +0.5 to +1.5 m | 1.0 m |
| Unburnt, square B | 305 | **+1.06 m** (+0.95 to +1.19) | +0.7 to +1.5 m | 0.7 m |
| Low | 1,455 | **+0.79 m** (+0.74 to +0.84) | +0.4 to +1.2 m | 0.9 m |
| Moderate | 735 | **+0.45 m** (+0.34 to +0.54) | −0.3 to +0.9 m | 1.9 m |
| High | 1,144 | **−0.59 m** (−0.71 to −0.47) | −1.6 to +0.1 m | 3.2 m |
| Extreme | 641 | **−1.12 m** (−1.28 to −0.95) | −2.3 to −0.4 m | 3.3 m |

- Square A: **0.22 m per year** (0.19 to 0.24). Square B: 0.24 m per year. They differ by 0.12 m in total. The rule allowed 0.5 m.
- 45 % of the control trees grew more than the limit for one tree. 3 % lost more than that.

**Growth against height**

![Height change against the first height](tracking_growth.png)

| Height in 2018 | Trees per run | Change of the middle tree | Per year | Above the limit |
|---|---|---|---|---|
| 10–15 m | 40 | +1.90 m (+1.44 to +2.22) | 0.44 m | 78 % |
| 15–20 m | 203 | +1.36 m (+1.17 to +1.61) | 0.31 m | 67 % |
| 20–25 m | 422 | +1.06 m (+0.96 to +1.16) | 0.24 m | 52 % |
| 25–30 m | 288 | +0.77 m (+0.65 to +0.91) | 0.18 m | 36 % |
| 30–35 m | 107 | +0.48 m (+0.40 to +0.56) | 0.11 m | 18 % |
| 35–40 m | 44 | +0.34 m (+0.22 to +0.45) | 0.08 m | 12 % |
| above 40 m | 32 | +0.24 m (+0.16 to +0.35) | 0.05 m | 6 % |

There is a trap here. If a 2018 height is too low by chance, the tree looks short *and* fast. So we made two checks before we believed it:

| Slope (metres of change per metre of height) | Against the 2018 height | Against the mean of both heights |
|---|---|---|
| 2018 → 2022, square A | −0.058 (−0.070 to −0.046) | −0.051 (−0.063 to −0.038) |
| 2018 → 2022, square B | −0.060 (−0.088 to −0.031) | −0.039 (−0.071 to −0.006) |
| No growth: two copies of 2022, square A | −0.002 (−0.003 to −0.000) | +0.001 (−0.001 to +0.002) |

Both checks pass, so **shorter trees did grow faster**. In this young forest, 10 m more height means about 0.5 m less growth in 4.4 years.

**Compared with a growth report for the Eden forests**

The main reference is a report of the Forestry Commission of NSW about these coastal forests: Bruskin and Horne 1990 [1]. It uses measured plots that grew back after fire or logging.
It gives the height of a stand for each age, in four site classes (how good the ground is for growth). Classes 1 and 2 were found only in Mumbulla State Forest. So classes 3 and 4 are the right ones here.
We took the height growth over 4.35 years from its equations. This comparison was made after our growth was known, and the rules did not fix its method.

*By height.* How fast does the report's stand grow when it is as high as our trees?

| Height in 2018 | Our middle tree | Report, class 3 | Report, class 4 |
|---|---|---|---|
| 10–15 m | +1.90 m (1.44 to 2.22) | 3.16 m | 2.52 m |
| 15–20 m | +1.36 m (1.17 to 1.61) | 2.09 m | 1.71 m |
| 20–25 m | +1.06 m (0.96 to 1.16) | 1.36 m | 1.15 m † |
| 25–30 m | +0.77 m (0.65 to 0.91) | 0.88 m † | 0.77 m † |
| 30–35 m | +0.48 m (0.40 to 0.56) | 0.55 m † | 0.50 m † |
| 35–40 m | +0.34 m (0.22 to 0.45) | 0.31 m † | 0.30 m † |
| above 40 m | +0.24 m (0.16 to 0.35) | 0.16 m † | 0.16 m † |

† The stand would be older than the report's data (41 years). Here we only extend the curve, so this is weak evidence.

![Our growth and the curves of the Eden report](tracking_reference.png)

*By age.* The harvest records give the age of some unburnt stands. This is the more direct test.

| Stand | Age in 2018 | Trees per run | Middle height 2018 (report, class 4 to 3) | Our growth (95 % interval) | Report, class 3 to 4 |
|---|---|---|---|---|---|
| A, harvested 1982 | 35 years | 531 | 24 m (22 to 25 m) | **+0.92 m** (0.77 to 1.05) | 1.10 to 1.21 m |
| A, harvested 1998 | 20 years | 401 | 21 m (16 to 19 m) | **+1.15 m** (0.97 to 1.34) | 1.89 to 2.08 m |
| B, harvested 1983 | 34 years | 198 | 24 m (22 to 24 m) | **+1.13 m** (1.01 to 1.25) | 1.13 to 1.25 m |
| B, harvested 1996 | 22 years | 62 | 25 m (17 to 20 m) | **+0.80 m** (0.73 to 0.95) | 1.72 to 1.89 m |
| A, no harvest on record | not known | 197 | 27 m | **+0.72 m** (0.55 to 0.93) | – |

- **At about 35 years, our growth is close to the report:** 0.92 and 1.13 m against 1.1 to 1.2 m. The heights fit too.
- **At about 20 years, our growth is much lower:** 0.80 and 1.15 m against 1.7 to 2.1 m.
  A likely reason: these harvests left some older trees standing. They are tall, so we see them well, and they grow slowly.
  If we leave out the trees that are much too tall for the age, the 1998 stand grew 1.5 m. That is still less than the report. We chose this cut after we saw the result.
- **Short trees also grew more slowly than the report says.** In the report, a stand of 14 m is about 11 to 16 years old. Our stands are older, so our short trees are probably slow trees in the shade of taller ones.
- **What this means for the scanner question:** inside the report's data, we found no sign that our growth is too high. This does not prove that the scanners agree.

Limits of this comparison:

- The report uses the mean of the 100 tallest trees per hectare. We use the middle tree of about 50 tops per hectare that the thin scan shows.
- The report's trees are mostly silvertop ash (*Eucalyptus sieberi*). We did not check the tree species in our squares.
- Its plots were measured from 1974 on. The climate and the harvest methods can be different now. Its plots after logging were at most 17 years old; the older ones grew back after fire.
- The harvest record is incomplete, and a cell takes the year of its last harvest. New trees can start a few years after the harvest.

A second source for the method: in dry, old woodland in Western Australia, two plane scans showed growth of only 0.20 m per *decade* [2]. That forest is not comparable with Eden.
But the study also found that a denser second scan makes growth look too large. This is why we thin both scans.

## 6. Burnt forest

![Loss and height change by fire severity](tracking_severity.png)

| Severity | No partner | Against control (points) | Crown gone (95 % interval) | Against control (points) | Height of the middle tree, 2018 |
|---|---|---|---|---|---|
| Unburnt | 62 % | −1 | **0.9 %** (0.6 to 1.2) | −0.1 (−0.5 to 0.3) | 24 m |
| Low | 63 % | +0 | **3.1 %** (2.4 to 3.8) | +2.1 (1.4 to 2.9) | 27 m |
| Moderate | 64 % | +1 | **6.5 %** (5.4 to 7.6) | +5.4 (4.3 to 6.7) | 26 m |
| High | 70 % | +7 | **8.1 %** (6.9 to 9.5) | +7.1 (5.9 to 8.5) | 21 m |
| Extreme | 73 % | +10 | **5.9 %** (4.7 to 7.2) | +4.9 (3.6 to 6.3) | 14 m |

- **No partner** hardly tells us anything about the fire. The dashed line in the picture shows that two copies of one scan give nearly the same rate.
- **Crown gone** rises from unburnt to high severity. It is lower again for extreme severity. A likely reason: trees there were short (about 14 m), and a short tree can hardly lose more than 5 m.
- **Height of the trees found again** falls step by step with severity. These trees are the survivors, and the 1.5 m gate does not look at height. So the true loss is probably larger.
  Up to a quarter of the pairs in extreme severity are wrong, so this value is less certain than the one for unburnt forest.
- **How does this fit the loss of 53 points of canopy cover** in the [change report](change.md)? Probably most burnt trees still stand, with thinner crowns and dead or broken tips. That would fit both results. The scans cannot tell if a standing tree is alive.

Inside each square:

| Square, severity | 2018 tops per run | Found again | Crown gone | Height change of the middle tree |
|---|---|---|---|---|
| A, unburnt | 3,086 | 37 % | 1.0 % | +0.94 m (+0.83 to +1.05) |
| A, low | 632 | 31 % | 6.1 % | +0.55 m (+0.39 to +0.70) |
| B, unburnt | 749 | 41 % | 0.4 % | +1.06 m (+0.95 to +1.19) |
| B, low | 2,919 | 38 % | 2.3 % | +0.86 m (+0.81 to +0.91) |
| B, moderate | 173 | 40 % | 2.9 % | +0.88 m (+0.81 to +1.01) |
| C, low | 351 | 38 % | 4.1 % | +0.54 m (+0.41 to +0.62) |
| C, moderate | 1,491 | 37 % | 6.8 % | +0.49 m (+0.40 to +0.56) |
| C, high | 1,231 | 30 % | 7.2 % | −0.29 m (−0.43 to −0.16) |
| C, extreme | 143 | 27 % | 7.7 % | −0.89 m (−1.12 to −0.76) |
| D, moderate | 340 | 33 % | 7.3 % | −0.76 m (−1.15 to −0.32) |
| D, high | 2,569 | 30 % | 8.5 % | −0.80 m (−0.98 to −0.61) |
| D, extreme | 2,207 | 27 % | 5.8 % | −1.14 m (−1.33 to −0.97) |

The class does not decide everything: after moderate fire, the trees in B kept growing and the trees in D became shorter.

## 7. What to keep in mind

- **Only larger canopy trees.** Small trees and young plants under them are invisible here.
- **Missed tops.** About 6 of 10 trees are not found again even where nothing happened. The trees that we do find may not be a fair sample.
- **"The same tree" means the same place.** There are no tree numbers. We estimate that up to 10 % of the pairs in the control are wrong, and up to 26 % in extreme severity.
- **No field heights.** Nobody measured these trees by hand.
- **Growth and scanner cannot be separated.** If the 2018 scanner missed more of the tips than the 2022 scanner, part of the "growth" is not real.
  A warning sign: the earlier measure per 20 m cell rose by only 0.5 m in the same forest. The two measures are not the same thing, but the growth rate could be too high.
  The *differences* between groups (short and tall, burnt and unburnt) are safer than the rate itself.
- **The second scan is about 2.5 years after the fire.** Damage and regrowth are mixed.
- **The control is young forest.** Older forest grows more slowly.
- The test was not fully blind: the change per cell was known before.

## Sources

1. Bruskin and Horne 1990, [*An Analysis of Growth Data from Eucalypt Stands in the Coastal Forests of the Eden Region*](https://www.dpird.nsw.gov.au/__data/assets/pdf_file/0007/389716/TP-53-An-Analysis-of-Growth-Data-from-Eucalypt-Stands-in-the-Coastal-Forests-of-the-Eden-Region.pdf), Technical Paper 53, Forestry Commission of New South Wales. Height equations: Appendix 1, page 18. We cite the report and do not copy it here.
2. Battison et al. 2024, *Tracking tree demography and forest dynamics at scale using remote sensing*, New Phytologist, [doi:10.1111/nph.20199](https://doi.org/10.1111/nph.20199) (42,213 trees, two plane scans 9 years apart).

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
.venv/bin/python src/fire/track_compare.py
.venv/bin/python src/fire/track_report.py
```
