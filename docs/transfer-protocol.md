# Pre-training plan for friction randomization

The previous study showed that optimizing only at floor friction 1.15 can leave a champion planted on both legs when grip increases. This final study asks whether experiencing more than one surface during training prevents that failure. The reference code is commit `bf225e3`. The experiment below is fixed before its first full run.

## Design

Pair seeds 401–410. Start both arms with the same initial genomes, original fitness with zero slip penalty, clock on, controller and physics unchanged, 40 candidates per generation, four elites, tournaments of three, full uniform crossover and 10% mutation with Gaussian standard deviation 0.1. Trials last up to 15 seconds on level ground.

- **Fixed** runs 60 generations on coefficient 1.15. Its best controller through generation 20 is a secondary checkpoint.
- **Variable** runs 20 generations. Each candidate faces the same panel for the entire run. The panel consists of 1.15 and two coefficients drawn once per seed from uniform intervals [0.90, 1.05) and [1.40, 1.55). Use NumPy's default generator seeded with `[seed, 1]`, separate from the evolution generator. Rank by the arithmetic mean of the three trial scores. Replay on the 1.15 reference floor.

Each primary arm gets 2,400 scored simulations per seed, giving **48,000** total. Fixed has more chances to propose new controllers. Comparing against its generation-20 checkpoint separately matches the number of candidate slots, 800 per arm, while giving variable three times the simulations. Do not count the checkpoint twice. Winner replays and transfer tests do not affect selection.

Freeze the earliest highest-scoring controller using only that arm's training objective. Evaluate each frozen controller on floor coefficients **0.82, 1.27 and 1.60**, all outside the training panel, and on 1.15 for reference. A controller is never told the friction value. No tuning on these outcomes.

## Tests for success

Measure signed horizontal progress after the scheduled 7.5-second midpoint, assigning zero if the robot already fell. A stall is less than 1 unit of late progress. A successful mover finishes without falling and covers at least 2 units in the second half.

The primary high-grip test at 1.60 requires **all four** of the following for variable training.

1. Median late progress of at least 2 units.
2. At least seven successful movers out of ten.
3. Fewer stalls than the matched-budget fixed arm.
4. No more falls than that same arm.

Broader transfer requires passing the primary test, at least seven movers on each of the three unseen surfaces and retention of at least 90% of the fixed arm's positive median late progress at 1.15. A nonpositive reference median cannot establish retention. The checkpoint comparison is diagnostic only. Preserve the original fixed training default for historical reproducibility.

## Reporting

Show every seed and outcome, including falls and stalled robots. Report means, medians and sample variances, plus paired variable-minus-baseline differences and 95% bootstrap intervals for mean changes. Resample the ten seed pairs, never individual contact events or repeated surfaces as independent observations. Inspect slip, flight and support changes alongside distance. The success criteria concern movement under changed grip. They do not establish natural walking or transfer to real hardware.
