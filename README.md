# Forest LiDAR inventory: from drone scan to single trees

Finds single trees in drone laser scans of forests and measures them: **trunk diameter (DBH), height and crown width**.
It uses hand-made geometric features, a Random Forest and a path search. It runs on a laptop with 8 GB of RAM and no GPU.
A neural network (PTv3) was then tested in place of the Random Forest: [it finds more trees, but does not measure trunks more accurately](#deep-learning-vs-random-forest).

![Side view of a forest plot: true classes, predicted classes and errors](results/figures/side_view_NIBIO__plot_16.png)

*A 3 m thick slice through a Norwegian spruce plot (validation data).*

**Why it matters:** a forest inventory tells owners how much wood and carbon a forest holds. Today, people measure trunks by hand.
**DBH** (diameter at breast height) is the trunk thickness 1.3 m above the ground. It is the most used number in forestry.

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
- One training run and one random seed for each model. PTv3 was not trained without laser intensity, because of the GPU time.

## Reports

[Data](results/data_summary.md) · [Classes](results/segmentation.md) · [Tree finding](results/tree_segmentation.md) · [Measurements](results/measurements.md) ·
[New regions](results/cross_region.md) · [Test rules](results/final_test_rules.md) · [**Final test**](results/final_test.md) ·
[PTv3 validation](results/dl_comparison.md) · [PTv3 test rules](results/dl_final_test_rules.md) · [**PTv3 test**](results/dl_final_test.md)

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

The PTv3 test is the same two scripts with `test`, then `src/report_final_dl.py`. It also runs only once: it stops if `results/dl_final_test.json` exists.
It uses the test files that `src/final_test.py test` prepared.

## Credits

- **Data:** FOR-instance, Puliti et al. 2023 ([arXiv:2309.01279](https://arxiv.org/abs/2309.01279)), [Zenodo](https://zenodo.org/records/8287792), CC BY 4.0. The data is not in this repository. The figures and tables here are made from it.
- **PTv3:** Wu et al. 2024 ([arXiv:2312.10035](https://arxiv.org/abs/2312.10035)). The package `point-transformer-v3` is CC BY-NC 4.0 and is not in this repository.
- **Code:** MIT licence. Parts are adapted from my [railway LiDAR project](https://github.com/big8uck/railway-lidar-inspection).
