# Does a slip penalty improve locomotion?

**On the training floor, median contact slip fell 11.3% while median second-half progress rose 2.0%. The improvement did not transfer reliably.** On the lower-friction floor the slip reduction was only 2.5%. On the higher-friction floor seven of ten penalized controllers stalled. The original score remains the default. The slip cost is available for experiments.

[Protocol frozen before training](friction-protocol.md) · [Study code](../experiments/friction.py) · [All 20 genomes and 60 evaluations](../experiments/friction.json)

## Why penalize slipping?

Imagine dragging a foot forward while it touches the floor. The torso can travel a long way even when ground contact looks nothing like a stable footfall. The original fitness rewards distance and survival. This experiment asks whether charging for the speed of that sliding contact leads to a different solution.

At each physics step, Pymunk supplies points of contact between the ground and each leg. We project the velocity of the leg surface at each point onto the ground, take the absolute value and average over contact samples. The [motion guide](motion.md) explains how rotation affects the result.

Let $F_0$ denote the original fitness, $d$ the signed horizontal displacement, $t$ the time before the trial ends, and $s$ the mean absolute slip speed. In [fitness.py](../engine/fitness.py), the selected objective is

$$
F_{\lambda}=F_0-\lambda\min(\max(d,0),t s).
$$

The control uses $\lambda=0$ and the treatment uses $\lambda=0.5$. Suppose a robot travels 12 units in 15 seconds and averages 0.6 units/s of slip. The estimate $ts$ is 9 units, so the penalty is 4.5 points. If slip rises to 1 unit/s, the cap limits the penalty to 6 points. Missing contact samples incur the capped cost. Backward movement never earns a credit.

The cap preserves at least half of the positive distance term in this treatment. Without it, a large slip cost could make standing still more attractive than moving. A limitation is that once the cap binds, more slip carries no further cost. The product $ts$ is a distance-scale proxy. It is **not** the physical distance travelled by sliding.

## How the comparison was controlled

- Ten fresh seeds, 301–310, each initialized identical populations for the two scoring rules. All runs used timing inputs, uniform crossover, four elites, tournaments of three, 10% per-parameter mutation and Gaussian noise with standard deviation 0.1.
- Each arm received 40 candidates × 20 generations per seed, with up to 15 seconds per trial. This is 16,000 scored candidates. We also ran 400 generation-winner replays and 60 surface evaluations outside selection. The treatment measured slip at 60 Hz without storing poses during candidate evaluation. Its extra measurement work can take longer.
- [Training](../engine/train.py) used a flat floor with friction coefficient 1.15 and leg friction 1.0. We selected the first occurrence of the highest training score in each run, froze the genome, and replayed it on three surfaces. Coefficients 0.75 and 1.55 were held out of selection.
- The two arms optimize different scores. We compared their **physical measurements**. Each surface has ten matched pairs. The same genomes appear on all three surfaces, so pooling the 60 evaluations as independent samples would overstate the evidence.

## Did progress survive?

For each condition, the table reports **mean / median / sample variance** across ten winners. Slip is in simulation units per second. Total and late distances are in simulation units. Variances have squared units. Late distance is signed progress after the scheduled midpoint of 7.5 seconds, with zero assigned for a fall before then. A stall means less than one unit of late progress. A trial can be both a stall and a fall.

| Floor | Cost weight | Slip | Total distance | Late distance | Falls | Stalls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.75 | 0 | 0.703 / 0.685 / 0.011 | 9.796 / 12.315 / 29.996 | 4.453 / 6.692 / 14.298 | 4 | 4 |
| 0.75 | 0.5 | 0.653 / 0.668 / 0.011 | 10.211 / 12.700 / 41.861 | 4.918 / 6.644 / 14.318 | 3 | 3 |
| 1.15 | 0 | 0.758 / 0.760 / 0.004 | 13.407 / 13.383 / 1.954 | 6.936 / 6.905 / 0.637 | 0 | 0 |
| 1.15 | 0.5 | 0.637 / 0.674 / 0.014 | 12.644 / 13.449 / 9.116 | 6.647 / 7.046 / 1.484 | 0 | 0 |
| 1.55 | 0 | 0.125 / 0.081 / 0.024 | 0.842 / 0.089 / 3.102 | −0.088 / 0.006 / 0.192 | 1 | 10 |
| 1.55 | 0.5 | 0.190 / 0.069 / 0.040 | 3.460 / 0.298 / 25.679 | 1.694 / 0.047 / 7.312 | 1 | 7 |

The [preselected criteria](friction-protocol.md) require at least 10% lower median slip and retention of at least 90% of median total and late distance, with no increase in falls or stalls and at most five additional percentage points of median flight. Percent changes below use unrounded figures.

| Floor | Median slip change | Median flight, control → treatment | Individual pairs meeting all per-seed criteria | Outcome |
| --- | ---: | ---: | ---: | --- |
| 0.75 | −2.5% | 4.72% → 4.50% | 2/10 | Failed slip threshold |
| 1.15 | −11.3% | 4.11% → 4.17% | 7/10 | Passed |
| 1.55 | −14.4% | 2.00% → 3.11% | 0/10 | Passed relative thresholds, widespread stalls |

A **per-seed success** requires strictly less slip, at least 90% of that control's total and late distances, at least one unit of late progress, no treatment fall and at most five additional percentage points of flight. This descriptive count checks whether the *same* robot improves multiple outcomes. Group medians can come from different robots.

### Where the criteria mislead

At 1.55, the control's median late distance was only 0.0063 units. Relative retention was easy to satisfy. The treatment median was still just 0.0471 units. Median double contact occupied 89.4% of the control trial and 92.3% of the treatment trial. Low slip here is compatible with remaining planted on both legs.

The three treatment controllers that escaped the high-friction stall were seeds 305, 306 and 310. They all slipped **more** than their almost stationary matched controls. This explains how treatment median slip could decline while mean slip rose. No individual pair met all per-seed criteria on this surface. The report retains the original relative decision rule and shows its limitation. A future protocol should add an absolute progress threshold before training begins.

## How uncertain are the paired effects?

For each seed we subtract the control measurement from the treatment measurement. We resample those ten paired differences with replacement 10,000 times using a separate random generator with seed 937. Each entry gives the mean paired change and the 2.5th and 97.5th percentiles of the resampled means. These exploratory intervals describe uncertainty in the **mean change**, not the difference of group medians or the probability of meeting the decision rule.

| Floor | Slip change [95% interval] | Total distance change [95% interval] | Late distance change [95% interval] |
| --- | ---: | ---: | ---: |
| 0.75 | −0.050 [−0.154, +0.027] | +0.414 [−2.152, +3.646] | +0.465 [−0.697, +2.035] |
| 1.15 | −0.121 [−0.214, −0.052] | −0.763 [−2.879, +0.781] | −0.289 [−1.187, +0.443] |
| 1.55 | +0.065 [−0.105, +0.223] | +2.618 [−0.324, +5.763] | +1.782 [+0.419, +3.408] |

At training friction, nine of ten penalized controllers slipped less. The distance interval still allows a meaningful loss. The median fraction of time with both legs touching fell from 28.8% to 19.4% while median support switches stayed near 30. That change in contact mix is one possible explanation for lower measured slip. Light brushing and load-bearing contacts count equally, and a support switch can include a jump. The data do not certify a walking gait.

**Compare two training-floor replays.** For seed 304 the treatment cut slip from 0.762 to 0.665 units/s while distance changed from 13.20 to 13.01. For seed 303 slip dropped from 0.877 to 0.387, but distance also fell from 14.14 to 4.82. The larger slip improvement came with a much worse trade-off.

## Reproduce or inspect the evidence

From the repository root with the Python environment active, run the following.

```sh
python -m pytest -q tests/test_friction.py
python -m experiments.friction
```

The study creates a new directory under `runs/`, including population histories and a new `friction.json`. The optional `--output` argument accepts a fresh file path. An existing file is never overwritten. The [published JSON](../experiments/friction.json) preserves all configurations, 20 winning genomes, generation-best scores, motion diagnostics, per-seed differences, group statistics and the frozen checks. Exact trajectories can depend on the recorded CPU and numerical environment.

To repeat one training pair, run these two commands or choose the same settings in the dashboard.

```sh
python -m engine.train --method crossover --seed 304 --friction 1.15 --slip-weight 0
python -m engine.train --method crossover --seed 304 --friction 1.15 --slip-weight 0.5
```

Changing the training floor would create a different experiment. To test transfer, keep the trained parameters fixed. The following Python snippet evaluates the stored seed 304 treatment on the lower-friction floor.

```python
import json
from pathlib import Path
from engine.train import Config
from experiments.friction import evaluate_surface

data = json.loads(Path("experiments/friction.json").read_text())
champion = next(r for r in data["runs"] if r["seed"] == 304 and r["slip_weight"] == 0.5)
cfg = Config(**champion["config"])
trial = evaluate_surface(champion["genome"], cfg, 0.75)
print(trial["distance"], trial["motion"]["slip_speed"])
```

**Interview question.** How can a lower median slip coexist with higher mean slip? Inspect the 1.55 outcomes. Most robots hardly moved. A few travelled far while sliding, pulling the mean upward. The motion of individual pairs explains what the two summaries conceal.
