# Forest LiDAR inventory: from drone scan to single trees

Finds single trees in drone laser scans of forests and measures them: **trunk diameter (DBH), height and crown width**.
It uses hand-made geometric features, a Random Forest and a path search. It runs on a laptop with 8 GB of RAM and no GPU.

![Side view of a forest plot: true classes, predicted classes and errors](results/figures/side_view_NIBIO__plot_16.png)

*A 3 m thick slice through a Norwegian spruce plot (validation data).*

**Why it matters:** a forest inventory tells owners how much wood and carbon a forest holds. Today, people measure trunks by hand.
**DBH** (diameter at breast height) is the trunk thickness 1.3 m above the ground. It is the most used number in forestry.

## Results on the test plots

The test data is 11 forest plots in five countries. The pipeline was frozen, the rules were committed, and then the test ran **once**.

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
- **All choices on training and validation data.** The test files were opened only for the leak check and the one final run.
- **The error and the share of measured trees are always shown together.** A method can look accurate when it skips the hard trees.

## Known limits

- **It does not notice a wrong circle.** A check for impossible trunk sizes is the clear next step. I did not add it after I saw the test.
- **It can cut one tree into parts.** In one Norwegian plot, all 24 false trees were pieces of real trees.
- **The Austrian field DBH does not fit the scan.** It is about 1.65 times the scanned trunk, also for very clear circles. I report this plot separately and did not correct it.
- **Heights have no field check.** The dataset has none, so heights are compared with the hand-labelled trees only.
- One model and one random seed.

## Reports

[Data](results/data_summary.md) · [Classes](results/segmentation.md) · [Tree finding](results/tree_segmentation.md) · [Measurements](results/measurements.md) ·
[New regions](results/cross_region.md) · [Test rules](results/final_test_rules.md) · [**Final test**](results/final_test.md)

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

## Credits

- **Data:** FOR-instance, Puliti et al. 2023 ([arXiv:2309.01279](https://arxiv.org/abs/2309.01279)), [Zenodo](https://zenodo.org/records/8287792), CC BY 4.0. The data is not in this repository. The figures and tables here are made from it.
- **Code:** MIT licence. Parts are adapted from my [railway LiDAR project](https://github.com/big8uck/railway-lidar-inspection).
