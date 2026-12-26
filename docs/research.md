# Is the robot learning to move?

A robot can improve its score by leaning once, sliding on its feet, bounding or alternating support. We need two kinds of evidence. A **controlled experiment** tests whether selection improves the search. **Motion measurements** tell us what that search actually found.

Start with the [lab notebook](guide.md) for the construction steps. The [experiment report](experiments.md) applies the tests below to 24,000 scored trials.

## 1. Inspect the controller as it acts

Imagine pausing a replay just as the rear leg touches the floor. The contact flag changes, which can alter all twelve hidden activations and both motor commands. In [network.py](../engine/network.py), a forward pass computes

$$
h_j = \tanh\left(b_j + \sum_{i=1}^{8} x_i W_{ij}\right), \qquad
u_k = \tanh\left(c_k + \sum_{j=1}^{12} h_j V_{jk}\right).
$$

A connection contributes its **source activation times its weight**. A weight of −0.8 receiving an activation of −0.5 contributes +0.4 to the sum before the bias and tanh. Saturation matters. Once the sum is already large, a substantial change in one input can have a tiny effect on the output.

The genome is a flat array. Python slices below use zero-based indexing and exclude the right endpoint.

| Slice | Shape | Meaning |
| --- | --- | --- |
| `0:96` | 8 × 12 | Sensor-to-hidden weights |
| `96:108` | 12 | Hidden biases |
| `108:132` | 12 × 2 | Hidden-to-motor weights |
| `132:134` | 2 | Motor biases |

[Training](../engine/train.py) performs an instrumented replay for each generation winner. At decision index *i*, the controller records eight normalized observations, twelve hidden activations and two commands. These 22 values drive the transition from pose *i* to pose *i + 1*. The final pose has no new decision. A 15-second trial at 20 decisions per second has 300 decisions and 301 poses. A fall shortens both sequences.

The recorded values are rounded to six decimal places after inference. The motors receive the original numbers. Recomputing a hidden activation from the rounded inputs may differ by a few millionths. Computing the network from animated poses alone would lose angular speeds and introduce false decisions between recorded ticks.

**Interview question.** Why use a network this small? With eight inputs and two outputs, 134 parameters are enough to test whether simple feedback works. Searching a large network would consume more trials. A recurrent controller could learn internal state, at the cost of more parameters and another state to reset each trial.

## 2. Isolate the effect of the clock

The clock supplies sine and cosine of a one-second cycle. Together they identify phase, even at points where sine alone repeats the same value. There is no predetermined left or right motor sequence.

To test the value of that timing cue, set `clock=False` in [Config](../engine/train.py) or use `--no-clock`. The controller sets indices 4 and 5 to zero on a copy of each observation. Initial genomes, observation layout, physics, scoring rule and evaluation budget remain unchanged. The controls are trained from scratch under each setting.

The 24 weights at indices 48 through 71 receive no signal when the clock is disabled. They can drift under mutation and crossover, but changing only those weights cannot affect decisions. The remaining 110 parameters can still produce periodic behavior through feedback between the body and environment. This experiment jointly removes timing information and 24 effective parameters. It does not compare all possible ways of supplying 8 useful inputs.

**Interview question.** Why train again instead of switching off the clock at replay time? Retraining asks whether a population can evolve useful behavior without that information. Switching it off only at replay time asks whether an already trained controller depends on the clock. Both are valid but answer different questions.

## 3. Separate inheritance from chance

A random search can improve its best observed score simply by taking more samples. Compare the **best candidate anywhere in each run** under equal budgets, including all random candidates. Also compare the population mean. Selection should make useful controllers more common, even if a lucky random search finds one exceptional candidate.

The [breeding code](../engine/evolution.py) samples three competitors per tournament with replacement, preserves elites and mutates non-elites. In crossover mode, a per-child probability $p_c$ determines whether a child mixes two parents. For participating children, each locus independently selects either parent's parameter with equal probability.

- At $p_c=0$, the run follows the mutation-only random draw sequence.
- At $p_c=1$, all non-elites mix using the original uniform crossover sequence.
- At $p_c=0.5$, about half the non-elites participate over repeated draws. The actual fraction can differ, and the same parent can win both tournaments.

Mutation independently changes each parameter with probability $p_m$. The expected number changed per child is $134 p_m$. When clock inputs are masked, only $110 p_m$ changes on average can affect the policy. With independent Gaussian increments of standard deviation 0.1, the variance of the added noise per parameter is $0.01 p_m$.

**Interview question.** Why could crossover hurt? A hidden unit's input weights may only be useful alongside particular output weights. Mixing individual numbers can break this coordination. A future comparison could inherit entire hidden units together with their outgoing weights.

## 4. Detect loss of diversity

Picture a population of near-identical copies of one good robot. The mean score might be high while almost no new behaviors are being tried. To measure genetic spread, [diversity](../engine/evolution.py) computes the root mean square deviation around the population centre.

$$
D = \sqrt{\frac{1}{NP}\sum_{i=1}^{N}\sum_{j=1}^{P}(g_{ij}-\bar g_j)^2}.
$$

Here $N$ counts controllers and $P$ counts eligible parameters, 134 with the clock or 110 without it. A population of exact copies has zero diversity up to floating-point error. Two chromosomes containing all −1s and all +1s have diversity 1. NumPy takes the population variance of each eligible column, averages those variances, then takes the square root. This is linear in the size of the population matrix.

We use a population denominator here because every current controller is observed. The [experiment report](experiments.md) uses **sample** variance across independent seeds because those runs represent a sample of possible outcomes.

**Interview question.** Does a low value prove premature convergence? No. The search might have found a good solution. And different genomes can behave identically because hidden units can be permuted or saturated. An alternative would measure variation in motor commands on a fixed bank of sensor observations.

## 5. Look for reward exploitation

[Physics](../engine/physics.py) measures the winning behavior without feeding these diagnostics into [fitness](../engine/fitness.py). See the [motion guide](motion.md) for how each signal is measured and how to inspect a motor decision in the dashboard.

Large sustained displacement plus repeated support changes is stronger evidence for locomotion than a single high score. Substantial slip or airtime makes a claim of human-like walking inappropriate. The [friction study](friction.md) subsequently tested both higher and lower grip without retraining.

**Interview question.** Why leave these metrics out of the first study’s fitness? Adding a slip penalty changes the objective. Measuring slip first makes it possible to design a later experiment that changes only the penalty and checks its effect on both distance and contact behavior.
