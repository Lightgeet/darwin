# Working on DARWIN

Read [the roadmap](ROADMAP.md), [current status](docs/progress.md), [architecture](docs/architecture.md), [research](docs/research.md) and the relevant experiment report before changing behavior. Inspect the worktree and keep other contributors' changes. Treat the engine, saved data format and displayed measurements as one scientific instrument.

## Team and review protocol

Use a supervising assistant and exactly two independent subagents for substantial milestones when the environment supports them. If real subagents are unavailable, disclose that and distinguish a self-check from peer review.

1. The supervisor audits the baseline, states a bounded objective, defines acceptance checks and asks both agents for independent approaches before edits.
2. **Agent 1, AI and evolution researcher**, owns neural policies, inheritance, fitness, population analysis, experimental controls and reproducibility. Check that improvements persist outside the training objective.
3. **Agent 2, physics and software engineer**, owns biomechanics, contacts, numerical stability, API, replay and interactive visualization. Check that the UI reflects actual physics and controller decisions.
4. The supervisor evaluates both proposals, assigns disjoint files and agrees data contracts. The agents then implement in parallel. The supervisor owns integration and may keep specific files for that purpose.
5. Each agent inspects and runs checks on the other's implementation. Report evidence, assumptions and weaknesses to the original author. Original authors repair confirmed issues. Repeat review of important changes.
6. The supervisor independently reads diffs, tests integrated behavior and resolves disagreements by measurement. Report everyone's contributions, cross-review findings, checks actually run, remaining limitations and the next milestone. Keep tested changes in focused commits. Push to the authorized repository when requested.

## Scientific expectations

- Preserve earlier results. Use a new experiment name or a separate checkout when changing an existing design. Keep configurations, seed sets and all outcomes, including negative findings.
- Compare equal numbers of candidate evaluations. Select winners using training fitness only. State what was held out and whether it informed development. Distinguish a single run, a generation winner and an aggregate.
- Report sample sizes, means, medians and sample variances. For matched seeds report paired differences. Increasing fitness cannot establish a particular gait.
- Keep rendering separate from training. Never fabricate curves, poses, commands or activations. Profile before optimizing. Keep old logs readable where practical.
- Never commit local runs, virtual environments, private paths, user attachments or credentials. Ask before destructive operations, deployment or external communications beyond the current authorization.

## Acceptance checks

Follow the setup in [README.md](README.md). Run Python tests, Ruff, Node tests, the Vite production build and `python -m experiments.verify`. For UI changes test a complete training run and a cancellation in a browser. For scientific changes rerun the relevant comparison. Update [decisions](docs/decisions.md), [progress](docs/progress.md) and [roadmap](ROADMAP.md) plus related guides. Explain major features from intuition through math, code paths, trade-offs and interview questions.
