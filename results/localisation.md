# Finding the same trees again: tree map, localisation and repeat visits

*Validation plots only. The test files stayed closed. All models and settings of the earlier steps are frozen. Written by `src/report_localisation.py`.*

## Short answer

1. **The trees can be the landmarks.** From trunk positions alone, the program found the right place of a second scan in every trial with a full scan.
   The position error was about 4 cm. It matched 137 of the 138 trees of visit 1 to a tree of visit 2.
2. **A GPS error of 2–5 m is not good enough in a dense forest.** It matched 92.3 % and 86 % of the trees to the wrong tree in the two spruce plots.
   In the open pine plot it was wrong for only 4.9 %.
3. **To find a tree again is not the same as to measure its growth.** When nothing changed, the trunk diameter of 95 in 100 trees differed by up to about
   12 cm between two visits. For the mean of 50 trees, random errors alone give a limit of 1.7 cm. Smaller changes can be noise.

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

[`tree_map.csv`](tree_map.csv) has one row for each tree that the program found (248 trees in six plots). It uses the PTv3 classes and the frozen tree finder.
Each row has: an ID, the trunk position x and y, height, DBH, crown width, and signs of how far to trust the DBH.

| Quality | Meaning |
|---|---|
| good | 50 or more trunk points at 1.0–1.6 m, circles in 3 or more slices, and the slices differ by 20 % of the DBH or less |
| weak | there is a DBH, but one of these conditions fails |
| none | no DBH: too few trunk points, or no clear circle |

| Plot | Trees on the map | Good | Weak | None | Known false trees |
|---|---:|---:|---:|---:|---:|
| NIBIO plot 16 | 82 | 15 | 60 | 7 | 2 |
| NIBIO plot 21 | 60 | 24 | 30 | 6 | 2 |
| CULS plot 1 | 11 | 11 | 0 | 0 | 0 |
| TUWIEN | 43 | 2 | 25 | 16 | 7 |
| RMIT | 12 | 0 | 9 | 3 | 0 |
| SCION plot 39 | 40 | 0 | 25 | 15 | 7 |
| **All** | 248 | 52 | 149 | 47 | 18 |

Only 52 of 248 trees are "good". Most trunks have fewer than 50 laser points at breast height.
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

|  | Trees in the scan | Place found | Wrong place | No answer | Position error, median | Turn error, median | Trees matched right | GPS only: matched to the wrong tree |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| NIBIO plot 16 | 83 | 100 % | 0 % | 0 % | 3.6 cm | 0.03° | 100 % | 92.3 % |
| NIBIO plot 21 | 56 | 100 % | 0 % | 0 % | 3.9 cm | 0.03° | 100 % | 86 % |

The error is about the same in each trial. It is the real difference between the trunk positions of the two visits.
"Trees matched right" counts the trees that stand in both scans within 0.5 m.

### When trees are missing

Trees were removed from the scan at random.

|  | Trees in the scan | Place found | Wrong place | No answer | Position error, median | Turn error, median | Trees matched right | GPS only: matched to the wrong tree |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| NIBIO plot 16, 0 % removed | 83 | 100 % | 0 % | 0 % | 3.6 cm | 0.03° | 100 % | 92.8 % |
| NIBIO plot 16, 50 % removed | 42 | 100 % | 0 % | 0 % | 3.6 cm | 0.04° | 100 % | 92.4 % |
| NIBIO plot 16, 80 % removed | 17 | 100 % | 0 % | 0 % | 3.9 cm | 0.07° | 100 % | 92.7 % |
| NIBIO plot 16, 90 % removed | 8 | 97.5 % | 0 % | 2.5 % | 4.1 cm | 0.09° | 97.7 % | 92.6 % |
| NIBIO plot 21, 0 % removed | 56 | 100 % | 0 % | 0 % | 3.9 cm | 0.03° | 100 % | 85.8 % |
| NIBIO plot 21, 50 % removed | 28 | 100 % | 0 % | 0 % | 4.0 cm | 0.04° | 100 % | 85.9 % |
| NIBIO plot 21, 80 % removed | 11 | 100 % | 0 % | 0 % | 4.0 cm | 0.06° | 100 % | 86.7 % |
| NIBIO plot 21, 90 % removed | 6 | 96 % | 0 % | 4 % | 4.1 cm | 0.07° | 96.3 % | 87.8 % |

### When the scanner sees only a small circle

|  | Trees in the scan | Place found | Wrong place | No answer | Position error, median | Turn error, median | Trees matched right | GPS only: matched to the wrong tree |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| NIBIO plot 16, sees 4 m | 8 | 84 % | 0 % | 16 % | 4.2 cm | 0.19° | 88.2 % | 99 % |
| NIBIO plot 16, sees 6 m | 18 | 100 % | 0 % | 0 % | 4.1 cm | 0.11° | 100 % | 98.5 % |
| NIBIO plot 16, sees 8 m | 30 | 100 % | 0 % | 0 % | 3.7 cm | 0.06° | 100 % | 97.5 % |
| NIBIO plot 16, sees 10 m | 43 | 100 % | 0 % | 0 % | 3.4 cm | 0.05° | 100 % | 96.5 % |
| NIBIO plot 21, sees 4 m | 5 | 57.5 % | 0 % | 42.5 % | 4.2 cm | 0.27° | 70.9 % | 94.9 % |
| NIBIO plot 21, sees 6 m | 11 | 98.5 % | 0 % | 1.5 % | 3.8 cm | 0.18° | 99.5 % | 94 % |
| NIBIO plot 21, sees 8 m | 18 | 100 % | 0 % | 0 % | 3.6 cm | 0.11° | 100 % | 92.3 % |
| NIBIO plot 21, sees 10 m | 27 | 100 % | 0 % | 0 % | 3.7 cm | 0.07° | 100 % | 91.4 % |

![Share of trees matched right when trees are missing or the view is small](figures/localisation_limits.png)

**About 10 trunks were enough here.** With 5 to 8 trunks the program sometimes says "I do not know". It did not choose a wrong place.

### When the scan has fewer points

Here the whole pipeline ran again on fewer laser points. First: visit 2 on the map of visit 1.

|  | Trees in the scan | Place found | Wrong place | No answer | Position error, median | Turn error, median | Trees matched right | GPS only: matched to the wrong tree |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| NIBIO plot 16, 100 % of the points | 83 | 100 % | 0 % | 0 % | 3.6 cm | 0.03° | 100 % | 92.3 % |
| NIBIO plot 16, 50 % of the points | 81 | 100 % | 0 % | 0 % | 3.9 cm | 0.08° | 100 % | 92.4 % |
| NIBIO plot 16, 25 % of the points | 71 | 100 % | 0 % | 0 % | 5.8 cm | 0.04° | 100 % | 93.7 % |
| NIBIO plot 16, 10 % of the points | 39 | 100 % | 0 % | 0 % | 5.3 cm | 0.02° | 100 % | 92.4 % |
| NIBIO plot 21, 100 % of the points | 56 | 100 % | 0 % | 0 % | 3.9 cm | 0.03° | 100 % | 86 % |
| NIBIO plot 21, 50 % of the points | 55 | 100 % | 0 % | 0 % | 3.7 cm | 0.05° | 100 % | 85.8 % |
| NIBIO plot 21, 25 % of the points | 50 | 100 % | 0 % | 0 % | 4.4 cm | 0.06° | 100 % | 86.3 % |
| NIBIO plot 21, 10 % of the points | 42 | 100 % | 0 % | 0 % | 5.7 cm | 0.19° | 100 % | 85.1 % |

Second: all six plots, each on its own full map. This is an **easier** test, because the points that remain are the same points.

|  | Trees in the scan | Place found | Wrong place | No answer | Position error, median | Turn error, median | Trees matched right | GPS only: matched to the wrong tree |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| NIBIO plot 16, 50 % | 82 | 100 % | 0 % | 0 % | 0.8 cm | 0.00° | 100 % | 92.3 % |
| NIBIO plot 16, 25 % | 80 | 100 % | 0 % | 0 % | 0.9 cm | 0.04° | 100 % | 92.7 % |
| NIBIO plot 16, 10 % | 68 | 100 % | 0 % | 0 % | 3.6 cm | 0.04° | 100 % | 93.5 % |
| NIBIO plot 21, 50 % | 56 | 100 % | 0 % | 0 % | 0.6 cm | 0.02° | 100 % | 87.4 % |
| NIBIO plot 21, 25 % | 57 | 100 % | 0 % | 0 % | 1.0 cm | 0.04° | 100 % | 87.2 % |
| NIBIO plot 21, 10 % | 53 | 100 % | 0 % | 0 % | 3.4 cm | 0.03° | 100 % | 86.9 % |
| CULS plot 1, 50 % | 11 | 100 % | 0 % | 0 % | 0.4 cm | 0.03° | 100 % | 4.9 % |
| CULS plot 1, 25 % | 11 | 100 % | 0 % | 0 % | 0.6 cm | 0.02° | 100 % | 5 % |
| CULS plot 1, 10 % | 11 | 100 % | 0 % | 0 % | 2.1 cm | 0.01° | 100 % | 5.1 % |
| TUWIEN, 50 % | 36 | 100 % | 0 % | 0 % | 1.8 cm | 0.05° | 100 % | 76 % |
| TUWIEN, 25 % | 27 | 100 % | 0 % | 0 % | 9.9 cm | 0.11° | 94.4 % | 73.8 % |
| TUWIEN, 10 % | 16 | 100 % | 0 % | 0 % | 11.1 cm | 0.18° | 90.9 % | 72.9 % |
| RMIT, 50 % | 11 | 100 % | 0 % | 0 % | 7.1 cm | 0.18° | 100 % | 41.3 % |
| RMIT, 25 % | 11 | 100 % | 0 % | 0 % | 17.0 cm | 0.05° | 100 % | 40.6 % |
| RMIT, 10 % | 6 | 0 % | 0 % | 100 % | – | – | 0 % | 28.4 % |
| SCION plot 39, 50 % | 38 | 100 % | 0 % | 0 % | 4.6 cm | 0.12° | 97.1 % | 74.2 % |
| SCION plot 39, 25 % | 23 | 100 % | 0 % | 0 % | 6.7 cm | 0.82° | 100 % | 82.8 % |
| SCION plot 39, 10 % | 10 | 100 % | 0 % | 0 % | 7.0 cm | 0.56° | 100 % | 75.6 % |

RMIT (Australian eucalypt, already a sparse scan) fails at 10 %: too few trunks are left, and the program says so.
GPS alone works well in CULS, because few trees stand there and they are far apart.

### One map with all six plots

The plots were put on one map, 100 m apart. Every scan was found in the right plot in every trial.
Then the right plot was taken off the map. The correct answer is now "I do not know", and the program gave it in **100 %** of the trials for all six plots.

In all trials of this report together (10,800), the program chose a wrong place 0 times. Many trials repeat the same scan, so this is not proof for other forests.

## 3. Repeat visits: how much does a measurement change when the tree does not?

**The split.** The two NIBIO validation plots were scanned in several flights in about 4.5 hours, with a break of about 40 minutes near the middle.
Visit 1 is every laser pulse before the break (GPS time 129,000 s). Visit 2 is every pulse after it. This rule was fixed before any result.
Each visit has about half of the points (2,744,670 and 2,287,685 in plot 16; 3,057,754 and 2,556,260 in plot 21).
The full frozen pipeline ran on each visit alone. Then visit 2 was moved and turned by a random amount, found again, and its trees were matched.

**Same trees.** 82 of 82 trees (plot 16) and 55 of 56 trees (plot 21) of visit 1 were found again.
Where both trees have a hand label, it is the same tree in 61 of 61 pairs.
The plots touch, so 5 trees are in both. They count once. This leaves 132 pairs, 95 of them with a DBH in both visits.

**The trees did not change, so every difference below is a measurement error.**

| Visit 2 − visit 1 | Pairs | Bias | SD | 95 % limits | Median size |
|---|---:|---:|---:|---:|---:|
| Trunk diameter (DBH), all pairs | 95 | -1.3 cm | 6.1 cm | -13.3 to +10.7 cm | 4.1 cm |
| DBH, checked trees (hand-labelled) | 45 | +0.0 cm | 5.3 cm | -10.3 to +10.4 cm | 3.3 cm |
| DBH, quality "good" in both visits | 6 | -0.5 cm | 3.1 cm | -6.6 to +5.5 cm | 2.2 cm |
| Height, all pairs | 132 | -0.21 m | 1.41 m | -2.97 to +2.55 m | 0.07 m |
| Crown width, all pairs | 132 | -0.01 m | 0.38 m | -0.75 to +0.74 m | 0.16 m |

![Differences in trunk diameter, and the smallest change that can be seen for a group of trees](figures/repeat_dbh.png)

- **DBH:** 22 % of the pairs agree within 2 cm and 62 % within 5 cm. Few laser points are one reason: with 20–29 trunk points the SD is 7.6 cm,
  with 30 or more it is 5.0 cm (this look at the points was made after the result).
- **Height:** half of the trees agree within 7 cm. But 27 of 132 differ by more than 1 m, and these trees cause most of the SD.
  The likely cause is a treetop that the program gave to a neighbour tree in one of the visits. I did not check each tree.
- **Against the tape:** 40 pairs have a field DBH. The RMSE (typical error) is 4.2 cm in visit 1 and 4.1 cm in visit 2.

### Smallest detectable change

For one tree it is 1.96 × SD. For the mean of N trees it is 1.96 × SD / √N, because random errors partly cancel in a group.

| Number of trees | 1 | 5 | 10 | 20 | 50 |
|---|---:|---:|---:|---:|---:|
| DBH, all pairs (cm) | 12.0 | 5.4 | 3.8 | 2.7 | 1.7 |
| DBH, checked trees (cm) | 10.3 | 4.6 | 3.3 | 2.3 | 1.5 |
| DBH, "good" in both (cm), only 6 trees | 6.1 | 2.7 | 1.9 | 1.4 | 0.9 |
| Height (m) | 2.76 | 1.23 | 0.87 | 0.62 | 0.39 |
| Crown width (m) | 0.74 | 0.33 | 0.23 | 0.17 | 0.10 |

A check with 20,000 random groups gave the same DBH limits within 0.9 cm.
The group rule removes random errors only. An error that all trees share stays, also in a large group. Here the bias was -1.3 cm for all pairs.
With this bias added, the careful limit for 50 trees is **3.0 cm**, not 1.7 cm. Each visit has only half of the laser points, so a full scan may do better (not tested).

**What this means for growth.** Eucalypts in 2,409 Australian plots grew 0.16–0.56 cm per year on average, from the least to the most productive climates
([Prior and Bowman 2014](https://www.frontiersin.org/articles/10.3389/fpls.2014.00260/full)). **Estimates** from these growth rates and the repeatability measured here, **not tested over years**:

- One tree needs about 21 to 75 years before its growth is larger than the noise.
- A group of 50 trees needs about 3 to 11 years, or 5 to 19 years with the bias added.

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
