# Reading movement and the neural controller

## Did the robot actually travel?

Imagine a robot that leans as far forward as possible, then stands still. Its torso moved and its score improved. We need other measurements to tell that behavior apart from sustained movement. DARWIN records the following diagnostics during each generation winner's replay. By default they do not affect selection. A positive slip weight also collects them during candidate trials without storing the poses.

| Measurement | How to read it | Important limitation |
| --- | --- | --- |
| `late_distance` | Signed horizontal movement between halfway through the scheduled trial and its final pose. Positive values indicate continued progress. | Zero if the robot fell before halfway. Check `fell` and `seconds` alongside this value. |
| `airborne_fraction` | Fraction of elapsed physics steps with neither capsule on the ground. Large values can indicate bounding. | Includes the initial drop under gravity. |
| `both_contact_fraction` | Fraction of elapsed steps with both capsules touching the ground. | Touching does not tell us how much weight each leg supports. |
| `support_switches` | Count changes from one single-contact leg to the other, skipping intervals of zero or double contact. | A switch can occur across a jump. Brief contact flicker can add switches. This is not a step counter. |
| `slip_speed` | Mean absolute ground-parallel speed of the capsule surface at contact points, in simulation units per second. | A grazing contact gets the same weight as a load-bearing contact. Missing when there are no contact samples. |

Each trial has up to 60 physics samples per simulated second. At step 450 of a scheduled 15-second trial we store the torso position, then subtract it from the final position. We use elapsed steps as the denominator for contact fractions, so a fall can shorten the sample. The remaining fraction after subtracting airtime and double contact is the share with one leg touching.

### Why measure slip at the contact point?

A wheel can roll forward with no slipping because its rotation cancels its forward speed where it meets the road. The same idea applies to a rotating leg. Let **r** be the vector from its center of mass to a contact point. With angular speed ω the point's velocity is

```text
v_point = v_center + ω × (−r_y, r_x)
tangent = (1, grade) / sqrt(1 + grade²)
slip sample = abs(v_point · tangent)
```

In [physics.py](../engine/physics.py), Pymunk's post-solve callback supplies the contact point on the leg. The floor is stationary. We use the leg's velocity at that point and project it onto the unit tangent. Each reported point contributes one sample. Averaging absolute values prevents opposing slip directions from cancelling. A future measurement could weight samples by normal impulse to emphasize loaded contacts.

**Read the signals together.** In the bundled generation 20 replay for seed 104, the flat winner advanced 6.65 units after the midpoint, switched single-contact legs 29 times and was airborne 4.3% of the time. Its mean slip was 0.706 units per second. These observations show sustained movement with alternating contacts and appreciable slip. They cannot certify a human-like gait or isolate how much forward distance came from sliding.

## How does grip differ from a slip penalty?

**Floor friction** changes the physical interaction between the legs and ground. **Slip weight** changes how [fitness](../engine/fitness.py) ranks the resulting trials. Increasing the weight cannot change an already recorded robot's motor commands. It can change which robots become parents.

```text
cap = max(horizontal distance, 0)
proxy = elapsed seconds × mean absolute contact slip speed
slip cost = weight × min(cap, proxy)
training score = original score − slip cost
```

For example, if a robot covers 10 units in 15 seconds at a mean slip speed of 0.4 units/s, the proxy is 6 units. A weight of 0.5 subtracts 3 points. If no contact was observed, the cost uses the full cap multiplied by the weight. The proxy uses a contact-sample average multiplied by total time, including flight. It cannot measure the exact distance lost to sliding.

The [friction protocol](friction-protocol.md) changes only the floor when testing frozen controllers. High grip can make both motion and slip disappear. At coefficient 1.55, ten original winners and seven penalty-trained winners made less than one unit of second-half progress. Compare actual distances and stalls alongside relative improvements.

## What caused a motor decision?

Pause the replay and select **Rear motor** in the neural controller. Choose an incoming connection, then scrub forward. The weight stays fixed for that controller while the source activation changes. The product is one contribution to the motor's input. A negative activation through a negative weight makes a positive contribution.

```text
target activation = tanh(target bias + sum of source activation × weight)
```

The [inspector](../web/src/Network.jsx) colors nodes by signed activation and highlighted edges by signed contribution. Blue is positive, green is negative and gray is zero. The thicker selected edge corresponds to the chosen connection. Values in logs are rounded to six decimals, and displayed values to three, so manually recomputed products may differ slightly.

The [indexing helper](../web/src/neuralTrace.js) maps each link to its position in the [genome layout](research.md). Decision 1 occurs at time zero. It controls the first three physics steps. At the final pose the inspector holds the last command because no new decision follows. Only champion replays include traces, and older saved runs may lack them.

## Questions for an interview

- **Could a high score be misleading?** Describe the leaning example and explain what late distance adds. Then consider an agent that hops the whole way.
- **Why measure contact at 60 Hz if the network runs at 20 Hz?** Brief contacts can begin and end between decisions. Sampling only poses would miss some of them.
- **Can the inspector explain learning?** It explains the arithmetic of one decision. To investigate learning, compare controlled runs and population statistics across generations and seeds.

Run `python -m pytest tests/test_motion.py tests/test_traction.py` for checks on stationarity, slip, contact transitions, friction and unchanged dynamics. Run `npm --prefix web test` to check parameter mapping, all bundled decisions and replay timing.
