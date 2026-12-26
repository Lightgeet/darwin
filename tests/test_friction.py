"""Regression tests for scoring, matched surfaces and the frozen protocol."""

import json
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from engine.fitness import fitness, slip_cost
from engine.physics import Trial
from engine.train import Config, main
from experiments.friction import (
    FRICTIONS,
    SEEDS,
    analyze,
    criteria,
    design,
    evaluate,
    evaluate_surface,
    joint_win,
    paired,
)


@pytest.mark.parametrize(
    ("distance", "speed", "expected"),
    [
        (8, 0.25, 0.5),
        (8, 3, 4),
        (8, None, 4),
        (8, 0, 0),
        (0, 0.1, 0),
        (-2, 1, 0),
    ],
)
def test_penalty_charges_elapsed_slip_and_caps_positive_progress(
    distance, speed, expected
):
    trial = Trial(distance, 4, True, 3, [], {"slip_speed": speed})
    base = distance + 0.05 * 4 - 1 - 0.003
    assert fitness(trial) == base
    assert slip_cost(trial, 0.5) == expected
    assert fitness(trial, 0.5) == base - expected


def test_no_contact_is_different_from_disabled_instrumentation():
    trial = Trial(2, 4, False, 0, [])
    assert slip_cost(trial, 0) == 0
    with pytest.raises(ValueError, match="motion measurements"):
        fitness(trial, 0.5)


def test_cli_bounds_and_roundtrip(tmp_path, monkeypatch):
    for invalid in (
        {"friction": 0.09},
        {"friction": float("nan")},
        {"friction": 2.1},
        {"slip_weight": -0.1},
        {"slip_weight": 1.1},
    ):
        with pytest.raises(ValidationError):
            Config(**invalid)
    legacy = Config().model_dump()
    assert "slip_weight" not in legacy and "friction" not in legacy
    assert Config(**legacy).friction == 1.15 and Config(**legacy).slip_weight == 0
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "train",
            "--friction",
            "0.75",
            "--slip-weight",
            "0.5",
            "--seconds",
            "2",
            "--population",
            "4",
            "--generations",
            "1",
        ],
    )
    main()
    directory = next(Path("runs").iterdir())
    config = Config.model_validate_json((directory / "config.json").read_text())
    assert config.friction == 0.75 and config.slip_weight == 0.5
    row = json.loads((directory / "generations.jsonl").read_text())
    recorded = row["replay"]
    assert recorded["friction"] == config.friction
    assert (
        recorded["base_score"] - recorded["slip_cost"]
        == recorded["score"]
        == row["best"]
    )


def test_winner_frozen_before_transfer(tmp_path):
    cfg = Config(
        seed=11,
        method="crossover",
        slip_weight=0.5,
        population=4,
        generations=3,
        seconds=2,
    )
    outcome = evaluate(tmp_path, cfg)
    rows = [
        json.loads(s)
        for s in next(tmp_path.glob("*/generations.jsonl")).read_text().splitlines()
    ]
    assert all(row["replay"]["friction"] == 1.15 for row in rows)
    best = max(rows, key=lambda r: r["best"])
    assert outcome["generation"] == best["generation"]
    assert outcome["genome"] == best["genome"]
    assert outcome["surfaces"] == [
        evaluate_surface(best["genome"], cfg, f) for f in FRICTIONS
    ]


def test_unmeasured_slip_stalling_and_flight_cannot_win():
    a = {
        "slip_speed": 0.5,
        "distance": 10,
        "late_distance": 5,
        "airborne_fraction": 0.1,
        "fell": False,
        "stalled": False,
    }
    b = {
        **a,
        "slip_speed": 0.4,
        "distance": 9,
        "late_distance": 4.5,
        "airborne_fraction": 0.15,
    }
    assert joint_win(a, b)
    for bad in [
        {"slip_speed": None},
        {"slip_speed": 0.5},
        {"distance": 8.99},
        {"late_distance": 4.49},
        {"fell": True},
        {"stalled": True},
        {"airborne_fraction": 0.151},
    ]:
        assert not joint_win(a, {**b, **bad})


def test_median_gates_include_stalls_and_positive_reference():
    ref = {
        "slip_speed": {"n": 10, "median": 1},
        "distance": {"median": 10},
        "late_distance": {"median": 5},
        "airborne_fraction": {"median": 0.1},
        "falls": 0,
        "stalls": 0,
    }
    treatment = {
        **ref,
        "slip_speed": {"n": 10, "median": 0.9},
        "distance": {"median": 9},
        "late_distance": {"median": 4.5},
    }
    assert all(criteria(ref, treatment).values())
    for change in [
        {"slip_speed": {"n": 9, "median": 0.8}},
        {"slip_speed": {"n": 10, "median": 0.91}},
        {"stalls": 1},
        {"falls": 1},
        {"airborne_fraction": {"median": 0.151}},
        {"distance": {"median": 8.99}},
        {"late_distance": {"median": 4.49}},
    ]:
        assert not all(criteria(ref, {**treatment, **change}).values())
    assert not criteria({**ref, "late_distance": {"median": 0}}, treatment)["late"]


def test_paired_deltas_preserve_missing_values_and_seed_order():
    result = paired([1, 2, 3, None], [3, 4, 5, 100])
    assert result["n"] == 3 and result["delta"] == [2, 2, 2, None]
    assert result["ci95"] == [2, 2] and result["variance"] == 0
    assert paired([None], [0])["ci95"] is None


def test_published_friction_evidence():
    data = json.loads(
        (Path(__file__).resolve().parents[1] / "experiments/friction.json").read_text()
    )
    assert data["seeds"] == SEEDS == list(range(301, 311))
    assert data["frictions"] == list(FRICTIONS) == [0.75, 1.15, 1.55]
    assert (
        data["evaluations"]
        == sum(c.population * c.generations for c in design())
        == 16000
    )
    runs = data["runs"]
    for cfg, r in zip(design(), runs, strict=True):
        assert cfg == Config.model_validate(r["config"])
        assert (r["seed"], r["slip_weight"]) == (cfg.seed, cfg.slip_weight)
        assert len(r["genome"]) == 134 and len(r["best"]) == 20
        assert r["generation"] == r["best"].index(max(r["best"])) + 1
        assert [s["friction"] for s in r["surfaces"]] == data["frictions"]
        assert r["surfaces"][1]["score"] == max(r["best"])
        for s in r["surfaces"]:
            assert s["score"] == s["base_score"] - s["slip_cost"]
    assert analyze(list(reversed(runs))) == {
        k: data[k]
        for k in ("summary", "comparisons", "transfer_passed", "default_passed")
    }
    with pytest.raises(ValueError, match="one outcome"):
        analyze(runs[1:] + [runs[1]])
