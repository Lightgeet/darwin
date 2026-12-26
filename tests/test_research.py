import json
import sys
from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError

from engine.evolution import breed, diversity, initialize
from engine.network import CLOCK_WEIGHTS, SIZE, controller, unpack
from engine.physics import World
from engine.train import Config, main, replay
from experiments.study import contrasts, describe, design, evaluate, summarize


def test_crossover_rate_endpoints_and_per_child_gate():
    # Every parameter encodes its parent's ID. With no mutation a child
    # comprises either one intact parent or values from two tournaments.
    pop = np.repeat(np.arange(40, dtype=float)[:, None], SIZE, axis=1)

    def draw(cross, rate):
        return breed(pop, np.arange(40), np.random.default_rng(4), 0, cross, rate)

    a, b, c = [draw(True, rate) for rate in (0, 0.5, 1)]
    np.testing.assert_array_equal(a, draw(False, 1))
    assert np.any(np.any(a != b, axis=1))
    assert np.any(np.any(b != c, axis=1))
    for i in range(len(a)):
        assert np.array_equal(b[i], a[i]) or np.array_equal(b[i], c[i])
    # In the all-crossover path retain the original draw order.
    rng = np.random.default_rng(4)
    parent_a = rng.integers(40, size=(36, 3)).max(axis=1)
    mask = rng.random((36, SIZE)) < 0.5
    parent_b = rng.integers(40, size=(36, 3)).max(axis=1)
    np.testing.assert_array_equal(c[4:], np.where(mask, pop[parent_a], pop[parent_b]))


def test_diversity_ignores_disabled_loci():
    pop = np.zeros((2, SIZE))
    assert diversity(pop) == 0
    pop[:, CLOCK_WEIGHTS] = np.array([[-1], [1]])
    assert diversity(pop) == pytest.approx(np.sqrt(24 / 134))
    assert diversity(pop, clock=False) == 0
    pop[0, :] = -1
    pop[1, :] = 1
    assert diversity(pop) == diversity(pop, clock=False) == 1


@pytest.mark.parametrize("clock", [True, False])
def test_logged_activation_matches_actual_sensor_tick_and_replay(clock):
    cfg = Config(seconds=3, clock=clock)
    genome = initialize(np.random.default_rng(8), 1)[0]
    record = replay(genome, cfg, "slope")
    world = World("slope")
    w1, b1, w2, b2 = unpack(genome)
    assert len(record["activations"]) == len(record["frames"]) - 1
    assert record["frames"][0] == world.frame()
    for i, logged in enumerate(record["activations"]):
        sensors = world.observe()
        if not clock:
            sensors[4:6] = 0
        hidden = np.tanh(sensors @ w1 + b1)
        action = np.tanh(hidden @ w2 + b2)
        np.testing.assert_allclose(
            logged, np.r_[sensors, hidden, action], atol=5.1e-7, rtol=0
        )
        world.advance(action)
        assert record["frames"][i + 1] == world.frame()


def test_clock_ablation_is_isolated_and_does_not_mutate_sensors():
    genome = initialize(np.random.default_rng(11), 1)[0]
    observation = World().observe()
    original = observation.copy()
    masked = controller(genome, clock=False)(observation)
    np.testing.assert_array_equal(observation, original)
    np.testing.assert_allclose(
        masked, controller(np.r_[genome[:48], np.zeros(24), genome[72:]])(original)
    )
    assert not np.allclose(masked, controller(genome)(original))


def test_config_and_cli(monkeypatch, tmp_path):
    assert Config().clock and Config().crossover_rate == 1
    for kwargs in [
        {"clock": "false"},
        {"crossover_rate": 1.1},
        {"crossover_rate": -0.1},
    ]:
        with pytest.raises(ValidationError):
            Config(**kwargs)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "train",
            "--generations",
            "1",
            "--seconds",
            "1",
            "--population",
            "4",
            "--method",
            "crossover",
            "--no-clock",
            "--crossover-rate",
            "0.25",
        ],
    )
    main()
    path = next(Path("runs").glob("*/config.json"))
    cfg = Config.model_validate_json(path.read_text())
    assert cfg.clock is False and cfg.crossover_rate == 0.25


def test_held_out_terrain_uses_flat_winner(tmp_path):
    cfg = Config(
        seed=17, seconds=1, population=4, generations=4, method="random", clock=False
    )
    observed = evaluate(tmp_path, cfg)
    log = next(tmp_path.glob("*/generations.jsonl"))
    rows = [json.loads(s) for s in log.read_text().splitlines()]
    best = max(rows, key=lambda r: r["best"])
    assert all(r["replay"]["terrain"] == "flat" for r in rows)
    assert observed["generation"] == best["generation"]
    assert (
        observed["slope_distance"]
        == replay(np.array(best["genome"]), cfg, "slope")["distance"]
    )


def test_study_budget_and_recomputable_statistics():
    source = Path(__file__).resolve().parents[1] / "experiments" / "study.json"
    data = json.loads(source.read_text())
    assert data["configs"] == [cfg.model_dump() for cfg in design()]
    assert len(data["runs"]) == len(data["configs"]) == 30
    assert (
        sum(c["population"] * c["generations"] for c in data["configs"])
        == data["evaluations"]
        == 24000
    )
    first = {}
    for row, cfg in zip(data["runs"], data["configs"], strict=True):
        assert all(row[k] == cfg[k] for k in ("seed", "method", "clock"))
        assert (
            len(row["best"])
            == len(row["mean"])
            == len(row["diversity"])
            == cfg["generations"]
        )
        assert row["score"] == max(row["best"])
        assert row["generation"] == row["best"].index(row["score"]) + 1
        key = (row["seed"], row["clock"])
        initial = (
            row["first_score"],
            row["first_distance"],
            row["mean"][0],
            row["diversity"][0],
        )
        assert first.setdefault(key, initial) == initial
    assert describe([0, 2, 4, None]) == {"n": 3, "mean": 2, "median": 2, "variance": 4}
    # JSON converts contrast labels from tuples to lists.
    assert data["contrasts"] == json.loads(json.dumps(contrasts(data["runs"])))
    assert data["summary"] == summarize(data["runs"])
