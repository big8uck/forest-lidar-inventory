# Synthetic change detection: rules fixed before the runs

Committed before any edited scan was made. Nothing here may change after the first result.

**Data.** NIBIO validation plots 16 and 21, with the same two same-day visits as in [localisation.md](localisation.md). The test files stay closed. All models and settings are frozen.
**Before** = visit 1. **After** = visit 2 with one change made in the raw points. The change is **synthetic**: no tree really died, burnt or grew.

## The changes

The hand labels are used only to make the change and to know the truth. Trees are chosen by a fixed random order, in groups that share no tree.

| Change | What is done to the raw points | Sizes | Runs |
|---|---|---|---:|
| Tree death | all points of some labelled trees are removed | 5, 10, 20 % of the labelled trees in each plot | 3 × 5 |
| Crown scorch | a random part of the live-branch points is removed, in one third of the trees with 2,000 or more such points | 30, 60, 90 % | 3 × 3 |
| Burnt understorey | low vegetation **more than 0.3 m above the ground** is removed in one fifth of the 2 m squares | all of it | 3 |
| Growth | labelled trunk points are scaled outwards, metre by metre, by (D + growth) / D. D is the field DBH | +1, +2, +5, +10 cm | 4 × 3 |

*Why 0.3 m:* in NIBIO, most "low vegetation" is the ground itself (median height 12–14 cm). Removing all of it would remove the ground.

## The alarms

The after-scan is moved and turned at random, found again from its trunks, and its trees are matched to the map (0.5 m), as before.
The limits are the 95 % limits of the **unchanged** visits: bias ± 1.96 SD ([change_limits.json](change_limits.json)).

| Alarm | Rule |
|---|---|
| Tree missing | no tree of the after-scan within 0.5 m of a tree on the map |
| Trunk diameter | change below −13.3 cm or above +10.7 cm (repeat-visit result). Growth counts as detected only above +10.7 cm |
| Height | change below −2.97 m or above +2.55 m (repeat-visit result) |
| Crown width | change below −0.75 m or above +0.74 m (repeat-visit result) |
| Leaves *(new measure)* | live-branch points of the tree, after / before, corrected by the plot median: alarm when the logarithm is below −1.65, a loss of about 81 % |
| Bushes *(new measure)* | share of the points below 2 m that are 0.3–2 m high and not trunk, per 2 m square: alarm when it falls by more than 0.052 |

The last two measures are new, because the pipeline has no number for leaves or bushes. They only count points and change nothing in the pipeline.

**Group rule for growth.** For N trees: alarm when the mean change is above bias + 1.96 SD / √N. N = 1, 5, 10, 20, 30, with 5,000 random groups from the changed trees.

## What is reported

- **Detection rate** = changed trees (or squares) with the right alarm / all changed trees (or squares) on the map. A changed tree that gets no value counts as not detected. The number with a value is shown too.
- **False alarms** = unchanged trees (or squares) with an alarm / all unchanged ones. Also for the visit 2 without any change.
- **Estimated against true size.**
- **"We can detect it"** = a detection rate of 80 % or more. "Partly" = 20–80 %. "We cannot" = below 20 %.
- Scorch is scored with the leaf alarm first. Crown width and height are shown next to it, because they are the frozen outputs.
- Burnt squares are also shown by the share of points that was really removed: below 1 %, 1–5 %, 5–10 %, above 10 %.
- A tree in both plots counts once. Trees are counted in each run, so an unchanged tree counts many times.

## Known weak points

- The limits come from the same trees that are tested. About 5 % false alarms on unchanged trees is therefore expected by design.
  As a harder check, the limits of one plot are also used on the other plot.
- "After" is made from visit 2, so the difference includes the real measurement error between two flights, but only of one day.
- Removing points is not a fire. Real scorch changes colour and shape, and a laser would reach deeper into an open forest. Dead trees usually stay standing for some time.
