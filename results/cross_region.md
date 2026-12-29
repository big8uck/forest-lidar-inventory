# Cross-region test (Step 5)

Written by `src/report_cross.py`. Text template: `src/cross_region_template.md`.

**Question.** Does the pipeline work in a country that the model has never seen?
**Test.** For each of the five collections, the Step 2 Random Forest was trained again on the training plots of the *other four* only.
Then the frozen Steps 2–4 ran on the validation plots of the collection that was left out. Nothing was tuned.
**All scores are on validation data** (147 trees on 6 plots). The test files stay closed.

"In-region" = the normal result, with the collection in the training data. "Cross-region" = without it.

## Main findings

1. **Finding trees transfers well.** Pooled tree F1 is 0.78 cross-region and 0.77 in-region. Both find 108 of 147 trees. The small plus is chance, not an improvement.
2. **The classes lose a little.** Pooled mIoU goes from 0.65 to 0.61. The largest loss is 0.08, in NIBIO.
3. **The forest and the scan matter more than the training region.** In-region mIoU goes from 0.49 to 0.79 between collections. That is a much larger difference than any cross-region loss.
4. **DBH also transfers.** Without TUWIEN: 67 of 100 (67 %) measured with RMSE 7.5 cm, against 62 of 100 (62 %) with 5.8 cm. Two very thin trees cause most of this difference.
5. **Why it works:** steps 3 and 4 start from the lower trunk. The model finds trunks at breast height almost equally well in a new region.

![Scores in-region and cross-region](figures/cross_region.png)

## Results side by side

### Classes

| collection | mIoU in-region | cross-region | change | stem IoU in-region | cross-region | change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 0.707 | 0.626 | -0.080 | 0.463 | 0.391 | -0.072 |
| CULS | 0.793 | 0.773 | -0.019 | 0.825 | 0.816 | -0.009 |
| SCION | 0.612 | 0.604 | -0.008 | 0.201 | 0.180 | -0.021 |
| RMIT | 0.522 | 0.459 | -0.063 | 0.398 | 0.351 | -0.047 |
| TUWIEN | 0.488 | 0.508 | +0.020 | 0.380 | 0.354 | -0.026 |
| **Pooled** | 0.651 | 0.610 | -0.041 | 0.427 | 0.367 | -0.061 |

IoU per class, in-region → cross-region:

| collection | Ground IoU | Stem IoU | Live branches IoU | Woody branches IoU |
| --- | ---: | ---: | ---: | ---: |
| NIBIO | 0.99 → 0.99 | 0.46 → 0.39 | 0.85 → 0.79 | 0.52 → 0.34 |
| CULS | 1.00 → 1.00 | 0.83 → 0.82 | 0.97 → 0.96 | 0.38 → 0.32 |
| SCION | 0.99 → 0.98 | 0.20 → 0.18 | 0.83 → 0.83 | 0.44 → 0.43 |
| RMIT | 0.99 → 0.99 | 0.40 → 0.35 | 0.51 → 0.35 | 0.18 → 0.15 |
| TUWIEN | 0.97 → 0.96 | 0.38 → 0.35 | 0.52 → 0.63 | 0.09 → 0.08 |

### Trees

Method A with the trunk split. Same settings in both columns.

| collection | trees | precision in | cross | recall in | cross | F1 in | cross | trees gained | trees lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 61 | 0.918 | 0.951 | 0.918 | 0.951 | 0.918 | 0.951 | 4 | 2 |
| CULS | 6 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| SCION | 48 | 0.737 | 0.763 | 0.583 | 0.604 | 0.651 | 0.674 | 2 | 1 |
| RMIT | 5 | 1.000 | 1.000 | 1.000 | 0.800 | 1.000 | 0.889 | 0 | 1 |
| TUWIEN | 27 | 0.542 | 0.524 | 0.481 | 0.407 | 0.510 | 0.458 | 0 | 2 |
| **Pooled** | 147 | 0.806 | 0.831 | 0.735 | 0.735 | 0.769 | 0.780 | 6 | 6 |

"Gained" and "lost" count the trees that only one of the two versions finds.

### DBH against field DBH

| collection | in-region: measured | bias (cm) | RMSE (cm) | cross-region: measured | bias (cm) | RMSE (cm) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 42 of 46 (91 %) | -0.6 | 3.7 | 45 of 46 (98 %) | -0.6 | 3.6 |
| CULS | 6 of 6 (100 %) | 0.6 | 1.3 | 6 of 6 (100 %) | 0.6 | 1.3 |
| SCION | 14 of 48 (29 %) | 7.6 | 10.3 | 16 of 48 (33 %) | 11.5 | 14.0 |
| **Pooled without TUWIEN** (headline) | 62 of 100 (62 %) | 1.4 | 5.8 | 67 of 100 (67 %) | 2.4 | 7.5 |
| TUWIEN | 9 of 27 (33 %) | -25.0 | 29.2 | 7 of 27 (26 %) | -29.1 | 30.2 |

RMIT has no row, because none of its 5 scored trees has a field DBH. The TUWIEN field values do not fit the scan (see [measurements.md](measurements.md)), so its error is not a fair test.

The two halves of this table contain different trees. The next table uses only trees that both versions measure:

| collection | trees measured both times | in-region: bias (cm) | RMSE (cm) | cross-region: bias (cm) | RMSE (cm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 42 | -0.6 | 3.7 | -0.6 | 3.7 |
| CULS | 6 | 0.6 | 1.3 | 0.6 | 1.3 |
| SCION | 14 | 7.6 | 10.3 | 9.7 | 11.4 |
| **Pooled without TUWIEN** (headline) | 62 | 1.4 | 5.8 | 1.8 | 6.2 |
| TUWIEN | 7 | -29.0 | 30.0 | -29.1 | 30.2 |

## Facts about the collections

| collection | forest | points per m² | share of the normal training sample | scored trees | median height (m) | trunk points per tree at 1.0–1.6 m (median) | stem recall at 1.0–1.6 m: in → cross |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | Norway, spruce | 4,769 | 70 % | 61 | 25 | 50 | 100 % → 100 % |
| CULS | Czech Republic, Scots pine, all of one age | 1,699 | 5 % | 6 | 26 | 204 | 100 % → 100 % |
| SCION | New Zealand, planted radiata pine | 2,317 | 11 % | 48 | 21 | 15 | 97 % → 96 % |
| RMIT | Australia, dry eucalypt | 285 | 3 % | 5 | 13 | 22 | 99 % → 98 % |
| TUWIEN | Austria, mixed river forest, scanned without leaves | 920 | 12 % | 27 | 15 | 21 | 83 % → 84 % |

- Points per m² and trunk points are from the validation plots, without the trees at the plot edge.
- "Share of the normal training sample" shows how much the in-region model learned from this collection. The sample has the same number of voxels per class, but not per collection.
- Trunk points per tree are the true stem points. They depend on the density, the trunk size and how much the crowns hide.

## Which collections transfer, and why?

**CULS (Scots pine): transfers almost fully.** The trees are tall, stand apart, and have bare lower trunks with many points. A trunk like this looks the same in every country.
But there are only 6 trees, so a tree F1 of 1.00 is weak evidence.

**SCION (radiata pine): transfers almost fully, but the scores were already low.** The mIoU changes by less than 0.01. The problem in SCION is not the region.
The trees stand close together and have few trunk points. The stem IoU is only 0.20, also with local training plots.
Two thin trees (field DBH 8 cm) are new in the cross-region result. They are measured as 24 and 40 cm, and this makes the DBH error larger.

**NIBIO (spruce): the largest class loss, but no tree loss.** NIBIO gives 70 % of the normal training sample, and it is the only spruce forest. Without it, the training sample has the same size, but it loses its main source.
The loss is mainly in the crown: more live branches are called woody (5 % → 11 %), more woody branches are called stem, and more stem is called live branches.
The trunks at breast height are still found, because the scan is dense. So the tree and DBH results stay the same.

**RMIT (eucalypt): the classes transfer badly.** This is the sparsest scan, and the only eucalypt forest. Its crowns are open and thin.
A likely reason: the model learned from the other four that sparse branches are bare wood. 64 % of the live branches are called woody (in-region: 47 %).
The four real trees are still found. The one lost tree is only 3 m high and has 134 voxels. With 5 trees, one tree changes F1 from 1.00 to 0.89.

**TUWIEN (leaf-off): weak everywhere, and the trees become weaker.** F1 goes from 0.51 to 0.46 (two trees fewer).
With the final Method A setting, the drop is larger: 0.61 to 0.44. So this result depends on the settings.
The model finds fewer stem points at breast height here than elsewhere, with or without local training plots. Crossing bare branches look like trunks.
The mIoU goes *up* a little. Without TUWIEN in training, fewer live branches are called woody (46 % → 34 %).
A likely reason: in a leaf-off scan, live and woody branches look almost the same, so local examples do not teach a clear difference.

**In short**

| collection | classes | trees | DBH |
| --- | --- | --- | --- |
| CULS | transfer | transfer (6 trees) | transfers (6 trees) |
| SCION | transfer, but weak | transfer, but weak | weak in both |
| NIBIO | lose some, in the crown | transfer | transfers |
| RMIT | lose some, live and woody branches | too few trees to say (5) | no field DBH |
| TUWIEN | weak in both | weak, and lose some | no fair test |

## What does this mean for a new forest?

- Expect good trees and DBH if the scan has many trunk points and the trees stand apart.
- Expect problems with dense stands, thin trees, sparse scans and leaf-off forest. In this test, local training plots did not solve these problems. In TUWIEN they helped a little.
- Do not trust the split between live and woody branches in a new forest type.

## Limits

- **This test is a little too kind.** Only the Random Forest was trained again. Its settings, the smoothing, the Method A settings and the circle checks were chosen earlier with data from all collections.
- **The samples are small.** RMIT has 5 trees and CULS has 6. In four collections, there is only one validation plot or block. A change of one or two trees is not a finding.
- **RMIT, CULS, SCION and TUWIEN are only a small part of the normal training sample.** So leaving one out changes the training data little. This also makes their losses look small.
- One random seed for each model. I did not measure how much the scores change with another seed.
- All scans come from laser scanners on drones, and one team prepared the dataset. A different scanner type can be harder.
- The intensity rank of the left-out collection uses its own points, but no labels. This is also possible in a real new forest.

**Check of the code.** With the old in-region model, the Step 5 code gives exactly the saved results of Steps 2–4 on all 6 plots.

## Data credit

FOR-instance, Puliti et al. 2023 (arXiv:2309.01279), Zenodo record 8287792, CC BY 4.0.
