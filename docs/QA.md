# 25 questions and answers

Short answers to say aloud. Each answer names the file to look at. Words are explained in the [word list of the story](STORY.md#short-word-list).

## The project

**1. What is this project, in short?**
I find single trees in drone laser scans, measure them, and find the same trees again in a second scan. With two plane scans from Eden in Australia, I also measured real change after the Black Summer fire and found the same tree tops again after 4.4 years. In both parts, I report a change only when it is larger than the normal error.
→ [OVERVIEW.md](OVERVIEW.md)

**2. Why must it be the same trees or the same place?**
Recovery is a change, and a change needs two measurements of the same thing. If the position is wrong by 3 metres in a dense forest, I measure the neighbour tree. Then a difference tells me nothing about growth or damage.
→ [STORY.md](STORY.md), sections 1 and 2

**3. What is your own work, and what did you take from others?**
The neural network design, the Random Forest and the basic circle and path methods are known methods. My project joins them into one chain, with rules fixed in advance and errors measured at each step. I used an AI coding assistant, and the commit messages say so.
→ [README.md](../README.md), "How it works" and "Credits"

**4. Why did you use two different data sets?**
The drone scans are dense and people marked each tree by hand, so I can check my results. But they show no fire. The Eden scans show a real fire, but the 2018 scan is so sparse that it shows no trunks, only the tops of larger trees.
→ [data summary](../results/data_summary.md), [fire data check](../results/fire/data_check.md)

## The methods

**5. How does the program find a single tree?**
It looks at trunk points between 1 and 3 metres above the ground, because trunks stand apart there and crowns touch higher up. Each group of trunk points starts one tree. Every other point then joins the trunk with the cheapest path through the cloud.
→ [ONE_TREE.md](ONE_TREE.md), [trees.py](../src/trees.py)

**6. How do you measure a trunk diameter?**
I take the trunk points between 1.0 and 1.6 metres and fit circles in five thin slices. The middle value is the diameter at breast height, called DBH. A circle must pass checks, for example that the points cover at least a quarter of the way round.
→ [circles.py](../src/circles.py), [measurements](../results/measurements.md)

**7. Why a neural network, when you already had a Random Forest?**
I wanted to know if better point labels give better trees. On the test plots, tree finding improved from F1 0.73 to 0.83, where 1 is perfect. The typical error of the trunk diameter stayed at 2.3 cm, so the labels were not the main problem there.
→ [PTv3 test](../results/dl_final_test.md)

**8. What is the "smallest detectable change"?**
I compared two scans of the same day, when no tree had changed, so every difference is an error. About 95 % of the differences are smaller than the limit (apart from a small shared error). For the trunk diameter it is 12 cm for one tree and 1.7 cm for the mean of 50 trees.
→ [repeat.py](../src/repeat.py), [localisation report](../results/localisation.md)

**9. How did you put the two Eden scans on top of each other?**
I applied the official change between the two Australian map systems, but 1.1 to 1.8 metres were still left. Hills do not move, so I used the shape of the ground to calculate the rest for each flight line. Ground heights on flat, unburnt land then agreed to about 5 cm.
→ [preparation](../results/fire/preparation.md), [ONE_CELL.md](ONE_CELL.md)

**10. Why did you throw away most of the 2022 points?**
The 2022 scan is many times denser than the 2018 scan, and more points can look like more forest. So I kept 160 laser pulses in each cell of both scans, with 10 random selections. Without thinning, the result is almost the same, so this choice did not create the effect.
→ [metrics.py](../src/fire/metrics.py), [change report](../results/fire/change.md), section 5

## The results

**11. How good is the tree finding on data that the program never saw?**
On 11 closed test plots it found 249 of 298 trees, with 54 false trees. I froze the method first and opened the test data once for each model. I also left out places where the official test file shares points with the training file.
→ [PTv3 test](../results/dl_final_test.md), [test rules](../results/dl_final_test_rules.md)

**12. What did you find at Eden?**
The stronger the fire on the official map, the more tree canopy is gone. Canopy cover fell by 4 points after low, 18 after moderate, 34 after high and 53 after extreme fire. The order is also the same inside two separate squares.
→ [change report](../results/fire/change.md)

**13. Is the forest recovering?**
After high and extreme fire, the plant layer between 0.5 and 4 metres is much fuller than before, which fits regrowth. The tree canopy is still much thinner 2.5 years after the fire. I have no scan from right after the fire, so I cannot say how much has already grown back.
→ [change report](../results/fire/change.md), section 2

**14. Which changes of single trees can you detect?**
In a synthetic test, the program noticed 105 of 106 removed trees. It noticed 73 % of the trees that lost 90 % of their live-branch points, but almost none that lost 30 or 60 %. These were changes that I made in the data, not real fire damage.
→ [synthetic changes](../results/change_detection.md)

## The limits

**15. What is the weakest part?**
The trunk diameter. The typical error on the test plots is 2.3 cm, but a few completely wrong circles raise the RMSE to 9.4 cm. One 32 cm trunk was measured as 135 cm, so a check for impossible circles is the next step.
→ [PTv3 test](../results/dl_final_test.md)

**16. Can you measure how much a tree grew?**
For the trunk: not for one tree and one year, because eucalypts grow about 0.2 to 0.6 cm per year and my limit is 12 cm. For the height: yes for groups, because unburnt trees at Eden grew about 0.9 m in 4.4 years. Part of that may come from the two different scanners, so the differences between groups are safer than the rate.
→ [STORY.md](STORY.md), sections 5 and 8

**17. How do you know that the fire caused the change at Eden?**
I subtracted the change of unburnt forest nearby, seen by the same two scans, and the loss gets larger with each step of fire severity. No harvest is on record there between the scans. But the unburnt forest is young and the harvest record is incomplete, so this is strong evidence and not proof for each cell.
→ [rules](../results/fire/rules.md), [change report](../results/fire/change.md), section 6

**18. Does it work in other forests?**
I trained the Random Forest without one region and tested it there. Tree finding stayed about the same, and the point labels lost a little. But results differ a lot between forests: sparse scans and forest scanned without leaves are hard.
→ [new regions](../results/cross_region.md)

## Why not something else?

**19. Why not simply use better GPS?**
You can, with a survey receiver and 15 minutes or more at each point. Fast and cheap GPS under trees can be wrong by metres, and in my simulation an error of 2–5 m gave the wrong tree in 86–92 % of cases in dense forest. Trunk matching needs no extra device, and the two work well together.
→ [localisation report](../results/localisation.md), [STORY.md](STORY.md), section 2

**20. Why not find trees from the tops, with a canopy height map?**
I tested that standard method too. On the test plots it reached F1 0.56, and the trunk method with the same labels reached 0.73. A height map sees only the top surface, so it misses small trees below large ones.
→ [final test](../results/final_test.md)

**21. Could you follow single trees at Eden?**
Yes, but only the tops of larger trees, because trunks are not visible at 1–2 points per square metre. I found 37 % of the tops again in unburnt forest, and two copies of the same scan repeat only 41 %. Those trees grew about 0.9 m in 4.4 years, but one single tree needs 1.0 m before it is more than noise.
→ [tracking report](../results/fire/tracking.md), [ONE_TRACKED_TREE.md](ONE_TRACKED_TREE.md)

**22. Why use laser scans, when satellites already map fire severity?**
Satellite images mostly show the forest from above, as colour. The laser also measures height and sees plants below the crowns, so I can separate lost canopy from new low plants. I use the satellite map as a separate check, not as my own result.
→ [change report](../results/fire/change.md)

## Robotics and localisation

**23. How does the program find its place without GPS?**
Three trunks make a triangle, and its side lengths stay the same when the scan is moved or turned. The program finds equal triangles on the map, tries each suggested place, and counts how many trunks fit. The best place wins, and a fine step (ICP) then reduces the error to about 4 cm.
→ [localise.py](../src/localise.py)

**24. How is this related to robots?**
A robot without GPS has the same task: find landmarks, match them to a map, and calculate position and direction. Roboticists call this global localisation, because no starting position is needed. I did not build a live robot system: my map is made first, and each scan is matched once.
→ [localisation report](../results/localisation.md)

**25. What happens when landmarks are missing or look alike?**
With 80 % of the trees removed, the place was still found every time. When too few trunks fit, or two places fit almost equally well, the program says "I do not know", and it never chose a wrong place in 10,800 trials. But these were six small plots, and large plantations with regular rows are still to be tested.
→ [localisation report](../results/localisation.md), [localisation.json](../results/localisation.json)
