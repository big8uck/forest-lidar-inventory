# The story of this project

*A script for a talk of about ten minutes. Each part starts with the one sentence to remember. All numbers come from the reports in [`results/`](../results/).*

## In 60 seconds

After a bushfire, people want to know how the forest recovers. For this they must measure **the same trees** again and again.
But under the trees, a cheap satellite position can be wrong by metres. In a dense forest that leads to the wrong tree.

So I use **the trees themselves as landmarks**. A program finds the trunks in a laser scan and puts them on a map.
When a new scan comes, the program compares the pattern of trunks and finds the place again, like finding a place by the stars.
Then it compares the same trees. It should report a change only when the change is larger than the normal measurement error.

In my test, the place was found with an error of about **4 cm**, and **137 of 138** trees were found again.
The honest limit: the trunk diameter of one tree can differ by **12 cm** between two scans when nothing changed. So yearly growth of one tree is not visible yet.
In a test with **synthetic** changes, the program noticed 105 of 106 removed trees, but not 5 cm of growth in one tree.

**My data is not from a burnt forest, and it has no real repeat visits.** I tested the method, not the recovery of a forest.

---

## 1. The problem

> **To see change, you must come back to the same tree.**

- In the 2019–20 "Black Summer", fire affected 10.3 million hectares in southern and eastern Australia (up to the end of April 2020). Of this, 8.5 million hectares was forest [1].
- Two questions matter after a fire, and before the next one. **How does the forest recover? How much fuel is there?** "Fuel" means plants that can burn.
- Laser scans can help. Scans on the ground showed how plants near the ground and in the crowns connect, in forests that burnt in 2019–20 [2].
  Scans from the air showed the crowns of eucalypts years after a fire in 2009 [3].
- One scan shows one moment. Recovery is a **change**, so it needs the same trees at two or more times.

**LiDAR** is a laser scanner. It sends light pulses and measures how long they take to come back. The result is a cloud of millions of points in 3D.

## 2. Why localisation?

> **If the position is wrong by 3 metres, you measure the neighbour tree.**

**Localisation** means finding out where you are on a map.

- Satellite positioning (GNSS, often called GPS) is weaker under trees. The canopy blocks and reflects satellite signals, so positioning under trees is less reliable.
- One paper reports that cheap receivers with short measurements in the forest are generally wrong by more than 5 to 20 metres.
  Its own test, under tall conifers, shows that expensive survey receivers work well if they measure for 15 minutes or more at each point [4].
- So the exact statement is **not** "GPS never works in a forest". It is: **fast and cheap GPS under trees is not good enough to pick one tree.**
- A drone above the canopy has a clearer view of the sky. The problem is largest for people, robots and scanners **on the ground**.

**Why 2–5 m in my test?** The literature reports this range: even high-end receivers under dense canopy often had errors of 2–5 m [11].
Errors can also be smaller: the forest machines in that same paper had a mean error of 1.52 m. My simulation uses the 2–5 m range. I did not measure a real GPS.

In the dense spruce plots, **86–92 %** of the trees were matched to the wrong tree.
In an open pine plot, only 5 % were wrong. So localisation matters most where trees stand close together.

Trunks are good landmarks. They stay in place and form irregular patterns, which makes them useful as landmarks. I am not the first to use them:
GlobalMatch joins forest scans by trunk positions [5], TreePS finds a position from a trunk map [6], and TreeLoc++ does it for robots [7].
What I add is the full chain on one laptop, from raw points to the question "is this change real?".

## 3. The data

> **The data fits the method, not the fire.**

I used **FOR-instance** [8]: laser scans from drones in Norway, Czechia, Austria, New Zealand and Australia. People marked each tree by hand. It is free to use (CC BY 4.0).

| Good for this project | Not in this data |
|---|---|
| Each tree is marked by hand, so I can check my results | No burnt forest |
| Five countries and different forests | No real repeat visits |
| Trunk diameters measured by hand in the field | No field heights |
| Flight times are stored in the Norwegian files | Only one Australian site, and its scan is sparse |

**How I made two "visits":** two Norwegian plots were scanned in several flights on one day, with a break of about 40 minutes.
Flights before the break are visit 1. Flights after it are visit 2. They share no laser point.
The trees did not grow in 40 minutes. So **every difference is a measurement error**, and that is exactly what I wanted to measure.

## 4. The method

> **Find trunks, make a map, match the pattern, compare the same trees.**

1. **Label the points.** A neural network (Point Transformer V3) marks each point as ground, trunk, live branch or bare branch.
2. **Find the trees.** The program looks for groups of trunk points at 1–3 m height. Each group starts one tree. Every other point joins the trunk with the easiest path through the cloud.
3. **Measure.** It fits circles to the trunk at about 1.3 m. This gives the **DBH** (diameter at breast height). DBH is a standard measurement in forest inventory. It also measures height and crown width.
4. **Make the map.** One row per tree: number, position, size, and how far to trust the diameter.
5. **Find the place again.** Three trunks make a triangle. Its side lengths do not change when the scan is moved or turned.
   The program looks for the same triangle on the map, tries the suggested place, and counts how many trunks fit. The best place wins. Then it makes small corrections.
6. **Say "I do not know"** when too few trunks fit, or when two places fit almost equally well. A wrong place is worse than no place.
7. **Compare, with a limit.** First measure how much the results differ when nothing changed. Report only changes above that.

The labelling and measuring steps were finished and frozen before. I tested them once on closed test data.
On that test the program found 249 of 298 trees, with 54 false trees. The localisation work used only the validation plots, and the test files stayed closed.

## 5. The results

> **Finding the tree again works very well. Measuring its growth does not work yet.**

![The trunks of a new scan before and after the match](../results/figures/localisation_match.png)

**Finding the place**

| Test | Result |
|---|---|
| Visit 2 on the map of visit 1 | found every time, about 4 cm error |
| 80 % of the trees removed | still found every time |
| Only 5 to 8 trunks visible (4 m view) | found in 58–84 % of the trials; in the others it said "I do not know" |
| Only 10 % of the laser points | found in both Norwegian plots; not found in the sparse Australian plot (only 6 trunks left) |
| The right place is not on the map | it always said "I do not know" |

It never chose a wrong place in these tests. But these are six small plots, so this is not a proof for every forest.

**Finding the same trees:** 137 of 138 trees of visit 1 were found again. Where hand labels exist, it was the same tree in 61 of 61 pairs.

**Comparing the same trees when nothing changed**

| | Typical difference (median) | Limit for one tree | Limit for 50 trees |
|---|---:|---:|---:|
| Trunk diameter | 4.1 cm | 12 cm | 1.7 cm |
| Height | 0.07 m | 2.8 m | 0.4 m |
| Crown width | 0.16 m | 0.7 m | 0.1 m |

"Limit" is the **smallest detectable change**: a smaller difference can be noise.

- **Why is the limit smaller for a group?** Some errors are too high and some are too low. In an average they partly cancel.
- **What does not cancel?** An error that all trees share. Here visit 2 was 1.3 cm thinner on average. With this included, the limit for 50 trees is about 3 cm.
- **Why is the height limit so large when the typical difference is only 7 cm?** One tree in five differs by more than 1 m. Probably a treetop was given to the neighbour tree.

**What does it mean for growth?** Eucalypts in 2,409 Australian plots grew about 0.2–0.6 cm per year on average [9].
**My estimate:** 50 trees need about 3 to 19 years before their growth is larger than the error, and one tree needs more than 20 years.
I calculated this from the published growth rates and my measured repeatability. It was **not tested over years**.

![Differences in trunk diameter, and the smallest change for a group of trees](../results/figures/repeat_dbh.png)

## 6. What changes we can and can't detect

> **We can see that a tree is gone. We cannot see that a tree grew a little.**

**This test is synthetic.** No tree died, burnt or grew. I changed the laser points of a healthy forest myself, so I know the right answer.
It is like a fire drill: it tests the alarm, not the fire.

**How:** visit 1 is "before". In visit 2, I made one change at a time. Then the whole program ran again and compared the trees.
An alarm means that the change is larger than the normal error between two visits. I fixed these limits before I saw any result.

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

![Detection rate against the size of the change](../results/figures/change_detection_curves.png)

**What I learned**

- **A missing tree is a clear signal.** A trunk is there or it is not.
- **Thinner leaves are hard to see.** When nothing changed, the number of leaf points per tree already varies a lot. Only a very large loss is clearly more than that.
- **Crown width does not show scorch well.** A crown with fewer leaves mostly keeps its outline.
- **Growth needs a group.** The errors of single trunks are larger than the growth.
- **Groups also give false alarms.** In 11 % of the cases, 30 trees that did not grow still gave an alarm, because an error that all trees share does not cancel.
- **About 16 of 100 unchanged trees got at least one alarm** when all alarms are used together. So a person must check the alarms.

**What this test cannot tell:** dead trees usually stay standing for some time. Real fire changes bark, colour and shape. Months between two scans add more differences.

## 7. Where this can be used

> **The idea is general: use fixed objects as landmarks, and know your error before you report a change.**

- **After a fire:** go back to the same trees. Which ones are gone? Which crowns lost almost all leaves? (Tested with synthetic changes only, not on burnt forest.)
- **Fuel checks:** compare the same small areas before and after a planned burn.
- **Forest owners and carbon projects:** follow groups of trees over several years.
- **Inspection of built things:** poles, signs and beams along a route can be landmarks in the same way. The same rule holds for wear: first measure the error, then report the change.

## 8. Next steps

1. **Real repeat scans.** LiPheStream is a free dataset: 458 trees in Finland, scanned 103 times in 18 months [10]. The trunks are visible, but the scanner stood on a tower and saw each tree from one side only. So the trunk diameter will be harder to measure.
2. **Better diameters.** More laser points per trunk, and a check that refuses impossible circles. This is the weakest step today.
3. **Burnt forest in Australia.** Black bark, missing crowns and new shoots can confuse the program. It must be tested there before anyone uses it there.
4. **Larger maps and planted rows.** Regular rows look the same in many places. That is the hardest case for this method.

---

## Questions people may ask

**Is this post-fire data?** No. The forest is healthy. The fire is the reason for the work, not the content of the data.

**Did you track growth?** No. Both "visits" are from one day. I measured how large a change must be before it can be seen.

**Did you detect real changes?** No. I made the changes in the data myself. This shows which changes are large enough to see. It does not show how well this works after a real fire.

**Why not simply use better GPS?** You can, if you have a survey receiver and 15 minutes per point. Trunk matching needs no extra device and no waiting. They also work well together: GPS gives the area, the trunks give the exact tree.

**How do you know that a pair is the same tree?** People gave each tree a number. I used these numbers only to check. The matching never sees them.

**What if trees fell?** I removed up to 90 % of the trees at random. With 80 % removed, the place was still found every time. A real fire also changes the trees that stay, and I did not test that.

**Why is the diameter error so large?** At breast height most trunks have fewer than 50 laser points, and here each visit has only half of the points. A circle through few points is uncertain.

**What was hard?** To stay honest. I fixed the rules before I saw each result, opened the test data once per model, and show the errors next to the good numbers.

## Short word list

| Word | Meaning |
|---|---|
| Point cloud | Millions of 3D points from a laser scanner |
| DBH | Trunk diameter at 1.3 m above the ground |
| Crown | The branches and leaves of a tree |
| Canopy | The roof of the forest, made by all crowns |
| GNSS | Satellite positioning. GPS is one of the systems |
| Landmark | A fixed thing that helps you find your place |
| Validation data | Data to check choices during the work |
| Test data | Data that stays closed until the end |
| RMSE | A typical error that gives large mistakes more weight |
| Bias | The average error: always a bit too high or too low |

## Sources

1. ABARES, *Australia's State of the Forests*, [supporting information for Indicator 3.1b: area of forest burnt](https://www.agriculture.gov.au/node/10040).
2. Wilson, Bradstock and Bedward 2021, [Influence of fuel structure derived from terrestrial laser scanning on wildfire severity in logged forests](https://doi.org/10.1016/j.jenvman.2021.114011).
3. Karna et al. 2019, [Legacy effects of wildfires on the crown structure of fire-tolerant eucalypt trees using airborne LiDAR](https://www.mdpi.com/2072-4292/11/20/2433).
4. Strunk et al. 2025, [An examination of GNSS positioning under dense conifer forest canopy](https://research.fs.usda.gov/treesearch/68916).
5. Wang et al. 2023, [GlobalMatch: registration of forest point clouds by matching relative stem positions](https://arxiv.org/abs/2112.11121).
6. Salerno et al. 2026, [TreePS: tree-based positioning in forests](https://research.fs.usda.gov/treesearch/81324).
7. Jung et al. 2026, [TreeLoc++: LiDAR localization in forests](https://arxiv.org/abs/2603.03695).
8. Puliti et al. 2023, [FOR-instance](https://arxiv.org/abs/2309.01279), data on [Zenodo](https://zenodo.org/records/8287792), CC BY 4.0.
9. Prior and Bowman 2014, [growth of eucalypts across Australia](https://www.frontiersin.org/articles/10.3389/fpls.2014.00260/full), Table 1.
10. [LiPheStream](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11589874/), Scientific Data 2024.
11. Lopatin et al. 2025, [Integrating pre-harvest UAV scans to enhance harvester tree localization accuracy](https://doi.org/10.5194/isprs-annals-X-2-W2-2025-117-2025) ([open copy](https://jukuri.luke.fi/bitstreams/89dfb3a5-90f5-435d-aaa3-86c9d9ed18f5/download)). The 2–5 m range is in its introduction, where it cites Kaartinen et al. 2015.

My own numbers: [localisation and repeat visits](../results/localisation.md) · [synthetic changes](../results/change_detection.md) · [PTv3 test](../results/dl_final_test.md).
