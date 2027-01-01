# FOR-instance data summary (Step 1)

Written by `src/inspect_data.py`. Text template: `src/data_summary_template.md`.

**How test was treated.** For test files, only the file header was read (point count, bounding box, field names).
No test points, labels or tree IDs were loaded. The tree CSV files mix dev and test trees, so only their row counts
include test. All other numbers on this page are from **dev** files.

## Main findings

1. **The data is good for the plan.** It has 32 LAS files (21 dev, 11 test) and 151 million points.
   Each point has a class. Almost every tree point has a tree number.
2. **RGB is not real colour. Do not use it.** It is paint from the labelling work, and it gives away the answer (section 4).
3. **Neighbouring NIBIO plots share the same points, also across dev and test.** Remove the shared parts from dev before training (section 6).
4. **There is no field-measured height.** The files give only DBH (trunk diameter). Heights must be checked against the labelled point cloud.
5. **The split file lists 50 files that are not in the data** (a collection called `NIBIO2`).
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

| collection | country | dev files | test files | dev points (M) | test points (M) | dev area (m²) | dev density (points/m²) | point spacing (cm) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NIBIO | Norway | 14 | 6 | 79.4 | 36.6 | 8,902 | 8,923 | 3.2 |
| CULS | Czech Republic | 2 | 1 | 4.9 | 3.9 | 2,127 | 2,304 | 3.1 |
| TUWIEN | Austria | 1 | 1 | 7.6 | 2.3 | 3,665 | 2,065 | 4.9 |
| RMIT | Australia | 1 | 1 | 1.5 | 0.4 | 2,834 | 523 | 5.5 |
| SCION | New Zealand | 3 | 2 | 8.4 | 6.6 | 2,052 | 4,084 | 4.3 |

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
- `treeSP` (NIBIO, CULS, SCION) is not documented. It looks like a species code. CULS: code 2 = 27 trees; NIBIO: code 1 = 330 trees, code 2 = 36 trees, code 3 = 48 trees; SCION: code 4 = 92 trees.
  From the forest types, a likely reading is 1 = spruce, 2 = Scots pine, 3 = birch or other deciduous, 4 = radiata pine. This is a guess.

## 3. Classes

| code | class | NIBIO % | CULS % | TUWIEN % | RMIT % | SCION % | all % | all, without out-points % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Unclassified | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 1 | Low vegetation | 13.8 | 0.0 | 0.8 | 4.5 | 3.7 | 11.2 | 19.3 |
| 2 | Terrain | 0.6 | 46.7 | 17.1 | 41.5 | 7.0 | 5.1 | 8.8 |
| 3 | Out-points | 47.5 | 24.3 | 21.6 | 7.7 | 21.4 | 41.7 | - |
| 4 | Stem | 2.9 | 2.3 | 2.8 | 4.3 | 2.2 | 2.8 | 4.9 |
| 5 | Live branches | 33.2 | 25.6 | 50.6 | 37.7 | 59.8 | 36.4 | 62.4 |
| 6 | Woody branches | 2.0 | 1.2 | 7.2 | 4.3 | 6.0 | 2.7 | 4.6 |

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

| collection | intensity 5 / 50 / 95 % | files with RGB | exact duplicate points % | tree points without tree ID % | low-vegetation height, median (m) | terrain height range (m) |
| --- | --- | --- | --- | --- | --- | --- |
| NIBIO | 15,876 / 24,934 / 28,521 | 8 of 14 | 0.5 | 0.0 | 0.09 | 4.3 |
| CULS | 0 / 28,474 / 39,370 | 2 of 2 | 0.0 | 0.0 | class absent | 1.8 |
| TUWIEN | 427 / 1,497 / 2,282 | 1 of 1 | 17.6 | 1.3 | 3.12 | 3.1 |
| RMIT | 0 / 28,802 / 36,765 | 1 of 1 | 15.7 | 4.8 | 0.07 | 5.6 |
| SCION | 57 / 176 / 212 | 3 of 3 | 0.0 | 0.0 | 0.06 | 0.0 |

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

| collection | rows in CSV (dev + test) | trees in dev clouds | dev trees with field DBH | dev trees without | height-DBH rank correlation |
| --- | --- | --- | --- | --- | --- |
| NIBIO | 481 | 414 | 358 | 56 | 0.86 |
| CULS | 52 | 27 | 27 | 0 | 0.84 |
| TUWIEN | 165 | 115 | 115 | 0 | 0.92 |
| RMIT | 125 | 159 | 97 | 62 | 0.85 |
| SCION | 155 | 92 | 91 | 1 | 0.85 |

- **The link looks right.** Within each collection, trees that are taller in the cloud also have larger field DBH (rank correlation 0.84 to 0.92; 1.0 is perfect).
- The readme says every labelled tree has a DBH. That is not true: 119 dev trees have none. They still count for tree detection, but not for DBH scores.
- CSV rows without a cloud: SCION plot 65 (20 trees) has no file. TUWIEN has a row with `treeID` 0, which means "no tree": ignore it.

| collection | DBH median (cm) | DBH min | DBH max | height median (m) | height min | height max | stem points near 1.3 m, median per tree | trees with < 20 such points % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NIBIO | 23.2 | 5.0 | 54.3 | 22.7 | 3.8 | 33.1 | 19 | 50.2 |
| CULS | 29.3 | 22.2 | 37.0 | 24.4 | 21.9 | 27.2 | 36 | 0.0 |
| TUWIEN | 32.5 | 10.5 | 133.0 | 16.8 | 2.5 | 37.6 | 10 | 80.9 |
| RMIT | 15.5 | 7.0 | 55.0 | 9.9 | 1.2 | 16.5 | 4 | 93.7 |
| SCION | 27.1 | 5.0 | 50.0 | 24.6 | 5.5 | 31.6 | 7 | 90.2 |

- Heights here are rough. They use the labelled tree points and labelled terrain, and are only for exploration.
- "Near 1.3 m" is a 20 cm thick slice. With so few points, a circle fit needs a thicker slice or several slices, and some trees will have no valid fit.
  Report how many trees were measured, not only the error of the good ones.

## 6. Official split

- `data_split_metadata.csv` marks each file `dev` or `test`. The paper aimed for about 70 % / 30 % of the area.
- There is no validation set. We must take one from dev.
- **50 listed files are missing** (35 dev, 15 test), all from `NIBIO2`. The Zenodo page describes five collections, without `NIBIO2`.
  Use only files that exist.

**Overlap between neighbouring NIBIO plots.** The circles overlap at the edges, and each file keeps its own copy of the shared points.
In the dev pair plot 2 and plot 3, 100 % of the 416,977 points of plot 2 inside plot 3 are also in plot 3, to the millimetre.
7.6 % of them have a different class, mostly because a tree of one plot is an out-point in the next.

The same geometry holds between dev and test plots:

| dev file | points inside a test plot | % of file | of these, labelled (not out-points) |
| --- | --- | --- | --- |
| NIBIO/plot_10_annotated.las | 175,599 | 4.3 | 23,697 |
| NIBIO/plot_16_annotated.las | 389,308 | 7.1 | 46,769 |
| NIBIO/plot_19_annotated.las | 181,471 | 2.6 | 45,185 |
| NIBIO/plot_2_annotated.las | 210,418 | 4.2 | 30,614 |
| NIBIO/plot_21_annotated.las | 189,535 | 3.2 | 47,523 |
| NIBIO/plot_4_annotated.las | 273,591 | 4.7 | 124,807 |
| NIBIO/plot_6_annotated.las | 92,624 | 2.0 | 26,254 |

- In total, 1,512,546 dev points in 7 files lie inside a test circle, and 344,849 of them carry a real label.
- This was found from the test file headers and the dev points. It was not checked point by point, because test stays closed.
- **Suggested rule:** remove dev points inside any test circle before training. Do the same between training and validation, or keep neighbouring plots together.
- The RMIT and TUWIEN dev and test boxes also overlap. Those areas have irregular outlines, so box overlap proves nothing. This is still open.

## 7. Coordinates: is an offset needed?

**Yes, but one per collection, not one global offset.**

| collection | x (from) | y (from) | z range (m) |
| --- | --- | --- | --- |
| NIBIO | 599,054 | 6,655,053 | 201 to 291 |
| CULS | 480,580 | 5,601,140 | 333 to 365 |
| TUWIEN | 527,669 | 5,340,127 | 260 to 302 |
| RMIT | 524,176 | 5,248,486 | 333 to 352 |
| SCION | 1,886,403 | 5,771,722 | -1 to 34 |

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

| file | split | points | LAS point format | size x (m) | size y (m) |
| --- | --- | --- | --- | --- | --- |
| CULS/plot_1_annotated.las | dev | 1,816,672 | 2 | 28.1 | 31.6 |
| CULS/plot_2_annotated.las | test | 3,946,098 | 2 | 34.4 | 36.3 |
| CULS/plot_3_annotated.las | dev | 3,084,916 | 2 | 34.7 | 35.4 |
| NIBIO/plot_1_annotated.las | test | 5,000,698 | 3 | 27.8 | 27.8 |
| NIBIO/plot_10_annotated.las | dev | 4,066,375 | 3 | 27.8 | 27.8 |
| NIBIO/plot_11_annotated.las | dev | 6,374,998 | 1 | 27.8 | 27.8 |
| NIBIO/plot_12_annotated.las | dev | 7,866,181 | 1 | 27.8 | 27.8 |
| NIBIO/plot_13_annotated.las | dev | 6,705,567 | 1 | 27.8 | 27.8 |
| NIBIO/plot_16_annotated.las | dev | 5,460,307 | 1 | 27.8 | 27.8 |
| NIBIO/plot_17_annotated.las | test | 6,890,118 | 1 | 27.8 | 27.8 |
| NIBIO/plot_18_annotated.las | test | 6,915,118 | 1 | 27.8 | 27.8 |
| NIBIO/plot_19_annotated.las | dev | 7,061,905 | 1 | 27.8 | 27.8 |
| NIBIO/plot_2_annotated.las | dev | 5,027,570 | 3 | 27.8 | 27.8 |
| NIBIO/plot_21_annotated.las | dev | 5,846,863 | 1 | 27.8 | 27.8 |
| NIBIO/plot_22_annotated.las | test | 6,366,607 | 1 | 27.8 | 27.8 |
| NIBIO/plot_23_annotated.las | test | 6,163,377 | 1 | 27.8 | 27.8 |
| NIBIO/plot_3_annotated.las | dev | 5,302,422 | 3 | 27.8 | 27.8 |
| NIBIO/plot_4_annotated.las | dev | 5,762,467 | 3 | 27.8 | 27.8 |
| NIBIO/plot_5_annotated.las | test | 5,223,631 | 3 | 27.8 | 27.8 |
| NIBIO/plot_6_annotated.las | dev | 4,551,358 | 3 | 27.8 | 27.8 |
| NIBIO/plot_7_annotated.las | dev | 4,943,818 | 3 | 27.8 | 27.8 |
| NIBIO/plot_8_annotated.las | dev | 5,269,942 | 3 | 27.8 | 27.8 |
| NIBIO/plot_9_annotated.las | dev | 5,195,391 | 3 | 27.8 | 27.8 |
| RMIT/test.las | test | 357,435 | 2 | 28.5 | 25.6 |
| RMIT/train.las | dev | 1,483,208 | 2 | 48.0 | 68.0 |
| SCION/plot_31_annotated.las | test | 2,977,537 | 2 | 32.2 | 32.2 |
| SCION/plot_35_annotated.las | dev | 3,184,258 | 2 | 32.2 | 32.2 |
| SCION/plot_39_annotated.las | dev | 1,884,678 | 2 | 32.2 | 32.2 |
| SCION/plot_61_annotated.las | test | 3,589,254 | 2 | 32.2 | 32.2 |
| SCION/plot_87_annotated.las | dev | 3,311,297 | 2 | 32.2 | 32.2 |
| TUWIEN/test.las | test | 2,280,049 | 3 | 33.7 | 49.5 |
| TUWIEN/train.las | dev | 7,568,844 | 3 | 85.9 | 61.0 |
