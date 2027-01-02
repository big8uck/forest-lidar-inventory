# Rules for the fire change test

Written on 2 January 2027, **before any change between 2018 and 2022 was calculated**. This file is committed first.
If a rule must change later, the report says so and shows both results.

## Question

Do the plane scans show more loss of forest where the severity map shows a stronger fire?
The 2022 scan is about 2.5 years after the fire. So the result is always "fire damage plus recovery".

## What I already knew when I wrote this

- The severity shares, the harvest dates, the point densities and the position offset of each square.
- Ground heights in both years, for the position check.
- The share of points in the plant classes of each raw file, for both years ([raw_check.json](raw_check.json)).
  This already hints that tall plants are fewer and low plants are more in squares C and D. So the direction of the result is not a full surprise.
- Tree cover in the south-east corner of square A, in the 2022 scan only.

## Data preparation (fixed)

1. Change 2018 to GDA2020 with the official transformation (EPSG 8048). Then remove the remaining offset in `correction.json`.
2. Measure all heights from one ground model: the 2022 ground, 1 m pixels. It is used for both years.
3. Ignore noise points (classes 7 and 18). Use all other classes, **also the class "overlap"**: in 2018 it holds ground points.
   No other class label is used, because the two scans may have used different rules.
4. Thin both scans to **160 laser pulses per 20 m cell** (0.4 per m², about 0.7 points per m²). Keep or drop whole pulses.
   Use 10 random seeds (0–9) and take the mean of the 10 values for each cell.

## Cells

Cells are 20 m × 20 m. A cell is used only if all of these are true:

- It is not in the outer ring of the square, where the 2018 file can be incomplete.
- No harvest is recorded from 2018 to 2022 within 20 m (Forestry Corporation of NSW harvest history).
- It is not in the cleared corner of square A (the south-east 280 m × 400 m).
- It has at least 160 pulses in both scans.
- At least 75 % of it has the same severity class. Mixed cells are not used.

## Measures

"Height" is height above the ground model. "First return" is the first echo of a laser pulse.

| Measure | Definition |
|---|---|
| Canopy height | 95th percentile of the heights of first returns |
| Canopy cover | Share of first returns higher than 4 m |
| Fuel cover 0.5–4 m | Returns from 0.5 to 4 m, divided by all returns at or below 4 m |
| Fuel cover 4–15 m | Returns from 4 to 15 m, divided by all returns at or below 15 m |
| Fuel cover above 15 m | Returns above 15 m, divided by all returns |

Each fuel layer is divided by the returns that reached it. If not, a layer looks fuller only because the trees above it are gone.
A value needs at least 10 returns in the divisor. These numbers describe plants that the laser hits. They are not fuel weight.

## Change and noise

- **Control cells:** unburnt, usable cells of square A (1,574 cells).
- **Raw change** = 2022 minus 2018. **Corrected change** = raw change minus the median raw change of the control cells.
  This removes normal growth and the difference between the two scanners, as far as the control shows them.
- **Noise limits for one cell:** the 2.5th and 97.5th percentile of the corrected change in the control cells, for each measure.
  A cell has "changed" only outside these limits. By design, about 5 % of the control cells are outside.
- **Independent check:** the unburnt usable cells of square B (360 cells) are not used for the limits.
  If more than 10 % of them are outside the limits for a measure, single cells are not reliable for that measure. The report must say so.
- **Noise for a group:** the mean corrected change of the unburnt cells of square B shows how far two unburnt places can differ.
  A mean change of a severity class counts only if its 95 % interval excludes zero **and** it is larger than this difference.
- **Interval:** 2,000 bootstrap samples of whole 100 m blocks, from the class cells and from the control cells. Neighbouring cells are not independent.

## What the report must show

1. For each severity class (low, moderate, high, extreme), all squares together and each square alone: number of cells, mean corrected change
   with interval, and share of cells with loss and with gain outside the noise limits. All five measures, also those without a change.
   Groups with fewer than 30 cells or fewer than 5 blocks get no conclusion.
2. The raw change of the control cells.
3. The independent check in square B.
4. Whether loss of canopy height and canopy cover becomes larger from class to class (Spearman rank correlation over cells, with block interval).

**Side results, never the headline:** without thinning; without the overlap strips; with the official datum change but no further offset correction;
and with control cells of a similar 2018 canopy height (groups of 5 m).

## Known limits

- **The control is not the same forest.** Recorded harvests in square A are mostly from 1982 and 1998. Square C has almost none on record.
  Young forest grows faster, so the control can hide or add some change. The comparison by similar height is a partial check.
- There is one control place, next to burnt forest. The cells are many, but the places are few.
- The severity map is a model from satellite images. "Unburnt" cells may have had a light fire under the trees.
- The harvest map is incomplete, as its owner says. A harvest without a record could look like fire damage.
- The result is for four squares near Eden. It is not a result for all forests.
- No single trees, no trunk diameter, no fuel weight, and no statement about what caused a change in one cell.
