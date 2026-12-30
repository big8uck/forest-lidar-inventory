# Rules for the PTv3 test run

Written and committed **before** the run. No PTv3 test prediction and no PTv3 test score existed at this time.
The Random Forest test results already existed. They were not used to design or to choose the PTv3 model.

1. **One run.** The frozen PTv3 (epoch 80, chosen by validation mIoU) predicts the 11 official test files once. Nothing is trained, tuned or changed after the scores are seen.
   Weights: `ptv3_best.pt`, SHA-256 `1a54f30f0bf74bea2144cb5064586a9f09f777557d0b7cac1b4f4c14c866fec4`.
2. **Only the classes change.** The input is the same 5 cm voxels as in the Random Forest test run. Steps 3–4 use the same frozen code and the same final Method A setting.
3. **The prediction runs on a laptop CPU** in fp32, not on Kaggle. On the validation files, it must give the Kaggle mIoU within 0.002.
4. **Headline mIoU:** the Random Forest with its 0.40 m smoothing against PTv3 without smoothing. This is the rule from the validation comparison. Both models are also shown the other way.
   Trees and DBH use the classes without smoothing, for both models.
5. **Headline = leak-free**, with the official files next to it. RMIT is treated exactly as in [rule 3 of the first test](final_test_rules.md): both models had the same training points.
   The trunk recall and precision at 1.0–1.6 m get the same 1 m rule.
6. **DBH headline** without TUWIEN, with TUWIEN next to it. The share of measured trees always stands next to the error.
7. **Same-tree DBH:** the RMSE of both models on the headline trees that both models measure. It is always shown together with the full result.
8. **The Random Forest is not run again.** Its numbers come from the saved test run. The unsmoothed scores and the leak-free trunk scores are counted from its saved predictions.
9. **No PTv3 without intensity.** This second training was dropped before the test, because it needs another 8.5 h of GPU time. It may be done later, on validation only.
10. The result is reported as it is, also if PTv3 is not better.
