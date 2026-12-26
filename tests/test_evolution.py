import numpy as np
import pytest
from pydantic import ValidationError

from engine.evolution import breed, initialize
from engine.train import Config, generations, replay


def test_breeding_preserves_elites_and_improves_sphere():
    rng = np.random.default_rng(0)
    pop = initialize(rng, 40)
    start = np.min((pop**2).sum(axis=1))
    for _ in range(50):
        scores = -(pop**2).sum(axis=1)
        new = breed(pop, scores, rng)
        np.testing.assert_array_equal(new[:4], pop[np.argsort(-scores)[:4]])
        pop = new
    assert np.min((pop**2).sum(axis=1)) < 0.8 * start


def test_matched_budget_replay():
    cfg = Config(seed=104, generations=3, method="crossover", seconds=3)
    rows = list(generations(cfg))
    assert rows[0] == next(generations(cfg.model_copy(update={"method": "random"})))
    assert rows[0]["best"] <= rows[1]["best"] <= rows[2]["best"]
    for row in rows:
        assert replay(np.array(row["genome"]), cfg, "flat")["score"] == row["best"]


def test_bounds():
    with pytest.raises(ValidationError):
        Config(mutation=-1)
    with pytest.raises(ValidationError):
        Config(population=2)
