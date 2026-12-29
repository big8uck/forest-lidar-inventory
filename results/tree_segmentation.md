# Individual tree segmentation (Step 3)

Tables written by `src/report_trees.py` from `results/tree_runs.json`. Text template: `src/tree_segmentation_template.md`.

**Task.** Give each tree voxel a tree number, so that every tree can be measured on its own.
**All scores are on validation data** (147 trees on 6 plots). The test files stay closed.

## Main findings

1. **Method A (trunk seeds) is clearly better:** held-out F1 **0.76**, against **0.48** for Method B (height map).
2. **Small trees make the difference.** Of the 65 trees below 20 m, A finds 36 and B finds 6.
3. **Method A fails where trunks stand very close together.** It then joins two to six trunks into one tree. This is the main problem in SCION.
4. **A better path cost was the largest improvement:** held-out F1 went from 0.59 to 0.76.
5. **TUWIEN stays difficult for both methods** (F1 0.43 for A).

## Words

| word | meaning |
| --- | --- |
| Crown | The branches and leaves of one tree. |
| Canopy / understory | The layer of all crowns together / the small trees below it. |
| Canopy height model (CHM) | A map from above. Each cell has the height of its highest point. |
| Watershed | Turn the map upside down, so that each tree top is a hollow. Fill the hollows with water. Where two pools meet is the border of two crowns. |
| Seed | A starting point for one tree. Here: one trunk. |
| Merge / split | Two trees predicted as one / one tree predicted as several. |
| Precision | Of the predicted trees, the share that is a real tree. |
| Recall | Of the real trees, the share that is found. |
| F1 | One number for precision and recall together. 1 is perfect. |
| IoU | Shared voxels / all voxels of the predicted and the true tree together. |
| Held-out | The settings were chosen without the plot that is scored. |
| In-sample | The settings were chosen on the same plots that are scored. |

## The two methods

Both methods split the same voxels: those that the Step 2 model does not call ground. No labels are used.

**A. Trunk seeds.**
1. Take the voxels predicted as stem (not smoothed) between 1 and 3 m above the ground model.
2. Cluster them in x,y (DBSCAN). One cluster is one trunk, thus one seed.
3. Connect each voxel with its near neighbours. Give each voxel to the seed with the cheapest path through this network.

*Why paths, and not "the nearest trunk"?* Trees lean, and branches of one tree reach over the trunk of another. A path follows the wood.
The simple "nearest trunk" variant gives a much lower F1 (table below).

**B. Height map.** Make a CHM, take local maxima as tree tops, and separate the crowns with a watershed.

## Results

A predicted tree counts as found if its IoU with a true tree is 0.5 or more. Each tree can match only once (Hungarian matching).

| method | **held-out F1** | precision | recall | IoU of matched trees | settings tried | best in-sample F1 (too optimistic) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A: trunk seeds + paths | **0.764** | 0.820 | 0.714 | 0.823 | 256 | 0.784 |
| A with the first path cost | **0.588** | 0.640 | 0.544 | 0.807 | 32 | 0.604 |
| A variant: nearest trunk | **0.507** | 0.543 | 0.476 | 0.772 | 16 | 0.535 |
| B: height map + watershed | **0.477** | 0.636 | 0.381 | 0.795 | 40 | 0.542 |

**How to read this.** The held-out F1 is the headline. For each plot, the settings were chosen on the other five plots. The six results were then pooled.
The best in-sample F1 is too optimistic: 256 settings of Method A were tried on only 6 validation plots, so some look good by luck.

**How the settings were chosen.** I did not take the single best score. For each setting and plot, I took the gap to the best F1 on that plot.
The setting with the smallest mean gap wins. This prefers a setting that is stable across plots. I fixed this rule before I saw its scores.
With the simple rule "highest pooled F1", the held-out F1 is 0.68 (A) and 0.45 (B). The order of the methods does not change.
But the exact score of A depends on the selection rule. Read it as "about 0.7 to 0.75", not as an exact number.

The order is also not a result of tuning: the *worst* of the 256 settings of A (in-sample F1 0.64) is better than the *best* of B (0.54).

### Method A per collection (held-out)

| collection | true trees | found | false trees | precision | recall | F1 | IoU of matched trees |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CULS | 6 | 6 | 0 | 1.000 | 1.000 | 1.000 | 0.998 |
| NIBIO | 61 | 56 | 4 | 0.933 | 0.918 | 0.926 | 0.836 |
| RMIT | 5 | 5 | 0 | 1.000 | 1.000 | 1.000 | 0.952 |
| SCION | 48 | 28 | 9 | 0.757 | 0.583 | 0.659 | 0.793 |
| TUWIEN | 27 | 10 | 10 | 0.500 | 0.370 | 0.426 | 0.662 |
| **Pooled** | 147 | 105 | 23 | 0.820 | 0.714 | 0.764 | 0.823 |

### Method B per collection (held-out)

| collection | true trees | found | false trees | precision | recall | F1 | IoU of matched trees |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CULS | 6 | 6 | 0 | 1.000 | 1.000 | 1.000 | 0.993 |
| NIBIO | 61 | 24 | 3 | 0.889 | 0.393 | 0.545 | 0.801 |
| RMIT | 5 | 3 | 12 | 0.200 | 0.600 | 0.300 | 0.612 |
| SCION | 48 | 20 | 7 | 0.741 | 0.417 | 0.533 | 0.775 |
| TUWIEN | 27 | 3 | 10 | 0.231 | 0.111 | 0.150 | 0.666 |
| **Pooled** | 147 | 56 | 32 | 0.636 | 0.381 | 0.477 | 0.795 |

CULS has 6 trees and RMIT has 5. One tree changes their scores a lot.

### Recall by tree height

| tree height | true trees | found by A | found by B |
| --- | ---: | ---: | ---: |
| below 10 m | 15 | 7 (47 %) | 1 (7 %) |
| 10–15 m | 22 | 12 (55 %) | 2 (9 %) |
| 15–20 m | 28 | 17 (61 %) | 3 (11 %) |
| 20–25 m | 23 | 15 (65 %) | 4 (17 %) |
| above 25 m | 59 | 54 (92 %) | 46 (78 %) |

## Where does each method win?

| collection | both find it | only A | only B | neither |
| --- | ---: | ---: | ---: | ---: |
| CULS | 6 | 0 | 0 | 0 |
| NIBIO | 24 | 32 | 0 | 5 |
| RMIT | 3 | 2 | 0 | 0 |
| SCION | 16 | 12 | 4 | 16 |
| TUWIEN | 3 | 7 | 0 | 17 |
| **Pooled** | 52 | 53 | 4 | 38 |

- **A wins, or is equal, in every collection.** It is strongest in NIBIO. The trunks there are well scanned, and there are many small trees.
- **CULS is easy for both.** The six scored trees are tall and stand apart.
- **B finds four trees that A misses, all in SCION.** Two of them (trees 2 and 14) are in the group in the side view. Their trunks touch in the scan,
  but their tops are apart. Tops help where trunks stand close together.
- **RMIT shows that B is sensitive to its settings.** Its F1 there is 1.00 with the final setting, but 0.30 held-out.
  With only 5 trees, this is a weak result in both directions.

![Map of true and predicted trees](figures/tree_map_NIBIO__plot_16.png)

NIBIO plot 16 from above. For B, most missed trees (red crosses) are small trees below or between larger crowns.
The grey crowns on the right are trees at the plot edge. They are not scored. [The same map for SCION](figures/tree_map_SCION__plot_39.png).

## Where Method A fails

I checked each tree that A misses:

| collection | no seed: trunk joined to a neighbour | no seed: trunk hardly scanned | has a seed, but the crown is wrong | missed by A |
| --- | ---: | ---: | ---: | ---: |
| CULS | 0 | 0 | 0 | 0 |
| NIBIO | 1 | 0 | 4 | 5 |
| RMIT | 0 | 0 | 0 | 0 |
| SCION | 12 | 0 | 8 | 20 |
| TUWIEN | 3 | 5 | 9 | 17 |
| **Pooled** | 16 | 5 | 21 | 42 |

- **Joined trunks (merged trees).** This is the largest cause in SCION (12 of 20 misses). The trunks are visible, but they stand less than about 0.3 m apart in the scan,
  or false stem points make a bridge between them. The clustering makes one seed from several trunks.
- **Hidden trunks are rarer than expected.** We expected them to be the main problem in SCION and TUWIEN.
  In SCION, no missed tree has a hidden trunk: all have 30 or more true stem voxels at seed height. In TUWIEN, five small or thin trees have too few trunk points.
- **Wrong crown.** This is the largest cause over all collections (21 of 42 misses). The tree has its own seed, but neighbours take a part of the crown, or it takes a part of theirs. The IoU then drops below 0.5.
  This often happens to small trees that touch a large crown.
- **Small trees.** Below 10 m, A finds about half. A small error is a large share of a small tree, so its IoU drops fast.
- **TUWIEN.** Leaf-off trees with wide, crossing branches. One cluster is 3.3 m wide and contains several trunks.
  The result also depends on the settings: F1 is 0.53 with the final setting, but 0.43 held-out.

![Side view of a merge error](figures/tree_side_SCION__plot_39_A_2_14_15_48.png)

A merge error in SCION plot 39. Four trees stand in a tight group. Method A finds one seed for them, so it predicts one tree.
All four count as missed, and the merged tree counts as false.

## Where Method B fails

- **Missed small trees.** The map contains only the highest point of each cell. A small tree below a large crown is not in the map, and no setting can change this.
- **Merged crowns.** Two crowns of similar height make one smooth hill with one top. The orange crown in the NIBIO map is an example.
- **Split trees.** A wide crown with several high branches has several tops. This happens most in TUWIEN and RMIT.

## Design change: the path cost

The first version of Method A used "step length squared" as the cost of a path. The errors showed a problem in SCION:
one tree often took the whole crown of its neighbour. The likely cause is gaps in the scanned trunks. The square makes a gap very expensive,
so the path through a better-scanned neighbour is cheaper.

The new cost has two changes:
1. **A milder gap penalty:** step length to the power 1.5 instead of 2.
2. **Sideways steps cost more:** the horizontal part of a step counts 4 times. To climb the own trunk is now cheaper than to cross into a neighbour's crown.

Before and after, both held-out with the same selection rule and the same trunk settings to choose from:

| collection | before: found | false | F1 | after: found | false | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CULS | 6 | 0 | 1.000 | 6 | 0 | 1.000 |
| NIBIO | 48 | 13 | 0.787 | 56 | 4 | 0.926 |
| RMIT | 4 | 0 | 0.889 | 5 | 0 | 1.000 |
| SCION | 13 | 20 | 0.321 | 28 | 9 | 0.659 |
| TUWIEN | 9 | 12 | 0.375 | 10 | 10 | 0.426 |
| **Pooled** | 80 | 45 | 0.588 | 105 | 23 | 0.764 |

**This comparison favours the new cost.** I made the change after I looked at errors on these same plots. The held-out score cannot remove this effect.
The new cost also had more settings to choose from (256 against 32).

## Final setting for the next steps

- Method A: eps 0.3, min_samples 10, min_extent 1, power 1.5, side_cost 4, stem_cost 0.25.
- Method B: cell 0.5, sigma_m 0, min_dist_m 1.

5 of the 6 held-out rounds chose the same setting for Method A. Two values (side_cost 4, stem_cost 0.25) are at the edge of the range that I tried,
so a better value can exist outside it.

## Scoring rules

- Not scored: out-points (trees at the plot edge), unclassified voxels, and tree voxels without a treeID.
- Out-points stay in the *input*, because a real scan also contains such trees. The Step 2 model predicted their class. It was not trained on them.
- 15 true trees in RMIT and TUWIEN are not scored. The edge of the validation block cuts them (less than 90 % of their voxels are inside).
- A predicted tree with more than half of its voxels on such places is not counted as false.

## Limits

- Only 147 trees on 6 plots, and one plot or block in four of the five collections. The score can change much on other forests.
- The held-out F1 of A is probably still a little too high, because of the design change above, and because an earlier round of 96 settings and a short trial of 13 were also run on these plots.
- The Step 2 model saw other plots of the same collections in training. A new country can be harder (Step 5).

## Data credit

FOR-instance, Puliti et al. 2023 (arXiv:2309.01279), Zenodo record 8287792, CC BY 4.0.
