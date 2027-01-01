# FOR-instance data summary (Step 1)

Written by `src/inspect_data.py`. Text template: `src/data_summary_template.md`.

**How test was treated.** For test files, only the file header was read (point count, bounding box, field names).
No test points, labels or tree IDs were loaded. The tree CSV files mix dev and test trees, so only their row counts
include test. All other numbers on this page are from **dev** files.

## Main findings

1. **The data is good for the plan.** It has {n_files} LAS files ({n_dev} dev, {n_test} test) and {total_m:.0f} million points.
   Each point has a class. Almost every tree point has a tree number.
2. **RGB is not real colour. Do not use it.** It is paint from the labelling work, and it gives away the answer (section 4).
3. **Neighbouring NIBIO plots share the same points, also across dev and test.** Remove the shared parts from dev before training (section 6).
4. **There is no field-measured height.** The files give only DBH (trunk diameter). Heights must be checked against the labelled point cloud.
5. **The split file lists {n_miss} files that are not in the data** (a collection called `NIBIO2`).
6. **DBH from this data will be hard.** Many trunks have fewer than 20 points near 1.3 m (section 5).

## Forestry words

| word | meaning |
| --- | --- |
| Plot | A small measured piece of forest. NIBIO plots here are circles about 28 m wide. |
| Stem | The trunk. |
| Crown | The branches and leaves of one tree. |
| Canopy | The layer made by all the crowns together. |
| Understory | Small trees and bushes below the canopy. |
| DBH | "Diameter at breast height": trunk diameter 1.3 m above the ground. It is the standard size measure in forestry. |
| Live / woody branches | Branches with leaves or needles / bare branches. |
| Conifer / deciduous | Needle trees (spruce, pine) / trees that drop their leaves in winter. |
| Leaf-off | Scanned in winter without leaves, so the laser sees more of the trunks. |
| Terrain | The bare ground. |

## 1. Collections, plots, density

{overview}

- The scans come from Riegl laser scanners on drones, so the laser looks **down**. The points of my earlier point-cloud pipeline were closer together (about 2.4 cm).
- Density is points per m² of ground, over all heights. A forest is up to about 38 m tall, so each m² shares its points between
  ground, trunk and crown. Trunks get few points because the crowns block the laser.
- Density differs by about 17 times between NIBIO and RMIT. The robustness test of the earlier pipeline showed that raw neighbour counts fail when density changes.
- RMIT and TUWIEN are one continuous area each, cut into `train.las` (dev) and `test.las`. The others are separate plots.
- Forest types (from the paper): NIBIO = spruce forest; CULS = even-aged Scots pine; TUWIEN = mixed deciduous river forest, scanned leaf-off;
  RMIT = dry eucalypt forest; SCION = planted radiata pine.

## 2. File format and fields

- Format: LAS 1.2, uncompressed, 1 mm resolution. Read with `laspy`. The earlier data was PLY.
- Useful fields: `x y z`, `intensity`, `return_number`, `number_of_returns`, `scan_angle_rank`, `classification`, `treeID`.
- **Return number is new compared with the earlier data.** One laser pulse can hit a leaf, then a branch, then the ground. Each hit is a "return".
  This helps to separate crown from trunk and ground. The maximum is 4 to 7 returns, depending on the collection.
- `gps_time` exists only in NIBIO and TUWIEN. `point_source_id` (flight line number) has real values only in NIBIO.
- `treeSP` (NIBIO, CULS, SCION) is not documented. It looks like a species code. {species}.
  From the forest types, a likely reading is 1 = spruce, 2 = Scots pine, 3 = birch or other deciduous, 4 = radiata pine. This is a guess.

## 3. Classes

{classes}

- **Out-points** are trees and plants outside the measured plot. They were not labelled in detail. Keep them as neighbours when computing features,
  but do not train on them or score them.
- As in the earlier data, the classes are unbalanced. Live branches dominate and the stem is only about 5 % of the labelled points.
- **The ground labels are not consistent between countries:**
  - NIBIO: most "low vegetation" is only about 9 cm above the terrain, so much of it is really ground. Terrain itself is only 0.6 % of points.
  - CULS: there is no low-vegetation class. Everything low is terrain.
  - TUWIEN: "low vegetation" has a median height of about 3 m, so it is mostly bushes and small trees.
  - Suggestion for Step 2: merge terrain and low vegetation, or report scores with and without the merge. The paper also allows this merge.
- The paper warns that the live/woody branch border is rough, and that stem labels are weaker high in the tree.

**Tree labels.** `treeID` gives each tree a number. 0 means "not a tree". In dev, no ground, vegetation or out-point has a tree number.
The same number can appear in different plots, so the unique key is collection + plot + `treeID`. The earlier data had no labels for single objects.

## 4. Data problems to handle

{quirks}

- **RGB leaks the labels.** In most RGB files, stem, live branches and woody branches each have one (or nearly one) fixed colour.
  In RMIT and TUWIEN, each tree has its own colour. A model with RGB would look excellent and be useless. Six NIBIO dev files have no RGB.
  In the earlier pipeline RGB was real colour and was a feature. `features.py` is adapted from an earlier point-cloud pipeline, so RGB was removed from it.
- **Intensity has a different scale in each collection.** Rescale it per collection, or leave it out, especially for the cross-region test.
- **Exact duplicate points:** RMIT and TUWIEN store about one point in six twice, with the same label. Remove the copies first. NIBIO has 0.5 %.
- **Tree points without a tree number:** some in RMIT and a few in TUWIEN. Use them for class training, but ignore them when scoring single trees.
- **SCION is already flattened.** Its ground is at height 0, so `z` is already height above ground. The other collections still have real terrain.

## 5. Field-measured trees (reference data)

- One CSV per collection: `plotID, treeID, DBH`. DBH is in **cm**. RMIT has no `plotID` column.
- The readme mentions species, height, volume and biomass "in some datasets". **None of these are in the files.**
- Link: `plotID` = the number in the file name, and `treeID` = `treeID` in the cloud. For RMIT and TUWIEN, `treeID` alone is enough.

{link}

- **The link looks right.** Within each collection, trees that are taller in the cloud also have larger field DBH (rank correlation 0.84 to 0.92; 1.0 is perfect).
- The readme says every labelled tree has a DBH. That is not true: 119 dev trees have none. They still count for tree detection, but not for DBH scores.
- CSV rows without a cloud: SCION plot 65 (20 trees) has no file. TUWIEN has a row with `treeID` 0, which means "no tree": ignore it.

{dbh}

- Heights here are rough. They use the labelled tree points and labelled terrain, and are only for exploration.
- "Near 1.3 m" is a 20 cm thick slice. With so few points, a circle fit needs a thicker slice or several slices, and some trees will have no valid fit.
  Report how many trees were measured, not only the error of the good ones.

## 6. Official split

- `data_split_metadata.csv` marks each file `dev` or `test`. The paper aimed for about 70 % / 30 % of the area.
- There is no validation set. We must take one from dev.
- **{n_miss} listed files are missing** ({miss_dev} dev, {miss_test} test), all from `NIBIO2`. The Zenodo page describes five collections, without `NIBIO2`.
  Use only files that exist.

**Overlap between neighbouring NIBIO plots.** The circles overlap at the edges, and each file keeps its own copy of the shared points.
In the dev pair plot 2 and plot 3, {share_same:.0f} % of the {share_n:,} points of plot 2 inside plot 3 are also in plot 3, to the millimetre.
{share_diff:.1f} % of them have a different class, mostly because a tree of one plot is an out-point in the next.

The same geometry holds between dev and test plots:

{leak}

- In total, {leak_pts:,} dev points in {leak_files} files lie inside a test circle, and {leak_lab:,} of them carry a real label.
- This was found from the test file headers and the dev points. It was not checked point by point, because test stays closed.
- **Suggested rule:** remove dev points inside any test circle before training. Do the same between training and validation, or keep neighbouring plots together.
- The RMIT and TUWIEN dev and test boxes also overlap. Those areas have irregular outlines, so box overlap proves nothing. This is still open.

## 7. Coordinates: is an offset needed?

**Yes, but one per collection, not one global offset.**

{coords}

- Values reach 6.7 million metres. A float32 number of that size has steps of 0.5 m, so a trunk would be destroyed.
- The earlier tiles were all on one line, so one offset worked. Here the plots are in five countries with different map systems.
  After one global offset, the values would still be above one million.
- Map systems stored in the files: NIBIO = EPSG:25832, CULS = EPSG:25833, SCION = EPSG:2193. RMIT and TUWIEN files do not state one.
  All units are metres.
- One offset per collection keeps values below a few hundred metres and keeps neighbouring NIBIO plots aligned.

## 8. Earlier pipeline data compared with forest data

| topic | earlier data | forest | effect |
| --- | --- | --- | --- |
| Format | PLY | LAS | new reader |
| Unit | 100 m strip | plot or small area | no main direction, so code for strips does not apply |
| Labels | class only | class and tree number | allows single-tree segmentation |
| RGB | real | paint from labels | never use |
| Returns | none | up to 7 per pulse | useful new features |
| Density | similar in all tiles | about 17 times difference | use ratios, not raw neighbour counts |
| Height | above a nearly flat bed | up to 38 m, on slopes | needs a ground model |
| Reference | nominal design size | field DBH per tree | real check of the measurements |

## 9. Licence

- Zenodo record 8287792 (version 1, 27 August 2023): **CC BY 4.0**. You may use, change and share the data, also commercially, if you give credit.
- The downloaded files contain **no licence text**. The Zenodo page is the only source.
- Credit: Puliti et al. (2023), *FOR-instance: a UAV laser scanning benchmark dataset for semantic and instance segmentation of individual trees*,
  doi:10.5281/zenodo.8287792, arXiv:2309.01279.

## 10. All files (headers only)

{files}
