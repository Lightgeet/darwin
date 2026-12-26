"""Evaluate matched simulation budgets and transfer the winner to a new terrain."""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from engine.train import Config, replay, run

SEEDS = [101, 102, 103, 104, 105]
METHODS = ["mutation", "random", "crossover"]


def evaluate(pair):
    root, seed, method = pair
    cfg = Config(seed=seed, method=method)
    path = root / f"{method}-{seed}"

    champion = None
    for row in run(cfg, path):
        if champion is None or row["best"] > champion["best"]:
            champion = row
    slope = replay(np.array(champion["genome"]), cfg, "slope")
    result = {
        "seed": seed,
        "method": method,
        "generation": champion["generation"],
        "score": champion["best"],
        "distance": champion["replay"]["distance"],
        "fell": champion["replay"]["fell"],
        "slope_distance": slope["distance"],
        "slope_fell": slope["fell"],
    }
    (path / "result.json").write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    from uuid import uuid4

    root = Path("runs") / uuid4().hex
    with ProcessPoolExecutor(max_workers=3) as pool:
        results = list(
            pool.map(evaluate, [(root, s, m) for s in SEEDS for m in METHODS])
        )
    Path("experiments/results.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))
