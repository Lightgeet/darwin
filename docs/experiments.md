# Clock ablation and locomotion study

**The search learned sustained movement in this simulator.** With clock inputs available, crossover plus mutation beat the best random controller on flat fitness in all five paired runs. The same controllers showed measurable slip and periods of flight. The evidence supports simulated locomotion, with a mixture of contact behaviors.

This study extends the [pilot and original five-seed benchmark](experiment.md). Those measurements remain separate. See the [research guide](research.md) for the network equations and interpretation of each diagnostic.

## Experimental design

We asked whether inheritance beats independent sampling, whether crossover improves mutation-only search, whether a clock is needed and whether the resulting motion transfers uphill.

| Factor | Settings |
| --- | --- |
| Search | Fresh random genomes, mutation only, uniform crossover followed by mutation |
| Timing | Normal 1 Hz sine and cosine inputs, or both channels set to zero throughout training and evaluation |
| Independent seeds | 201, 202, 203, 204, 205. All six conditions begin from identical genomes within each seed. |
| Budget per run | 40 controllers × 20 generations = 800 scored trials, each up to 15 seconds |
| Inheritance | Four elites, tournaments of three, crossover probability 1 in the crossover group, mutation probability 0.1 per parameter, Gaussian noise standard deviation 0.1 |
| Physics | 60 Hz integration and 20 Hz controller, same initial pose, torque limit 22 and hip limits ±0.6 radians |
| Selection | Highest flat fitness across all generations, earliest occurrence when tied |
| Transfer | One 6% uphill trial per selected genome. No uphill feedback enters selection. |

The 30 runs comprise **24,000 scored trials**. Another 600 generation-winner replays and 30 uphill evaluations are excluded from the search budget. Each random generation also receives a new population of 40. Matched trial budgets do not imply identical simulation time because falls end trials early.

The independent unit is a seed, not an individual trial. Sample variance uses the sum of squared deviations from the mean divided by four for five seeds. Pairing by seed controls for luck in the starting population. Methods use different random draws after the first generation. Each reported group has only five outcomes. These are exploratory comparisons, without a claim of statistical significance.

## Did the search find better controllers?

Flat fitness includes displacement, survival, motor effort and a fall penalty. Higher scores are better. Distances are signed horizontal displacement in simulation units. The variance column is in squared fitness units.

| Search | Clock | Mean fitness | Median fitness | Sample variance | Median flat distance | Median uphill distance | Uphill falls |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Random | On | 11.18 | 11.86 | 8.00 | 11.12 | 7.10 | 1/5 |
| Mutation | On | 10.31 | 11.88 | 24.14 | 11.14 | 7.73 | 1/5 |
| Crossover + mutation | On | 13.25 | 12.85 | 1.40 | 12.11 | 9.42 | 0/5 |
| Random | Off | 7.42 | 6.37 | 6.95 | 5.63 | 4.52 | 1/5 |
| Mutation | Off | 7.78 | 6.70 | 32.08 | 5.95 | 1.31 | 1/5 |
| Crossover + mutation | Off | 12.26 | 12.40 | 8.91 | 11.66 | 4.00 | 3/5 |

All 30 selected champions completed their flat trials. The full [measurements](../experiments/study.json) include separate means, medians and sample variances for distances, motion signals, population outcomes and pairwise differences.

**Paired results.** Each cell shows how often the first search scored higher than the second and the mean of the five signed fitness differences.

| Comparison | Clock on | Clock off |
| --- | ---: | ---: |
| Crossover + mutation vs random | 5/5, +2.07 | 4/5, +4.84 |
| Crossover + mutation vs mutation | 3/5, +2.94 | 4/5, +4.47 |
| Mutation vs random | 3/5, −0.87 | 3/5, +0.36 |

The mutation-only result is a useful warning. With the clock enabled, mutation won three pairs but lost badly on seed 204. Its champion scored 2.02 against random search's 11.86. The mean paired difference was negative. In the original seeds 101–105, crossover with a clock beat random on four of five flat fitness comparisons. Changing the seeds changed the size of the advantage.

## Was the clock necessary?

No. The best individual flat fitness in this study was **17.01** for mutation without a clock on seed 205. That candidate travelled 16.27 units and had a mean contact slip speed of 0.95 units per second. This was also a high-slip result.

Across the crossover pairs the clock improved flat fitness on three seeds and reduced it on two. The median paired gain was only 0.45. The more conspicuous difference appeared in transfer. With a clock, crossover champions travelled farther uphill on four seeds and all five completed their trials. Without it three fell. A 6% grade is one held-out condition, already known from the earlier project. These results do not establish robustness to arbitrary terrain.

## Did the population converge?

Values below are medians across seeds. Population mean refers to the fitness of all 40 candidates in a generation. Diversity measures spread in the eligible genome coordinates.

| Method | Clock | Population mean, generation 1 → 20 | Diversity, generation 1 → 20 |
| --- | --- | ---: | ---: |
| Random | On | −0.54 → −0.40 | 0.544 → 0.541 |
| Mutation | On | −0.54 → 6.45 | 0.544 → 0.075 |
| Crossover + mutation | On | −0.54 → 6.53 | 0.544 → 0.164 |
| Random | Off | −0.48 → −0.35 | 0.543 → 0.541 |
| Mutation | Off | −0.48 → 1.57 | 0.543 → 0.078 |
| Crossover + mutation | Off | −0.48 → 3.22 | 0.543 → 0.188 |

Random sampling can produce a lucky winner while the typical population remains poor. Both evolutionary searches raised population performance and reduced diversity. Mutation alone retained less spread than crossover in both groups. To investigate whether this cost performance, a follow-up could replace a fixed fraction of the least fit candidates with random newcomers under the same budget.

## What did the champions do?

These flat-trial diagnostics are medians across the five selected champions in each group. Late distance covers seconds 7.5–15. Slip is the average absolute tangential speed at registered contact points after collision resolution.

| Method | Clock | Late distance | Airborne | Both legs touching | Support switches | Slip (units/s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Random | On | 5.54 | 4.6% | 41.2% | 30 | 0.619 |
| Mutation | On | 5.52 | 3.8% | 40.4% | 29 | 0.634 |
| Crossover + mutation | On | 6.38 | 4.3% | 30.7% | 29 | 0.647 |
| Random | Off | 2.99 | 2.0% | 29.0% | 57 | 0.280 |
| Mutation | Off | 3.08 | 2.9% | 25.6% | 19 | 0.172 |
| Crossover + mutation | Off | 5.89 | 4.6% | 30.9% | 25 | 0.689 |

Each clock-enabled crossover champion travelled at least 5.6 units in the final half. An initial lean cannot explain that sustained displacement. The median 29 changes of single support are compatible with a rhythmic gait, but the contact measurements also show sliding and brief flight. A support switch can include a jump, and low-load contacts can contribute to the measured slip. Never interpret 29 switches as 29 verified steps.

**A counterexample worth replaying.** On seed 203, mutation without the clock reached a flat distance of 2.25 units with zero support switches and negligible second-half travel. Survival and early movement can still earn a positive score without sustained locomotion. To see that controller, run the following and open generation 19 in History.

```sh
python -m engine.train --seed 203 --method mutation --no-clock
```

## Reproduce or audit the study

From the repository root with the Python environment active, run the following.

```sh
python -m experiments.study
python -m pytest -q tests/test_research.py
```

[The runner](../experiments/study.py) launches up to three worker processes, writes per-generation logs under a new folder in `runs/` and regenerates [study.json](../experiments/study.json). The JSON includes package versions, exact configurations, best and mean fitness by generation, diversity trajectories, flat and uphill diagnostics, per-group summaries and paired contrasts. In each contrast the delta is group A minus group B, ordered by seed. Floating-point changes can alter contact timing and later generations, so record the environment for comparisons.

To isolate a partial crossover probability, try `python -m engine.train --seed 201 --method crossover --crossover-rate 0.5`. This setting is available for exploration. The study only compares crossover disabled versus full participation.

**Interview question.** Why is an improving chart insufficient proof of learning? A best-so-far random search also improves with more tries. Check matched evaluation budgets, the full population, independent seeds, the motion itself and transfer to an environment that did not choose the winner.
