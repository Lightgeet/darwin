# Gait experiment protocol

Frozen before training against reference commit `39e0886`. This experiment asks whether charging for sliding reduces mean contact slip while preserving sustained forward progress. It does not attempt to certify a natural walking gait.

## Plan

- Use the existing two-capsule robot, fixed reset pose, flat floor, gravity, contacts, motor and joint limits. Leg friction stays at 1.0. The floor coefficient is 1.15 during selection. Preserve the original score, controller, reproduction and earlier datasets.
- Pair seeds **301 through 310** across two treatments. Use the clock, full uniform crossover, tournament size 3, four elites and 10% Gaussian mutation with standard deviation 0.1. Each run gets 40 candidates × 20 generations, up to 15 seconds each. Total budget is 16,000 scored candidates. Extra diagnostic replays never influence selection.
- Score the control with the original objective. Subtract **0.5 × min(max(horizontal distance, 0), elapsed time × mean absolute contact slip speed)** from the treatment score. Use the upper bound for a missing contact measurement. The cap limits the loss to half of positive distance. It does not prevent all possible exploits. The speed is measured at contact points after the solver acts, as in [motion measurements](motion.md). It gives light and heavy contacts equal weight. Multiplication by elapsed time yields a proxy with distance units.
- Pick the highest training score in each arm, earliest occurrence on a tie. Freeze the resulting genome. Test it unchanged at floor coefficients **0.75, 1.15 and 1.55**. Lower and higher friction are held out of training. Compare physical measurements under common conditions because the two selection scores use different scales.

## Acceptance criteria

For **each surface separately**, require all of the following.

1. Median mean-absolute contact slip speed falls by at least 10%. Missing contact measurements cannot count as evidence of success.
2. Median total and median second-half horizontal distance each retain at least 90% of control. A nonpositive control median cannot establish useful retention.
3. Falls do not increase. Stalls do not increase. A stall is less than one unit of horizontal progress during the scheduled second half, including falls before the midpoint.
4. Median airborne time fraction increases by no more than five percentage points.

Require both held-out surfaces to pass before claiming transfer. Require all three to pass before promoting the treatment to the default. Keep the original default otherwise. Inspect each seed and count cases with strictly less slip, at least 90% of both control distances, late distance at least one unit, no fall and at most five percentage points of additional flight. This count is descriptive.

Report mean, median and sample variance, paired treatment-minus-control differences and uncertainty across seeds. Repeated surfaces use the same controllers, so there are ten independent pairs per surface. Check whether a change in contact pattern, flight or stalling explains a lower slip metric. Preserve negative results. Further tuning requires a separate experiment with fresh seeds.
