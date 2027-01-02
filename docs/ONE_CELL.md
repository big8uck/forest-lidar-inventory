# One cell, step by step

This page follows **one real piece of forest** near Eden, Australia: a cell of 20 m × 20 m in square D. It burnt in the 2019–20 Black Summer fires.
A plane scanned it in March 2018, before the fire, and in August 2022, about 2.5 years after it.

**Why this cell?** It is a typical case. I chose it after the results: of all cells with *high* fire severity in square D, it is closest to the average change.

| Step | What we know after it |
|---|---|
| 1. Points | Two clouds: 352 points and 18,360 points |
| 2. Alignment | The two scans lie on top of each other |
| 3. Thinning | Both scans have the same number of laser pulses |
| 4. Measures | Five numbers for each year |
| 5. Change | All five numbers changed more than unburnt forest does |
| 6. Severity class | The official map says: high |

## 1. The points from 2018 and 2022

> **The two scans look very different, even where the forest is the same.**

In 2018 the plane recorded 352 points in this cell, less than 1 per m². In 2022 it recorded 18,360, about 46 per m².
No single trunk is visible in 2018. So we cannot compare trees here. We compare the whole cell.

![The points of both years](../results/fire/example_cell_1_points.png)

## 2. Alignment

> **First put the two scans on top of each other.**

Hills do not move. So the ground must have the same height in both scans. This picture shows the ground around our cell: blue means that 2018 is higher, red means that 2018 is lower.

On the left, only the official change between the two map systems was made. Slopes that face opposite ways are blue and red. That pattern means: **one scan is shifted sideways.**
The program removed 0.31 m east, 1.03 m north and 5 cm in height. On the right, the strong pattern is gone.
The typical spread fell from 20 cm to 10 cm.

![Ground height difference before and after the correction](../results/fire/example_cell_2_alignment.png)

The fit is not perfect. This place is steep (26 degrees), and after the correction the 2018 ground is still about 5 cm higher here. For trees of 20 to 30 m, this is small.

## 3. Thinning

> **More points must not look like more forest.**

The program keeps **160 laser pulses** from each year and drops the rest. One pulse can give several points, and it is kept or dropped as a whole.
From now on, height means height above the ground. The same ground model is used for both years.

![Both years with 160 pulses](../results/fire/example_cell_3_thinned.png)

The choice of pulses is random. So it is made 10 times, and the average counts.

## 4. Five measures

> **Each year becomes five numbers.**

| Measure | In plain words | 2018 | 2022 |
|---|---|---:|---:|
| Canopy height | 95 % of the first echoes are lower than this | 27.7 m | 23.8 m |
| Canopy cover | Share of pulses that first hit something above 4 m | 77 % | 42 % |
| Plants 0.5–4 m | Of all echoes that came down to this layer, the share that hit something in it | 32 % | 72 % |
| Plants 4–15 m | The same for the middle layer | 36 % | 22 % |
| Plants above 15 m | The same for the top layer | 28 % | 17 % |

"First echo" is the first thing that a laser pulse hits on its way down.

## 5. The change

> **Subtract what is normal. Then ask if the rest is larger than the noise.**

Unburnt forest changed too: it grew, and the two scanners differ. In unburnt forest, canopy cover went up by about 3 points. So this is subtracted.

| Measure | Measured change | Normal change | Change of this cell | Noise limits | Real change? |
|---|---:|---:|---:|---:|---|
| Canopy height | −3.8 m | +0.5 m | **−4.3 m** | −2.3 to +1.6 m | Yes, loss |
| Canopy cover | −35 points | +3 | **−37** | −14 to +13 | Yes, loss |
| Plants 0.5–4 m | +40 | +8 | **+32** | −17 to +16 | Yes, gain |
| Plants 4–15 m | −14 | +10 | **−24** | −12 to +11 | Yes, loss |
| Plants above 15 m | −10 | +3 | **−13** | −11 to +12 | Yes, loss (just) |

"Points" are percentage points. The numbers are rounded, so a sum can look wrong by 1.

![The change of the cell against the noise limits](../results/fire/example_cell_4_change.png)

**In words:** many tree crowns are gone or thinner, and the plants near the ground are much denser. This fits a strong fire and then regrowth.

## 6. The severity class

> **A satellite map, made by other people, says the same.**

The official fire severity map puts this cell in the class **high**. That means: the tree crowns were fully scorched, and some burnt away.
The program did not use the map to calculate the change. The map is used only at the end, to sort the cells into groups.

![Square D with the example cell](../results/fire/example_cell_5_severity.png)

The same steps ran for 7,583 cells. Together they show the main result: the stronger the fire, the more canopy is gone. See the [change report](../results/fire/change.md).

## What this example does not show

- It is one cell, and I chose it because it is average. It does not prove the result. All cells together do that work.
- The second scan is about 2.5 years after the fire. Damage and regrowth are mixed.
- "Real change" means larger than the noise. It does not prove that the fire caused it in this one cell.

**Make the pictures again:** [example_cell.py](../src/fire/example_cell.py). All values: [example_cell.json](../results/fire/example_cell.json).
**Data:** laser scans from NSW Spatial Services (2018) and the NSW Natural Resources Commission (2022), from [ELVIS](https://elevation.fsdf.org.au), CC BY. Severity: [FESM 2019–20](https://data.nsw.gov.au/data/dataset/fire-extent-and-severity-mapping-fesm-2019-20), State of NSW, CC BY.
