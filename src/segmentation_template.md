# Semantic segmentation baseline (Step 2)

Tables written by `src/report_segmentation.py` from `results/rf_runs.json` and `results/rf_diagnosis.json`.
Text template: `src/segmentation_template.md`.

**Task.** Give each point a class: ground, stem, live branches or woody branches. It does not separate single trees yet.
**All scores are on validation data.** The test files stay closed. The settings were also chosen on validation,
so expect somewhat lower scores on test.

## Main findings

1. **Pooled mIoU is {miou:.3f}** (4 merged classes, after smoothing). Ground is almost perfect ({ground:.2f}). Live branches are good ({live:.2f}).
   Stem ({stem:.2f}) and woody branches ({woody:.2f}) are weak.
2. **Stems are found well where DBH is measured.** Between 1.0 and 1.6 m above the ground, stem recall is 0.99 or more in four
   collections and 0.86 in TUWIEN. This is good news for Step 4.
3. **Most stem errors are high in the crown.** The model calls many live branches "stem" there, mostly above 20 m.
4. **Stem against woody branches is not the largest confusion.** Live branches called woody, and live branches called stem, are both larger.
5. **Intensity adds almost nothing** (+{abl:.3f} mIoU). A model without it is nearly as good.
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

{split}

Whole plots, or whole groups of touching plots, stay together. Thus the share is not exactly 20 % where there are few plots.
TUWIEN and RMIT have one dev file each. They use a block at one side, with a 1 m empty strip between train and validation.
Check on NIBIO: 0 points are in both train and validation.

### Ground model check

The median height of labelled terrain should be 0 m. In the training files it is 0.02 to 0.10 m.
In TUWIEN only 78 % of the labelled terrain is within 20 cm of 0. In the other files it is 82 % or more.

## Results: 4 merged classes

IoU per class, smoothed model:

{merged}

"Pooled" puts all validation voxels together. NIBIO is {nibio_share:.0f} % of them, so it has the most weight.
"Mean of collections" gives each collection the same weight.

Precision and recall, pooled:

{pr}

### Confusion matrix (pooled, % of each true class)

{cm}

### Results: unmerged classes

{unmerged}

- CULS has no low-vegetation labels. Its mean uses 4 classes.
- The sixth class, "unclassified", has only 54 validation voxels, all in NIBIO. The model does not train on it, so its IoU is 0.
  If it counts as a class, the pooled mIoU is {miou6:.3f} instead of {miou5:.3f}.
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

- Stem recall is {stem_r:.2f}, but precision is only {stem_p:.2f}. So the model finds most trunk voxels, and adds many false ones.
- {fs_live:.0f} % of all "stem" predictions are live branches. {fs_high:.0f} % of these are more than 20 m above the ground.
- Probable reason: near the tree top, the trunk is thin and dense needles surround it. The features see "a dense vertical shape" for both.
- Below 0.5 m, most stem is called ground. Smoothing makes this worse, because the ground around the trunk foot has more votes.
  It does not reach breast height.

Stem scores between 1.0 and 1.6 m:

{breast}

Stem recall by height above ground, pooled:

{height}

### 2. Woody branches: live branches are called woody

- Recall is {woody_r:.2f}, but precision is {woody_p:.2f}. {fw_live:.0f} % of all "woody" predictions are live branches.
- Half of these errors come from one collection, TUWIEN. It was scanned leaf-off. A live branch without leaves looks like a bare branch.
  Woody IoU there is only 0.09.
- RMIT has the same problem: 47 % of its live branches are called woody. It has the lowest point density. This is a possible reason, but I did not test it.
- Woody branches are rare (7 % of the validation voxels). The balanced training sample makes the model choose rare classes more often.
  This increases recall and decreases precision.

### 3. Stem against woody branches (the confusion we expected)

- It exists: {sw:.0f} % of the stem is called woody, and {ws:.0f} % of the woody branches are called stem.
- Both are bare wood. A branch near the trunk has a similar shape at a 5 cm voxel size.
- The number of voxels is smaller than for the two live-branch errors above.

## Which features matter

Permutation importance: shuffle one group of features and measure the drop in mIoU. A large drop means that the model needs it.
(Unsmoothed model, 60,000 voxels per collection, base mIoU {imp_base:.3f}, 3 repeats.)

{imp}

The five most important single features:

{imp1}

Height above ground is by far the most important. The 15 shape features are important as a group. One shape feature alone shows little,
because the others carry the same information.

## With and without intensity

{ablation}

The difference is small. The model without intensity is safer for a new sensor, because intensity has a different scale for each scanner.

## Tuning (validation only)

{tuning}

The best and worst settings differ by only 0.01 mIoU. With one validation split, such small differences are not reliable.

Smoothing radius (selected: {radius:.2f} m):

{smooth}

The selected radius is the largest that I tried. The gain from 0.30 to 0.40 m is only 0.0004, so the curve is flat there.
For woody branches 0.20 m is best. For thin parts, a smaller radius is worth a test later.

## Limits

- One validation split, one seed. Validation has only one plot (CULS, SCION) or one block (TUWIEN, RMIT) per collection, and one group of two plots in NIBIO.
- Each collection is in both train and validation. Step 5 tests a country that the model has not seen.
- Scores are per voxel, not per original point.

## Data credit

FOR-instance, Puliti et al. 2023 (arXiv:2309.01279), Zenodo record 8287792, CC BY 4.0.
