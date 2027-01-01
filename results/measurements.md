# Tree measurements (Step 4)

Written by `src/report_measurements.py`. Text template: `src/measurements_template.md`.

**Task.** Measure each predicted tree: trunk diameter (DBH), height and crown diameter.
**All scores are on validation data** (147 trees on 6 plots). The test files stay closed.

## Main findings

1. **DBH is good where the trunk has enough points.** NIBIO: RMSE 3.7 cm (14 %). CULS: 1.3 cm, but only 6 trees.
2. **Many trees get no DBH.** Without TUWIEN, 62 of 100 trees with a field DBH are found *and* measured (62 %).
   For these, the bias is +1.4 cm and the RMSE is 5.8 cm (21 %).
3. **SCION is weak:** only 14 of 48 trees are measured, and they come out 7.6 cm too thick on average.
4. **The TUWIEN field values do not fit the scan.** The field DBH is about 1.65 times the scanned trunk, also for clear circles. Its error is reported, but it is not a fair test of the method.
5. **For the error, the scan is the limit, not the segmentation.** On the same trees, true labels give almost the same error (5.2 cm instead of 5.8 cm).
   For the number of measured trees, both count: with true labels, 74 of 100 trees get a DBH instead of 62.
6. **The trunk split did not help overall:** held-out F1 0.764 before, 0.769 after.

## Words

| word | meaning |
| --- | --- |
| DBH | Diameter at breast height: the thickness of the trunk 1.3 m above the ground. A standard measurement in forest inventory. |
| Field DBH | The DBH that a person measured in the forest. |
| Bias | The average error. Plus means "measured too thick". |
| RMSE | The typical size of an error. Large errors count more. |
| Relative RMSE | RMSE as a percentage of the average tree. |
| Arc | The part of the trunk's circle that has points. A scanner often sees only one side. |
| RANSAC | Draw many circles through 3 random points, and keep the circle that has the most points on its edge. |
| Best case | The same measurement, but with the true tree and the true trunk points (labels). |

## 4a. Trunk circles to separate joined trunks

**Why.** In Step 3, Method A often made one seed from several trunks. This step was motivated by those **validation errors**, so its validation score can be a little too high.

**How.**
1. Take the raw points of each seed cluster that the Step 2 model calls stem, 1.0–1.6 m above the ground model. A raw point gets the class of its 5 cm voxel.
2. Find circles one after the other with RANSAC. Refine each circle with least squares. The circle may lean.
3. Keep a circle only if it passes all checks: radius 3–70 cm, 15 or more points on the edge, 90° or more of arc, fit residual 3 cm or less,
   at most 30 % of its points inside, and points over 30 cm of height or more. Circles must not overlap.
4. If a cluster has two or more good circles, each circle becomes a seed. Then run Method A again with the frozen Step 3 settings.

The check "at most 30 % inside" was not in the plan. A laser sees only the bark, so a trunk is hollow. Many points inside mean that the circle is not one trunk.

**The circle settings come from the training trees, not from validation.** I tried 144 settings on 638 training trees with true trunk points.
On pairs of real trunks that I moved close together (10–30 cm of air between them), the chosen setting separates 84 %. It splits 1.3 % of the single trunks by mistake.

### Tree F1 before and after (held-out, as in Step 3)

| collection | true trees | before: found | false | F1 | after: found | false | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 61 | 56 | 4 | 0.926 | 56 | 5 | 0.918 |
| CULS | 6 | 6 | 0 | 1.000 | 6 | 0 | 1.000 |
| SCION | 48 | 28 | 9 | 0.659 | 28 | 10 | 0.651 |
| RMIT | 5 | 5 | 0 | 1.000 | 5 | 0 | 1.000 |
| TUWIEN | 27 | 10 | 10 | 0.426 | 13 | 11 | 0.510 |
| **Pooled** | 147 | 105 | 23 | 0.764 | 108 | 26 | 0.769 |

With the final setting for all plots (in-sample), F1 is 0.784 before and 0.789 after.

**This is not a real improvement.** The split finds 108 trees instead of 105, but false trees go from 23 to 26. It changed only 6 clusters.
- **TUWIEN gains three trees.** Its trunks are thick and round, so the circles are clear.
- **SCION does not gain.** The joined trunks stand 0.5–1 m apart, but most have only 10–30 scattered points at breast height. These points do not form a ring.
  Some circles even run across two trunks. The training pairs were easier: each of those trunks had 25 points or more.

I did not change the method again after I saw this. More changes on the same plots would only fit these plots.

## 4b. How each tree is measured

- **DBH:** first one leaning circle for all trunk points at 1.0–1.6 m. Then five slices, each 20 cm thick, with one circle per slice.
  The DBH is the median of the good slices. If fewer than two slices are good, the DBH is the first circle (weaker).
- **Height:** the 99.9th percentile of the height of the raw points. This ignores a few stray points. It is 0.16 m below the highest point (median).
- **Crown diameter:** the convex hull (a rubber band around the tree, seen from above). The value is the diameter of a circle with the same area.

The predicted trees are the held-out trees from step 4a. "Found" means IoU 0.5 or more with a true tree, as in Step 3.

## DBH against field DBH

### Predicted trees

| collection | trees with field DBH | found | found and DBH measured | bias (cm) | RMSE (cm) | relative RMSE (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 46 | 43 | 42 (91 %) | -0.6 | 3.7 | 13.6 |
| CULS | 6 | 6 | 6 (100 %) | 0.6 | 1.3 | 4.3 |
| SCION | 48 | 28 | 14 (29 %) | 7.6 | 10.3 | 37.3 |
| RMIT | 0 | 0 | – | – | – | – |
| TUWIEN | 27 | 13 | 9 (33 %) | -25.0 | 29.2 | 49.7 |
| **Pooled without TUWIEN** | 100 | 77 | 62 (62 %) | 1.4 | 5.8 | 21.0 |
| **Pooled, all** | 127 | 90 | 71 (56 %) | -2.0 | 11.7 | 37.2 |

The errors are for measured trees only. Always read them together with "found and DBH measured". RMIT: none of the 5 scored trees has a field DBH.

![DBH from the scan against field DBH](figures/dbh_scatter.png)

### Best case: true trees and true trunk points

| collection | DBH measured | bias (cm) | RMSE (cm) | relative RMSE (%) |
| --- | ---: | ---: | ---: | ---: |
| NIBIO | 45 (98 %) | -0.7 | 3.8 | 14.3 |
| CULS | 6 (100 %) | 0.6 | 1.3 | 4.3 |
| SCION | 23 (48 %) | 10.8 | 14.5 | 58.9 |
| RMIT | – | – | – | – |
| TUWIEN | 15 (56 %) | -14.1 | 28.2 | 53.4 |
| **Pooled without TUWIEN** | 74 (74 %) | 3.0 | 8.6 | 32.6 |
| **Pooled, all** | 89 (70 %) | 0.1 | 14.0 | 45.3 |

The best case has *more* error than the predicted trees. The reason is that it also contains the difficult trees that the segmentation misses.
A fair comparison needs the same trees:

| collection | trees with both | predicted: bias (cm) | RMSE (cm) | best case: bias (cm) | RMSE (cm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 42 | -0.6 | 3.7 | -0.7 | 3.9 |
| CULS | 6 | 0.6 | 1.3 | 0.6 | 1.3 |
| SCION | 14 | 7.6 | 10.3 | 6.4 | 8.6 |
| RMIT | 0 | – | – | – | – |
| TUWIEN | 9 | -25.0 | 29.2 | -17.4 | 35.1 |
| **Pooled without TUWIEN** | 62 | 1.4 | 5.8 | 1.1 | 5.2 |
| **Pooled, all** | 71 | -2.0 | 11.7 | -1.3 | 13.4 |

**On the same trees, segmentation and class errors add little.** The predicted and the best-case DBH can also be compared directly. This includes trees without a field DBH:

| collection | trees | bias (cm) | RMSE (cm) | relative RMSE (%) |
| --- | ---: | ---: | ---: | ---: |
| NIBIO | 54 | 0.1 | 0.6 | 2.5 |
| CULS | 6 | 0.0 | 0.0 | 0.0 |
| SCION | 14 | 1.2 | 4.2 | 12.3 |
| RMIT | 4 | 0.0 | 0.0 | 0.0 |
| TUWIEN | 9 | -7.5 | 18.2 | 44.1 |
| **Pooled without TUWIEN** | 78 | 0.3 | 1.8 | 6.7 |
| **Pooled, all** | 87 | -0.5 | 6.1 | 21.1 |

Only 7 of 87 trees differ by more than 2 cm. The segmentation costs DBH values mostly because it **misses trees**, not because it measures found trees badly.

## Where DBH fails

| collection | true trees | tree not found | too few trunk points | no good circle | DBH from one circle | DBH from slices |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 61 | 5 | 1 | 1 | 10 | 44 |
| CULS | 6 | 0 | 0 | 0 | 0 | 6 |
| SCION | 48 | 20 | 7 | 7 | 11 | 3 |
| RMIT | 5 | 0 | 1 | 0 | 4 | 0 |
| TUWIEN | 27 | 14 | 3 | 1 | 3 | 6 |
| **Pooled without TUWIEN** | 120 | 25 | 9 | 8 | 25 | 53 |
| **Pooled, all** | 147 | 39 | 12 | 9 | 28 | 59 |

### Few trunk points: the main reason

Best case, without TUWIEN:

| true trunk points at 1.0–1.6 m | trees | DBH measured | bias (cm) | RMSE (cm) | relative RMSE (%) | within 10 % of field |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| below 20 | 31 | 6 (19 %) | 7.3 | 10.4 | 48.5 | 0 % |
| 20–49 | 29 | 28 (97 %) | 6.0 | 12.0 | 53.3 | 24 % |
| 50 or more | 40 | 40 (100 %) | 0.3 | 4.5 | 15.0 | 75 % |

With 50 or more points, the bias is almost zero. With fewer points, the circles are often too large. The points scatter by several centimetres,
and a wide circle can pass near a few scattered points more easily than a small one. Below 20 points, most trees get no DBH.

The slices help as a quality sign. Predicted trees, without TUWIEN:

| how the DBH was made | trees | bias (cm) | RMSE (cm) | relative RMSE (%) |
| --- | ---: | ---: | ---: | ---: |
| median of 2 or more slices | 47 | 0.2 | 4.5 | 15.8 |
| one circle for 1.0–1.6 m | 15 | 5.2 | 8.7 | 34.1 |

![Three trunks from above](figures/trunk_sections.png)

### Merged trunks

Two trunks in one predicted tree can give a circle that touches both. SCION tree 17 is an example: 48 cm predicted, 37 cm with true labels.
But most merged trees do not count as found, so they appear above as "tree not found", not as a wrong DBH.

### Leaning trees

| fitted lean | trees | trunk points (median) | bias (cm) | RMSE (cm) | relative RMSE (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| below 5° | 44 | 88 | 0.6 | 6.6 | 24.2 |
| 5–10° | 22 | 43 | 5.0 | 7.8 | 32.2 |
| 10° or more | 8 | 28 | 10.7 | 16.8 | 59.5 |

The error grows with the lean. But the leaning trees also have fewer points, and with few points the fitted lean itself is uncertain.
This data cannot separate the two causes. The circle fit already corrects for the lean.

### TUWIEN

There are two different problems:
- **The field values do not fit the scan.** For 24 *training* trees with a very clear circle (180° or more, four or more good slices), scan DBH / field DBH is 0.60 ± 0.03.
  The 3 clear validation trees give 0.59. A measuring error of the method would not be so constant, and NIBIO and CULS show no such offset.
  I do not know the cause. It can be a different unit, a different measuring height or a scale error in the table. I did not correct the values. I show the pooled results with and without TUWIEN.
- **Half of the trees are not found** (14 of 27). The scan was made without leaves. Many trees are small and thin, and their branches cross.
  Small trees have few trunk points, and nearby branches are sometimes called stem.

## Height and crown diameter against the labelled tree

**The dataset has no field heights and no field crown diameters.** The reference is the same measurement on the labelled tree.
So these tables show only the effect of the segmentation. They do not show if the scan itself gives the correct height.

### Height (108 found trees)

| collection | trees | bias (m) | RMSE (m) | relative RMSE (%) |
| --- | ---: | ---: | ---: | ---: |
| NIBIO | 56 | 0.36 | 1.09 | 4.68 |
| CULS | 6 | -0.00 | 0.00 | 0.01 |
| SCION | 28 | 0.46 | 2.30 | 10.46 |
| RMIT | 5 | 0.00 | 0.00 | 0.01 |
| TUWIEN | 13 | 0.42 | 0.88 | 4.38 |
| **Pooled without TUWIEN** | 95 | 0.35 | 1.51 | 6.69 |
| **Pooled, all** | 108 | 0.36 | 1.45 | 6.51 |

Half of the trees differ by 0.01 m or less. 23 trees differ by more than 1 m. Usually the predicted tree is too tall, because it took branches from a taller neighbour.

### Crown diameter

| collection | trees | bias (m) | RMSE (m) | relative RMSE (%) |
| --- | ---: | ---: | ---: | ---: |
| NIBIO | 56 | 0.01 | 0.48 | 13.16 |
| CULS | 6 | 0.15 | 0.36 | 6.70 |
| SCION | 28 | 0.48 | 1.10 | 23.97 |
| RMIT | 5 | 0.09 | 0.31 | 6.19 |
| TUWIEN | 13 | 0.71 | 1.89 | 29.96 |
| **Pooled without TUWIEN** | 95 | 0.16 | 0.71 | 17.31 |
| **Pooled, all** | 108 | 0.23 | 0.93 | 21.38 |

Crowns are harder than heights: the border between two crowns is where the segmentation makes its errors.
The second version (mean of the two main extents) gives almost the same RMSE: 1.08 m instead of 0.93 m.

## Limits

- The errors are for found trees only. A real inventory with this method also misses the other trees.
- The set is small: CULS has 6 trees, and SCION has 14 measured trees.
- The trunk split was designed after I saw validation errors. The circle settings were not tuned on validation.
- The date and the tool of the field measurement are not known to us. Trees grow between a field visit and a scan.
- The circle settings were chosen at the edge of the tried range for two checks: arc 90° (the planned minimum) and inside points 30 %.

## Data credit

FOR-instance, Puliti et al. 2023 (arXiv:2309.01279), Zenodo record 8287792, CC BY 4.0.
