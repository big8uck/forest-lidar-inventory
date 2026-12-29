# Final test (Step 6)

Written by `src/report_final.py`. Text template: `src/final_test_template.md`.

**Question.** How good is the frozen pipeline on forest plots that it has never seen?
**Test.** One run on the 11 official test files. The [rules](final_test_rules.md) were written and committed before the run. Nothing was tuned or changed after it.

**Two results for RMIT.** The official RMIT test file shares points with the RMIT training file. So this page always shows two results:
the **official file**, and a **leak-free** part without the shared places. The headline is leak-free. This was also decided before the run.

## Main findings

| | test, leak-free (headline) | test, official files | validation |
| --- | ---: | ---: | ---: |
| Classes: mIoU (4 classes) | **0.663** | 0.661 | 0.651 |
| Trees: F1, Method A | **0.727** | 0.723 | 0.769 |
| Trees: F1, Method B (for reference) | 0.559 | 0.545 | 0.477 |
| DBH without TUWIEN: trees measured | **154 of 197 (78 %)** | 159 of 214 (74 %) | 62 of 100 (62 %) |
| DBH without TUWIEN: RMSE | **11.1 cm** | 11.6 cm | 5.8 cm |

1. **The classes hold.** The mIoU is as high as on validation.
2. **Finding trees is a little weaker.** Method A finds 226 of 298 trees (76%), with 98 false trees. The recall is as good as on validation, but there are more false trees.
3. **The DBH error is about twice the validation error.** Three trees with a completely wrong circle cause most of this. The typical error is much smaller: the median is 2.3 cm.
   But the pipeline did not notice that these three values were wrong. A user would not notice it either.
4. **The RMIT leak makes little difference.** Without the shared places, the RMIT mIoU falls from 0.505 to 0.490, and the tree F1 from 0.644 to 0.618.
   RMIT is weak in both versions. The perfect validation score (F1 1.00) came from 5 trees only.
5. **TUWIEN stays the weakest collection for trees** (F1 0.40).

## Words

| word | meaning |
| --- | --- |
| DBH | Diameter at breast height: the thickness of the trunk 1.3 m above the ground. |
| IoU, mIoU | Overlap between the prediction and the truth, and its mean over the classes. 1 is perfect. |
| Precision / recall | Of the predicted trees, the share that is real / of the real trees, the share that is found. |
| F1 | One number for precision and recall together. 1 is perfect. |
| Bias | The average error. Plus means "measured too thick". |
| RMSE | The typical size of an error. Large errors count much more than small ones. |
| Median error | Half of the trees have a smaller error than this. A few extreme values do not change it. |
| Leak | Test data that the model saw in training. It makes a score too good. |

## Which test points did the model already know?

| test file | points | scored points that are also training points | points within 1 m of a training point | points that are also validation points |
| --- | ---: | ---: | ---: | ---: |
| NIBIO/plot_1 | 5,000,698 | 0.0 % | 2.5 % | 0.0 % |
| NIBIO/plot_17 | 6,890,118 | 0.0 % | 0.0 % | 0.0 % |
| NIBIO/plot_18 | 6,915,118 | 0.0 % | 1.6 % | 0.0 % |
| NIBIO/plot_22 | 6,366,607 | 0.0 % | 0.0 % | 0.0 % |
| NIBIO/plot_23 | 6,163,377 | 0.0 % | 0.0 % | 0.0 % |
| NIBIO/plot_5 | 5,223,631 | 0.0 % | 3.6 % | 0.0 % |
| CULS/plot_2 | 3,946,098 | 0.0 % | 0.0 % | 0.0 % |
| TUWIEN/test | 2,280,049 | 0.0 % | 0.0 % | 21.9 % |
| RMIT/test | 357,435 | 43.1 % | 46.7 % | 0.0 % |
| SCION/plot_31 | 2,977,537 | 0.0 % | 0.0 % | 0.0 % |
| SCION/plot_61 | 3,589,254 | 0.0 % | 0.0 % | 0.0 % |

- **RMIT:** 43 % of the scored test points are also training points, with the same labels. This is in the official dataset split.
- **TUWIEN:** no training point is near the test file. But about a fifth of its points are also in our validation block, which helped to choose settings. Nothing was left out for this.
- **NIBIO:** no shared points. In three plots, 2–4 % of the points are within 1 m of a training point.

**How the leak-free part is made.** Classes: without voxels closer than 1 m to a training point. 51 % of the scored RMIT voxels stay.
Trees: without true trees that share 10 % or more of their voxels with the training part. 39 of 64 RMIT trees stay.

## Classes

IoU per class after smoothing:

| collection | Ground | Stem | Live branches | Woody branches | **mIoU test** | mIoU validation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 0.989 | 0.458 | 0.828 | 0.431 | 0.676 | 0.707 |
| CULS | 0.997 | 0.733 | 0.946 | 0.401 | 0.769 | 0.793 |
| SCION | 0.989 | 0.213 | 0.882 | 0.578 | 0.666 | 0.612 |
| RMIT (official file) | 0.967 | 0.383 | 0.520 | 0.149 | 0.505 | 0.522 |
| RMIT (leak-free part) | 0.971 | 0.317 | 0.556 | 0.118 | 0.490 | 0.522 |
| TUWIEN | 0.884 | 0.438 | 0.645 | 0.121 | 0.522 | 0.488 |
| **Pooled, official files** | 0.982 | 0.429 | 0.835 | 0.399 | 0.661 | 0.651 |
| **Pooled, leak-free** | 0.983 | 0.429 | 0.836 | 0.403 | 0.663 | 0.651 |
| Pooled, validation | 0.990 | 0.427 | 0.814 | 0.372 | 0.651 | – |

"mIoU validation" for the leak-free RMIT row is the same number as for the official file.

**Without intensity**, the mIoU on the official files is 0.657 (with intensity: 0.661). As on validation, intensity adds almost nothing.

With terrain and low vegetation as separate classes (official files):

| collection | Terrain | Low vegetation | Stem | Live branches | Woody branches | **mIoU test** | mIoU validation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 0.007 | 0.916 | 0.461 | 0.830 | 0.431 | 0.529 | 0.552 |
| CULS | 0.961 | – | 0.734 | 0.947 | 0.406 | 0.762 | 0.791 |
| SCION | 0.605 | 0.037 | 0.212 | 0.881 | 0.575 | 0.462 | 0.432 |
| RMIT (official file) | 0.842 | 0.029 | 0.382 | 0.522 | 0.149 | 0.385 | 0.399 |
| TUWIEN | 0.931 | 0.027 | 0.438 | 0.641 | 0.120 | 0.431 | 0.387 |
| **Pooled** | 0.758 | 0.850 | 0.431 | 0.836 | 0.398 | 0.655 | 0.666 |
| Pooled, validation | 0.866 | 0.849 | 0.429 | 0.814 | 0.371 | 0.666 | – |

The dataset does not use these two ground classes in the same way in each collection. In NIBIO, almost all ground is called low vegetation, so the terrain IoU is close to zero.
This is the reason for the merged ground class in the headline.

**Trunks at breast height (1.0–1.6 m).** The tree and DBH steps depend on them:

| collection | recall | precision |
| --- | ---: | ---: |
| NIBIO | 97 % | 87 % |
| CULS | 100 % | 100 % |
| SCION | 99 % | 95 % |
| RMIT | 96 % | 91 % |
| TUWIEN | 89 % | 51 % |

The model finds the trunks well. In TUWIEN, half of the voxels that it calls stem there are something else. This is a likely reason for its many false trees.

## Trees

A predicted tree counts as found if its IoU with a true tree is 0.5 or more. Each tree can match only once.

**Method A: trunk seeds and cheapest paths (the final method)**

| collection | true trees | found | false trees | precision | recall | **F1 test** | trees in validation | F1 validation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 161 | 134 | 48 | 0.736 | 0.832 | 0.781 | 61 | 0.918 |
| CULS | 20 | 20 | 0 | 1.000 | 1.000 | 1.000 | 6 | 1.000 |
| SCION | 43 | 34 | 9 | 0.791 | 0.791 | 0.791 | 48 | 0.651 |
| RMIT (official file) | 64 | 38 | 16 | 0.704 | 0.594 | 0.644 | 5 | 1.000 |
| RMIT (leak-free trees) | 39 | 21 | 8 | 0.724 | 0.538 | 0.618 | 5 | 1.000 |
| TUWIEN | 35 | 17 | 33 | 0.340 | 0.486 | 0.400 | 27 | 0.510 |
| **Pooled, official files** | 323 | 243 | 106 | 0.696 | 0.752 | 0.723 | 147 | 0.769 |
| **Pooled, leak-free** | 298 | 226 | 98 | 0.698 | 0.758 | 0.727 | 147 | 0.769 |

**Method B: height map and watershed (for reference)**

| collection | true trees | found | false trees | precision | recall | **F1 test** | trees in validation | F1 validation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 161 | 71 | 4 | 0.947 | 0.441 | 0.602 | 61 | 0.545 |
| CULS | 20 | 17 | 4 | 0.810 | 0.850 | 0.829 | 6 | 1.000 |
| SCION | 43 | 34 | 18 | 0.654 | 0.791 | 0.716 | 48 | 0.533 |
| RMIT (official file) | 64 | 18 | 11 | 0.621 | 0.281 | 0.387 | 5 | 0.300 |
| RMIT (leak-free trees) | 39 | 12 | 7 | 0.632 | 0.308 | 0.414 | 5 | 0.300 |
| TUWIEN | 35 | 3 | 22 | 0.120 | 0.086 | 0.100 | 27 | 0.150 |
| **Pooled, official files** | 323 | 143 | 59 | 0.708 | 0.443 | 0.545 | 147 | 0.477 |
| **Pooled, leak-free** | 298 | 137 | 55 | 0.714 | 0.460 | 0.559 | 147 | 0.477 |

Method A is better than Method B overall and in each collection. In SCION, both find the same number of trees, but A has fewer false trees.
The validation F1 is the held-out score from Steps 3 and 4.

**By tree height** (official files). Method B looks from above, so it misses small trees below the canopy:

| tree height | true trees | found by A | found by B |
| --- | ---: | ---: | ---: |
| below 10 m | 73 | 42 (58 %) | 9 (12 %) |
| 10–15 m | 42 | 28 (67 %) | 12 (29 %) |
| 15–20 m | 36 | 27 (75 %) | 2 (6 %) |
| 20–25 m | 52 | 39 (75 %) | 26 (50 %) |
| above 25 m | 120 | 107 (89 %) | 94 (78 %) |

### Each test file

| test file | true trees | found | false trees | of these: piece of one true tree | of these: mostly ground or bushes | F1 | DBH measured | bias (cm) | RMSE (cm) | median error (cm) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CULS plot 2 | 20 | 20 | 0 | 0 | 0 | 1.000 | 20 of 20 | 2.5 | 3.0 | 2.6 |
| NIBIO plot 1 | 37 | 25 | 11 | 9 | 0 | 0.685 | 19 of 26 | 2.4 | 4.3 | 2.4 |
| NIBIO plot 17 | 30 | 27 | 3 | 2 | 0 | 0.900 | 20 of 23 | -0.2 | 2.8 | 1.6 |
| NIBIO plot 18 | 27 | 26 | 1 | 0 | 0 | 0.963 | 22 of 22 | 2.4 | 6.5 | 1.3 |
| NIBIO plot 22 | 20 | 16 | 4 | 4 | 0 | 0.800 | 13 of 15 | 1.3 | 3.0 | 1.7 |
| NIBIO plot 23 | 28 | 26 | 5 | 4 | 1 | 0.881 | 16 of 18 | -1.0 | 3.3 | 2.0 |
| NIBIO plot 5 | 19 | 14 | 24 | 24 | 0 | 0.491 | 13 of 19 | 14.3 | 34.0 | 3.1 |
| RMIT test | 64 | 38 | 16 | 13 | 1 | 0.644 | 5 of 28 | 15.0 | 21.6 | 7.7 |
| SCION plot 31 | 25 | 21 | 3 | 3 | 0 | 0.857 | 20 of 25 | 5.1 | 6.8 | 4.9 |
| SCION plot 61 | 18 | 13 | 6 | 3 | 0 | 0.703 | 11 of 18 | 3.4 | 10.1 | 10.5 |
| TUWIEN test | 35 | 17 | 33 | 10 | 16 | 0.400 | 16 of 35 | -6.8 | 23.6 | 17.0 |

The columns "of these" and "median error" were made after the run, to explain the results.

- **NIBIO plot 5 is the worst NIBIO plot.** It has 24 false trees, and all of them are pieces of real trees. So the method cuts real trees into parts there.
- **TUWIEN has 33 false trees, and 16 of them are mostly ground or bushes.**
- **NIBIO plots differ much:** F1 goes from 0.49 to 0.96. The two NIBIO validation plots were easier than the average test plot.

![True and predicted trees in NIBIO test plot 1](figures/tree_map_NIBIO__plot_1.png)

This plot was chosen before the run. It is below the NIBIO average.

## DBH against field DBH

"Measured" = the tree is found **and** the trunk gives a good circle. The errors are for measured trees only.

| collection | measured | bias (cm) | RMSE (cm) | relative RMSE (%) | validation: measured | bias (cm) | RMSE (cm) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 103 of 123 (84 %) | 2.7 | 12.8 | 46.3 | 42 of 46 (91 %) | -0.6 | 3.7 |
| CULS | 20 of 20 (100 %) | 2.5 | 3.0 | 9.9 | 6 of 6 (100 %) | 0.6 | 1.3 |
| SCION | 31 of 43 (72 %) | 4.5 | 8.1 | 22.6 | 14 of 48 (29 %) | 7.6 | 10.3 |
| RMIT (official file) | 5 of 28 (18 %) | 15.0 | 21.6 | 139.4 | – | – | – |
| RMIT (leak-free trees) | 0 of 11 (0 %) | – | – | – | – | – | – |
| TUWIEN | 16 of 35 (46 %) | -6.8 | 23.6 | 63.3 | 9 of 27 (33 %) | -25.0 | 29.2 |
| **Headline: pooled without TUWIEN, leak-free** | 154 of 197 (78 %) | 3.1 | 11.1 | 37.5 | 62 of 100 (62 %) | 1.4 | 5.8 |
| Pooled without TUWIEN, official files | 159 of 214 (74 %) | 3.4 | 11.6 | 39.8 | 62 of 100 (62 %) | 1.4 | 5.8 |
| Pooled with TUWIEN, official files | 175 of 249 (70 %) | 2.5 | 13.2 | 44.0 | 71 of 127 (56 %) | -2.0 | 11.7 |

![DBH from the scan against field DBH](figures/final_dbh_scatter.png)

RMIT shows the leak-free trees only. An arrow marks a value outside the chart.

**A few very large errors.** 3 of the 154 headline trees are wrong by more than 20 cm:

| test file | tree | field DBH (cm) | measured (cm) | with true labels (cm) |
| --- | ---: | ---: | ---: | ---: |
| NIBIO plot 18 | 26 | 9.0 | 37.7 | 12.4 |
| NIBIO plot 5 | 19 | 30.5 | 86.9 | 39.3 |
| NIBIO plot 5 | 20 | 19.3 | 126.8 | 29.4 |

- With true labels, the same trunks are measured much better, but two of them are still 9–10 cm too thick. So wrong points in the tree or in the stem class cause most of these errors.
- Without these 3 trees, the RMSE would be 4.8 cm. **This is an explanation, not a result.** In a real inventory, nobody knows which values to remove.
- 53 % of the measured trees are within 10 % of the field DBH.
- A check for impossible values (for example, a 127 cm trunk on a 21 m high tree) is a clear next step. It was not added, because the pipeline is frozen.

**RMIT has almost no usable DBH.** Half of the trees have fewer than 9 trunk points at breast height. None of the 11 leak-free trees with a field DBH was measured.
**TUWIEN is not a fair test.** Its field DBH does not fit the scan, also with true labels (see [measurements.md](measurements.md)). So it is not in the headline.

### Best case: true trees and true trunk points

| collection | measured | bias (cm) | RMSE (cm) | relative RMSE (%) | validation: measured | bias (cm) | RMSE (cm) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 120 of 123 (98 %) | 1.3 | 6.8 | 25.0 | 45 of 46 (98 %) | -0.7 | 3.8 |
| CULS | 20 of 20 (100 %) | 2.5 | 3.0 | 9.9 | 6 of 6 (100 %) | 0.6 | 1.3 |
| SCION | 37 of 43 (86 %) | 4.1 | 9.5 | 26.3 | 23 of 48 (48 %) | 10.8 | 14.5 |
| RMIT (official file) | 5 of 28 (18 %) | 14.1 | 19.6 | 126.5 | – | – | – |
| RMIT (leak-free trees) | 0 of 11 (0 %) | – | – | – | – | – | – |
| TUWIEN | 28 of 35 (80 %) | -16.2 | 21.9 | 55.8 | 15 of 27 (56 %) | -14.1 | 28.2 |
| **Headline: pooled without TUWIEN, leak-free** | 177 of 197 (90 %) | 2.1 | 7.2 | 24.4 | 74 of 100 (74 %) | 3.0 | 8.6 |
| Pooled without TUWIEN, official files | 182 of 214 (85 %) | 2.4 | 7.8 | 26.8 | 74 of 100 (74 %) | 3.0 | 8.6 |
| Pooled with TUWIEN, official files | 210 of 249 (84 %) | -0.1 | 10.8 | 35.5 | 89 of 127 (70 %) | 0.1 | 14.0 |

With perfect labels, the same method gives 7.2 cm RMSE. This is the limit of the scan and of the circle method.

### Why trees have no DBH

| collection | true trees | not found | too few trunk points | no good circle | DBH from one circle | DBH from slices |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 161 | 27 | 1 | 1 | 20 | 112 |
| CULS | 20 | 0 | 0 | 0 | 0 | 20 |
| SCION | 43 | 9 | 0 | 3 | 19 | 12 |
| RMIT (official file) | 64 | 26 | 19 | 12 | 7 | 0 |
| RMIT (leak-free trees) | 39 | 19 | 10 | 9 | 1 | 0 |
| TUWIEN | 35 | 18 | 0 | 1 | 5 | 11 |

### More trunk points give more DBH values

Best case, headline trees:

| true trunk points at 1.0–1.6 m | trees | DBH measured | bias (cm) | RMSE (cm) | relative RMSE (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| below 20 | 20 | 1 (5 %) | 0.3 | 0.3 | 0.8 |
| 20–49 | 48 | 47 (98 %) | 3.2 | 6.3 | 22.9 |
| 50 or more | 129 | 129 (100 %) | 1.6 | 7.5 | 24.9 |

Below 20 points, almost no tree gets a DBH. On validation, 50 or more points also gave clearly smaller errors than 20–49 points. **The test does not repeat this.**

## Height and crown diameter

The dataset has no field heights. So the reference is the same measurement on the labelled tree. The tables show only the effect of the tree finding, for found trees.

**Height**

| collection | found trees | bias (m) | RMSE (m) | relative RMSE (%) | validation: trees | RMSE (m) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 134 | 0.35 | 1.15 | 5.15 | 56 | 1.09 |
| CULS | 20 | 0.00 | 0.00 | 0.02 | 6 | 0.00 |
| SCION | 34 | -0.07 | 0.29 | 1.02 | 28 | 2.30 |
| RMIT (official file) | 38 | 0.37 | 1.38 | 16.64 | 5 | 0.00 |
| RMIT (leak-free trees) | 20 | 0.45 | 1.80 | 23.58 | 5 | 0.00 |
| TUWIEN | 17 | 0.11 | 0.51 | 3.10 | 13 | 0.88 |
| Pooled with TUWIEN, official files | 243 | 0.25 | 1.03 | 4.95 | 108 | 1.45 |

**Crown diameter**

| collection | found trees | bias (m) | RMSE (m) | relative RMSE (%) | validation: trees | RMSE (m) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 134 | -0.05 | 0.55 | 13.51 | 56 | 0.48 |
| CULS | 20 | -0.08 | 0.20 | 3.46 | 6 | 0.36 |
| SCION | 34 | 0.37 | 0.80 | 13.35 | 28 | 1.10 |
| RMIT (official file) | 38 | 0.07 | 0.53 | 20.10 | 5 | 0.31 |
| RMIT (leak-free trees) | 20 | 0.11 | 0.60 | 23.22 | 5 | 0.31 |
| TUWIEN | 17 | -0.09 | 0.66 | 9.92 | 13 | 1.89 |
| Pooled with TUWIEN, official files | 243 | 0.02 | 0.58 | 13.05 | 108 | 0.93 |

In the leak-free RMIT rows, one tree is missing: it counts as found only after the shared places are left out, so it was not measured.

## Limits

- **One run, one model, one random seed.** The random error of these scores was not measured.
- **Some groups are small.** CULS has 20 test trees in one plot, and TUWIEN and RMIT have one test file each.
- **NIBIO has half of the test trees** (161 of 323), so it has a large effect on each pooled number.
- **The test forests are not new regions.** Each collection is also in the training data. See [cross_region.md](cross_region.md) for that test (validation data).
- Trees at the border of a test file can be cut off. The size of this effect is not known.
- The time between the field measurements and the scans is not known to us. Trees grow in that time.

**About the run.** The process stopped once, during the class prediction and before any score existed. It continued with the saved files, the same models and the same settings.
Each file was scored once. Before the run, the same code gave exactly the saved results on the validation plots.

## Data credit

FOR-instance, Puliti et al. 2023 (arXiv:2309.01279), Zenodo record 8287792, CC BY 4.0.
