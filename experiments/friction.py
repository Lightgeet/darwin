"""Paired friction study. See docs/friction-protocol.md before interpreting results."""

import argparse
import json
import platform
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from uuid import uuid4

import numpy as np
import pymunk

from engine.physics import HZ, RATE
from engine.train import Config, replay, run
from experiments.study import describe

SEEDS = list(range(301, 311))
FRICTIONS = (0.75, 1.15, 1.55)
TRAIN = 1.15
WEIGHTS = (0.0, 0.5)
BOOTSTRAP_SEED = 937
RESAMPLES = 10_000
METRICS = (
    "distance",
    "late_distance",
    "slip_speed",
    "airborne_fraction",
    "both_contact_fraction",
    "support_switches",
    "fell",
    "stalled",
    "seconds",
    "effort",
    "base_score",
)


def design():
    return [
        Config(
            method="crossover",
            clock=True,
            seed=seed,
            slip_weight=w,
            friction=TRAIN,
            terrain="flat",
            population=40,
            generations=20,
            seconds=15,
            mutation=0.1,
            crossover_rate=1.0,
        )
        for seed, w in product(SEEDS, WEIGHTS)
    ]


def evaluate_surface(genome, cfg, friction):
    test = cfg.model_copy(update={"friction": friction})
    row = replay(np.array(genome), test, test.terrain)
    return {
        "friction": friction,
        "base_score": row.get("base_score", row["score"]),
        "slip_cost": row.get("slip_cost", 0.0),
        **{
            key: row[key]
            for key in ("distance", "seconds", "fell", "effort", "score", "motion")
        },
    }


def evaluate(root, cfg):
    directory = root / f"{cfg.seed}-{cfg.slip_weight}"
    rows = list(run(cfg, directory))
    # Freeze before any transfer test. max() preserves the first winner on ties.
    winner = max(rows, key=lambda r: r["best"])
    genome = winner["genome"]
    surfaces = [evaluate_surface(genome, cfg, f) for f in FRICTIONS]
    reference = next(s for s in surfaces if s["friction"] == cfg.friction)
    if reference["score"] != winner["best"]:
        raise ValueError("Replayed winner differs from training score")
    return {
        "config": {
            **cfg.model_dump(),
            "friction": cfg.friction,
            "slip_weight": cfg.slip_weight,
        },
        "seed": cfg.seed,
        "slip_weight": cfg.slip_weight,
        "generation": winner["generation"],
        "genome": genome,
        "best": [row["best"] for row in rows],
        "surfaces": surfaces,
    }


def measurements(surface):
    motion = surface["motion"]
    return {**surface, **motion, "stalled": motion["late_distance"] < 1}


def paired(control, treatment):
    """Resample seed differences, never individual contacts, frames or trials."""
    delta = [
        b - a if a is not None and b is not None else None
        for a, b in zip(control, treatment, strict=True)
    ]
    sample = np.array([v for v in delta if v is not None])
    interval = None
    if len(sample) >= 2:
        rng = np.random.default_rng(BOOTSTRAP_SEED)
        replicates = rng.choice(sample, size=(RESAMPLES, len(sample))).mean(axis=1)
        interval = np.quantile(replicates, [0.025, 0.975]).tolist()
    return {**describe(delta), "delta": delta, "ci95": interval}


def summarize(group, friction, weight):
    return {
        "friction": friction,
        "slip_weight": weight,
        "falls": sum(r["fell"] for r in group),
        "stalls": sum(r["stalled"] for r in group),
        **{key: describe([r[key] for r in group]) for key in METRICS},
    }


def criteria(control, treatment):
    def retains(metric):
        ref = control[metric]["median"]
        return ref > 0 and treatment[metric]["median"] >= 0.9 * ref

    slip = control["slip_speed"]
    cost = treatment["slip_speed"]
    return {
        "slip": slip["n"] == cost["n"] == len(SEEDS)
        and slip["median"] > 0
        and cost["median"] <= 0.9 * slip["median"],
        "progress": retains("distance"),
        "late": retains("late_distance"),
        "falls": treatment["falls"] <= control["falls"],
        "stalls": treatment["stalls"] <= control["stalls"],
        "airtime": treatment["airborne_fraction"]["median"]
        <= control["airborne_fraction"]["median"] + 0.05,
    }


def joint_win(a, b):
    return (
        a["slip_speed"] is not None
        and b["slip_speed"] is not None
        and b["slip_speed"] < a["slip_speed"]
        and not b["fell"]
        and not b["stalled"]
        and b["distance"] >= 0.9 * a["distance"]
        and b["late_distance"] >= 0.9 * a["late_distance"]
        and b["airborne_fraction"] <= a["airborne_fraction"] + 0.05
    )


def analyze(runs):
    table = {
        (r["seed"], r["slip_weight"], s["friction"]): measurements(s)
        for r in runs
        for s in r["surfaces"]
    }
    expected = set(product(SEEDS, WEIGHTS, FRICTIONS))
    if set(table) != expected or sum(len(r["surfaces"]) for r in runs) != len(expected):
        raise ValueError("Expected one outcome per seed, weight and friction")
    summaries = []
    comparisons = []
    for f in FRICTIONS:
        groups = [[table[seed, w, f] for seed in SEEDS] for w in WEIGHTS]
        stats = [summarize(g, f, w) for g, w in zip(groups, WEIGHTS, strict=True)]
        summaries.extend(stats)
        checks = criteria(*stats)
        comparisons.append(
            {
                "friction": f,
                "passed": all(checks.values()),
                "checks": checks,
                "paired": {
                    k: paired([r[k] for r in groups[0]], [r[k] for r in groups[1]])
                    for k in METRICS
                },
                "joint_wins": [
                    s for s in SEEDS if joint_win(table[s, 0.0, f], table[s, 0.5, f])
                ],
            }
        )
    return {
        "summary": summaries,
        "comparisons": comparisons,
        "transfer_passed": all(
            c["passed"] for c in comparisons if c["friction"] != TRAIN
        ),
        "default_passed": all(c["passed"] for c in comparisons),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, help="New JSON path. Defaults to the new run directory."
    )
    args = parser.parse_args()
    root = Path("runs") / uuid4().hex
    output = args.output or root / "friction.json"
    if output.exists():
        parser.error("Choose a new output path to preserve previous results.")
    configs = design()
    print(f"Logs: {root}", flush=True)
    results = []
    with ProcessPoolExecutor(max_workers=3) as pool:
        for r in pool.map(evaluate, [root] * len(configs), configs):
            results.append(r)
            print(
                f"{len(results)}/{len(configs)} seed={r['seed']} weight={r['slip_weight']} generation={r['generation']}",
                flush=True,
            )
    data = {
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pymunk": pymunk.version,
            "system": platform.system(),
            "machine": platform.machine(),
        },
        "protocol": "f46bdee",
        "physics_hz": HZ,
        "control_hz": RATE,
        "training_friction": TRAIN,
        "seeds": SEEDS,
        "frictions": FRICTIONS,
        "weights": WEIGHTS,
        "bootstrap": {
            "seed": BOOTSTRAP_SEED,
            "resamples": RESAMPLES,
            "statistic": "mean",
            "percentiles": [2.5, 97.5],
            "delta": "treatment minus control",
        },
        "evaluations": sum(c.population * c.generations for c in configs),
        "runs": results,
        **analyze(results),
    }
    with output.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(f"Results: {output}")


if __name__ == "__main__":
    main()
