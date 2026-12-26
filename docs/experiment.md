# Can selection beat random search?

We gave each method the same budget of 40 controllers × 20 generations × at most 15 seconds. These are **800 scored trials** per method per seed. We also simulate each generation winner again for replay. Those extra runs do not influence selection. With five matched seeds and three methods, that makes 12,000 scored trials. Early falls mean actual CPU time varies.

Each cell below reports a median across seeds 101–105. Brackets show the minimum and maximum. Higher is better for all but falls. Distance is signed horizontal displacement in simulation units.

| Search | Best fitness | Flat distance | Unseen 6% uphill distance | Uphill falls |
| --- | ---: | ---: | ---: | ---: |
| Random | 12.08 [9.80, 14.72] | 11.34 [9.05, 13.98] | 9.39 [0.04, 11.65] | 1/5 |
| Mutation | 12.09 [11.31, 12.81] | 11.35 [10.57, 12.06] | 6.52 [−0.90, 9.41] | 2/5 |
| Crossover + mutation | 14.25 [13.87, 15.35] | 13.51 [13.13, 14.62] | 11.48 [3.69, 12.41] | 1/5 |

[Individual measurements](../experiments/results.json) · [Benchmark code](../experiments/benchmark.py)

Every method starts with the same population for a given seed. Random search draws fresh controllers each generation. We select the highest **flat fitness across the entire run**, breaking ties by earliest generation. We then replay that controller once on the slope with no further tuning. None of the 15 champions fell on flat ground.

Crossover + mutation beat random search on flat fitness in four of five pairs. The median flat distance was about 19% higher. Seed 102 was the exception. Mutation alone barely changed the median, and a random controller can be surprisingly effective. Five seeds are a small exploratory sample. The experiment does not establish that crossover always helps.

## What went wrong first

The [pilot](../experiments/pilot.json) used relative leg velocities, a wider ±1.05 radian joint limit, leg friction 1.3 and motor torque limit 4. At seed 27 the mutation champion reached 0.62 units, then mostly stood still. A forward lean can move the torso while both feet stay planted.

We tried several mechanical settings on development seed 7. The current design uses ±0.6 radians, friction 1.0, torque limit 22 and a one-cycle-per-second clock. Several variables changed together, so this comparison cannot isolate the effect of any single change. The clock provides timing. It never specifies a motor command. A useful follow-up would remove the clock while holding everything else fixed.

The new motion includes bounding and sliding. The score measures progress and survival, without enforcing alternating footsteps. Ground flags detect any contact along each capsule. Self-collisions are disabled. In particular, this simplified robot is a poor predictor of how real hardware would behave.

## Reproduce

From a clean checkout with dependencies installed, run `python -m experiments.benchmark`. Results are written to `experiments/results.json` and full logs to a unique folder under `runs/`. Run `python -m experiments.demo` to regenerate the dashboard data. Seed 104 is the median flat-distance crossover run. The seed 102 crossover champion fell on the uphill test.

Recorded on Windows x64, CPython 3.14.2 and Pymunk 7.4.0. Small floating-point differences across systems can change contact timing and subsequent generations. Compare distributions when changing platforms.

