# Rules for tracking single trees at Eden, 2018 to 2022 (Step B5)

Written on 2 January 2027, **before any tree of 2018 was compared with a tree of 2022**. This file is committed first.
The earlier fire results and their [rules](rules.md) do not change.

## Question

Can we find the same tree tops again after 4.4 years, and measure how much they grew? How many trees are gone in burnt forest?

## What I already knew when I wrote this

- All results of the [change report](change.md). So I know that canopy height (20 m cells) rose by 0.5 m in the unburnt control, and that burnt cells lost canopy.
  The direction of the tree result is not a full surprise.
- Two pilot tests with **2022 points only** ([pilot 1](tracking_pilot.json), [pilot 2](tracking_pilot2.json)). Two thinned copies of the same scan were compared. They cannot show growth.

**What the pilot showed, and why it matters:** at this low density, a tree top is easy to miss. In two copies of the *same* scan, only 32 to 42 % of the tops have a partner within 1.5 m.
So most unmatched tops will be missed tops and not dead trees. The rules below are made for this problem.

## Tree tops

1. First returns, thinned as in Step B2: 160 pulses per 20 m cell, seeds 0 to 9 for each year. Heights above the 2022 ground model. The B2 position correction is used.
2. Height map with pixels of 1 m: the highest first return. Empty pixels stay empty. (A smoothed map was tested in a pilot. Its tops repeated less well.)
3. A pixel is a top if it is at least 5 m high and no pixel within its window is higher. **Window radius = 3.5 m + 0.1 × height** (6 m for a tree of 25 m).
   Of nine windows in pilot 1, those with 3.5 m had the most repeated tops above luck. I took the middle one. Effect: only the larger trees of the canopy are found.
4. Each seed is one full run. Results are the mean over the 10 seeds. Seed 0 is used for maps.

## Finding the place

Start: the B2 ground alignment. Then, for each square and seed, the pattern of the tops gives one small shift and turn:
RANSAC on pairs of tops that are at least 200 m apart (candidates within 4 m), then ICP on tops that are mutual nearest neighbours within 1.5 m.
In pilot 2, this found a known artificial shift with a mean error of 0.02 to 0.06 m.
The **mean over the 10 seeds** is used for the square. I report its size, and a hold-out test: fit on half of the 100 m blocks, compare with the other half (10 random splits).
A side result uses no refinement. Trees lean and move in the wind, so a shift of tops is not proof of a map error.

## Matching

- One-to-one Hungarian matching: most pairs first, then the smallest total distance. **Gate 1.5 m.**
- **Why 1.5 m?** A larger gate finds more pairs, but also more pairs by luck. In the pilot, luck gives 8 to 23 % of the pairs at 1.5 m, and 12 to 32 % at 2.0 m.
  I took the largest tested gate at which luck stays below one quarter in every square.
- **Luck test for the real pairs:** the 2018 tops are moved by 20 m in four directions and matched again. This rate is always shown next to the match rate.
  Estimated share of wrong pairs = luck rate / match rate (a little too high, so it is a careful value).
- Heights are **not** used for the matching, because this would hide large changes.
- Scored: 2018 tops in cells that the change report used (not masked, 160 pulses in both years, one clear severity class). The class is that of the cell.

## Lost trees: two measures

1. **Unmatched:** 2018 tops without a partner ("lost" in the simple sense). It contains many missed tops.
   So the result is the **difference to the unburnt control cells of square A**, not the raw rate. The repeat rate within 2022 is shown next to it.
2. **Crown gone:** the 2022 scan with *all* points is used as a map. If its highest first return within 1.5 m of the 2018 top is **more than 5 m lower** than the 2018 top, the crown is gone.
   This does not depend on finding a top again, so **it is the main loss measure**. A dead tree that still stands with its branches does not count as gone. A fallen tree, a broken top or a burnt-away crown does.

## Noise (fixed before the growth is calculated)

- **Height noise:** the 2022 scan is thinned twice (seed s and seed s + 10). Tops are found and matched in the same way. The true change is zero.
  Single-tree limit from noise = the 95th percentile of the absolute height difference, after subtracting its median. (Not 1.96 × SD, because pairs made by luck give a few very large values. The SD is shown too.)
- **Alignment term:** hold-out position error of the square × tangent of the median ground slope, times 1.96.
- **Smallest detectable height change of one tree** = square root of (noise limit² + alignment term²). It is calculated for the unburnt cells of A. Burnt classes get their own value.
- **Density bias:** heights of tops in the thinned 2022 scan minus the height of the same place in the full 2022 scan (highest first return within 1.5 m).
  Both years have the same number of pulses, so this bias mostly cancels. It may not cancel fully, because the two scanners differ.

## Growth

- Height change = 2022 top minus 2018 top, for matched pairs. Main value: the **median**, because it is hardly changed by a few wrong pairs. Also: the mean, the middle half, and the share of trees above the limit.
- Intervals: 1,000 bootstrap samples of whole 100 m blocks, with all seeds together.
- **Control:** the unburnt cells of A. The unburnt cells of B are shown as a second, separate place.
- The growth per year uses 4.35 years (March 2018 to 1 August 2022).
- **Growth against the first height.** Expected: shorter trees grow faster. There is a trap: if the first height is too low by chance, the tree looks short *and* fast.
  So the same slope is calculated for the two copies of 2022, where nothing grew. I also calculate the slope against the **mean** of the two heights, which mostly avoids the trap.
  I say "shorter trees grow faster" only if (a) the slope is more negative than in the no-growth copies, with intervals that do not overlap, **and** (b) the slope against the mean height is below zero, with an interval that excludes zero.
  Slopes: Theil–Sen (median of all pair slopes), which is robust against wrong pairs.
- **Burnt forest:** height change by severity class, together with the loss measures. Matched trees are survivors, so their height change alone is too kind. I say this next to the numbers.
- **Comparison with published rates:** one is fixed now: eucalypts in dry, old woodland in Western Australia grew 0.20 m per *decade* on average, and 0.50 m per decade when small
  (Battison et al. 2024, [doi:10.1111/nph.20199](https://doi.org/10.1111/nph.20199), 42,213 trees, two plane laser scans 9 years apart). Young wet forest must grow faster than that. I will look for a source for such forest and will cite only text that I could read.

## What would make this a failed test

- If the match rate in the control is less than three times the luck rate, I do not report growth of single trees.
- If the median change in the unburnt cells of A and B differs by more than 0.5 m, the scanners or the place matter as much as growth, and I say that the growth rate is not reliable.

## Known limits

- Only the larger canopy trees can be found. Small trees under them are invisible here.
- There are no field heights and no tree numbers. A "same tree" is a top at the same place, not a proven identity.
- The change includes growth, the difference between two scanners, wind, and missed tips. The control cannot separate these.
- 2.5 years after the fire, damage and regrowth are mixed. Most of the control forest is young.
