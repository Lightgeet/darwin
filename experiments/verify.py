"""Check the published data in memory, without retraining or replacing files."""

import json
from pathlib import Path

import numpy as np

from engine.train import Config, replay
from experiments import friction
from experiments.study import SEEDS, contrasts, design

ROOT = Path(__file__).resolve().parents[1]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify_example(data, baseline):
    cfg = Config.model_validate(data["config"])
    check(
        cfg == Config(method="crossover", seed=104), "Unexpected example configuration"
    )
    rows = data["rows"]
    check(len(rows) == cfg.generations, "Incomplete example")
    for i, row in enumerate(rows, 1):
        name = f"Generation {i}"
        check(row["generation"] == i, f"{name} is missing or out of order")
        actual = replay(np.array(row["genome"]), cfg, cfg.terrain)
        for key, value in actual.items():
            check(row["replay"].get(key) == value, f"{name} replay mismatch in {key}")
        check(row["best"] == actual["score"], f"{name} fitness mismatch")

    best = max(rows, key=lambda r: r["best"])
    record = next(
        r for r in baseline if r["seed"] == cfg.seed and r["method"] == cfg.method
    )
    slope = replay(np.array(best["genome"]), cfg, "slope")
    observed = {
        "generation": best["generation"],
        "score": best["best"],
        "distance": best["replay"]["distance"],
        "fell": best["replay"]["fell"],
        "slope_distance": slope["distance"],
        "slope_fell": slope["fell"],
    }
    for key, value in observed.items():
        check(record[key] == value, f"Original benchmark mismatch in {key}")


def check_stats(stats, values, name):
    check(stats["n"] == len(values), f"{name} sample size mismatch")
    expected = [np.mean(values), np.median(values), np.var(values, ddof=1)]
    actual = [stats[key] for key in ("mean", "median", "variance")]
    check(
        np.allclose(expected, actual, rtol=1e-10, atol=1e-12),
        f"{name} statistics mismatch",
    )


def verify_study(data):
    configs = design()
    check(data["seeds"] == SEEDS, "Study seed order mismatch")
    check(
        data["configs"] == [cfg.model_dump() for cfg in configs],
        "Study configuration mismatch",
    )
    check(
        data["evaluations"] == sum(c.population * c.generations for c in configs),
        "Budget mismatch",
    )
    records = {}
    for cfg, run in zip(configs, data["runs"], strict=True):
        key = cfg.seed, cfg.method, cfg.clock
        check(
            key == (run["seed"], run["method"], run["clock"]), f"Run mismatch at {key}"
        )
        check(
            len(run["best"]) == cfg.generations
            and run["score"] == max(run["best"])
            and run["generation"] == run["best"].index(run["score"]) + 1,
            f"Winner mismatch at {key}",
        )
        records[key] = run
    # The design fixes group order and the direction of each contrast. This
    # matters for the UI, which looks up A minus B and labels table columns.
    groups = [(g["method"], g["clock"]) for g in data["summary"]]
    expected_groups = list(dict.fromkeys((c.method, c.clock) for c in configs))
    check(groups == expected_groups, "Study groups or order mismatch")

    def labels(rows):
        return [(tuple(c["a"]), tuple(c["b"]), c["metric"]) for c in rows]

    check(
        labels(data["contrasts"]) == labels(contrasts(data["runs"])),
        "Unexpected contrast labels or direction",
    )
    for group in data["summary"]:
        pair = group["method"], group["clock"]
        rows = [records[seed, *pair] for seed in data["seeds"]]
        for field in ("score", "distance", "slope_distance"):
            check_stats(group[field], [r[field] for r in rows], f"{pair} {field}")
        for field, key in [("fell", "falls"), ("slope_fell", "slope_falls")]:
            check(group[key] == sum(r[field] for r in rows), f"{pair} {key} mismatch")
    for contrast in data["contrasts"]:
        a, b, k = contrast["a"], contrast["b"], contrast["metric"]
        label = f"{a} vs {b} {k}"
        delta = [records[s, *a][k] - records[s, *b][k] for s in data["seeds"]]
        check(contrast["delta"] == delta, f"{label} paired differences mismatch")
        check(
            contrast["wins"] == sum(d > 0 for d in delta)
            and contrast["ties"] == delta.count(0),
            f"{label} wins or ties mismatch",
        )
        check_stats(contrast, delta, label)


def verify_traction(data):
    """Re-run every frozen controller. No selection or genetic search here."""
    configs = friction.design()
    check(
        data["evaluations"] == sum(cfg.population * cfg.generations for cfg in configs),
        "Friction budget mismatch",
    )
    check(
        data["frictions"] == list(friction.FRICTIONS)
        and data["weights"] == list(friction.WEIGHTS)
        and data["seeds"] == friction.SEEDS,
        "Unexpected friction conditions",
    )
    for cfg, run in zip(configs, data["runs"], strict=True):
        label = f"Seed {cfg.seed}, penalty {cfg.slip_weight}"
        check(
            cfg == Config(**run["config"])
            and (run["seed"], run["slip_weight"]) == (cfg.seed, cfg.slip_weight),
            f"{label} configuration mismatch",
        )
        scores = run["best"]
        check(
            len(scores) == cfg.generations
            and run["generation"] == scores.index(max(scores)) + 1,
            f"{label} wrong winner",
        )
        for mu, saved in zip(friction.FRICTIONS, run["surfaces"], strict=True):
            actual = friction.evaluate_surface(run["genome"], cfg, mu)
            check(saved == actual, f"{label} replay mismatch at friction {mu}")
            if mu == cfg.friction:
                check(
                    actual["score"] == max(scores), f"{label} training score mismatch"
                )
    for key, expected in friction.analyze(data["runs"]).items():
        check(data[key] == expected, f"Friction study mismatch in {key}")


def main():
    def read(name):
        return json.loads((ROOT / name).read_text())

    verify_study(read("experiments/study.json"))
    print("Verified 30 study records, six outcome summaries and 27 paired comparisons.")
    verify_traction(read("experiments/friction.json"))
    print("Verified all 60 friction replays, summaries and paired decisions.")
    verify_example(read("web/public/example.json"), read("experiments/results.json"))
    print(
        "Replayed all 20 example winners exactly and matched the seed 104 benchmark on both terrains."
    )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, StopIteration) as error:
        raise SystemExit(
            f"Verification failed: {error}. Check the data and the recorded Python/physics versions."
        ) from error
