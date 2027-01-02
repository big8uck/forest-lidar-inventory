# One tree, step by step

This page follows **one real tree** through the whole program: a spruce in Norway, number `NIBIO__plot_16-027` on the [tree map](../results/tree_map.csv).
It stands in a validation plot, so the neural network never trained on it.

**Why this tree?** It is a typical case, not the best one. I chose it after the results: its trunk diameter differs between two scans about as much as the middle tree of all pairs.

| Step | What we know after it |
|---|---|
| 1. Raw points | Only positions in 3D |
| 2. Class labels | Which points are trunk, branches or ground |
| 3. Trunk seed | That a tree stands here |
| 4. Tree | Which points belong to it: height 26.7 m, crown 4.5 m wide |
| 5. Trunk circle | Trunk diameter 25.6 cm (by hand: 26.4 cm) |
| 6. Second visit | It is the same tree, and how exact the measurement is |

## 1. Raw points

> **The scanner gives points, not trees.**

A drone flew over the forest and sent out laser pulses. Each echo is one point with a position. The whole plot has about 5 million points.
The picture shows a slice, 3 metres thick, with our tree in the middle. We see the tree at once. The computer sees only numbers.

![Raw points in grey](../results/figures/example_tree_1_raw.png)

## 2. Class labels

> **Each point gets one of four names.**

A neural network (Point Transformer V3) looks at each point and its neighbours. It decides: ground, trunk, live branch or bare branch.
It learned this from other plots, where people had marked the points by hand.

![The same slice, coloured by class](../results/figures/example_tree_2_classes.png)

## 3. Trunk seed

> **One group of trunk points is the start of one tree.**

Higher up, the crowns touch. Near the ground, the trunks stand apart. So the program looks only at trunk points between 1 and 3 metres height.
Seen from above, each trunk is a small round group. Each group is a **seed**: the start of one tree.

![Groups of trunk points from above](../results/figures/example_tree_3_seed.png)

## 4. The whole tree

> **Every point joins the trunk that it can reach most easily.**

From each seed, the program walks through the cloud from point to point. Large gaps and sideways steps are expensive. Steps along a trunk are cheap.
Each point joins the seed with the cheapest path. Our tree gets 130,614 points.

Now it can be measured: it is **26.7 m** high, and its crown is **4.5 m** wide.

![Our tree in blue](../results/figures/example_tree_4_tree.png)

## 5. Trunk circle and DBH

> **A circle around the trunk points gives the diameter.**

**DBH** is the trunk diameter at breast height, 1.3 m above the ground. The program takes the 87 trunk points between 1.0 and 1.6 m and fits circles in five thin slices.
The middle value is **25.6 cm**. People measured **26.4 cm** in the field, so the error is 0.8 cm.

The points do not lie exactly on the circle. The laser has small errors, the bark is rough and the trunk can lean. This is why the diameter is the weakest measurement of the project.

![Trunk points from above with the fitted circle](../results/figures/example_tree_5_circle.png)

## 6. Found again in visit 2

> **The pattern of the trunks shows which tree is which.**

The plot was scanned in several flights on one day. Flights before a break are visit 1. Flights after it are visit 2. The two visits share no laser point.
For the test, I moved visit 2 by 1.7 m and turned it by 133 degrees. The program did not know this.

It compared triangles of trunks and found the place: 82 of the 83 trunks in visit 2 fit on the map. No other place fitted.
Our tree landed **2.7 cm** from its position in visit 1. The hand labels confirm that it is the same tree.

![All trunks before and after the match](../results/figures/example_tree_6_match.png)

**Did the tree change?** The whole program ran again for each visit, with about half of the points each time.

| | Visit 1 | Visit 2 | Difference | Limit for one tree |
|---|---:|---:|---:|---:|
| Trunk diameter | 22.5 cm | 26.3 cm | 3.8 cm | 12 cm |
| Height | 26.66 m | 26.73 m | 0.07 m | 2.8 m |
| Crown width | 4.42 m | 4.45 m | 0.03 m | 0.7 m |

![The same trunk in both visits](../results/figures/example_tree_7_two_visits.png)

The diameter differs by 3.8 cm, but the tree did not grow on that day. The difference is a **measurement error**: visit 1 has only 39 trunk points, and visit 2 has 51.
It is below the limit of 12 cm, so the program correctly reports **no change**.

## What this example does not show

- It is one tree. The results for all trees are in the [localisation report](../results/localisation.md) and the [final test](../results/dl_final_test.md).
- The forest is healthy, and both visits are from the same day. It is not a real repeat visit and not a burnt forest.
- In steps 1 to 5, I used all points. In step 6, each visit has only its own flights.

**Make the pictures again:** [example_tree.py](../src/example_tree.py). All values: [example_tree.json](../results/example_tree.json).
**Data:** FOR-instance, Puliti et al. 2023, [Zenodo](https://zenodo.org/records/8287792), CC BY 4.0.
