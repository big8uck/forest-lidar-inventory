# Cross-region test (Step 5)

Written by `src/report_cross.py`. Text template: `src/cross_region_template.md`.

**Question.** Does the pipeline work in a country that the model has never seen?
**Test.** For each of the five collections, the Step 2 Random Forest was trained again on the training plots of the *other four* only.
Then the frozen Steps 2–4 ran on the validation plots of the collection that was left out. Nothing was tuned.
**All scores are on validation data** ({n} trees on 6 plots). The test files stay closed.

"In-region" = the normal result, with the collection in the training data. "Cross-region" = without it.

## Main findings

1. **Finding trees transfers well.** Pooled tree F1 is {fx:.2f} cross-region and {fi:.2f} in-region. Both find {tp_i} of {n} trees. The small plus is chance, not an improvement.
2. **The classes lose a little.** Pooled mIoU goes from {mi:.2f} to {mx:.2f}. The largest loss is {drop:.2f}, in NIBIO.
3. **The forest and the scan matter more than the training region.** In-region mIoU goes from {lo:.2f} to {hi:.2f} between collections. That is a much larger difference than any cross-region loss.
4. **DBH also transfers.** Without TUWIEN: {dx[0]} measured with RMSE {dx[2]} cm, against {di[0]} with {di[2]} cm. Two very thin trees cause most of this difference.
5. **Why it works:** steps 3 and 4 start from the lower trunk. The model finds trunks at breast height almost equally well in a new region.

![Scores in-region and cross-region](figures/cross_region.png)

## Results side by side

### Classes

{seg}

IoU per class, in-region → cross-region:

{cls}

### Trees

Method A with the trunk split. Same settings in both columns.

{trees}

"Gained" and "lost" count the trees that only one of the two versions finds.

### DBH against field DBH

{dbh}

RMIT has no row, because none of its 5 scored trees has a field DBH. The TUWIEN field values do not fit the scan (see [measurements.md](measurements.md)), so its error is not a fair test.

The two halves of this table contain different trees. The next table uses only trees that both versions measure:

{same}

## Facts about the collections

{facts}

- Points per m² and trunk points are from the validation plots, without the trees at the plot edge.
- "Share of the normal training sample" shows how much the in-region model learned from this collection. The sample has the same number of voxels per class, but not per collection.
- Trunk points per tree are the true stem points. They depend on the density, the trunk size and how much the crowns hide.

## Which collections transfer, and why?

**CULS (Scots pine): transfers almost fully.** The trees are tall, stand apart, and have bare lower trunks with many points. A trunk like this looks the same in every country.
But there are only 6 trees, so a tree F1 of 1.00 is weak evidence.

**SCION (radiata pine): transfers almost fully, but the scores were already low.** The mIoU changes by less than 0.01. The problem in SCION is not the region.
The trees stand close together and have few trunk points. The stem IoU is only {D[SCION][in][stem]:.2f}, also with local training plots.
Two thin trees (field DBH 8 cm) are new in the cross-region result. They are measured as 24 and 40 cm, and this makes the DBH error larger.

**NIBIO (spruce): the largest class loss, but no tree loss.** NIBIO gives {nib:.0f} % of the normal training sample, and it is the only spruce forest. Without it, the training sample has the same size, but it loses its main source.
The loss is mainly in the crown: more live branches are called woody ({lw[NIBIO][0]:.0f} % → {lw[NIBIO][1]:.0f} %), more woody branches are called stem, and more stem is called live branches.
The trunks at breast height are still found, because the scan is dense. So the tree and DBH results stay the same.

**RMIT (eucalypt): the classes transfer badly.** This is the sparsest scan, and the only eucalypt forest. Its crowns are open and thin.
A likely reason: the model learned from the other four that sparse branches are bare wood. {lw[RMIT][1]:.0f} % of the live branches are called woody (in-region: {lw[RMIT][0]:.0f} %).
The four real trees are still found. The one lost tree is only 3 m high and has 134 voxels. With 5 trees, one tree changes F1 from 1.00 to 0.89.

**TUWIEN (leaf-off): weak everywhere, and the trees become weaker.** F1 goes from {D[TUWIEN][in][f1]:.2f} to {D[TUWIEN][cross][f1]:.2f} (two trees fewer).
With the final Method A setting, the drop is larger: {D[TUWIEN][final][0]:.2f} to {D[TUWIEN][final][1]:.2f}. So this result depends on the settings.
The model finds fewer stem points at breast height here than elsewhere, with or without local training plots. Crossing bare branches look like trunks.
The mIoU goes *up* a little. Without TUWIEN in training, fewer live branches are called woody ({lw[TUWIEN][0]:.0f} % → {lw[TUWIEN][1]:.0f} %).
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
