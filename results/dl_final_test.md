# PTv3 against the Random Forest: test (Step 8)

Written by `src/report_final_dl.py`. Text template: `src/final_test_dl_template.md`.

**Question.** Does a neural network for the classes give better trees and better trunk diameters on forest plots that it has never seen?
**Test.** One run of the frozen PTv3 (epoch 80) on the 11 official test files. The [rules](dl_final_test_rules.md) were written and committed before the run.
The Random Forest (RF) numbers are from its own single run ([final_test.md](final_test.md)). Finding and measuring the trees uses the same frozen code for both.

## Main findings

1. **PTv3 labels the points much better.** The mIoU is 0.788 against 0.663. The gain is at least as large as on validation, and it is there in every collection.
2. **It also finds more trees.** The F1 is 0.829 against 0.727: 23 more trees found and 44 fewer false trees. No test file gets worse, and 9 of 11 get better.
   NIBIO plot 5 gives a large part of this, but without that plot the F1 is still 0.826 against 0.750. On validation, the gain was only 0.02.
3. **More trees get a DBH** (87 % against 78 %), because more trees are found.
4. **The DBH itself does not get more accurate.** The median error is 2.3 cm for both models. This is the bottleneck: the circle step, not the classes, limits the accuracy.
5. **On the same trees, the PTv3 RMSE is worse** (9.8 cm against 6.9 cm). One tree causes this: a circle of 135 cm for a trunk of 32 cm. The pipeline does not notice such a value.

| metric | **test, RF** | **test, PTv3** | PTv3 − RF | official files, RF | official files, PTv3 | validation, RF | validation, PTv3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **mIoU** (4 classes) | 0.663 | 0.788 | +0.125 | 0.661 | 0.787 | 0.651 | 0.762 |
| IoU Ground | 0.983 | 0.983 | -0.000 | 0.982 | 0.982 | 0.990 | 0.987 |
| IoU Stem | 0.429 | 0.606 | +0.177 | 0.429 | 0.605 | 0.427 | 0.575 |
| IoU Live branches | 0.836 | 0.934 | +0.097 | 0.835 | 0.933 | 0.814 | 0.914 |
| IoU Woody branches | 0.403 | 0.630 | +0.226 | 0.399 | 0.628 | 0.372 | 0.572 |
| Stem recall at 1.0–1.6 m | 0.972 | 0.976 | +0.004 | 0.972 | 0.976 | 0.975 | 0.984 |
| Stem precision at 1.0–1.6 m | 0.856 | 0.917 | +0.061 | 0.858 | 0.918 | 0.946 | 0.961 |
| **Tree F1** | 0.727 | 0.829 | +0.102 | 0.723 | 0.818 | 0.769 | 0.788 |
| Trees found | 226 of 298 | 249 of 298 |  | 243 of 323 | 266 of 323 | 108 of 147 | 108 of 147 |
| False trees | 98 | 54 |  | 106 | 61 | 26 | 19 |
| **DBH measured** | 154 of 197 (78 %) | 171 of 197 (87 %) |  | 159 of 214 (74 %) | 176 of 214 (82 %) | 62 of 100 (62 %) | 67 of 100 (67 %) |
| **DBH RMSE (cm)** | 11.1 | 9.4 | -1.7 | 11.6 | 9.8 | 5.8 | 6.2 |
| DBH bias (cm) | 3.1 | 2.1 | -1.0 | 3.4 | 2.4 | 1.4 | 1.9 |
| DBH median error (cm) | 2.3 | 2.3 | -0.0 | 2.6 | 2.5 | 2.5 | 2.7 |
| Trees that both models measure | 149 | 149 |  | 154 | 154 | 61 | 61 |
| **DBH RMSE (cm), the same trees** | 6.9 | 9.8 | +3.0 | 7.8 | 10.3 | 5.6 | 5.5 |
| DBH median error (cm), the same trees | 2.3 | 2.4 | +0.1 | 2.3 | 2.6 | 2.4 | 2.4 |

"Test" is the leak-free headline: RMIT without the places that are also in the training file. DBH rows are without TUWIEN. Validation trees use the held-out settings.

## Classes

IoU per class, RF with its 0.40 m smoothing and PTv3 without (rule 4):

| collection | mIoU RF | mIoU PTv3 | stem RF | stem PTv3 | live branches RF | live branches PTv3 | woody branches RF | woody branches PTv3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 0.676 | 0.801 | 0.458 | 0.632 | 0.828 | 0.932 | 0.431 | 0.656 |
| CULS | 0.769 | 0.855 | 0.733 | 0.830 | 0.946 | 0.972 | 0.401 | 0.621 |
| SCION | 0.666 | 0.751 | 0.213 | 0.406 | 0.882 | 0.936 | 0.578 | 0.671 |
| RMIT (official file) | 0.505 | 0.690 | 0.383 | 0.519 | 0.520 | 0.879 | 0.149 | 0.393 |
| RMIT (leak-free part) | 0.490 | 0.666 | 0.317 | 0.503 | 0.556 | 0.896 | 0.118 | 0.295 |
| TUWIEN | 0.522 | 0.650 | 0.438 | 0.480 | 0.645 | 0.906 | 0.121 | 0.280 |
| **Pooled, leak-free** | 0.663 | 0.788 | 0.429 | 0.606 | 0.836 | 0.934 | 0.403 | 0.630 |
| Pooled, official files | 0.661 | 0.787 | 0.429 | 0.605 | 0.835 | 0.933 | 0.399 | 0.628 |

The other way round:

| test, leak-free | Random Forest | PTv3 |
| --- | ---: | ---: |
| mIoU, no smoothing | 0.616 | 0.788 |
| mIoU, 0.40 m smoothing | 0.663 | 0.779 |
| Stem IoU, no smoothing | 0.363 | 0.606 |
| Stem IoU, 0.40 m smoothing | 0.429 | 0.587 |

**Trunks at breast height (1.0–1.6 m), without smoothing.** The tree and DBH steps depend on them:

| collection | recall RF | recall PTv3 | precision RF | precision PTv3 |
| --- | ---: | ---: | ---: | ---: |
| NIBIO | 0.974 | 0.973 | 0.872 | 0.947 |
| CULS | 1.000 | 1.000 | 0.999 | 1.000 |
| SCION | 0.994 | 0.996 | 0.950 | 0.957 |
| RMIT (official file) | 0.963 | 0.974 | 0.913 | 0.932 |
| RMIT (leak-free part) | 0.936 | 0.979 | 0.879 | 0.918 |
| TUWIEN | 0.891 | 0.943 | 0.512 | 0.573 |
| **Pooled, leak-free** | 0.972 | 0.976 | 0.856 | 0.917 |
| Pooled, official files | 0.972 | 0.976 | 0.858 | 0.918 |

## Trees

| collection | true trees | found RF | found PTv3 | false RF | false PTv3 | F1 RF | F1 PTv3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 161 | 134 | 147 | 48 | 18 | 0.781 | 0.902 |
| CULS | 20 | 20 | 20 | 0 | 0 | 1.000 | 1.000 |
| SCION | 43 | 34 | 39 | 9 | 5 | 0.791 | 0.897 |
| RMIT (official file) | 64 | 38 | 42 | 16 | 16 | 0.644 | 0.689 |
| RMIT (leak-free part) | 39 | 21 | 25 | 8 | 9 | 0.618 | 0.685 |
| TUWIEN | 35 | 17 | 18 | 33 | 22 | 0.400 | 0.480 |
| **Pooled, leak-free** | 298 | 226 | 249 | 98 | 54 | 0.727 | 0.829 |
| Pooled, official files | 323 | 243 | 266 | 106 | 61 | 0.723 | 0.818 |

Of the 298 headline trees, 31 are found only by PTv3 and 8 only by the RF.

| test file | true trees | found RF | found PTv3 | false RF | false PTv3 | F1 RF | F1 PTv3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CULS plot 2 | 20 | 20 | 20 | 0 | 0 | 1.000 | 1.000 |
| NIBIO plot 1 | 37 | 25 | 29 | 11 | 4 | 0.685 | 0.829 |
| NIBIO plot 17 | 30 | 27 | 30 | 3 | 0 | 0.900 | 1.000 |
| NIBIO plot 18 | 27 | 26 | 26 | 1 | 1 | 0.963 | 0.963 |
| NIBIO plot 22 | 20 | 16 | 18 | 4 | 4 | 0.800 | 0.857 |
| NIBIO plot 23 | 28 | 26 | 25 | 5 | 3 | 0.881 | 0.893 |
| NIBIO plot 5 | 19 | 14 | 19 | 24 | 6 | 0.491 | 0.864 |
| RMIT test | 64 | 38 | 42 | 16 | 16 | 0.644 | 0.689 |
| SCION plot 31 | 25 | 21 | 23 | 3 | 2 | 0.857 | 0.920 |
| SCION plot 61 | 18 | 13 | 16 | 6 | 3 | 0.703 | 0.865 |
| TUWIEN test | 35 | 17 | 18 | 33 | 22 | 0.400 | 0.480 |

## DBH against field DBH

| collection | measured RF | measured PTv3 | bias (cm) RF | bias (cm) PTv3 | RMSE (cm) RF | RMSE (cm) PTv3 | median error (cm) RF | median error (cm) PTv3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NIBIO | 103 of 123 (84 %) | 118 of 123 (96 %) | 2.7 | 1.8 | 12.8 | 10.6 | 1.7 | 1.8 |
| CULS | 20 of 20 (100 %) | 20 of 20 (100 %) | 2.5 | 2.5 | 3.0 | 3.0 | 2.6 | 2.6 |
| SCION | 31 of 43 (72 %) | 33 of 43 (77 %) | 4.5 | 2.8 | 8.1 | 7.2 | 5.1 | 4.9 |
| RMIT (official file) | 5 of 28 (18 %) | 5 of 28 (18 %) | 15.0 | 14.1 | 21.6 | 19.6 | 7.7 | 7.7 |
| RMIT (leak-free trees) | 0 of 11 (0 %) | 0 of 11 (0 %) | – | – | – | – | – | – |
| TUWIEN | 16 of 35 (46 %) | 18 of 35 (51 %) | -6.8 | -13.6 | 23.6 | 23.6 | 17.0 | 15.7 |
| **Headline: without TUWIEN, leak-free** | 154 of 197 (78 %) | 171 of 197 (87 %) | 3.1 | 2.1 | 11.1 | 9.4 | 2.3 | 2.3 |
| Without TUWIEN, official files | 159 of 214 (74 %) | 176 of 214 (82 %) | 3.4 | 2.4 | 11.6 | 9.8 | 2.6 | 2.5 |
| With TUWIEN, official files | 175 of 249 (70 %) | 194 of 249 (78 %) | 2.5 | 0.9 | 13.2 | 11.8 | 3.1 | 3.2 |

**The same trees.** 149 headline trees are measured by both models. On these, the RMSE is 6.9 cm (RF) and 9.8 cm (PTv3),
and the median error is 2.3 cm and 2.4 cm.

- For 124 of these 149 trees, both models give the same DBH within 1 mm. For the others, PTv3 is closer 10 times and the RF 15 times.
- Without one tree (NIBIO plot 5, tree 7), the RMSE on the same trees would be 6.8 cm (RF) and 5.1 cm (PTv3). **This is an explanation, not a result:** in a real inventory, nobody knows which value to remove.

**Errors above 20 cm** in the headline trees: 3 for the RF and 2 for PTv3 ("–" = not measured):

| test file | tree | field DBH (cm) | RF (cm) | PTv3 (cm) |
| --- | ---: | ---: | ---: | ---: |
| NIBIO plot 18 | 26 | 9.0 | 37.7 | 37.6 |
| NIBIO plot 5 | 7 | 31.9 | 42.0 | 135.0 |
| NIBIO plot 5 | 19 | 30.5 | 86.9 | 38.4 |
| NIBIO plot 5 | 20 | 19.3 | 126.8 | – |

## Cost

| | Random Forest | PTv3 |
| --- | --- | --- |
| Training | 7 min on a laptop CPU, after about 1 h for the hand-made features | 8.5 h on a Tesla T4 GPU |
| Prediction of the 11 test files | not measured in the same way (needs the features first) | 10 min on the same laptop CPU |
| Size | 200 trees, 24 features | 18.8 M parameters |

The RF prediction time is not compared, because the RF test run was interrupted and resumed.

## Where the bottleneck is

- **Trunk points at breast height were already good.** The RF finds 97 % of them, so PTv3 has little left to gain (98 %). Most of its gain is in the crown.
- **Trees:** PTv3 has fewer wrong trunk points at breast height (precision 92 % against 86 %). This probably explains part of the fewer false trees. It was not tested separately.
- **DBH:** also with perfect labels, the same circle method measures 177 of the 197 headline trees, with an RMSE of 7.2 cm and a median error of 2.4 cm ([final_test.md](final_test.md)).
  So better classes alone cannot make the typical DBH much better. The next step is a check for impossible circles, or a better circle method.

## Limits

- **One training run and one random seed** for each model. The random error of these scores was not measured.
- **Steps 3–4 were tuned with the RF classes.** This is a small advantage for the RF.
- **The PTv3 epoch was chosen on validation.** About a fifth of the TUWIEN test points are also in the validation block. This is the same for the RF settings.
- **The 1 m leak-free rule was made for the RF,** whose features look at most 1 m far. PTv3 looks further. The official and the leak-free results are close for both models.
- **No PTv3 without intensity.** It was dropped before the test because of the GPU time. For the RF, intensity adds almost nothing.
- The explanations (numbers without plot 5 or without tree 7, and the counts of closer trees) were made after the run.

## Data credit

FOR-instance, Puliti et al. 2023 (arXiv:2309.01279), Zenodo record 8287792, CC BY 4.0.
PTv3: Wu et al. 2024 (arXiv:2312.10035), with the package `point-transformer-v3` (CC BY-NC 4.0).
