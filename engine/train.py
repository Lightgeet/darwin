"""Train from the command line or import generations in a worker."""

import argparse
import json
from pathlib import Path
from typing import Literal
from uuid import uuid4

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from .evolution import breed, diversity, initialize
from .fitness import fitness, slip_cost
from .network import controller
from .physics import GRADES, RATE, simulate


class Config(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    seed: int = Field(7, ge=0, le=2**32 - 1)
    population: int = Field(40, ge=4, le=100)
    generations: int = Field(20, ge=1, le=100)
    seconds: int = Field(15, ge=1, le=30)
    mutation: float = Field(0.1, ge=0, le=1)
    crossover_rate: float = Field(1.0, ge=0, le=1)
    clock: bool = True
    method: Literal["mutation", "crossover", "random"] = "mutation"
    terrain: Literal["flat", "slope"] = "flat"
    # Preserve the baseline's exact archived configuration when both are default.
    slip_weight: float = Field(0.0, ge=0, le=1, exclude_if=lambda x: x == 0)
    friction: float = Field(1.15, ge=0.1, le=2, exclude_if=lambda x: x == 1.15)


def replay(genome, cfg, terrain):
    trace = []
    policy = controller(genome, clock=cfg.clock, trace=trace)
    trial = simulate(policy, cfg.seconds, terrain, record=True, friction=cfg.friction)
    result = {
        "terrain": terrain,
        "grade": GRADES[terrain],
        "fps": RATE,
        "frames": trial.frames,
        # Row i moves frame i to frame i+1. Rounding only affects the log.
        "activations": np.round(trace, 6).tolist(),
        "motion": trial.motion,
        "distance": trial.distance,
        "seconds": trial.seconds,
        "fell": trial.fell,
        "effort": trial.effort,
        "score": fitness(trial, cfg.slip_weight),
    }
    if cfg.slip_weight or cfg.friction != 1.15:
        result.update(
            friction=cfg.friction,
            base_score=fitness(trial),
            slip_cost=slip_cost(trial, cfg.slip_weight),
        )
    return result


def generations(cfg, stop=None):
    rng = np.random.default_rng(cfg.seed)
    pop = initialize(rng, cfg.population)
    for gen in range(1, cfg.generations + 1):
        scores = np.empty(cfg.population)
        for i, g in enumerate(pop):
            if stop is not None and stop.is_set():
                return
            policy = controller(g, clock=cfg.clock)
            trial = simulate(
                policy,
                cfg.seconds,
                cfg.terrain,
                friction=cfg.friction,
                measure_motion=cfg.slip_weight > 0,
            )
            scores[i] = fitness(trial, cfg.slip_weight)
        winner = scores.argmax()
        genome = pop[winner]
        yield {
            "generation": gen,
            "best": float(scores[winner]),
            "mean": float(scores.mean()),
            "diversity": diversity(pop, clock=cfg.clock),
            "genome": genome.tolist(),
            "replay": replay(genome, cfg, cfg.terrain),
        }
        if cfg.method == "random":
            pop = initialize(rng, cfg.population)
        else:
            pop = breed(
                pop,
                scores,
                rng,
                cfg.mutation,
                cfg.method == "crossover",
                cfg.crossover_rate,
            )


def run(cfg, directory, stop=None):
    directory.mkdir(parents=True, exist_ok=False)
    (directory / "config.json").write_text(cfg.model_dump_json(indent=2))
    with (directory / "generations.jsonl").open("w") as log:
        for row in generations(cfg, stop):
            log.write(json.dumps(row, separators=(",", ":")) + "\n")
            log.flush()
            yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name, field in Config.model_fields.items():
        if isinstance(field.default, bool):
            parser.add_argument(
                "--" + name,
                action=argparse.BooleanOptionalAction,
                default=field.default,
            )
            continue
        parser.add_argument(
            "--" + name.replace("_", "-"),
            type=type(field.default),
            default=field.default,
        )
    cfg = Config(**vars(parser.parse_args()))
    path = Path("runs") / uuid4().hex
    print("Writing", path, flush=True)
    for row in run(cfg, path):
        print(
            f"Generation {row['generation']:3}  best {row['best']:7.3f}  mean {row['mean']:7.3f}  distance {row['replay']['distance']:7.3f}",
            flush=True,
        )


if __name__ == "__main__":
    main()
