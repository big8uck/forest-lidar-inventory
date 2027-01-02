# Forest LiDAR inventory

**Finding the same trees again, with the trees themselves as landmarks.**

After a bushfire, people need to measure the **same trees** again and again: how much fuel is there, and how does the forest recover?
Under the trees, a quick satellite position can be wrong by metres. So this project uses the trunks as landmarks:

**find the trunks → make a tree map → find the place of a new scan from its trunk pattern → compare the same trees → report a change only when it is larger than the measurement error.**

![The trunks of a new scan before and after the match](results/figures/localisation_match.png)

| Question (validation plots) | Answer |
|---|---|
| Can it find the place of a second scan from trunks only? | **Yes**, with about 4 cm error, also with 80 % of the trees removed |
| Does it find the same trees again? | **137 of 138** |
| And with a GPS error of 2–5 m only? | In the two dense spruce plots, 86–92 % of the trees get matched to the wrong tree. In an open pine plot, 5 % |
| Which change in trunk diameter is more than noise? | **12 cm for one tree, 1.7 cm for the mean of 50 trees** (3 cm if all trees share an error). Yearly growth of one tree is not visible |

The GPS error is simulated. The 2–5 m range is reported in the literature for GNSS under dense canopy ([Lopatin et al. 2025](https://doi.org/10.5194/isprs-annals-X-2-W2-2025-117-2025), citing Kaartinen et al. 2015).

**What this table is not:** these drone scans show healthy forest, **not post-fire forest**, and there are **no real repeat visits**. The two "visits" are flights of the same day.
A real fire, and the same trees after 4.4 years, are in the next section, with other data.

## Real post-fire change: Black Summer, Eden NSW

**Real data, real fire.** Two plane laser scans of the same forest near Eden, Australia: March 2018 (before the 2019–20 fires) and August 2022 (after).
The logic is the same as above: **first put the two scans on top of each other, then measure the normal error, then report only larger changes.**
One part is different: the 2018 scan is too sparse to see trunks. So the ground is the first landmark here. I compare cells of 20 m, and then [single tree tops](#the-same-trees-44-years-later).

**The stronger the fire on the official severity map, the more tree canopy is gone.** Rank correlation −0.80 (−1 would be a perfect order).
The severity map comes from satellite images, so it is a separate check. The [rules](results/fire/rules.md) were committed before any change was calculated.

![Severity map and change in canopy cover in four squares](results/fire/change_maps.png)

| Fire severity | Cells | Canopy cover | Canopy height | Plants 0.5–4 m |
|---|---:|---:|---:|---:|
| Unburnt | 1,941 | 0 points | 0.0 m | 0 points |
| Low | 2,208 | −4 | −0.3 m (not clear) | +6 |
| Moderate | 1,115 | −18 | −1.3 m | +5 |
| High | 1,622 | −34 | −3.5 m | +28 |
| Extreme | 697 | **−53** | **−4.2 m** | **+34** |

*Mean change from 2018 to 2022, after subtracting the normal change of unburnt forest. Points = percentage points.
Canopy cover = share of laser pulses whose first echo is higher than 4 m. The fuller low layer fits regrowth, but does not prove it.*

![Change by severity class](results/fire/change_by_severity.png)

| Square (1 km²) | Main severity | Mean change in canopy cover | Cells with a loss above the noise |
|---|---|---:|---:|
| A (holds the control cells) | Unburnt | −1 point | 5 % |
| B | Low | −3 | 8 % |
| C | Moderate and high | −21 | 68 % |
| D | High and extreme | **−42** | **96 %** |

**Alignment:** the two scans did not fit, although I used the official change between their map systems. An offset of 1.1–1.8 m was left.
Probably one scan has a wrong map-system label. I removed the offset with the shape of the ground. Ground heights on flat, unburnt land then agree to **about 5 cm**.

**Noise test:** the limits come from unburnt cells in square A. In 360 other unburnt cells, in square B, at most 5.3 % were outside them (allowed: 10 %).

**Limits**

- The second scan is about **2.5 years after the fire**. Damage and regrowth are mixed.
- The 2018 scan is **sparse** (about 1–2 points per m²). This result is for 20 m cells: no trunks and no fuel weight.
- The **control forest is young**. Most of it grew back after harvests in 1982 and 1998, so its normal growth may not fit the older forest.
- **Scan-edge errors:** where a 2018 flight line ends, thin blue lines are visible in A and B. I found them after the calculation and did not remove them.
- **92 % of the extreme cells are in square D.** Four squares near Eden do not speak for all forests.
- The test was not fully blind: the raw files had already hinted at fewer tall and more low plants in C and D.

[Full report](results/fire/change.md) · [Alignment and preparation](results/fire/preparation.md) · [Data check](results/fire/data_check.md)

### The same trees, 4.4 years later

Then I asked the harder question: can I find **the same single trees** in both scans? Trunks are not visible in 2018, but tree tops are.
So the tops became the landmarks. The program matches the pattern of the tops, pairs each 2018 top with a 2022 top within 1.5 m, and compares the heights.

- **About 5,400 trees found again** in one run over four squares. In unburnt forest this is 37 % of the tops. Two copies of the *same* scan repeat only 41 %, so the thin scan is the limit, not the years.
- **Unburnt trees grew 0.9 m in 4.4 years** (about 0.2 m per year). A second unburnt place gives 1.1 m.
- **Checked against a growth report for the Eden forests** ([Bruskin and Horne 1990](https://www.dpird.nsw.gov.au/__data/assets/pdf_file/0007/389716/TP-53-An-Analysis-of-Growth-Data-from-Eucalypt-Stands-in-the-Coastal-Forests-of-the-Eden-Region.pdf)): stands of about 35 years grew 0.9 and 1.1 m here, and 1.1 to 1.2 m in the report.
  Stands of about 20 years grew only 0.8 and 1.1 m here, against 1.7 to 2.1 m. Older trees that were left at the harvest are a likely reason.
- **Shorter trees grew faster:** 1.9 m for trees of 10–15 m, and 0.2 m above 40 m. Two checks against a known statistical trap passed.
- **After strong fire, the trees found again are shorter.**

| Fire severity | Crown gone | Height change of the trees found again |
|---|---:|---:|
| Unburnt | 1 % | **+1.0 m** |
| Low | 3 % | +0.8 m |
| Moderate | 6 % | +0.5 m |
| High | 8 % | −0.6 m |
| Extreme | 6 % | **−1.1 m** |

![Height change against the first height, unburnt forest](results/fire/tracking_growth.png)

**Limits:** only larger canopy trees are found. One single tree must change by 1.0 m (in unburnt forest) before it is more than noise, so growth is a result for groups of trees.
"The same tree" means a top at the same place: up to 10 % of the pairs are wrong in unburnt forest, and up to 26 % after extreme fire. There are no field heights.
The two scanners differ, so part of the growth may not be real. The [rules](results/fire/tracking_rules.md) were committed first.

[Full report](results/fire/tracking.md) · [One tracked tree, step by step](docs/ONE_TRACKED_TREE.md)

### What changes we can and can't detect (synthetic test)

**Synthetic:** no tree died, burnt or grew. I edited the laser points of one visit, one change at a time, and ran the whole pipeline again.
The alarm limits come from the two unchanged visits and were [committed first](results/change_rules.md).

| Synthetic change | Can we detect it? | Detected | False alarms |
|---|---|---:|---:|
| A whole tree is gone | **Yes** | 105 of 106 | 0.6 % |
| 90 % of the live-branch points of a tree are gone | Partly | 73 % | 1.7 % |
| 30 % or 60 % of them are gone | **No** | 2 % | 2–3 % |
| Bushes burnt, where they were more than 10 % of the low points | **Yes** | 82 % | 1.2 % |
| Bushes burnt, where there were few (below 5 %) | **No** | 0–7 % | 1.2 % |
| One trunk grows by 1, 2 or 5 cm | **No** | 4–7 % | 2.3 % |
| One trunk grows by 10 cm | Partly | 30 % | 2.3 % |
| The mean of 30 trunks grows by 5 cm | **Yes**, with care | 98 % | 11 % |

The 11 % are groups of 30 trees that did not grow. With all alarms together, about 16 of 100 unchanged trees get at least one alarm.
[Full report](results/change_detection.md)

![Detection rate against the size of the change](results/figures/change_detection_curves.png)

**New here? Start with** [the project on one page](docs/OVERVIEW.md) · [one tree, step by step](docs/ONE_TREE.md) · [one burnt cell, step by step](docs/ONE_CELL.md) · [one tree after 4.4 years](docs/ONE_TRACKED_TREE.md) · [25 questions and answers](docs/QA.md)

[**The story in plain words**](docs/STORY.md) · [Localisation report](results/localisation.md) · [Tree map (CSV)](results/tree_map.csv)

## The base: from drone scan to single trees

Finds single trees in drone laser scans of forests and measures them: **trunk diameter (DBH), height and crown width**.
It uses hand-made geometric features, a Random Forest and a path search. It runs on a laptop with 8 GB of RAM and no GPU.
A neural network (PTv3) was then tested in place of the Random Forest: [it finds more trees, but does not measure trunks more accurately](#deep-learning-vs-random-forest).

![Side view of a forest plot: true classes, predicted classes and errors](results/figures/side_view_NIBIO__plot_16.png)

*A 3 m thick slice through a Norwegian spruce plot (validation data).*

**Why it matters:** a forest inventory tells owners how much wood and carbon a forest holds. Today, people measure trunks by hand.
**DBH** (diameter at breast height) is the trunk thickness 1.3 m above the ground. DBH is a standard measurement in forest inventory.

## Results on the test plots

The test data is 11 forest plots in five countries. The pipeline was frozen, the rules were committed, and then the test ran **once**.
This section is about the Random Forest pipeline.

| Question | Answer |
|---|---|
| Can it label each point? | mIoU **0.66** over ground, trunk, live branches and bare branches |
| Can it find single trees? | F1 **0.73**: 226 of 298 trees found, 98 false trees. A standard height-map method gets 0.56 |
| Can it measure the trunk? | It gives a DBH for **78 %** of the trees. RMSE **11.1 cm**, median error 2.3 cm |
| Why are these two errors so different? | 3 of 154 trees got a completely wrong circle, up to 127 cm for a 19 cm trunk |
| Does it work in a new region? | **Mostly.** Tree finding stays the same, the classes lose a little (validation data) |

mIoU is the mean overlap between prediction and truth (1 = perfect). F1 joins "how many trees are found" and "how many are real".
The DBH errors are for measured trees only, without the Austrian plot (see below).

![True and predicted trees in a test plot, from above](results/figures/tree_map_NIBIO__plot_1.png)

*Norwegian test plot 1, chosen before the run. The top row is the method of this project. The bottom row is the height-map method, which misses the small trees below the canopy.*

### By forest

| Collection | Forest | Test trees | Tree F1 | DBH measured | DBH RMSE |
|---|---|---:|---:|---:|---:|
| CULS, Czech Republic | Scots pine | 20 | 1.00 | 100 % | 3.0 cm |
| SCION, New Zealand | Planted radiata pine | 43 | 0.79 | 72 % | 8.1 cm |
| NIBIO, Norway | Spruce | 161 | 0.78 | 84 % | 12.8 cm |
| RMIT, Australia (leak-free) | Eucalypt, sparse scan | 39 | 0.62 | 0 % | – |
| TUWIEN, Austria | Scanned without leaves | 35 | 0.40 | 46 % | 23.6 cm (not a fair test) |

It works well where trees stand apart and trunks have many laser points. It is weak in sparse scans and in leaf-off forest.

## Deep learning vs Random Forest

Point Transformer V3 (PTv3) is a neural network for point clouds. Here it replaces only the point labels (step 2 below).
Finding and measuring the trees uses the same frozen code. The network was chosen on validation data, and its test also ran **once**, with [rules](results/dl_final_test_rules.md) committed first.

**Test (11 plots, leak-free)**

| | Random Forest | PTv3 |
|---|---:|---:|
| mIoU | 0.663 | **0.788** |
| Trunk IoU | 0.429 | **0.606** |
| Trunk recall / precision at 1.0–1.6 m | 0.97 / 0.86 | 0.98 / **0.92** |
| Tree F1 | 0.727 | **0.829** |
| Trees found, false trees | 226 of 298, 98 | **249** of 298, **54** |
| DBH measured | 78 % | **87 %** |
| DBH RMSE, bias | 11.1 cm, +3.1 cm | **9.4 cm**, +2.1 cm |
| DBH median error | 2.3 cm | 2.3 cm |
| DBH RMSE on the 149 trees that both measure | **6.9 cm** | 9.8 cm |

**Validation (6 plots)**

| | Random Forest | PTv3 |
|---|---:|---:|
| mIoU | 0.651 | **0.762** |
| Trunk IoU | 0.427 | **0.575** |
| Trunk recall / precision at 1.0–1.6 m | 0.98 / 0.95 | 0.98 / 0.96 |
| Tree F1 | 0.769 | **0.788** |
| Trees found, false trees | 108 of 147, 26 | 108 of 147, **19** |
| DBH measured | 62 % | **67 %** |
| DBH RMSE, bias | **5.8 cm**, +1.4 cm | 6.2 cm, +1.9 cm |
| DBH median error | **2.5 cm** | 2.7 cm |
| DBH RMSE on the 61 trees that both measure | 5.6 cm | 5.5 cm |

DBH rows are without the Austrian plot.

**The bottleneck is the trunk measurement, not the labels.**

- **Better labels gave better tree finding on the test plots** (F1 +0.10), but almost nothing on validation (+0.02).
- **They did not give a better trunk diameter.** The median error stays at 2.3 cm. Both models give the same DBH, within 1 mm, for 124 of the 149 shared trees.
- **Why:** the Random Forest already found 97 % of the trunk points at breast height. Even with perfect labels, the same circle method has a median error of 2.4 cm.
- **One wrong circle decides the RMSE.** PTv3 is worse on the shared trees because one 32 cm trunk was measured as 135 cm. A check for impossible circles is the clear next step (not tested).

**Cost:** PTv3 trained for 8.5 h on a Tesla T4 GPU. The Random Forest trained in 7 minutes on a laptop CPU, after about 1 h for its hand-made features.
PTv3 labels the 11 test plots in 10 minutes on the same laptop, without a GPU.

Details: [test](results/dl_final_test.md) · [validation](results/dl_comparison.md)

## A leak in the official test split

The official Australian test file shares points with its training file: **43 % of the scored test points are also training points.**
I found this before the test run and fixed the rules first. The headline numbers leave out the shared places, and the report shows the official-file result next to them.
Here the difference is small: mIoU 0.663 leak-free against 0.661, and tree F1 0.727 against 0.723.

## How it works

| Step | What happens | Code |
|---|---|---|
| 1. Preprocess | Remove duplicates, thin to one point per 5 cm cube, estimate the ground | [preprocess.py](src/preprocess.py), [ground.py](src/ground.py) |
| 2. Classify | 24 features per cube, Random Forest (200 trees), then smoothing within 40 cm | [features.py](src/features.py), [train_rf.py](src/train_rf.py) |
| 3. Find trees | Cluster trunk points at 1–3 m height. Each point joins the trunk with the cheapest path through the cloud | [trees.py](src/trees.py) |
| 4. Split joined trunks | Fit circles at breast height. Two good circles make two trees | [split_trunks.py](src/split_trunks.py) |
| 5. Measure | Circles in five thin slices give the DBH. Height and crown width come from the tree's points | [circles.py](src/circles.py), [measure.py](src/measure.py) |
| 6. Tree map | One row per tree: position, sizes, and how far to trust the DBH | [treemap.py](src/treemap.py) |
| 7. Localise | Match triangles of trunks, then a fine step (ICP). It says "I do not know" when the match is weak | [localise.py](src/localise.py) |
| 8. Compare | Match the same trees of two visits and measure the normal error | [revisit.py](src/revisit.py), [repeat.py](src/repeat.py) |
| 9. Detect change | Give an alarm when a change is larger than the normal error. Tested with synthetic changes | [change.py](src/change.py), [change_eval.py](src/change_eval.py) |

Steps 6–9 use the PTv3 classes (see above), because PTv3 was better on validation data.

**Choices that keep the scores honest**

- **Split by plot, not by point.** Touching plots share points, so they stay on the same side of the split.
- **No colour.** The colour in this dataset is paint from the labelling work. It gives away the answer.
- **All choices on training and validation data.** The test files were opened only for the leak check and for one final run per model.
- **The error and the share of measured trees are always shown together.** A method can look accurate when it skips the hard trees.

## Known limits

- **It does not notice a wrong circle.** A check for impossible trunk sizes is the clear next step. I did not add it after I saw the test.
- **It can cut one tree into parts.** In one Norwegian plot, all 24 false trees of the Random Forest pipeline were pieces of real trees. With PTv3, this plot has 6 false trees.
- **The Austrian field DBH does not fit the scan.** It is about 1.65 times the scanned trunk, also for very clear circles. I report this plot separately and did not correct it.
- **Heights have no field check.** The dataset has none, so heights are compared with the hand-labelled trees only.
- **Repeat visits were only simulated** with flights of one day, in two Norwegian plots. Real growth, seasons, other scanners and single burnt trees were not tested.
- **The change test for single trees is synthetic.** I removed or moved points. The real data from Eden shows cells of 20 m and the tops of larger trees, but no trunks.
- One training run and one random seed for each model. PTv3 was not trained without laser intensity, because of the GPU time.

## Reports

[Data](results/data_summary.md) · [Classes](results/segmentation.md) · [Tree finding](results/tree_segmentation.md) · [Measurements](results/measurements.md) ·
[New regions](results/cross_region.md) · [Test rules](results/final_test_rules.md) · [**Final test**](results/final_test.md) ·
[**Localisation and repeat visits**](results/localisation.md) · [Change rules](results/change_rules.md) · [**Synthetic changes**](results/change_detection.md) · [PTv3 validation](results/dl_comparison.md) · [PTv3 test rules](results/dl_final_test_rules.md) · [**PTv3 test**](results/dl_final_test.md) ·
[Fire: data check](results/fire/data_check.md) · [Fire: rules](results/fire/rules.md) · [Fire: preparation](results/fire/preparation.md) · [**Fire: real change**](results/fire/change.md) · [Fire: tracking rules](results/fire/tracking_rules.md) · [**Fire: the same trees**](results/fire/tracking.md)

## Run it

Python 3.11. Download [FOR-instance](https://zenodo.org/records/8287792) and unpack it to `data/raw/FORinstance_dataset/`.

```bash
python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt
# Classes (about 2.5 h)
for s in split preprocess features train_rf diagnose render report_segmentation; do .venv/bin/python src/$s.py; done
# Trees and measurements
for s in tree_input run_trees report_trees raw_points tune_circles split_trunks measure report_measurements; do .venv/bin/python src/$s.py; done
# New regions (about 1 h)
for s in collection_facts cross_region report_cross; do .venv/bin/python src/$s.py; done
```

The final test is `src/final_test.py test`. It stops if `results/final_test.json` exists, because the test runs only once.

**PTv3** (after the steps above):

1. Run `src/export_kaggle.py`. Upload the files in `kaggle_data/` to Kaggle as a dataset.
2. Train with [the notebook](kaggle/ptv3_forest.ipynb) (8.5 h on a T4). Its first cell explains how.
3. Unzip `dl_predictions.zip` into `kaggle_data/dl_predictions/`. Put `ptv3_best.pt` in `kaggle_data/`.
4. Compare on validation, then check the prediction on your own computer:

```bash
.venv/bin/python src/cross_region.py check && .venv/bin/python src/evaluate_dl.py
# PyTorch has its own environment
python3.11 -m venv .venv-dl && .venv-dl/bin/pip install -r requirements-dl.txt
.venv-dl/bin/pip install --no-deps point-transformer-v3==0.1.2
.venv-dl/bin/python src/predict_dl.py check && .venv/bin/python src/final_test_dl.py check
```

**Tree map, localisation and repeat visits** (validation plots, after the PTv3 steps above; about 45 min):

```bash
for s in treemap revisit localise repeat report_localisation; do .venv/bin/python src/$s.py; done
```

**Synthetic changes** (after that; about 1.5 h):

```bash
.venv/bin/python src/change.py base && .venv/bin/python src/change_eval.py limits   # the limits first
.venv/bin/python src/change.py all && .venv/bin/python src/change_eval.py score && .venv/bin/python src/report_change.py
```

**Real post-fire change** (separate data and code in [src/fire/](src/fire/)): order the 19 files as in the [data check](results/fire/data_check.md) and put them in `data/fire/raw/`.
Then run the commands at the end of [preparation.md](results/fire/preparation.md), [change.md](results/fire/change.md) and [tracking.md](results/fire/tracking.md).

The PTv3 test is `predict_dl.py` and `final_test_dl.py` with `test`, then `src/report_final_dl.py`. It also runs only once: it stops if `results/dl_final_test.json` exists.
It uses the test files that `src/final_test.py test` prepared.

## Credits

- **Data:** FOR-instance, Puliti et al. 2023 ([arXiv:2309.01279](https://arxiv.org/abs/2309.01279)), [Zenodo](https://zenodo.org/records/8287792), CC BY 4.0. The data is not in this repository. The figures and tables are made from it, except in the Eden section.
- **Eden laser scans:** NSW Spatial Services (2018) and NSW Natural Resources Commission (2022), from [ELVIS](https://elevation.fsdf.org.au), CC BY. Changed by this project: moved, thinned and averaged over cells. Not in this repository.
- **Fire severity:** [FESM 2019–20](https://data.nsw.gov.au/data/dataset/fire-extent-and-severity-mapping-fesm-2019-20), State of NSW, CC BY. Changed by this project: averaged to 20 m cells.
- **Harvest history:** [Forestry Corporation of NSW](https://services2.arcgis.com/iCBB4zKDwkw2iwDD/arcgis/rest/services/HFDHarvestHistory/FeatureServer). Cited only. I found no licence, so its records are not copied here.
- **PTv3:** Wu et al. 2024 ([arXiv:2312.10035](https://arxiv.org/abs/2312.10035)). The package `point-transformer-v3` is CC BY-NC 4.0 and is not in this repository.
- **Code:** MIT licence. Parts are adapted from an earlier project of mine.
