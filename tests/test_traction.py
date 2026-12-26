"""Changing the floor or measurement mode must leave unrelated mechanics intact."""

import json
from pathlib import Path

import numpy as np
import pytest

from engine.network import controller
from engine.physics import DEFAULT_FRICTION, World, simulate


@pytest.fixture(scope="module")
def champion():
    sample = Path(__file__).resolve().parents[1] / "web/public/example.json"
    return json.loads(sample.read_text())["rows"][-1]


@pytest.mark.parametrize("friction", [0.1, 0.75, 1.15, 1.55, 2.0])
def test_friction_changes_only_the_floor_material(friction):
    world = World(friction=friction)
    floor = next(iter(world.space.static_body.shapes))
    assert floor.friction == friction
    assert all(next(iter(leg.shapes)).friction == 1 for leg in world.legs)
    assert world.frame() == World().frame()
    assert DEFAULT_FRICTION == 1.15


@pytest.mark.parametrize("friction", [0, 0.099, 2.01, float("inf"), float("nan")])
def test_invalid_friction_rejected_before_entering_solver(friction):
    with pytest.raises(ValueError, match="friction"):
        World(friction=friction)


@pytest.mark.parametrize("friction", [0.75, 1.15, 1.55])
@pytest.mark.parametrize("terrain", ["flat", "slope"])
def test_measuring_slip_without_frames_matches_recording(champion, terrain, friction):
    policy = controller(np.array(champion["genome"]))
    params = {"terrain": terrain, "friction": friction}
    plain = simulate(policy, **params)
    measured = simulate(policy, measure_motion=True, **params)
    recorded = simulate(policy, record=True, **params)
    assert not plain.motion and not plain.frames
    assert measured.frames == []
    assert measured.motion == recorded.motion
    assert measured.motion["slip_speed"] is not None
    assert measured.motion["slip_speed"] >= 0
    for field in ("distance", "seconds", "fell", "effort"):
        assert (
            getattr(plain, field)
            == getattr(measured, field)
            == getattr(recorded, field)
        )


def test_default_matches_explicit_reference_and_grip_matters(champion):
    policy = controller(np.array(champion["genome"]))
    original = simulate(policy, record=True)
    assert original == simulate(policy, friction=1.15, record=True)
    assert original.frames != simulate(policy, friction=0.75, record=True).frames
    assert original.frames != simulate(policy, friction=1.55, record=True).frames
