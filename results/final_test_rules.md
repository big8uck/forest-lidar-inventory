# Rules for the final test run

Written and committed **before** the test run. No test score existed at this time.

1. **One run.** The frozen pipeline (Steps 2–4) runs once on the 11 official test files. Nothing is trained, tuned or changed after the scores are seen.
   Models: trained on the dev *training* plots only. The validation plots stay out of training, because a model trained with them would be a new model.
2. **Method A** uses its final setting and the trunk split. **Method B** uses its final setting, for reference.
3. **A leak in the official split.** `RMIT/test.las` and `RMIT/train.las` share identical points, with identical labels.
   43 % of the scored RMIT test points are also points of our training part. The model was trained on that part.
   So the RMIT result on the official file is too good. The pipeline stays frozen, and both of these results are reported:
   - **official file:** all test points;
   - **leak-free part:** classes without voxels closer than 1 m to a training point (1 m = largest feature radius). Trees: a true tree is left out if 10 % or more
     of its voxels are training voxels (nearest training voxel within 10 cm). A predicted tree with more than half of its voxels on left-out places is not counted as false.
4. **Headline = leak-free.** The official-file result is always next to it.
5. **TUWIEN.** No training point is within 3 m of the test file. But 21 % of the test points are also in our validation block, which helped to choose settings.
   Nothing is left out for this, but it is reported.
6. **DBH headline** without TUWIEN (its field DBH does not fit the scan), with TUWIEN next to it. This was decided in Step 4.
7. Test trees are scored as they are in the official files. The parts of trees that the file border cuts off are not known.
8. The figure shows the first NIBIO test plot (plot 1), chosen now.
