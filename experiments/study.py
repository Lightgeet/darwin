"""Factorial clock ablation with equal evaluation budgets and a held-out slope."""

import json
import platform
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from statistics import mean, median, variance
from uuid import uuid4

import numpy as np
import pymunk

from engine.physics import GRADES, HZ, RATE
from engine.train import Config, replay, run

SEEDS = list(range(201, 206))
METHODS = ("random", "mutation", "crossover")
CLOCKS = (True, False)


def design():
    return [
        Config(
            seed=seed,
            method=method,
            clock=clock,
            population=40,
            generations=20,
            seconds=15,
            mutation=0.1,
            crossover_rate=1.0,
            terrain="flat",
        )
        for seed, method, clock in product(SEEDS, METHODS, CLOCKS)
    ]


def evaluate(root, cfg):
    directory = root / f"{cfg.method}-{cfg.seed}-{int(cfg.clock)}"
    # Keep every generation on disk. Selection uses only flat-ground fitness.
    rows = list(run(cfg, directory))
    champion = max(rows, key=lambda r: r["best"])
    flat = champion["replay"]
    slope = replay(np.array(champion["genome"]), cfg, "slope")
    return {
        "seed": cfg.seed,
        "method": cfg.method,
        "clock": cfg.clock,
        "generation": champion["generation"],
        "first_score": rows[0]["best"],
        "first_distance": rows[0]["replay"]["distance"],
        "score": champion["best"],
        "distance": flat["distance"],
        "fell": flat["fell"],
        "motion": flat["motion"],
        "slope_distance": slope["distance"],
        "slope_fell": slope["fell"],
        "slope_motion": slope["motion"],
        **{key: [r[key] for r in rows] for key in ("diversity", "best", "mean")},
    }


def describe(values):
    # A run is the unit of analysis. Zero is a valid result, including for slip.
    sample = [x for x in values if x is not None]
    return {
        "n": len(sample),
        "mean": mean(sample) if sample else None,
        "median": median(sample) if sample else None,
        "variance": variance(sample) if len(sample) > 1 else None,
    }


def summarize(runs):
    summaries = []
    for method, clock in product(METHODS, CLOCKS):
        group = [r for r in runs if r["method"] == method and r["clock"] == clock]
        metrics = {
            k: [r[k] for r in group]
            for k in (
                "first_score",
                "first_distance",
                "score",
                "distance",
                "slope_distance",
            )
        }
        for k in group[0]["motion"]:
            metrics[k] = [r["motion"][k] for r in group]
            metrics["slope_" + k] = [r["slope_motion"][k] for r in group]
        metrics["initial_population_mean"] = [r["mean"][0] for r in group]
        metrics["final_population_mean"] = [r["mean"][-1] for r in group]
        metrics["initial_diversity"] = [r["diversity"][0] for r in group]
        metrics["final_diversity"] = [r["diversity"][-1] for r in group]
        metrics["fitness_gain"] = [r["score"] - r["first_score"] for r in group]
        summaries.append(
            {
                "method": method,
                "clock": clock,
                "falls": sum(r["fell"] for r in group),
                "slope_falls": sum(r["slope_fell"] for r in group),
                **{k: describe(v) for k, v in metrics.items()},
            }
        )
    return summaries


def contrasts(runs):
    matrix = {(r["seed"], r["method"], r["clock"]): r for r in runs}
    comparisons = [((m, True), (m, False)) for m in METHODS]
    for clock in CLOCKS:
        comparisons.extend(
            [
                ((a, clock), (b, clock))
                for a, b in (
                    ("crossover", "mutation"),
                    ("crossover", "random"),
                    ("mutation", "random"),
                )
            ]
        )
    result = []
    for a, b in comparisons:
        for metric in ("score", "distance", "slope_distance"):
            delta = [
                matrix[seed, *a][metric] - matrix[seed, *b][metric] for seed in SEEDS
            ]
            result.append(
                {
                    "a": a,
                    "b": b,
                    "metric": metric,
                    "wins": sum(d > 0 for d in delta),
                    "ties": sum(d == 0 for d in delta),
                    "delta": delta,
                    **describe(delta),
                }
            )
    return result


def main():
    root = Path("runs") / uuid4().hex
    configs = design()
    print(f"Writing logs to {root}", flush=True)
    with ProcessPoolExecutor(max_workers=3) as pool:
        runs = []
        for result in pool.map(evaluate, [root] * len(configs), configs):
            runs.append(result)
            print(
                f"{len(runs)}/{len(configs)}: {result['seed']} {result['method']} clock={result['clock']}, score={result['score']:.3f}",
                flush=True,
            )
    output = {
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pymunk": pymunk.version,
            "system": platform.system(),
            "machine": platform.machine(),
        },
        "physics_hz": HZ,
        "control_hz": RATE,
        "grades": GRADES,
        "seeds": SEEDS,
        "configs": [c.model_dump() for c in configs],
        "evaluations": sum(c.population * c.generations for c in configs),
        "runs": runs,
        "summary": summarize(runs),
        "contrasts": contrasts(runs),
    }
    Path("experiments/study.json").write_text(
        json.dumps(output, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
