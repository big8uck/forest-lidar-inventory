# Preparing the two scans (Step B2)

Before we compare the forest of 2018 with the forest of 2022, the two scans must lie on top of each other and have equal density.
**No forest change is calculated here.** The rules for the change test are in [rules.md](rules.md). They were committed first.

## Short answer

- **Map systems:** the official change from GDA94 to GDA2020 moves the 2018 scan by 1.49 m at Eden.
- **After it, the scans still do not fit: 1.1 to 1.8 m are left.** That is almost the same size, in the opposite direction.
  The scans fit much better without the official change. One scan probably has the wrong map system in its label.
- **We corrected the remaining offset.** Ground heights on flat, unburnt land now agree to about 5 cm.
- **Density:** both scans are thinned to 0.4 laser pulses per m². The flight-line strips in the 2018 scan then disappear.
- **Harvest:** no harvest is on record in the four squares between the two scans.

## 1. Map systems

| | 2018 | 2022 |
|---|---|---|
| Stated in the file | GDA94, MGA zone 55 (EPSG 28355) | GDA2020, MGA zone 55 (EPSG 7855) |
| Stated heights | AHD, older local geoid model | AHD, geoid model AUSGeoid2020 |

Official transformation: "GDA94 to GDA2020 (1)", EPSG 8048, 7 parameters. At Eden it moves points **0.50 m east and 1.41 m north**.
Heights do not change, because both scans state AHD.

## 2. Does the position fit?

Hills do not move, so the shape of the ground shows any shift. I compared the 2018 ground points with the 2022 ground.
A test with a known artificial shift gave the right answer to within about 3 cm.

| Square | Offset with the official change | Offset without it |
|---|---|---|
| A | 0.36 m east, 1.34 m north | 0.14 m west, 0.03 m south |
| B | 0.24 m east, 1.06 m north | 0.26 m west, 0.34 m south |
| C | 0.49 m east, 1.72 m north | 0.02 m west, 0.34 m north |
| D | 0.31 m east, 1.02 m north | 0.20 m west, 0.37 m south |

The stated accuracy of the 2018 scan is 0.8 m (95 %). With the official change, all squares are outside it. Without it, all are inside.
Tree-top positions in the unburnt forest of A and B also show a shift to the north (1.6 m and 0.8 m).

**What this means:** probably one of the two scans is not in the map system that its label states. I cannot tell which one.
For the comparison this does not matter, because the two scans must only fit each other. For exact map positions it matters: allow an error of about 1.5 m.

**Correction.** The rest is clearly not zero, so it is removed after the official change. Each 2018 flight line gets one shift:

| Flight line | East | North | Ground points from |
|---|---|---|---|
| 10 | 0.31 m | 1.03 m | D |
| 11 | 0.31 m | 1.73 m | B, D |
| 12 | 0.28 m | 1.03 m | A, B |
| 13 | 0.38 m | 1.69 m | A, C |
| 14 | 0.91 m | 1.12 m | C |

- Neighbouring lines differ by about 0.7 m north. Probably they were flown in opposite directions.
- Lines 11 and 14 have almost no points with a ground label. Their ground is in the class "overlap", so their shift is less certain.
  On lines 12 and 13, this second way agrees to about 0.2 m.
- **Height:** 4.8 cm (95 % interval 4.3 to 5.3) is removed. It is small, but clearly not zero.

| Check in flat, unburnt forest | Before the correction | After |
|---|---|---|
| Height difference, square A (middle value) | −8 cm | 0 cm |
| Height difference, square B (middle value) | 0 cm | 0 cm |
| Typical spread | 11 to 12 cm | 4 to 5 cm |
| Tree-top position | 0.8 to 1.6 m off | 0.3 to 0.4 m off |

These values are partly from the same points that set the correction. Trees also lean and move in the wind, so tree tops cannot fit exactly.
The remaining error is small for cells of 20 m.

## 3. Density

Where two flight lines overlap, the 2018 scan has more points. A simple count would show this as "more forest".

**Target: 160 pulses per 20 m cell** (0.4 pulses per m², about 0.7 points per m²).
The first idea was about 1 point per m². Most cells in squares B and D do not have that many in 2018. At 0.4 pulses, 99 % or more of the usable cells
have enough. Whole pulses are kept or dropped, with 10 random seeds.

Points above 4 m, per m², in the 2018 scan:

| Square | All points: inside strips | outside | After thinning: inside | outside |
|---|---|---|---|---|
| A | 1.45 | 0.53 | 0.40 | 0.40 |
| B | 1.54 | 0.45 | 0.42 | 0.40 |
| C | 1.42 | 0.43 | 0.43 | 0.36 |
| D | 2.38 | 0.47 | 0.41 | 0.41 |

Effect of thinning on the measures, all squares (each scan compared with itself):

| Measure | Mean effect, 2018 | Mean effect, 2022 | Random scatter of one cell, 2018 | 2022 |
|---|---|---|---|---|
| Canopy height | −0.08 to −0.12 m | −0.09 to −0.23 m | 0.1 to 0.3 m | 0.3 to 0.7 m |
| Canopy cover | 0.0 points | 0.0 points | 1 to 2 points | 3 to 4 points |
| Fuel cover (three layers) | 0.0 points | 0.0 to −0.1 points | 1 to 2 points | 2 to 3 points |

("Points" are percentage points. The scatter is for one random seed. The mean of 10 seeds is steadier.)
So the chosen measures are shares, and they hardly depend on density. Raw counts do. Thinning makes both scans equally noisy.

**One trap:** some 2018 ground points have no ground label, because they are in the class "overlap".
Without this class, leaves would stay and ground would go, and the forest would look too dense. We keep it.

## 4. Harvest and clearing

Source: [Forestry Corporation of NSW harvest history](https://services2.arcgis.com/iCBB4zKDwkw2iwDD/arcgis/rest/services/HFDHarvestHistory/FeatureServer),
last edited in October 2025. Its owner says that it is incomplete, above all before 2010. I found no licence on the service page.
So this project only cites the layer. The harvest records are not stored here; the script reads them from the source.

| Square | Harvest 2018–2022 | Main earlier harvests (share of the square) | Usable cells of 2,500 |
|---|---|---|---|
| A | none | 1982 (49 %), 1998 (29 %) | 2,057 |
| B | none | 1983 (65 %), 1996 (15 %) | 2,304 |
| C | none | almost none on record | 2,304 |
| D | none | 1986 (38 %), 2002 (19 %) | 2,304 |

- **Cleared corner of A:** masked (280 cells). In the 2022 scan, only a small pit was open there. So most of the clearing came after the scan.
- **Outer ring of each square:** masked (196 cells), because the 2018 file can be incomplete there.
- **Other fires:** the severity map shows no other fire from July 2017 to June 2023 in the squares.

Usable cells with one clear severity class:

| Square | Unburnt | Low | Moderate | High | Extreme | Mixed (not used) |
|---|---|---|---|---|---|---|
| A | **1,574** | 372 | 13 | 0 | 0 | 98 |
| B | 360 | 1,652 | 100 | 0 | 0 | 192 |
| C | 7 | 180 | 856 | 524 | 53 | 684 |
| D | 0 | 14 | 157 | 1,105 | 644 | 384 |

## 5. Weak points

- **The control forest is young.** Most of square A grew back after harvests in 1982 and 1998. Square C has almost no harvest on record.
  Young trees grow faster, so the "normal growth" of A may not fit C. The rules contain a check with cells of similar height.
- There is only one control place. The 360 unburnt cells of square B are an independent test.
- Extreme severity comes almost only from square D.

## Run again

From the project root, after the files are in `data/fire/raw/`:

```
.venv/bin/python src/fire/masks.py
.venv/bin/python src/fire/align.py
.venv/bin/python src/fire/datum_test.py
.venv/bin/python src/fire/correction.py
.venv/bin/python src/fire/align.py corrected
.venv/bin/python src/fire/metrics.py
.venv/bin/python src/fire/thin_test.py
```

Values: `masks.json`, `alignment.json`, `datum_test.json`, `correction.json`, `alignment_corrected.json`, `thinning.json`.
