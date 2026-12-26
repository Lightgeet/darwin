# A guided first session

## A one-minute explanation

DARWIN is a simulated two-legged robot with a neural controller. The simulator gives it sensors and two hip motors. A generation starts with 40 controllers. Each one gets the same trial, then a genetic algorithm selects and varies successful controllers. Learning happens across generations. During a trial the network only runs a forward pass.

The key check is whether inheritance improves on using the same number of random attempts. In the five new clock-enabled runs, crossover plus mutation beat random search on flat fitness in every pair. The mean advantage was 2.07 fitness points. The robots sometimes slipped or left the floor. The measurements establish sustained motion in this environment and leave open how transferable the gait is.

## Walk through one experiment

1. **See the outcome.** Open Simulation and play the provided example. Use the two-column icon to compare the first and twentieth generation. The cameras follow their respective robots, so read the rulers. These are generation winners from seed 104. The winner first appeared in generation 16.
2. **Find the cause of one action.** Pause and drag the replay slider. Select a hidden neuron and choose a connection. Multiply its source value by its weight. The neuron adds all incoming contributions and the bias, then applies tanh. The [genome map](research.md) tells you where those numbers live.
3. **Check for a shortcut.** Inspect second-half distance and contact slip. A single lean can move the center of the box. It cannot explain continued progress throughout the second half. Contact switching alone cannot rule out sliding.
4. **Change one variable.** Start a crossover run with seed 201 and defaults. Repeat with Clock input off. Use History to compare both. With the clock off, the two timing inputs are zero throughout training. See how the [decision changes](../engine/network.py).
5. **Look beyond a winner.** Select Diversity in the chart. A population can become more alike even while fitness rises. Compare against Random search at the same budget. Check the [five paired outcomes](experiments.md) before generalizing.

## Technical interview prompts

| Question | Explain it using the code |
| --- | --- |
| What is the difference between the neural network and the genetic algorithm? | [The network](../engine/network.py) maps an observation to an action. [Evolution](../engine/evolution.py) decides which parameter vectors form the next population. There is no backpropagation through collisions. |
| How do you know the best robot learned anything? | Treat the population as the learning system. Compare the best of 800 trials and the population mean against matched random search, then check held-out terrain and the movement itself. |
| Why does the top curve sometimes stay flat? | Elites are copied unchanged. A plateau means no higher-scoring controller appeared. The mean can still move. Random search replaces everyone and its per-generation best can fall. |
| Why might the best score transfer poorly? | Selection only evaluated a fixed starting pose and flat friction. One slope tests one distribution shift. Broader randomized training could improve transfer at a higher evaluation cost. |
| What is the time complexity? | For G generations, N candidates, T controller ticks and P parameters, dense inference takes order G × N × T × P operations. Physics adds three solver steps per tick. Early falls reduce actual work. |
| How do you keep the dashboard responsive? | The API starts a worker process. Completed generations are written to disk and streamed. Canvas interpolates the saved poses independently of simulation speed. |
| What would you improve first? | Examine the high-slip winners. Test a slip penalty against the same objective without it. Keep the number of evaluations fixed and measure whether the robot simply stops. |

When discussing authorship, describe which components you explored, tested or changed yourself, and where the AI assistants helped. Be ready to reproduce one result and explain one failure.

## Load a saved brain and test it uphill

A saved genome is the list of 134 parameters. You can use it in a new world even after shutting down the server. From the repository root in a Python shell with the dependencies installed, try this with the bundled example.

```python
import json
from pathlib import Path

import numpy as np
from engine.train import Config, replay

example = json.loads(Path("web/public/example.json").read_text())
cfg = Config(**example["config"])
winner = max(example["rows"], key=lambda row: row["best"])
genome = np.array(winner["genome"])
for terrain in ("flat", "slope"):
    result = replay(genome, cfg, terrain)
    print(terrain, round(result["distance"], 2), result["fell"])
```

In the release environment the distances are 13.51 and 11.48 units, and both trials finish upright. To test your own run, load its `config.json` and read each line of `generations.jsonl` as an individual row. Keep the original clock setting when testing terrain transfer so only the ground changes.

## Explain a misleading result

Open **Experiments → Gait & friction**. Choose seed 304 and the training floor. The penalty winner keeps almost all the distance with less slip. Now select seed 303. Slip falls much more, while distance falls from 14.14 to 4.82 units.

Switch to high friction and inspect all ten pairs. The median slip is low but seven penalty winners stalled. A robot standing still barely slides. Ask yourself what the acceptance rule was missing. An absolute minimum for progress would keep an almost stationary baseline from setting an easy target. Read the [precommitted criteria](friction-protocol.md) before proposing a new rule, and use fresh seeds to evaluate it.
