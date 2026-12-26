# Design decisions

These notes record the evidence behind choices that affect the experiment or what viewers see. When a choice changes, keep the earlier evidence and add the reason for the change.

## What counts as success?

We measure horizontal displacement, survival and estimated control effort. In the [pilot](experiment.md), a robot gained ground by shifting its weight, then stopped. We kept the scoring rule fixed during the next comparison and added [motion diagnostics](motion.md) to detect this failure mode.

A penalty for slipping could encourage a different gait. It would also change what we were comparing. Before adding that penalty, run an equal-budget control with the existing objective and compare slip, second-half progress and falls together.

## Why keep the clock optional?

The pilot changed motor strength, leg friction, joint limits and sensor inputs together. A better result could have come from any combination. We added a switch that masks the two timing channels while leaving the simulator, initial genomes and evaluation budget fixed.

The [clock study](experiments.md) found useful movement without timing inputs. Its clock-enabled crossover group transferred uphill more consistently across the five seeds. Keep both modes. A larger study could compare additional unseen slopes and different forms of feedback.

## Why compare three searches?

More independent attempts can yield a better winner by chance. The random baseline gets the same number of scored trials and keeps its best result across the entire budget. Mutation introduces local changes. Uniform crossover also mixes independent tournament winners. [The research guide](research.md) explains why mixing can help or disrupt useful combinations.

The crossover control is the probability that a child participates. The selection probability for an individual parameter within a mixed child remains one half. The endpoint settings preserve the original random draw order. Changing the random draw sequence can change a seeded experiment even when the underlying probability distribution stays the same.

## Which data belongs on the screen?

The dashboard replays the best controller in a selected generation. Its generation chart can dip under random search. The experiment table instead reports the best controller seen over the entire run. This difference prevents a weak final random generation from making its baseline look artificially poor.

The opening example is seed 104, the median flat-distance crossover run of the [original benchmark](experiment.md). In that run generation 16 first reached the best score. Elitism retained the solution through generation 20. The experiment table uses fresh seeds 201–205. Keep the example separate from claims about the five newer seeds.

## Why record decisions instead of reconstructing them?

An animation can interpolate between poses. A controller chooses one command every 50 milliseconds. Estimating its inputs from the smooth animation would invent intermediate decisions and lose precision. Recording each winner's sensor input, hidden state and output costs space but makes the neural inspector auditable. Training the entire population still runs without rendering.

## How can a reader verify this release?

Activate the project environment and run the following from the repository root.

```sh
python -m experiments.verify
```

[The verifier](../experiments/verify.py) reads the packaged files without overwriting results. It recomputes the main group statistics and paired differences from 30 study records, checks winners against each run's score history, then simulates the 20 example genomes. It compares recorded poses, motor decisions, motion measurements and fitness, and checks the original seed 104 winner on both terrains.

This is a consistency check. It cannot reconstruct all 24,000 candidate evaluations from aggregate data or prove that the published genomes were optimal. To rerun the complete comparison, follow the [study instructions](experiments.md) in a fresh checkout. Exact replay may differ across CPU architectures, physics libraries or numerical environments. If a mismatch occurs, record the first reported difference and compare package versions before drawing conclusions.

**Interview question.** How could the chart and inspector both be accurate while a scientific conclusion is wrong? A correctly plotted winner may exploit the objective. Compare a baseline, inspect actual contact behavior and test on held-out terrain before describing what the robot learned.

## When a slip cost helps

We kept the original fitness as the default and added an opt-in penalty. The [protocol](friction-protocol.md) fixed the budgets, thresholds and floors before training. On the training floor the penalty reduced median slip while retaining progress. At low grip the reduction was too small. At high grip many champions stayed planted, so a small slip measurement could be misleading. The [full results](friction.md) include uncertainty and examples where the trade-off failed.

The dashboard labels the two objectives and shows the raw physical measurements side by side. Comparing the two adjusted fitness scores would reward one group for using a different formula. The next design should require a minimum absolute distance as well as a relative comparison.

To preserve old runs, the default fields are omitted from serialized configurations. A missing weight means zero, and a missing friction coefficient means 1.15. New recordings with non-default values include a score breakdown. The browser checks it against measured slip. The read-only verifier now replays all 20 friction-study champions on all three floors and checks the published comparisons.
