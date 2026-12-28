# Semantic segmentation baseline (Step 2)

Tables written by `src/report_segmentation.py` from `results/rf_runs.json` and `results/rf_diagnosis.json`.
Text template: `src/segmentation_template.md`.

**Task.** Give each point a class: ground, stem, live branches or woody branches. It does not separate single trees yet.
**All scores are on validation data.** The test files stay closed. The settings were also chosen on validation,
so expect somewhat lower scores on test.

## Main findings

1. **Pooled mIoU is 0.651** (4 merged classes, after smoothing). Ground is almost perfect (0.99). Live branches are good (0.81).
   Stem (0.43) and woody branches (0.37) are weak.
2. **Stems are found well where DBH is measured.** Between 1.0 and 1.6 m above the ground, stem recall is 0.99 or more in four
   collections and 0.86 in TUWIEN. This is good news for Step 4.
3. **Most stem errors are high in the crown.** The model calls many live branches "stem" there, mostly above 20 m.
4. **Stem against woody branches is not the largest confusion.** Live branches called woody, and live branches called stem, are both larger.
5. **Intensity adds almost nothing** (+0.002 mIoU). A model without it is nearly as good.
6. **The collections differ much:** mIoU goes from 0.49 (TUWIEN) to 0.79 (CULS).

## Words

| word | meaning |
| --- | --- |
| Stem | The trunk. |
| Live / woody branches | Branches with leaves or needles / bare or dead branches. |
| Crown | The branches and leaves of one tree. |
| Breast height, DBH | 1.3 m above the ground. DBH is the trunk diameter there. |
| Low vegetation | Grass, moss and small bushes. |
| Leaf-off | Scanned in the season when the trees have no leaves. |
| Voxel | A small cube (here 5 cm). All points in it become one point. |
| Precision | Of the voxels that the model calls "stem", the share that is stem. |
| Recall | Of the true stem voxels, the share that the model finds. |
| IoU | Correct voxels / all voxels that are this class in the truth or in the prediction. 1 is perfect. |
| mIoU | The mean IoU of the classes. A rare class counts as much as a common class. |

## Method

1. **Clean.** One coordinate offset per collection. Dev points inside NIBIO test circles were removed (1.6 M points).
   Exact duplicates were removed. Then 5 cm voxels with the majority label.
2. **Out-points** (parts of trees outside the plot) stay as neighbours for features. They are never trained on and never scored.
3. **Ground model.** Low points per 1 m cell, then filters and interpolation. It uses no labels.
4. **24 features, no RGB.** Shape at 3 radii (0.2, 0.5 and 1 m), neighbour-count ratios, local height range, height above ground,
   return features, and intensity as a percentile rank per collection.
5. **Random Forest.** 200 trees, 200,000 training voxels per class.
6. **Smoothing.** Each voxel takes the majority class of its neighbours.

### Validation split (seed 42)

| collection | validation part | share of area | train voxels | validation voxels |
| --- | ---: | ---: | ---: | ---: |
| NIBIO | plots 16 and 21 (one touching group) | 14 % | 24,071,559 | 3,872,207 |
| CULS | plot 1 | 42 % | 1,633,590 | 880,832 |
| TUWIEN | block x < 43 m | 20 % | 3,617,537 | 619,782 |
| RMIT | block y ≥ 57 m | 20 % | 882,323 | 140,181 |
| SCION | plot 39 | 33 % | 4,123,433 | 1,341,425 |

Whole plots, or whole groups of touching plots, stay together. Thus the share is not exactly 20 % where there are few plots.
TUWIEN and RMIT have one dev file each. They use a block at one side, with a 1 m empty strip between train and validation.
Check on NIBIO: 0 points are in both train and validation.

### Ground model check

The median height of labelled terrain should be 0 m. In the training files it is 0.02 to 0.10 m.
In TUWIEN only 78 % of the labelled terrain is within 20 cm of 0. In the other files it is 82 % or more.

## Results: 4 merged classes

IoU per class, smoothed model:

| collection | Ground | Stem | Live branches | Woody branches | mIoU |
| --- | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 0.988 | 0.463 | 0.853 | 0.522 | 0.707 |
| CULS | 0.998 | 0.825 | 0.971 | 0.376 | 0.793 |
| TUWIEN | 0.968 | 0.380 | 0.517 | 0.085 | 0.488 |
| RMIT | 0.994 | 0.398 | 0.514 | 0.185 | 0.522 |
| SCION | 0.985 | 0.201 | 0.825 | 0.436 | 0.612 |
| **Pooled** | 0.990 | 0.427 | 0.814 | 0.372 | 0.651 |
| Mean of collections | 0.987 | 0.454 | 0.736 | 0.321 | 0.624 |

"Pooled" puts all validation voxels together. NIBIO is 56 % of them, so it has the most weight.
"Mean of collections" gives each collection the same weight.

Precision and recall, pooled:

| class | IoU | precision | recall |
| --- | ---: | ---: | ---: |
| Ground | 0.990 | 0.993 | 0.996 |
| Stem | 0.427 | 0.491 | 0.768 |
| Live branches | 0.814 | 0.970 | 0.836 |
| Woody branches | 0.372 | 0.427 | 0.744 |

### Confusion matrix (pooled, % of each true class)

| truth ↓ / prediction → | Ground | Stem | Live branches | Woody branches | voxels |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ground | 99.6 | 0.1 | 0.0 | 0.3 | 1,859,576 |
| Stem | 2.9 | 76.8 | 12.9 | 7.5 | 407,302 |
| Live branches | 0.0 | 6.3 | 83.6 | 10.1 | 4,133,946 |
| Woody branches | 0.0 | 13.3 | 12.2 | 74.4 | 453,603 |

### Results: unmerged classes

| collection | Terrain | Low vegetation | Stem | Live branches | Woody branches | mIoU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 0.003 | 0.913 | 0.466 | 0.855 | 0.521 | 0.552 |
| CULS | 0.997 | – | 0.817 | 0.972 | 0.380 | 0.791 |
| TUWIEN | 0.955 | 0.004 | 0.380 | 0.512 | 0.086 | 0.387 |
| RMIT | 0.914 | 0.002 | 0.385 | 0.510 | 0.183 | 0.399 |
| SCION | 0.678 | 0.019 | 0.201 | 0.825 | 0.438 | 0.432 |
| **Pooled** | 0.866 | 0.849 | 0.429 | 0.814 | 0.371 | 0.666 |
| Mean of collections | 0.709 | 0.234 | 0.450 | 0.735 | 0.322 | 0.512 |

- CULS has no low-vegetation labels. Its mean uses 4 classes.
- The sixth class, "unclassified", has only 54 validation voxels, all in NIBIO. The model does not train on it, so its IoU is 0.
  If it counts as a class, the pooled mIoU is 0.555 instead of 0.666.
- Terrain and low vegetation have good pooled scores, but these hide a problem. In NIBIO, 93 % of the ground is labelled low vegetation,
  and terrain IoU is almost 0. In the other collections ground is mostly terrain, and low-vegetation IoU is almost 0. The model learns the labelling habit of the collection.
  This supports the decision to merge them.

## Side view

![Side view: truth, prediction, errors](figures/side_view_NIBIO__plot_16.png)

NIBIO plot 16. The height axis starts at the lowest point of the slice. The errors are drawn in front, so they look larger than they are.
Look at the three tall trees: the model paints thick "stem" columns and "stem" tops inside the green crowns.

## Which classes fail, and why

The numbers are facts from the tables. The reasons are my interpretation, unless a check is named.

### 1. Stem: too much is called stem in the crown

- Stem recall is 0.77, but precision is only 0.49. So the model finds most trunk voxels, and adds many false ones.
- 41 % of all "stem" predictions are live branches. 84 % of these are more than 20 m above the ground.
- Probable reason: near the tree top, the trunk is thin and dense needles surround it. The features see "a dense vertical shape" for both.
- Below 0.5 m, most stem is called ground. Smoothing makes this worse, because the ground around the trunk foot has more votes.
  It does not reach breast height.

Stem scores between 1.0 and 1.6 m:

| collection | true stem voxels | precision | recall |
| --- | ---: | ---: | ---: |
| NIBIO | 4,044 | 0.980 | 1.000 |
| CULS | 1,027 | 0.995 | 1.000 |
| TUWIEN | 803 | 0.797 | 0.857 |
| RMIT | 192 | 0.974 | 0.995 |
| SCION | 912 | 0.952 | 0.989 |

Stem recall by height above ground, pooled:

| height | true stem voxels | called stem | ground | live | woody |
| --- | ---: | ---: | ---: | ---: | ---: |
| below 2 m | 31,338 | 63 % | 37 % | 0 % | 0 % |
| 2–5 m | 44,686 | 92 % | 0 % | 0 % | 7 % |
| 5–10 m | 77,518 | 88 % | 0 % | 0 % | 12 % |
| 10–15 m | 72,076 | 83 % | 0 % | 4 % | 14 % |
| 15–20 m | 56,832 | 70 % | 0 % | 20 % | 10 % |
| above 20 m | 124,852 | 67 % | 0 % | 31 % | 2 % |

### 2. Woody branches: live branches are called woody

- Recall is 0.74, but precision is 0.43. 53 % of all "woody" predictions are live branches.
- Half of these errors come from one collection, TUWIEN. It was scanned leaf-off. A live branch without leaves looks like a bare branch.
  Woody IoU there is only 0.09.
- RMIT has the same problem: 47 % of its live branches are called woody. It has the lowest point density. This is a possible reason, but I did not test it.
- Woody branches are rare (7 % of the validation voxels). The balanced training sample makes the model choose rare classes more often.
  This increases recall and decreases precision.

### 3. Stem against woody branches (the confusion we expected)

- It exists: 7 % of the stem is called woody, and 13 % of the woody branches are called stem.
- Both are bare wood. A branch near the trunk has a similar shape at a 5 cm voxel size.
- The number of voxels is smaller than for the two live-branch errors above.

## Which features matter

Permutation importance: shuffle one group of features and measure the drop in mIoU. A large drop means that the model needs it.
(Unsmoothed model, 60,000 voxels per collection, base mIoU 0.562, 3 repeats.)

| feature group | drop in mIoU |
| --- | ---: |
| Height above ground | 0.280 |
| Shape features (3 radii) | 0.117 |
| Returns | 0.016 |
| Count ratios | 0.015 |
| z range | 0.006 |
| Intensity | 0.001 |

The five most important single features:

| feature | drop in mIoU |
| --- | ---: |
| `height_above_ground` | 0.279 |
| `sphericity_0.20` | 0.026 |
| `axis_verticality_0.50` | 0.011 |
| `count_ratio_0.50_1.00` | 0.011 |
| `return_number` | 0.007 |

Height above ground is by far the most important. The 15 shape features are important as a group. One shape feature alone shows little,
because the others carry the same information.

## With and without intensity

| model | Ground | Stem | Live branches | Woody branches | mIoU |
| --- | ---: | ---: | ---: | ---: | ---: |
| with intensity | 0.988 | 0.372 | 0.758 | 0.342 | 0.615 |
| without intensity | 0.988 | 0.370 | 0.755 | 0.337 | 0.613 |
| with intensity, smoothed | 0.990 | 0.427 | 0.814 | 0.372 | 0.651 |
| without intensity, smoothed | 0.990 | 0.426 | 0.812 | 0.367 | 0.649 |

The difference is small. The model without intensity is safer for a new sensor, because intensity has a different scale for each scanner.

## Tuning (validation only)

| setting (before smoothing) | mIoU |
| --- | ---: |
| sampling: random over all collections | 0.613 |
| sampling: equal per collection | 0.605 |
| max_features sqrt, min_samples_leaf 5 | 0.613 |
| max_features sqrt, min_samples_leaf 20 | 0.610 |
| max_features 0.3, min_samples_leaf 5 (selected) | 0.615 |
| max_features 0.3, min_samples_leaf 20 | 0.613 |

The best and worst settings differ by only 0.01 mIoU. With one validation split, such small differences are not reliable.

Smoothing radius (selected: 0.40 m):

| radius | Ground | Stem | Live branches | Woody branches | mIoU |
| --- | ---: | ---: | ---: | ---: | ---: |
| none | 0.988 | 0.372 | 0.758 | 0.342 | 0.615 |
| 0.10 m | 0.989 | 0.388 | 0.776 | 0.362 | 0.628 |
| 0.15 m | 0.989 | 0.402 | 0.787 | 0.375 | 0.638 |
| 0.20 m | 0.990 | 0.414 | 0.795 | 0.381 | 0.645 |
| 0.30 m | 0.990 | 0.426 | 0.806 | 0.380 | 0.651 |
| 0.40 m | 0.990 | 0.427 | 0.814 | 0.372 | 0.651 |

The selected radius is the largest that I tried. The gain from 0.30 to 0.40 m is only 0.0004, so the curve is flat there.
For woody branches 0.20 m is best. For thin parts, a smaller radius is worth a test later.

## Limits

- One validation split, one seed. Validation has only one plot (CULS, SCION) or one block (TUWIEN, RMIT) per collection, and one group of two plots in NIBIO.
- Each collection is in both train and validation. Step 5 tests a country that the model has not seen.
- Scores are per voxel, not per original point.

## Data credit

FOR-instance, Puliti et al. 2023 (arXiv:2309.01279), Zenodo record 8287792, CC BY 4.0.
