# The whole project on one page

**In one sentence:** I use laser scans to find the same place in a forest again, and I report a change only when it is larger than the measurement error.

```mermaid
flowchart LR
  A[Story] --> B[Data] --> C[Steps] --> D[Results] --> E[Limits] --> F[Next steps]
```

## Story
After a bushfire, people need to know what is gone and what grows back, so they must compare the same place at two times.

## Data

| | Part 1: single trees | Part 2: a real fire |
|---|---|---|
| Scans | Drone scans of healthy forest in five countries (FOR-instance) | Two plane scans near Eden, Australia, from 2018 and 2022 |
| What I compare | The same trees | The same squares of 20 m × 20 m, and the same tree tops |
| Change | Synthetic: I edited the points myself | Real: the 2019–20 Black Summer fire |

## Steps

| Part 1: single trees | Part 2: a real fire |
|---|---|
| 1. **Label:** a neural network gives each laser point a class, such as trunk or branch. | 1. **Rules:** I wrote down all rules before I calculated any change. |
| 2. **Find trees:** each group of trunk points at 1–3 m height starts one tree. | 2. **Align:** the shape of the ground shows how far the two scans are apart. |
| 3. **Measure:** a circle around the trunk points gives the trunk diameter. | 3. **Thin:** both scans get the same number of laser pulses. |
| 4. **Map:** each tree gets a number, a position and its sizes. | 4. **Measure:** each cell gets a canopy height, a canopy cover and three plant layers. |
| 5. **Localise:** the pattern of trunks shows where a new scan belongs on the map. | 5. **Normal change:** unburnt forest shows how much changes without a fire. |
| 6. **Compare:** only a difference above the normal error counts as a change. | 6. **Compare:** the change is set against the official fire severity map. |
| | 7. **Track trees:** the pattern of the tree tops shows the same trees in both years. |

## Results

| Part 1: single trees | Part 2: a real fire |
|---|---|
| The program finds 249 of 298 trees on closed test data, with 54 false trees. | Canopy cover fell by 4 points after low fire and by 53 points after extreme fire. |
| It finds its place to about 4 cm, and 137 of 138 trees again. | The order agrees with the satellite fire map (rank correlation −0.80). |
| One trunk must change by 12 cm before I can call it a real change. | Plants near the ground became much denser after strong fire, which fits regrowth. |
| | **The same trees after 4.4 years:** unburnt trees grew about 0.9 m; after extreme fire they were about 1.1 m shorter. |

| | |
|---|---|
| ![Trunks of a new scan before and after the match](../results/figures/localisation_match.png) | ![Change by fire severity](../results/fire/change_by_severity.png) |

## Limits
- **Part 1** has no burnt forest and no real repeat visits, and the trunk diameter is not exact enough to see yearly growth.
- **Part 2** shows areas and the tops of larger trees only, 2.5 years after the fire, with a sparse first scan and a young comparison forest.

## Next steps
1. Test the tree method on real repeat scans.
2. Add a check that refuses impossible trunk circles.
3. Get dense scans soon after a fire, so that single trees can be followed in burnt forest.

**Read more:** [one tree, step by step](ONE_TREE.md) · [one cell, step by step](ONE_CELL.md) · [one tree after 4.4 years](ONE_TRACKED_TREE.md) · [the full story](STORY.md) · [25 questions and answers](QA.md)
