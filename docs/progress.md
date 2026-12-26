# Development record

## Baseline

The first two public commits implemented the world, controller and evolutionary loop. Their [benchmark](experiment.md) compared 12,000 scored trials after a pilot exposed stationary leaning. At the subsequent team audit, the API and replay were present locally, 10 Python tests and four renderer tests passed, and the web build failed on a font import. The stylesheet and research controls were still missing.

## Integrated lab

| Responsibility | Evidence |
| --- | --- |
| AI researcher | Added clock masking, per-child crossover probability, diversity and recorded decisions. Ran the [six-condition study](experiments.md) and checked instrumentation on 40 additional simulated trials. |
| Physics and software engineer | Built the replay and motion instrumentation, then the neural inspector. Replayed 30 study winners on both terrains and checked 600 generation records, 27 paired contrasts and group statistics. |
| Supervisor | Integrated the dashboard and API, corrected the font import and a history request race, validated replay data, and repeated the full study in a separate output folder. All 30 run records matched. Independent NumPy summaries matched for fitness, initial fitness and both distances. |

Peer review found a clipped slope ruler, malformed neural data handling, incomplete uphill summaries and the risk of interpreting contact changes as steps. The authors corrected the ruler and input guards, added held-out summaries and documented the measurement limits. The API supports live generation events, cancellation and local history. The dashboard supports synchronized generation comparison, speed controls, motion diagnostics, neural inspection, fitness and diversity plots, experiment statistics and local run settings.

At integration, 24 Python and nine frontend tests passed. Ruff checks and the production build passed. A Chrome smoke test covered pausing, seeking, comparing, selecting a connection, switching study conditions, loading history, completing a clock-disabled run on a slope with 50% crossover, and cancelling another run. Layout checks at 320, 390, 768, 1050 and 1420 pixels found no horizontal page overflow.

## Release checks

The [23-second clip](darwin.mp4) uses saved poses from seed 104. It compares generations 1 and 20, then shows group medians for seeds 201–205. The supervisor inspected frames from both sections and decoded 552 frames at 1280 × 720 and 24 fps. No sound is required.

The [verification command](decisions.md) checks recorded evidence without changing the committed study. See the [architecture](architecture.md) for how to trace one decision through the running application.

## Boundaries

- A single grade, five seeds per condition and fixed contact parameters limit generalization. Brief flights and sliding remain visible. Natural walking has not been established.
- The local dashboard streams each generation's winning controller. It does not display every candidate executing in real time. History stores completed generations on this computer. Resuming an interrupted population from its exact RNG state is outside this version.
- The current Starlette test client emits a deprecation warning about its HTTP test dependency. This did not prevent the API tests passing.
- The next research question and its controls are defined in [ROADMAP.md](../ROADMAP.md).

## Release review

Agent 1 added the read-only evidence verifier, its regression tests and the decision record. Agent 2 added the Windows launcher, architecture walkthrough and updated API reference. Cross-review caught a comparison whose labels could be reversed without changing the numbers, and a possible Python version mismatch at startup. The verifier now checks contrast direction and group order. The launcher checks for Python 3.14 before installing dependencies.

The Windows launcher passed a clean install and a subsequent launch with cached dependencies. The final suite passed 27 Python tests and nine frontend tests. The production build and Ruff checks passed. The evidence verifier reproduced all 20 example winners, matched seed 104 on both terrains, and checked 30 study records, six group summaries and 27 paired comparisons. The original pilot and first benchmark data remain unchanged.

## Gait and friction

[Protocol](friction-protocol.md) · [Results](friction.md) · [Data](../experiments/friction.json)

- The AI researcher added the capped cost, paired study runner, statistical comparisons and tests. The physics engineer added adjustable ground friction, measurements without pose capture, dashboard training controls and historical replay validation.
- Each reviewed the other's changes. The physics review reproduced the 60 outcomes and 33 paired intervals. The research review found that an inconsistent cost could pass historical validation. The corrected validator accepted all 400 recorded winners and rejected 20 corrupted records.
- The supervisor committed the acceptance criteria before training, integrated the side-by-side replay API and viewer and independently retrained both arms across ten seeds. The entire 16,000-evaluation output matched the study JSON. In Chrome the viewer matched the endpoint distances for all 30 pairs and passed checks at five widths. New training, history, cancellation and the older timing study still worked.
- Final checks passed 63 Python tests, ten Node tests, lint, formatting, production build and the evidence verifier. The existing Starlette warning remains.
- Median slip fell 11.3% on the training floor. On low grip it fell only 2.5%. Seven of ten penalized controllers stalled at high grip. The original objective remains the default. The next research question is whether training across multiple friction levels helps, with an absolute progress requirement.
