# One tree, 4.4 years later

This page follows **one real tree** near Eden, Australia. A plane scanned it in March 2018 and again in August 2022. It stands in square A, in forest that did not burn.

**Why this tree?** The program ran 10 times, each time with other random laser pulses. This is the only unburnt tree in square A whose 2018 top was found and matched in all 10 runs.
I chose it after the results. So it is an easy tree to follow, not an average one.

| Step | What we know after it |
|---|---|
| 1. The 2018 top | A tree top, 20.6 m high |
| 2. The place | Where to look in the 2022 scan |
| 3. The 2022 top | A top 0.7 m away, 21.2 m high |
| 4. The height change | +0.6 m |
| 5. The check | Too small to be sure for one tree |

![The tree in both years](../results/fire/tracking_example.png)

## 1. The 2018 top

> **A top is a point that is higher than everything around it.**

The picture at the top left is a height map, seen from above. Each square is 1 m wide. Dark green is high. White means that no laser pulse hit this place: that is about two thirds of the map.
The blue star is higher than all points within 5.6 m. So it is a tree top. Its height above the ground is **20.6 m**.

## 2. The place

> **The pattern of all tops puts the two scans on top of each other.**

The ground had already put the scans in place. Then the program compared the pattern of about 4,800 tops in each scan of this square. It moved the 2018 tops by 11 cm.
So we know where our tree must be in 2022: inside the dashed circle of 1.5 m.

## 3. The 2022 top

> **There is one top inside the circle.**

The orange star is **0.7 m** away from the 2018 top. It is **21.2 m** high.
Why not at exactly the same place? Only a few pulses hit each crown, so the highest echo is rarely the exact tip. Crowns also move in the wind.

The side view shows how little the program sees. The coloured points are all it may use. The grey points show the dense 2022 scan, only to help us.

## 4. The height change

> **21.2 m minus 20.6 m: the tree looks 0.6 m taller.**

With other random pulses, the answer changes. The 10 runs gave between **+0.2 m and +1.0 m**. The middle value is **+0.7 m**.
All 10 runs say that the tree is taller. But they are not 10 independent proofs: every run uses the same 2018 top.

## 5. The check

> **For one tree, a change below 1.0 m can be noise.**

Two copies of the *same* 2022 scan, where nothing grew, can also differ by up to about 1.0 m at one tree. So for this tree alone I **cannot** say for sure that it grew.

For a group it is different, because random errors cancel. In one run, 1,144 trees in the unburnt part of this square were found again. The middle tree grew **0.9 m**, and we know that value to about ± 0.1 m.
Trees that were 20 to 25 m high, like ours, grew about **1.1 m**. Our tree is a little slower than that.

## What this example does not show

- Most trees are harder: in unburnt forest, one run finds 37 % of the tops again. Most of the others are missed tops, not dead trees.
- Nobody measured this tree by hand, and it has no number. "The same tree" means a top at the same place.
- The two scanners differ. Part of a small change can come from that.
- It is unburnt forest. After extreme fire, the trees found again were about 1.1 m *shorter*.

**All trees:** [tracking report](../results/fire/tracking.md). **Rules, committed first:** [tracking_rules.md](../results/fire/tracking_rules.md).
**Make the picture again:** [track_figures.py](../src/fire/track_figures.py). All values: [tracking_example.json](../results/fire/tracking_example.json).
**Data:** laser scans from NSW Spatial Services (2018) and the NSW Natural Resources Commission (2022), from [ELVIS](https://elevation.fsdf.org.au), CC BY.
