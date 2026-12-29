# Final test (Step 6)

Written by `src/report_final.py`. Text template: `src/final_test_template.md`.

**Question.** How good is the frozen pipeline on forest plots that it has never seen?
**Test.** One run on the 11 official test files. The [rules](final_test_rules.md) were written and committed before the run. Nothing was tuned or changed after it.

**Two results for RMIT.** The official RMIT test file shares points with the RMIT training file. So this page always shows two results:
the **official file**, and a **leak-free** part without the shared places. The headline is leak-free. This was also decided before the run.

## Main findings

| | test, leak-free (headline) | test, official files | validation |
| --- | ---: | ---: | ---: |
| Classes: mIoU (4 classes) | **{miou:.3f}** | {miou_off:.3f} | {vmiou:.3f} |
| Trees: F1, Method A | **{fa:.3f}** | {fa_off:.3f} | {vfa:.3f} |
| Trees: F1, Method B (for reference) | {fb:.3f} | 0.545 | {vfb:.3f} |
| DBH without TUWIEN: trees measured | **{hd[0]} of {nf} ({pm:.0f} %)** | 159 of 214 (74 %) | 62 of 100 (62 %) |
| DBH without TUWIEN: RMSE | **{hd[2]:.1f} cm** | 11.6 cm | {hv[2]:.1f} cm |

1. **The classes hold.** The mIoU is as high as on validation.
2. **Finding trees is a little weaker.** Method A finds {a[tp]} of {nclean} trees ({a[recall]:.0%}), with {a[false]} false trees. The recall is as good as on validation, but there are more false trees.
3. **The DBH error is about twice the validation error.** Three trees with a completely wrong circle cause most of this. The typical error is much smaller: the median is {med:.1f} cm.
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

{over}

- **RMIT:** 43 % of the scored test points are also training points, with the same labels. This is in the official dataset split.
- **TUWIEN:** no training point is near the test file. But about a fifth of its points are also in our validation block, which helped to choose settings. Nothing was left out for this.
- **NIBIO:** no shared points. In three plots, 2–4 % of the points are within 1 m of a training point.

**How the leak-free part is made.** Classes: without voxels closer than 1 m to a training point. {rmfar:.0f} % of the scored RMIT voxels stay.
Trees: without true trees that share 10 % or more of their voxels with the training part. {rmclean} of {rmall} RMIT trees stay.

## Classes

IoU per class after smoothing:

{merged}

"mIoU validation" for the leak-free RMIT row is the same number as for the official file.

**Without intensity**, the mIoU on the official files is {noint:.3f} (with intensity: {miou_off:.3f}). As on validation, intensity adds almost nothing.

With terrain and low vegetation as separate classes (official files):

{unmerged}

The dataset does not use these two ground classes in the same way in each collection. In NIBIO, almost all ground is called low vegetation, so the terrain IoU is close to zero.
This is the reason for the merged ground class in the headline.

**Trunks at breast height (1.0–1.6 m).** The tree and DBH steps depend on them:

{breast}

The model finds the trunks well. In TUWIEN, half of the voxels that it calls stem there are something else. This is a likely reason for its many false trees.

## Trees

A predicted tree counts as found if its IoU with a true tree is 0.5 or more. Each tree can match only once.

**Method A: trunk seeds and cheapest paths (the final method)**

{A}

**Method B: height map and watershed (for reference)**

{B}

Method A is better than Method B overall and in each collection. In SCION, both find the same number of trees, but A has fewer false trees.
The validation F1 is the held-out score from Steps 3 and 4.

**By tree height** (official files). Method B looks from above, so it misses small trees below the canopy:

{size}

### Each test file

{files}

The columns "of these" and "median error" were made after the run, to explain the results.

- **NIBIO plot 5 is the worst NIBIO plot.** It has 24 false trees, and all of them are pieces of real trees. So the method cuts real trees into parts there.
- **TUWIEN has 33 false trees, and 16 of them are mostly ground or bushes.**
- **NIBIO plots differ much:** F1 goes from 0.49 to 0.96. The two NIBIO validation plots were easier than the average test plot.

![True and predicted trees in NIBIO test plot 1](figures/tree_map_NIBIO__plot_1.png)

This plot was chosen before the run. It is below the NIBIO average.

## DBH against field DBH

"Measured" = the tree is found **and** the trunk gives a good circle. The errors are for measured trees only.

{dbh}

![DBH from the scan against field DBH](figures/final_dbh_scatter.png)

RMIT shows the leak-free trees only. An arrow marks a value outside the chart.

**A few very large errors.** {nbad} of the {hd[0]} headline trees are wrong by more than 20 cm:

{large}

- With true labels, the same trunks are measured much better, but two of them are still 9–10 cm too thick. So wrong points in the tree or in the stem class cause most of these errors.
- Without these {nbad} trees, the RMSE would be {rest:.1f} cm. **This is an explanation, not a result.** In a real inventory, nobody knows which values to remove.
- {ten:.0f} % of the measured trees are within 10 % of the field DBH.
- A check for impossible values (for example, a 127 cm trunk on a 21 m high tree) is a clear next step. It was not added, because the pipeline is frozen.

**RMIT has almost no usable DBH.** Half of the trees have fewer than 9 trunk points at breast height. None of the 11 leak-free trees with a field DBH was measured.
**TUWIEN is not a fair test.** Its field DBH does not fit the scan, also with true labels (see [measurements.md](measurements.md)). So it is not in the headline.

### Best case: true trees and true trunk points

{best}

With perfect labels, the same method gives {hbest[2]:.1f} cm RMSE. This is the limit of the scan and of the circle method.

### Why trees have no DBH

{why}

### More trunk points give more DBH values

Best case, headline trees:

{pts}

Below 20 points, almost no tree gets a DBH. On validation, 50 or more points also gave clearly smaller errors than 20–49 points. **The test does not repeat this.**

## Height and crown diameter

The dataset has no field heights. So the reference is the same measurement on the labelled tree. The tables show only the effect of the tree finding, for found trees.

**Height**

{height}

**Crown diameter**

{crown}

In the leak-free RMIT rows, one tree is missing: it counts as found only after the shared places are left out, so it was not measured.

## Limits

- **One run, one model, one random seed.** The random error of these scores was not measured.
- **Some groups are small.** CULS has 20 test trees in one plot, and TUWIEN and RMIT have one test file each.
- **NIBIO has half of the test trees** (161 of {n}), so it has a large effect on each pooled number.
- **The test forests are not new regions.** Each collection is also in the training data. See [cross_region.md](cross_region.md) for that test (validation data).
- Trees at the border of a test file can be cut off. The size of this effect is not known.
- The time between the field measurements and the scans is not known to us. Trees grow in that time.

**About the run.** The process stopped once, during the class prediction and before any score existed. It continued with the saved files, the same models and the same settings.
Each file was scored once. Before the run, the same code gave exactly the saved results on the validation plots.

## Data credit

FOR-instance, Puliti et al. 2023 (arXiv:2309.01279), Zenodo record 8287792, CC BY 4.0.
