# Deep learning against the Random Forest (Step 7, validation)

Written by `src/evaluate_dl.py`. Validation plots only (147 trees on 6 plots). The test files were not used.

Both models give each 5 cm voxel one of four classes. Then the **same frozen Steps 3–4** find and measure the trees.

| metric | Random Forest | PTv3 | PTv3 − RF |
| --- | ---: | ---: | ---: |
| **mIoU** (4 classes) | 0.651 | 0.762 | +0.111 |
| IoU Ground | 0.990 | 0.987 | -0.003 |
| IoU Stem | 0.427 | 0.575 | +0.147 |
| IoU Live branches | 0.814 | 0.914 | +0.100 |
| IoU Woody branches | 0.372 | 0.572 | +0.200 |
| Stem recall at 1.0–1.6 m | 0.975 | 0.984 | +0.009 |
| Stem precision at 1.0–1.6 m | 0.946 | 0.961 | +0.015 |
| **Tree F1** (held-out) | 0.769 | 0.788 | +0.020 |
| Trees found | 108 of 147 | 108 of 147 |  |
| False trees | 26 | 19 |  |
| **DBH measured**, without TUWIEN | 62 of 100 (62 %) | 67 of 100 (67 %) |  |
| **DBH RMSE (cm)**, without TUWIEN | 5.8 | 6.2 | +0.4 |
| DBH bias (cm) | 1.4 | 1.9 | +0.5 |
| DBH median error (cm) | 2.5 | 2.7 | +0.1 |
| DBH measured, TUWIEN | 9 of 27 (33 %) | 11 of 27 (41 %) |  |
| DBH RMSE (cm), TUWIEN | 29.2 | 32.7 | +3.5 |

Trees and DBH use the classes without smoothing, for both models. The TUWIEN field DBH does not fit the scan (see [measurements.md](measurements.md)).

**Smoothing.** The 0.40 m smoothing is a part of the frozen Random Forest step. PTv3 is shown without it in the table above. This rule was fixed before the first PTv3 result.

|  | Random Forest | PTv3 |
| --- | ---: | ---: |
| mIoU without smoothing | 0.615 | 0.762 |
| mIoU with 0.40 m smoothing | 0.651 | 0.749 |
| Stem IoU without smoothing | 0.372 | 0.575 |
| Stem IoU with 0.40 m smoothing | 0.427 | 0.550 |

## By collection

| collection | mIoU Random Forest | mIoU PTv3 | stem IoU Random Forest | stem IoU PTv3 | stem recall 1.0–1.6 m Random Forest | stem recall 1.0–1.6 m PTv3 | stem precision 1.0–1.6 m Random Forest | stem precision 1.0–1.6 m PTv3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 0.707 | 0.793 | 0.463 | 0.600 | 0.997 | 0.997 | 0.962 | 0.975 |
| CULS | 0.793 | 0.868 | 0.825 | 0.896 | 1.000 | 1.000 | 0.995 | 0.998 |
| TUWIEN | 0.488 | 0.642 | 0.380 | 0.509 | 0.834 | 0.898 | 0.791 | 0.845 |
| RMIT | 0.522 | 0.694 | 0.398 | 0.524 | 0.995 | 0.995 | 0.979 | 0.990 |
| SCION | 0.612 | 0.688 | 0.201 | 0.366 | 0.969 | 0.985 | 0.956 | 0.958 |

### Trees (held-out setting, IoU 0.5)

| collection | true trees | found Random Forest | found PTv3 | false Random Forest | false PTv3 | F1 Random Forest | F1 PTv3 | gained | lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 61 | 56 | 57 | 5 | 4 | 0.918 | 0.934 | 2 | 1 |
| CULS | 6 | 6 | 6 | 0 | 0 | 1.000 | 1.000 | 0 | 0 |
| TUWIEN | 27 | 13 | 12 | 11 | 8 | 0.510 | 0.511 | 2 | 3 |
| RMIT | 5 | 5 | 5 | 0 | 0 | 1.000 | 1.000 | 0 | 0 |
| SCION | 48 | 28 | 28 | 10 | 7 | 0.651 | 0.675 | 3 | 3 |
| **Pooled** | 147 | 108 | 108 | 26 | 19 | 0.769 | 0.788 | 7 | 7 |

"Gained" and "lost" count the true trees that only one of the two models finds. With the final setting for all plots, F1 is 0.789 (RF) and 0.804 (PTv3).

### DBH against field DBH

| collection | measured Random Forest | measured PTv3 | bias (cm) Random Forest | bias (cm) PTv3 | RMSE (cm) Random Forest | RMSE (cm) PTv3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 42 of 46 (91 %) | 44 of 46 (96 %) | -0.6 | -0.6 | 3.7 | 3.7 |
| CULS | 6 of 6 (100 %) | 6 of 6 (100 %) | 0.6 | 0.6 | 1.3 | 1.3 |
| TUWIEN | 9 of 27 (33 %) | 11 of 27 (41 %) | -25.0 | -14.4 | 29.2 | 32.7 |
| RMIT | – | – | – | – | – | – |
| SCION | 14 of 48 (29 %) | 17 of 48 (35 %) | 7.6 | 8.8 | 10.3 | 10.7 |
| **Pooled without TUWIEN** | 62 of 100 (62 %) | 67 of 100 (67 %) | 1.4 | 1.9 | 5.8 | 6.2 |
| **Pooled, all** | 71 of 127 (56 %) | 78 of 127 (61 %) | -2.0 | -0.4 | 11.7 | 13.6 |

The two models measure different trees. On the 61 trees that both measure (without TUWIEN), the RMSE is 5.6 cm (RF) and 5.5 cm (PTv3).

## Models

- **Random Forest:** the frozen Step 2 model. 24 hand-made features, 200 trees. Without intensity, its mIoU is 0.649.
- **PTv3:** Point Transformer V3, reduced size, 10 cm grid, trained from random weights. 18.8 M parameters. Input: position, height above ground, intensity rank and four return features.
- **Training:** the same training plots, class-weighted loss, rotation, scaling, jitter and random thinning. 80 of 80 epochs of 300 steps, 8.5 h on Tesla T4.
- **Chosen epoch:** 80, the best of 16 validated epochs by validation mIoU (notebook value 0.7622, value here 0.7622).

## How to read this

- **Both scores are a little too good.** The settings of both models were chosen on these validation plots.
- **Steps 3–4 were tuned with the Random Forest classes.** This is a small advantage for the Random Forest in the tree and DBH rows.
- **The network works on a 10 cm grid.** All 5 cm voxels in one cell get the same class. With perfect predictions, this alone limits the mIoU to about 0.96 in the densest plots.
- At the cut edge of the RMIT and TUWIEN validation blocks, the Random Forest features also use points on the other side of the cut. The network does not see them.
- One training run and one seed. The set is small: a change of one or two trees is not a finding.

## Data credit

FOR-instance, Puliti et al. 2023 (arXiv:2309.01279), Zenodo record 8287792, CC BY 4.0.
