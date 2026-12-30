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

{main}

"Test" is the leak-free headline: RMIT without the places that are also in the training file. DBH rows are without TUWIEN. Validation trees use the held-out settings.

## Classes

IoU per class, RF with its 0.40 m smoothing and PTv3 without (rule 4):

{classes}

The other way round:

{smooth}

**Trunks at breast height (1.0–1.6 m), without smoothing.** The tree and DBH steps depend on them:

{breast}

## Trees

{trees}

Of the {n} headline trees, {gained} are found only by PTv3 and {lost} only by the RF.

{plots}

## DBH against field DBH

{dbh}

**The same trees.** {S[Random Forest][1]} headline trees are measured by both models. On these, the RMSE is {S[Random Forest][3]:.1f} cm (RF) and {S[PTv3][3]:.1f} cm (PTv3),
and the median error is {S[Random Forest][5]:.1f} cm and {S[PTv3][5]:.1f} cm.

- For 124 of these 149 trees, both models give the same DBH within 1 mm. For the others, PTv3 is closer 10 times and the RF 15 times.
- Without one tree (NIBIO plot 5, tree 7), the RMSE on the same trees would be 6.8 cm (RF) and 5.1 cm (PTv3). **This is an explanation, not a result:** in a real inventory, nobody knows which value to remove.

**Errors above 20 cm** in the headline trees: {nbig[Random Forest]} for the RF and {nbig[PTv3]} for PTv3 ("–" = not measured):

{big}

## Cost

| | Random Forest | PTv3 |
| --- | --- | --- |
| Training | {rf_fit:.0f} min on a laptop CPU, after about 1 h for the hand-made features | {hours:.1f} h on a {gpu} GPU |
| Prediction of the 11 test files | not measured in the same way (needs the features first) | {cpu_min:.0f} min on the same laptop CPU |
| Size | 200 trees, 24 features | {params:.1f} M parameters |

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
