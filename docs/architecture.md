# From a motor command to a replay

DARWIN separates three jobs. A simulator measures how one controller moves a rigid body. A search procedure compares many controllers to choose parents. A web application lets you inspect the results while the next generation trains. Only the first two jobs are needed to reproduce an experiment.

```mermaid
flowchart TD
    Browser["React dashboard"] -->|"WebSocket start or disconnect"| API["FastAPI"]
    API -->|"Spawn one training process"| Worker["Worker"]
    Worker --> Loop["Training loop"]
    CLI["Python CLI"] --> Loop
    Study["Experiment runner"] --> Loop
    Loop -->|"One genome"| Trial["NumPy controller and Pymunk world"]
    Trial -->|"Trial measurements"| Score["Fitness"]
    Score -->|"Ranked candidates"| Breed["Parent selection and reproduction"]
    Breed -->|"Next population"| Loop
    Loop -->|"Best controller replay and population metrics"| Log["Run directory"]
    Log -->|"Completed generations"| API
    API -->|"Live rows or saved run"| Browser
    Sample["Bundled example"] --> Browser
    Browser -->|"Selected row and time"| View["Canvas scene and neural inspector"]
```

## Follow one decision

1. [World.observe](../engine/physics.py) reads the torso, hips, clock and contact state. The controller can mask the two timing signals for a [clock ablation](research.md).
2. [The policy](../engine/network.py) applies two matrix products, biases and tanh. Its two outputs lie between −1 and +1. For a rear output of +0.4, the requested relative joint speed is 0.4 × 5 = 2 radians per second. The Pymunk motor receives −2 because its direction convention is reversed for this body ordering. Torque and contact constraints determine the achieved speed.
3. The world holds both commands for three physics steps. Each step lasts 1/60 second. Gravity, friction and joint constraints act on the bodies. After 50 milliseconds the controller can react again.
4. [The trial loop](../engine/physics.py) tracks progress, effort and falls. The same genome controls the robot throughout this trial. [Fitness](../engine/fitness.py) scores the result.

### Three different time scales

| Time scale | Responsibility | Consequence |
| --- | --- | --- |
| Physics, 60 Hz | Integrate movement and resolve contact | A full 15-second trial takes 900 simulation steps. |
| Controller, 20 Hz | Read sensors and choose new commands | The same trial has 300 decisions and 301 recorded poses including the initial state. |
| Browser, display-dependent | Interpolate two poses at the chosen replay speed | Pausing, scrubbing and playing at 4× only change the view. |

These are simulated rates. A local CPU can finish a trial in less than 15 seconds of wall time. Training throughput depends on the machine, the number of candidates and how often robots fall early.

## Follow one generation

In [generations](../engine/train.py), one seeded NumPy generator initializes a population. Each candidate starts in its own reset world. At the end of evaluation, the engine records the population's mean fitness, best fitness and [genetic diversity](research.md). It reruns the highest-scoring genome with [motion and decision recording](motion.md) enabled. This extra replay does not affect the ranking or consume random numbers from reproduction.

After yielding the row, the engine either draws a fresh random population or calls [breed](../engine/evolution.py). Evolution preserves elites and creates offspring. Only the resulting genomes carry information across generations. Neither momentum nor the previous world's contact flags persist.

At the default population of 40, a 20-generation run scores 800 candidates. Recording just the winner adds 20 simulations. This costs CPU time but avoids storing hundreds of pose and activation sequences. The experiment runner separately selects the best flat-ground winner across the run for its uphill test.

## Follow a dashboard request

1. [The browser](../web/src/main.jsx) sends a configuration over one WebSocket. The [API](../api/main.py) validates types and bounds and reserves a single training slot.
2. A separate [worker](../api/worker.py) runs the same generator used by the command line. CPU-intensive simulation can proceed while the API answers HTTP requests.
3. The worker saves the configuration and appends one JSON line for each completed generation. The server tracks its byte offset and forwards newline-terminated rows. It checks for new records roughly every 50 milliseconds and reads again when the worker exits.
4. [The dashboard](../web/src/Lab.jsx) updates its graphs and replays the selected winner. A comparison uses the same playback time for two recordings. If one ends earlier, its last pose stays visible. The [scene](renderer.md) interpolates movement while the [neural inspector](motion.md) displays the last applied decision.
5. Stopping the run closes the socket. The server signals the worker to stop between trials, waits up to two seconds and terminates it if necessary. Completed generations remain in History. There is no automatic resume of an interrupted population.

The first page load reads a [recorded example](../web/public/example.json). It does not start a training job. The Experiments view uses the published [study data](../experiments/study.json), independent of your own run history.

## Why use files instead of a database?

For a single local user, a small append-only log doubles as the live data source and replay archive. A queue alone would lose history when the server exits. The trade-off is that listing runs scans logs, loading a run reads all its completed rows, and the server holds one job per process. A larger shared service would need durable job coordination, authentication and indexed storage.

The [API guide](api.md) explains startup, messages and the on-disk format. A saved row contains the winner's parameters and a recording, not every parent, offspring and random generator state needed for exact resumption.

## Practice explaining the design

- **Why run physics outside the web server?** Compare CPU-bound simulation with processing requests that spend much of their time waiting for data.
- **Why save the genome as well as the poses?** Poses let viewers replay a past result. A genome can generate new decisions when the environment changes.
- **Why does 4× playback leave fitness unchanged?** Trace the control path from the replay slider to Canvas and check which process owns the solver.
- **What would you test first after changing the robot?** Run the [engine tests](../tests/test_engine.py), [motion tests](../tests/test_motion.py) and [research tests](../tests/test_research.py). Compare new results against the existing baseline under matched budgets. Record changed physics settings alongside new results.

## Comparing grip with frozen controllers

[The friction experiment](friction.md) adds a second route from the browser to the simulator. Selecting a pair in Experiments requests [two replays](../api/traction.py) by seed and floor coefficient. The API reads the two stored genomes, runs them on the selected surface and checks elapsed time, distance, falls and motion diagnostics against the recorded results. If the measurements disagree beyond tolerance the server returns HTTP 409 so the UI can distinguish an unavailable replay from the published numbers. No evolution job is started. Both views use the same simulated clock. A shorter trial holds its final pose.

During new training, a positive slip weight enables the contact observer for each candidate. Candidate scoring collects the measurements without keeping all poses. The winner is replayed with pose and neural recording as before. This saves memory while preserving the exact observation and action sequence.
