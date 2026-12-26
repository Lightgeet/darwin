# DARWIN lab notebook

## 1. Give the controller a body

Start with [World](../engine/physics.py). Drop a box onto a floor under gravity and it settles. Attach two capsule legs using pivots and it can support itself. Add a motor and an angle limit at each hip and it can push against the floor. Friction turns that push into forward motion. There is no direct command to change the robot's position.

The physics solver advances 60 times per second. Every three steps the controller gets a new reading. Keeping each command for 50 ms reduces computation and gives the motors time to act. Each candidate starts in a fresh world to avoid inheriting the previous candidate's velocity or contact state.

## 2. Turn observations into decisions

In [network.py](../engine/network.py), a row of eight numbers describes tilt, rotation speed, two relative hip angles, two relative angular speeds and two ground-contact flags. We scale and clip the sensors to keep a fast joint from dominating a binary signal.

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
