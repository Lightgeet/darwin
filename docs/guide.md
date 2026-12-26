# DARWIN lab notebook

## 1. Give the controller a body

Start with [World](../engine/physics.py). Drop a box onto a floor under gravity and it settles. Attach two capsule legs using pivots and it can support itself. Add a motor and an angle limit at each hip and it can push against the floor. Friction turns that push into forward motion. There is no direct command to change the robot's position.

The physics solver advances 60 times per second. Every three steps the controller gets a new reading. Keeping each command for 50 ms reduces computation and gives the motors time to act. Each candidate starts in a fresh world to avoid inheriting the previous candidate's velocity or contact state.

## 2. Turn observations into decisions

In [network.py](../engine/network.py), a row of eight numbers describes tilt, rotation speed, two relative hip angles, sine and cosine of a one-second clock and two ground-contact flags. We scale and clip the sensors to keep a fast joint from dominating a binary signal.

The first matrix multiplies those 8 numbers by 12 sets of weights. A bias shifts each result and tanh squashes it into the range from −1 to 1. A second layer does the same to produce two motor commands. Each command targets up to 5 radians per second, with torque limited by the simulator.

Count the values we can change. The hidden layer has 8 × 12 weights and 12 biases. The output layer has 12 × 2 weights and 2 biases. That's 134 numbers. Flatten them into a single array, called a genome, so we can copy and mutate a whole controller easily.

**Try it.** In a Python shell from the project root, run the following. Swap the signs and inspect the new angles.

```python
from engine.physics import World
w = World()
print(w.observe())
w.advance([1, -1])
print(w.observe())
```


## 3. Decide what counts as progress

[Fitness](../engine/fitness.py) is horizontal distance plus 0.05 per second survived, minus 1 for a fall and 0.001 times effort. Effort is the time integral of the average absolute motor command, a proxy for activity rather than physical energy. A trial stops at its time limit, when the torso drops below 0.62 units above ground or when it tilts past 1.25 radians.

For example, a robot that travels 4 units in 15 seconds with effort 8 and stays upright scores 4 + 0.75 − 0.008 = 4.742. If it covers the same distance and falls after 10 seconds with the same effort, it scores 3.492. The formula rewards survival but a fast fall can still beat standing still.

## 4. Evolve a population

[Training](../engine/train.py) starts with random parameters drawn from a normal distribution with standard deviation 0.55. The weights stay fixed during each trial. At the end of the generation [breed](../engine/evolution.py) copies the best 10% (rounded down, at least one) to preserve progress.

For each remaining slot, sample three indices with replacement and choose the highest scorer. This tournament gives weaker candidates a chance while favoring stronger ones. With crossover enabled, repeat the tournament and pick each parameter independently from either winner with equal probability. Mutation adds Gaussian noise of standard deviation 0.1 to each selected parameter. At a 10% rate, about 13 of 134 parameters change per child on average.

Why keep the mean if we save the winner? A high best score with a low mean can indicate one exceptional controller. A rising mean tells us that more of the population is succeeding. Elitism makes best fitness nondecreasing within a deterministic evolutionary run. It does not guarantee an improvement, and it does not apply to random search.

**Try it.** Run the following commands with identical budgets, then compare the highest score seen anywhere in each run.

```sh
python -m engine.train --method random --seed 104
python -m engine.train --method crossover --seed 104
```

Check the [experiment report](experiment.md) before drawing a conclusion from one seed. The pilot taught us how a robot could exploit our score by leaning forward.
