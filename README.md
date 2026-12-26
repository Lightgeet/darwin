# DARWIN · Evolution lab

**Can a two-legged robot discover how to move without a programmed sequence of steps?** DARWIN evolves small neural networks in a rigid-body simulation. You can train a population on your CPU, compare generations, inspect the exact decisions behind each motion and test the evidence for learning.

[Watch the 23-second demo](https://raw.githubusercontent.com/Lightgeet/darwin/main/docs/darwin.mp4) · [Read the study](docs/experiments.md) · [Take the guided tour](docs/interview.md)

![DARWIN replay of a two-legged robot alongside the fitness history for seed 104](docs/dashboard.png)

## Try it locally

Tested on Windows with Python 3.14.2 and Node.js 24.18.0. Clone the repository and run the launcher in PowerShell.

```powershell
git clone https://github.com/Lightgeet/darwin.git
cd darwin
.\start.ps1
```

Open **[localhost:8000](http://127.0.0.1:8000)**. The launcher creates a project-local Python environment, installs pinned dependencies, builds the dashboard and starts the local server. Stop with Ctrl+C. Use `.\start.ps1 -Port 8001` if the port is occupied. For manual setup, restricted PowerShell environments, macOS or Linux, see [installation and API](docs/api.md).

1. Start with the included replay. Use the split-view button next to playback speed to compare generation 1 with the selected generation. The rulers show distance in simulation units.
2. Pause and scrub. Scroll to **Neural controller** and select a neuron to see its recorded activation, incoming or outgoing weights and contributions.
3. Choose **New run**. Change the seed, method, population, timing inputs or terrain. Watch each generation's winner arrive, switch the chart from fitness to diversity, and reopen saved runs in **History**.
4. Open **Experiments** to compare all three algorithms with timing inputs enabled or disabled. These results come from the recorded study and stay separate from your local runs.

## Does the robot slip less?

Open **Experiments → Gait & friction** or [jump to the paired viewer](http://127.0.0.1:8000/#friction) after launch. Pick a seed, pause the replays and switch surfaces. You are watching the same two controllers handle a change of grip. To train your own comparison, keep the seed fixed and change **Slip weight** from 0 to 0.5 in New run.

In [16,000 new scored trials](docs/friction.md), the penalty cut median slip by **11.3% on the training floor** while retaining median progress. Only seven of ten seed pairs met all the individual goals. The gain shrank to 2.5% on the lower-friction floor. On the higher-friction floor, seven of ten penalized robots stalled. The original score remains the default.

![Synchronized comparison of controllers evaluated at the same floor friction](docs/traction.png)

## What changed through evolution?

In the example, the first generation's best robot travelled **2.36 units**. The twentieth generation's winner travelled **13.51**. That example is seed 104 from the [original benchmark](docs/experiment.md). Its best controller first appeared in generation 16.

The [follow-up study](docs/experiments.md) used five fresh seeds, three search methods and two clock settings, for **24,000 scored trials**. Each method had 800 evaluations per run. The table shows median horizontal distance with clock inputs enabled.

| Search | Flat training environment | 6% uphill transfer | Uphill falls |
| --- | ---: | ---: | ---: |
| Random search | 11.12 | 7.10 | 1/5 |
| Mutation alone | 11.14 | 7.73 | 1/5 |
| Crossover + mutation | **12.11** | **9.42** | 0/5 |

With the clock enabled, crossover plus mutation beat random search on flat **fitness** in all five matched pairs. The average advantage was 2.07 fitness points. Mutation alone lost on average. Useful movement also emerged without the clock. The [raw study](experiments/study.json) includes failed transfer trials and sample variances.

**What the robot actually learned.** The clock-enabled crossover winners continued moving well into the second half of the trial. They also slipped and briefly left the ground. Five seeds and one held-out slope support a limited claim about simulated locomotion. They cannot establish a natural walking gait or real-world transfer.

## Run without a browser

In the project's Python environment, run these commands from the repository root. On Windows, replace `python` with `.\.venv\Scripts\python.exe` if the environment is inactive.

```sh
python -m engine.train --method crossover --seed 104
python -m engine.train --method crossover --seed 104 --no-clock
python -m experiments.verify
```

The CLI logs each run in `runs/<id>/`. The verifier checks the example and both studies in memory. Use `python -m experiments.friction` to repeat the paired gait experiment in a fresh run directory. To repeat the full research comparison in a clean checkout, follow the [experiment instructions](docs/experiments.md). Reproduction commands regenerate tracked data files.

## How it fits together

- **Python, NumPy and Pymunk** run the 60 Hz world. An 8 → 12 → 2 neural controller chooses hip motor speeds 20 times per second. Selection, crossover and mutation act on 134 parameters between generations.
- **FastAPI and WebSockets** connect a separate training worker to the dashboard. Each completed generation saves a genome, replay, network trace, fitness and diversity data.
- **React and Canvas** display the recorded motion and controller arithmetic. Changing playback speed leaves training untouched. Training and history are local to your machine.

## Documentation

| Start here | What you will learn |
| --- | --- |
| [Lab notebook](docs/guide.md) and [interview walkthrough](docs/interview.md) | Build the controller, trace a trial and explain the trade-offs |
| [Friction protocol](docs/friction-protocol.md) and [outcomes](docs/friction.md) | Compare slip and progress while keeping the evaluation budget fixed |
| [Research](docs/research.md) and [motion](docs/motion.md) | Network equations, clock ablation, diversity, slip and support |
| [Architecture](docs/architecture.md), [API](docs/api.md) and [rendering](docs/renderer.md) | Follow data from the physics solver to the screen |
| [Decisions](docs/decisions.md), [progress](docs/progress.md) and [roadmap](ROADMAP.md) | Understand prior failures, tests and remaining research questions |
| [Team workflow](AGENTS.md) | Reproduce the two-agent review and supervisor checks |

## Development checks

```sh
python -m pytest -q
python -m ruff check engine experiments api tests
python -m ruff format --check engine experiments api tests
npm --prefix web test
npm --prefix web run build
python -m experiments.verify
```

For frontend development, run the API on port 8000 and use `npm --prefix web run dev`. The Vite proxy forwards HTTP and WebSocket requests to the local API. This single-user service is designed for loopback access.
