# DARWIN roadmap

The first release asks whether inherited neural controllers improve sustained movement in a simple, reproducible world.

| Stage | Acceptance criterion | Status |
| --- | --- | --- |
| 1. Body and controller | Fixed-step physics, bounded joint commands and deterministic forward pass | Complete |
| 2. Evolution | Preserve elites, improve a test function and log reproducible trials | Complete |
| 3. Matched benchmark | Equal evaluation counts, multiple seeds and a held-out slope | Complete · [original data](docs/experiment.md) |
| 4. Observe motion | Compare measured slip, contact changes, flight and late progress | Complete · [measurements](docs/motion.md) |
| 5. Controlled study | Mask timing channels, compare three searches and quantify diversity | Complete · [24,000 trials](docs/experiments.md) |
| 6. Interactive lab | Launch and stop runs, replay saved controllers, compare generations and inspect real activations | Complete · [dashboard](README.md) |
| 7. Release | Reproduction checks, an illustrated guide and a captioned clip | Complete · [release notes](docs/progress.md) |

## 8. Gait and friction · Complete

The [precommitted protocol](docs/friction-protocol.md) and [results](docs/friction.md) cover the targeted question below. The training-floor improvement did not meet the transfer requirement. The penalty remains optional.

**Does low contact slip survive a change in friction?** Freeze the current controller, physics and study outputs as the reference. Preselect new paired seeds and friction values. Compare unchanged fitness against an explicit slip cost under the same trial budget. Evaluate both groups at the original friction and at held-out values without further selection. Report second-half progress, mean absolute slip, falls and uncertainty together. A robot that stops moving to reduce slip is a failure case.

## Next bounded research question

**Can varying friction during training prevent high-grip stalls?** Compare fixed and variable training friction under equal trial budgets and new seeds. Hold out new floor coefficients for the final evaluation. Set an absolute minimum for second-half displacement in advance. At high grip, retaining 90% of an almost stationary control was too weak to demonstrate useful movement.

Additional terrains, higher-dimensional bodies and public hosted training are outside this release. Revisit them after the simple body has stronger transfer evidence.
