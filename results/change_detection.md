# Which changes can we detect? A test with synthetic changes

**Synthetic.** No tree really died, burnt or grew. I edited the laser points of a healthy forest, so that I know the truth.
Validation plots only (NIBIO 16 and 21). The test files stayed closed and all models are frozen.
The [rules](change_rules.md) and the alarm limits were committed before the first edited scan. Written by `src/report_change.py`.

## Short answer

| Change | Size | Detected | False alarms (unchanged) | Can we detect it? |
|---|---:|---:|---:|---:|
| Tree death | one whole tree | 105 of 106 (99 %) | 0.6 % | **yes** |
| Crown scorch | 30 % of the live-branch points | 1 of 45 (2.2 %) | 2.5 % | **no** |
| Crown scorch | 60 % of the live-branch points | 1 of 45 (2.2 %) | 2.3 % | **no** |
| Crown scorch | 90 % of the live-branch points | 33 of 45 (73 %) | 1.7 % | partly |
| Burnt understorey, 2 m squares | below 1 % of the low points removed | 0 of 82 (0 %) | 1.2 % | **no** |
| Burnt understorey, 2 m squares | 1–5 % of the low points removed | 4 of 56 (7.1 %) | 1.2 % | **no** |
| Burnt understorey, 2 m squares | 5–10 % of the low points removed | 9 of 15 (60 %) | 1.2 % | partly |
| Burnt understorey, 2 m squares | above 10 % of the low points removed | 23 of 28 (82 %) | 1.2 % | **yes** |
| Growth, one tree | +1 cm DBH | 2 of 46 (4.3 %) | 2.3 % | **no** |
| Growth, one tree | +2 cm DBH | 3 of 46 (6.5 %) | 2.3 % | **no** |
| Growth, one tree | +5 cm DBH | 3 of 46 (6.5 %) | 2.3 % | **no** |
| Growth, one tree | +10 cm DBH | 14 of 46 (30 %) | 2.3 % | partly |

*yes = 80 % or more detected; partly = 20–80 %; no = below 20 %. This was fixed before the runs.*

- **We can see that a whole tree is gone**, almost every time and with few false alarms.
- **We can see a burnt square only where there was clearly something to burn.** Most squares in these plots have almost no bushes.
- **We can see an almost complete loss of leaves in most trees.** A loss of 60 % or less stays hidden.
- **We cannot see the growth of one tree.** A group of 30 trees shows +5 cm (98 % of the groups), but not reliably +2 cm.
  Groups of 30 trees that did not grow also give a false alarm in 11 % of the cases.

![Detection rate against the size of the change, four kinds of change](figures/change_detection_curves.png)

## How the test works

1. **Before** = visit 1 of the same-day split ([localisation.md](localisation.md)). **After** = visit 2 with one known change in the raw points.
2. The full frozen pipeline runs on each edited scan: voxels, ground, classes, trees, sizes. There are 39 edited scans.
3. Each after-scan is moved and turned at random, found again from its trunks, and its trees are matched to the map.
   It was found in all 39 scans, with an error below 4.3 cm.
4. An **alarm** means: the change is larger than the normal difference between the two unchanged visits (95 % limits).

The trees are counted in each scan, so the numbers are not from that many different trees. The 133 trees on the map are the same in each run.

## Tree death

All points of some hand-labelled trees were removed.

| Removed | Reported as missing | False alarms | True share of missing trees | Reported share |
|---|---:|---:|---:|---:|
| 5 % of the labelled trees | 15 of 15 (100 %) | 3 of 650 (0.5 %) | 2.3 % | 2.7 % |
| 10 % of the labelled trees | 30 of 30 (100 %) | 3 of 635 (0.5 %) | 4.5 % | 5.0 % |
| 20 % of the labelled trees | 60 of 61 (98 %) | 5 of 604 (0.8 %) | 9.2 % | 9.8 % |

The true share is below 5, 10 and 20 %, because trees without a hand label (mostly at the edge) also stand on the map but were never removed.
One removed tree was not reported: another, much shorter tree stands within 0.5 m and took its place. Its height alarm did fire (−26 m).

![Example: map with alarms, and a slice through the plot before and after](figures/change_example.png)

*Example, plot 16: 8 trees removed, 8 reported as missing, 1 false alarm. Red triangles show where the removed trees stood.*

**Limit:** a tree that dies usually stays standing for some time. This test is about a tree that is **gone**.

## Crown scorch

A random part of the live-branch points was removed in one third of the trees.

| Removed (truth) | Estimated loss, median | Middle half of the trees | Detected by leaf count | by crown width | by height | False alarms, leaf count |
|---|---:|---:|---:|---:|---:|---:|
| 30 % | 23 % | 15 to 40 % | 2.2 % | 2.2 % | 4.4 % | 2.5 % |
| 60 % | 54 % | 46 to 67 % | 2.2 % | 2.2 % | 2.2 % | 2.3 % |
| 90 % | 87 % | 81 to 92 % | 73 % | 11 % | 4.4 % | 1.7 % |

- **The estimate is close on average**, a little too low, and very uncertain for one tree. When nothing changed, the leaf count of a tree already varies a lot, so only a loss above about 81 % gives an alarm.
- **Crown width and height do not help.** With fewer points, a crown keeps its outline.
- The leaf count is a new, simple measure. It is not part of the frozen pipeline.

## Burnt understorey

Low vegetation more than 0.3 m above the ground was removed in one fifth of the 2 m squares.
Lower points stay, because in these plots most "low vegetation" is the ground itself.

| Share of the low points that was removed | Squares | True loss, mean (points per 100) | Estimated loss, mean | Detected |
|---|---:|---:|---:|---:|
| below 1 % | 82 | 0.4 | 0.3 | 0 % |
| 1–5 % | 56 | 2.3 | 1.6 | 7.1 % |
| 5–10 % | 15 | 7.5 | 5.0 | 60 % |
| above 10 % | 28 | 20.2 | 14.8 | 82 % |

Over all burnt squares, 36 of 181 (20 %) gave an alarm. The false alarm rate is 1.2 %.
The reason is simple: 82 of the 181 squares lost less than 1 % of their low points. There was almost nothing to burn.
The estimate is about a quarter to a third too low. One reason is arithmetic: when bushes are removed, the plants that stay become a larger share of the points that are left.

## Growth

The labelled trunk points of one third of the trees were scaled outwards.

| True growth | Trees with a DBH in both scans | Measured change, mean | SD | Effect of the edit alone, mean | median | One tree: detected | False alarms |
|---|---:|---:|---:|---:|---:|---:|---:|
| +1 cm | 40 of 46 | +0.3 cm | 5.6 cm | +0.7 cm | +1.0 cm | 4.3 % | 2.3 % |
| +2 cm | 40 of 46 | +1.0 cm | 6.0 cm | +1.4 cm | +2.0 cm | 6.5 % | 2.3 % |
| +5 cm | 39 of 46 | +3.3 cm | 6.4 cm | +3.7 cm | +4.4 cm | 6.5 % | 2.3 % |
| +10 cm | 38 of 46 | +7.5 cm | 8.9 cm | +7.7 cm | +8.9 cm | 30 % | 2.3 % |

"Effect of the edit alone" compares the edited visit 2 with the same visit 2 without the edit. So the error between two flights is not in it.
The mean is only 65–77 % of the true growth, the median is closer. In some trees the circle changes little or jumps. I did not check each tree.

**Groups.** Alarm when the mean change of N trees is above the limit for N trees:

Each number is from 5,000 random groups, drawn from the same 38–40 trees. A tree can be in a group more than once.

| True growth | 1 tree | 5 trees | 10 trees | 20 trees | 30 trees |
|---|---:|---:|---:|---:|---:|
| none (false alarms) | 2 % | 3 % | 4 % | 7 % | 11 % |
| +1 cm | 5 % | 6 % | 11 % | 19 % | 27 % |
| +2 cm | 8 % | 14 % | 22 % | 40 % | 55 % |
| +5 cm | 7 % | 38 % | 65 % | 92 % | 98 % |
| +10 cm | 37 % | 81 % | 96 % | 100 % | 100 % |

**Read the first row with care.** Groups that did not grow give an alarm in up to 11 % of the cases. The limit expects 2.5 %.
The limit uses the bias of all trees (−1.3 cm), but these hand-labelled trees had a bias near zero. So a shared error of about 1 cm is enough for a false group alarm.
This row was added after the runs. The rules did not ask for it, but without it the group result looks better than it is.

## False alarms on unchanged trees

| Alarm | Visit 2 without any change | Unchanged trees in the edited scans | Limits from the other plot |
|---|---:|---:|---:|
| Tree missing | 0.8 % | 0.8 % | – |
| Trunk diameter | 7.4 % | 8.0 % | 7.4 % |
| Height | 6.1 % | 5.7 % | 8.3 % |
| Crown width | 5.3 % | 5.3 % | 5.3 % |
| Leaves | 3.5 % | 3.2 % | 3.5 % |
| **Any of these, per tree** | 16 % | 16 % | – |

- About 5 % per alarm is expected by design. The limits come from the same trees.
- **The edits do not disturb the other trees:** the rates in the first two columns are about the same.
- With limits from the other plot, the rates stay between 3 and 8 %.
- **All alarms together:** about 16 of 100 unchanged trees get at least one alarm. For daily use, a person must check alarms, or the limits must be stricter.

## Limits

- **Removing points is not a fire.** Real scorch changes colour and crown shape. A laser would also reach deeper into an open forest. Real bark, ash and new shoots are not in this test.
- **Same day, same scanner.** With months between two scans, unchanged trees will differ more. The detection will be worse.
- **Two small spruce plots in Norway.** Not eucalypt, not Australia.
- **Trees were chosen from the hand-labelled ones.** They stand inside the plot and are easier than trees at the edge.
- Scaling a trunk keeps its shape and its number of points. Real growth is less regular.
