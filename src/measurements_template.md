# Tree measurements (Step 4)

Written by `src/report_measurements.py`. Text template: `src/measurements_template.md`.

**Task.** Measure each predicted tree: trunk diameter (DBH), height and crown diameter.
**All scores are on validation data** ({n} trees on 6 plots). The test files stay closed.

## Main findings

1. **DBH is good where the trunk has enough points.** NIBIO: RMSE {nib_rmse:.1f} cm ({nib_rel:.0f} %). CULS: {cul_rmse:.1f} cm, but only 6 trees.
2. **Many trees get no DBH.** Without TUWIEN, {nm} of {nn} trees with a field DBH are found *and* measured ({pm:.0f} %).
   For these, the bias is {bias:+.1f} cm and the RMSE is {rmse:.1f} cm ({rel:.0f} %).
3. **SCION is weak:** only {sci_m} of {sci_n} trees are measured, and they come out {sci_bias:.1f} cm too thick on average.
4. **The TUWIEN field values do not fit the scan.** The field DBH is about 1.65 times the scanned trunk, also for clear circles. Its error is reported, but it is not a fair test of the method.
5. **For the error, the scan is the limit, not the segmentation.** On the same trees, true labels give almost the same error ({same_l:.1f} cm instead of {same_p:.1f} cm).
   For the number of measured trees, both count: with true labels, {nl} of {nn} trees get a DBH instead of {nm}.
6. **The trunk split did not help overall:** held-out F1 {f0:.3f} before, {f1:.3f} after.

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

**The circle settings come from the training trees, not from validation.** I tried {tg} settings on {tn} training trees with true trunk points.
On pairs of real trunks that I moved close together (10–30 cm of air between them), the chosen setting separates {pf:.0f} %. It splits {fs:.1f} % of the single trunks by mistake.

### Tree F1 before and after (held-out, as in Step 3)

{ab}

With the final setting for all plots (in-sample), F1 is {c0:.3f} before and {c1:.3f} after.

**This is not a real improvement.** The split finds {tp1} trees instead of {tp0}, but false trees go from {fp0} to {fp1}. It changed only {splits} clusters.
- **TUWIEN gains three trees.** Its trunks are thick and round, so the circles are clear.
- **SCION does not gain.** The joined trunks stand 0.5–1 m apart, but most have only 10–30 scattered points at breast height. These points do not form a ring.
  Some circles even run across two trunks. The training pairs were easier: each of those trunks had 25 points or more.

I did not change the method again after I saw this. More changes on the same plots would only fit these plots.

## 4b. How each tree is measured

- **DBH:** first one leaning circle for all trunk points at 1.0–1.6 m. Then five slices, each 20 cm thick, with one circle per slice.
  The DBH is the median of the good slices. If fewer than two slices are good, the DBH is the first circle (weaker).
- **Height:** the 99.9th percentile of the height of the raw points. This ignores a few stray points. It is {top:.2f} m below the highest point (median).
- **Crown diameter:** the convex hull (a rubber band around the tree, seen from above). The value is the diameter of a circle with the same area.

The predicted trees are the held-out trees from step 4a. "Found" means IoU 0.5 or more with a true tree, as in Step 3.

## DBH against field DBH

### Predicted trees

{field}

The errors are for measured trees only. Always read them together with "found and DBH measured". RMIT: none of the 5 scored trees has a field DBH.

![DBH from the scan against field DBH](figures/dbh_scatter.png)

### Best case: true trees and true trunk points

{best}

The best case has *more* error than the predicted trees. The reason is that it also contains the difficult trees that the segmentation misses.
A fair comparison needs the same trees:

{same}

**On the same trees, segmentation and class errors add little.** The predicted and the best-case DBH can also be compared directly. This includes trees without a field DBH:

{dp}

Only {ndiff} of {nboth} trees differ by more than 2 cm. The segmentation costs DBH values mostly because it **misses trees**, not because it measures found trees badly.

## Where DBH fails

{why}

### Few trunk points: the main reason

Best case, without TUWIEN:

{pts}

With 50 or more points, the bias is almost zero. With fewer points, the circles are often too large. The points scatter by several centimetres,
and a wide circle can pass near a few scattered points more easily than a small one. Below 20 points, most trees get no DBH.

The slices help as a quality sign. Predicted trees, without TUWIEN:

{kind}

![Three trunks from above](figures/trunk_sections.png)

### Merged trunks

Two trunks in one predicted tree can give a circle that touches both. SCION tree 17 is an example: 48 cm predicted, 37 cm with true labels.
But most merged trees do not count as found, so they appear above as "tree not found", not as a wrong DBH.

### Leaning trees

{lean}

The error grows with the lean. But the leaning trees also have fewer points, and with few points the fitted lean itself is uncertain.
This data cannot separate the two causes. The circle fit already corrects for the lean.

### TUWIEN

There are two different problems:
- **The field values do not fit the scan.** For {tr_n} *training* trees with a very clear circle (180° or more, four or more good slices), scan DBH / field DBH is {tr_r:.2f} ± {tr_s:.2f}.
  The {tv_n} clear validation trees give {tv_r:.2f}. A measuring error of the method would not be so constant, and NIBIO and CULS show no such offset.
  I do not know the cause. It can be a different unit, a different measuring height or a scale error in the table. I did not correct the values. I show the pooled results with and without TUWIEN.
- **Half of the trees are not found** (14 of 27). The scan was made without leaves. Many trees are small and thin, and their branches cross.
  Small trees have few trunk points, and nearby branches are sometimes called stem.

## Height and crown diameter against the labelled tree

**The dataset has no field heights and no field crown diameters.** The reference is the same measurement on the labelled tree.
So these tables show only the effect of the segmentation. They do not show if the scan itself gives the correct height.

### Height ({nfound} found trees)

{height}

Half of the trees differ by {h_med:.2f} m or less. {h_big} trees differ by more than 1 m. Usually the predicted tree is too tall, because it took branches from a taller neighbour.

### Crown diameter

{crown}

Crowns are harder than heights: the border between two crowns is where the segmentation makes its errors.
The second version (mean of the two main extents) gives almost the same RMSE: {ext:.2f} m instead of {cr_rmse:.2f} m.

## Limits

- The errors are for found trees only. A real inventory with this method also misses the other trees.
- The set is small: CULS has 6 trees, and SCION has {sci_m} measured trees.
- The trunk split was designed after I saw validation errors. The circle settings were not tuned on validation.
- The date and the tool of the field measurement are not known to us. Trees grow between a field visit and a scan.
- The circle settings were chosen at the edge of the tried range for two checks: arc 90° (the planned minimum) and inside points 30 %.

## Data credit

FOR-instance, Puliti et al. 2023 (arXiv:2309.01279), Zenodo record 8287792, CC BY 4.0.
