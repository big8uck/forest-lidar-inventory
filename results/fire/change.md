# What did the 2019–20 fire change? (Steps B3 and B4)

Two plane scans of the same forest near Eden, NSW: March 2018 and August 2022. Four squares of 1 km², cells of 20 m.
The rules were written and committed before any change was calculated: [rules.md](rules.md). They were not changed.
How the scans were prepared: [preparation.md](preparation.md).

## Short answer

- **Where the severity map shows a stronger fire, the scans show more loss of tree crowns.** Canopy cover fell by 4 points in low,
  18 in moderate, 34 in high and 53 in extreme severity. Rank correlation: −0.80.
- **The low plant layer (0.5–4 m) is fuller after a strong fire.** It gained 28 points in high and 34 points in extreme severity.
  This fits regrowth. New plants close to the ground are also fuel for a next fire.
- **The noise test passed.** In unburnt cells that did not set the limits, at most 5.3 % were outside them. The rule allowed 10 %.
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

The limits come from 1,574 unburnt cells of square A. They were then tested on 360 unburnt cells of square B.
Values are in points, height in metres. Brackets: 95 % interval.

| Measure | Normal change in the control | Limits for one cell | Unburnt cells of B outside |
|---|---|---|---|
| Canopy height | +0.5 m | −2.3 to +1.6 | 0.6 % (0.0 to 1.4) |
| Canopy cover | +3 | −14 to +13 | 3.3 % (1.5 to 5.5) |
| Plants 0.5–4 m | +8 | −17 to +16 | 0.6 % (0.0 to 1.4) |
| Plants 4–15 m | +10 | −12 to +11 | 5.3 % (2.6 to 8.4) |
| Plants above 15 m | +3 | −11 to +12 | 2.8 % (0.9 to 5.0) |

- All five measures pass. Single cells can be used.
- Counted over all five measures together, 10.6 % of the unburnt cells in B (and 18.7 % in A) are outside at least one limit.
- Unburnt forest in B still differs a little from A: +0.3 m in height and +2 points in cover.
  So a group counts as changed only if its mean change is larger than this difference.

## 2. Change by fire severity

**Bold** = passes the rule: the 95 % interval excludes zero, and the change is larger than the difference between two unburnt places.

| Severity | Cells | Height (m) | Canopy cover | Plants 0.5–4 m | Plants 4–15 m | Plants above 15 m |
|---|---|---|---|---|---|---|
| Unburnt | 1,941 | 0.0 (−0.2 to +0.1) | 0 (−1 to +2) | 0 (−1 to +1) | 0 (−1 to +1) | +1 (0 to +2) |
| Low | 2,208 | −0.3 (−0.5 to −0.1) | **−4 (−6 to −3)** | **+6 (+4 to +9)** | **−6 (−7 to −4)** | +2 (+1 to +3) |
| Moderate | 1,115 | **−1.3 (−1.6 to −1.1)** | **−18 (−21 to −16)** | **+5 (+1 to +10)** | **−14 (−17 to −12)** | **−6 (−7 to −4)** |
| High | 1,622 | **−3.5 (−3.9 to −3.1)** | **−34 (−36 to −32)** | **+28 (+25 to +32)** | **−22 (−25 to −19)** | **−15 (−17 to −13)** |
| Extreme | 697 | **−4.2 (−4.8 to −3.7)** | **−53 (−56 to −50)** | **+34 (+28 to +41)** | **−37 (−40 to −35)** | **−12 (−15 to −10)** |

The same in plain values, without subtracting the normal change:

| Severity | Canopy height 2018 → 2022 | Canopy cover | Plants 0.5–4 m |
|---|---|---|---|
| Unburnt | 26.4 → 26.9 m | 78 → 81 % | 12 → 20 % |
| Low | 30.4 → 30.6 m | 82 → 80 % | 16 → 30 % |
| Moderate | 27.0 → 26.2 m | 74 → 58 % | 23 → 36 % |
| High | 25.0 → 21.9 m | 82 → 51 % | 14 → 50 % |
| Extreme | 17.5 → 13.8 m | 85 → 34 % | 14 → 56 % |

![Change by severity class](change_by_severity.png)

**Does the loss increase with severity?** Yes. −1 would be a perfect order from no loss to most loss.

| Measure | Rank correlation, unburnt to extreme | Burnt classes only |
|---|---|---|
| Canopy height | −0.66 (−0.70 to −0.62) | −0.69 (−0.71 to −0.65) |
| Canopy cover | −0.80 (−0.83 to −0.77) | −0.81 (−0.82 to −0.78) |
| Plants 0.5–4 m | +0.49 (+0.43 to +0.55) | +0.43 (+0.36 to +0.49) |
| Plants 4–15 m | −0.68 (−0.72 to −0.63) | −0.61 (−0.66 to −0.54) |
| Plants above 15 m | −0.57 (−0.61 to −0.53) | −0.63 (−0.67 to −0.58) |

- **Canopy cover** gives the clearest order. Canopy height is weaker: dead trees can keep their height when the leaves are gone.
- **Plants above 15 m** break the order: extreme severity lost less than high. Forest in the extreme class was lower in 2018, so it had less above 15 m to lose.
- **Low layer after moderate fire:** the mean gain is small. Cells go both ways: 32 % gained and 15 % lost.
- "Regrowth" is the likely reason for the fuller low layer, but there is no scan from right after the fire. Fallen crowns or young trees from seed look similar in these scans.

## 3. Change by square

All usable cells of a square, with all its severity classes. Square A contains the control cells, so its change is near zero by design.

| Square | Cells | Height (m) | Canopy cover | Plants 0.5–4 m | Plants 4–15 m | Plants above 15 m |
|---|---|---|---|---|---|---|
| A | 1,959 | −0.2 (−0.4 to 0.0) | −1 (−2 to 0) | 0 (−2 to +1) | −1 (−3 to 0) | 0 (−1 to +1) |
| B | 2,104 | −0.1 (−0.2 to +0.1) | **−3 (−4 to −1)** | **+8 (+7 to +10)** | **−4 (−5 to −2)** | +2 (+2 to +4) |
| C | 1,619 | **−1.5 (−1.8 to −1.3)** | **−21 (−23 to −19)** | **+6 (+2 to +10)** | **−17 (−19 to −15)** | **−7 (−9 to −5)** |
| D | 1,901 | **−4.1 (−4.5 to −3.7)** | **−42 (−45 to −39)** | **+34 (+30 to +37)** | **−27 (−30 to −24)** | **−15 (−17 to −13)** |

Share of cells beyond the noise limits, **loss / gain in percent**. By design, about 2.5 / 2.5 is noise.

| Group | Canopy height | Canopy cover | Plants 0.5–4 m | Plants 4–15 m | Plants above 15 m |
|---|---|---|---|---|---|
| Square A | 4 / 3 | 5 / 3 | 5 / 4 | 8 / 3 | 4 / 4 |
| Square B | 3 / 1 | 8 / 2 | 1 / 24 | 16 / 2 | 3 / 3 |
| Square C | 22 / 1 | 68 / 0 | 15 / 31 | 58 / 0 | 31 / 1 |
| Square D | 69 / 0 | 96 / 0 | 1 / 75 | 82 / 3 | 54 / 0 |
| Unburnt | 2 / 2 | 2 / 3 | 2 / 2 | 2 / 3 | 2 / 3 |
| Low | 4 / 2 | 11 / 2 | 5 / 24 | 22 / 2 | 4 / 4 |
| Moderate | 21 / 2 | 61 / 0 | 15 / 32 | 49 / 0 | 27 / 1 |
| High | 57 / 0 | 94 / 0 | 2 / 67 | 76 / 3 | 59 / 0 |
| Extreme | 74 / 0 | 99 / 0 | 2 / 74 | 97 / 0 | 40 / 0 |

Spread over the 10 random thinning runs (each run calculated alone, standard deviation; cover and plants in points):

| Square | Height (m) | Canopy cover | Plants 0.5–4 m | Cells with cover loss |
|---|---|---|---|---|
| A | ± 0.02 | ± 0.1 | ± 0.1 | ± 0.3 % |
| B | ± 0.03 | ± 0.1 | ± 0.1 | ± 0.8 % |
| C | ± 0.03 | ± 0.1 | ± 0.1 | ± 1.5 % |
| D | ± 0.03 | ± 0.1 | ± 0.1 | ± 0.5 % |

The random thinning hardly matters. The brackets in the tables above are wider, because they also contain the differences from place to place.

The severity classes inside each square (groups with fewer than 30 cells or 5 blocks are left out):

| Square, severity | Cells | Height (m) | Canopy cover | Plants 0.5–4 m | Plants 4–15 m | Plants above 15 m |
|---|---|---|---|---|---|---|
| A, low | 372 | **−0.8 (−1.1 to −0.5)** | **−5 (−8 to −3)** | −2 (−7 to +2) | **−8 (−10 to −5)** | 0 (−2 to +2) |
| B, unburnt | 360 | +0.3 (+0.1 to +0.5) | +2 (+1 to +4) | −1 (−2 to +1) | +2 (+1 to +4) | +4 (+3 to +5) |
| B, low | 1,644 | −0.2 (−0.3 to 0.0) | **−4 (−5 to −2)** | **+10 (+8 to +12)** | **−5 (−7 to −3)** | +2 (+1 to +3) |
| B, moderate | 100 | 0.0 (−0.2 to +0.2) | **−4 (−8 to −1)** | **+12 (+7 to +17)** | **−3 (−7 to 0)** | 0 (−3 to +3) |
| C, low | 180 | **−0.6 (−0.9 to −0.3)** | **−9 (−11 to −6)** | **−10 (−20 to −1)** | **−10 (−14 to −6)** | +1 (−1 to +3) |
| C, moderate | 855 | **−1.2 (−1.4 to −0.9)** | **−18 (−21 to −16)** | +2 (−3 to +7) | **−16 (−18 to −13)** | **−6 (−7 to −4)** |
| C, high | 524 | **−2.2 (−2.6 to −1.9)** | **−29 (−31 to −26)** | **+14 (+10 to +19)** | **−21 (−24 to −18)** | **−12 (−14 to −9)** |
| C, extreme | 53 | **−3.3 (−4.2 to −2.7)** | **−41 (−46 to −37)** | **+33 (+22 to +40)** | **−31 (−36 to −26)** | **−13 (−17 to −9)** |
| D, moderate | 147 | **−3.3 (−4.1 to −2.4)** | **−30 (−36 to −24)** | **+21 (+15 to +26)** | **−17 (−22 to −12)** | **−11 (−16 to −7)** |
| D, high | 1,098 | **−4.1 (−4.6 to −3.7)** | **−37 (−39 to −34)** | **+35 (+32 to +38)** | **−22 (−26 to −19)** | **−17 (−19 to −15)** |
| D, extreme | 644 | **−4.3 (−4.9 to −3.7)** | **−54 (−58 to −51)** | **+35 (+28 to +41)** | **−38 (−41 to −35)** | **−12 (−15 to −9)** |

- The order from low to extreme is the same inside C and inside D. So it is not only a difference between squares.
- The same class does not mean the same change everywhere. Moderate fire cost 4 points of cover in B, 18 in C and 30 in D.
- After low fire, the low layer became fuller in B and thinner in C.

## 4. Is the position of the 2018 scan good enough?

**Hold-out test.** The shift of each flight line was calculated on one half of the ground points and tested on the other half, 10 times.
Random halves are easy, because neighbouring points are almost copies. So the test was also made with separate blocks of 100 m.

| Flight line | Random halves: gap between the two shifts | 100 m blocks: mean gap (largest) | Height spread in the test half, before → after |
|---|---|---|---|
| 10 | 0.4 cm | 6 cm (8) | 20 → 11 cm |
| 11 | 0.4 cm | 9 cm (15) | 46 → 14 cm |
| 12 | 0.2 cm | 3 cm (5) | 25 → 9 cm |
| 13 | 0.3 cm | 3 cm (6) | 27 → 9 cm |
| 14 | 1.5 cm | 65 cm (93) | 27 → 20 cm |

- The shifts of lines 10 to 13 are stable. **Line 14 (only in square C) is not.** Its shift can be wrong by more than half a metre.
- The height correction is stable: the other half differs by 0.7 cm (largest 1.2 cm).
- **No usable cell is covered only by lines 11 or 14** (less than 5 % of the pulses from other lines). So the results with and without such cells are equal.
  As a stricter test, added later, we left out cells where these lines give at least half (1,159 cells) or at least 10 % (1,276 cells) of the pulses.

## 5. Does the result depend on our choices?

Mean change in points. Side results only; the main result is the first row.

| Version | Cover: low | moderate | high | extreme | Plants 0.5–4 m: low | moderate | high | extreme |
|---|---|---|---|---|---|---|---|---|
| Main result | −4 | −18 | −34 | −53 | +6 | +5 | +28 | +34 |
| No thinning | −4 | −19 | −34 | −53 | +7 | +5 | +28 | +35 |
| No overlap strips | −6 | −20 | −37 | −56 | +5 | +3 | +29 | +31 |
| Official datum change only | −4 | −19 | −34 | −54 | +3 | +3 | +26 | +33 |
| Control cells of similar 2018 height | −4 | −19 | −34 | −53 | +5 | +5 | +29 | +46 |
| Without cells that are only from lines 11 or 14 | −4 | −18 | −34 | −53 | +6 | +5 | +28 | +34 |
| Without cells with half or more pulses from these lines | −4 | −18 | −35 | −54 | +6 | +6 | +31 | +34 |
| Without cells with 10 % or more pulses from these lines | −5 | −18 | −35 | −54 | +6 | +6 | +32 | +34 |

The order of the classes and the size of the loss stay almost the same. The last three rows were not in the rules. We added them after the rules were committed.
The comparison with similar height uses only 60 % of the extreme cells, because the control has too few low trees.

## 6. What to keep in mind

- **Damage and regrowth are mixed.** The second scan is about 2.5 years after the fire.
- **The 2018 scan is sparse** (about 1 to 2 points per m²). We can describe cells of 20 m, not single trees, trunks or fuel weight.
- **The control is not perfect.** It is one place, and most of it grew back after harvests in 1982 and 1998. Square C has almost no harvest on record.
  Forests of different age grow at different speeds. This can move the results by a small amount, but not by 30 to 50 points.
- **The test was not fully blind.** Before the rules were written, we had seen the share of plant classes in the raw files. It already hinted at fewer tall and more low plants in C and D.
- **Severity map and scans are independent measurements,** but the map is also a model from satellite images, with its own errors. Agreement does not prove that each cell is right.
- **Extreme severity comes almost only from square D** (644 of 697 cells). Four squares near Eden do not speak for all forests.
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
