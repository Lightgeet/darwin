from types import SimpleNamespace

import numpy as np
import pymunk as pm
import pytest

from engine.network import SIZE, controller
from engine.physics import HZ, RATE, Motion, simulate


@pytest.mark.parametrize("terrain", ["flat", "slope"])
def test_stationary_robot_has_little_slip_and_does_not_step(terrain):
    policy = controller(np.zeros(SIZE))
    motion = simulate(policy, 3, terrain, record=True).motion
    assert motion["support_switches"] == 0
    assert motion["both_contact_fraction"] > 0.95
    assert motion["airborne_fraction"] < 0.05
    assert motion["slip_speed"] < 0.01
    assert abs(motion["late_distance"]) < 0.001


@pytest.mark.parametrize("terrain", ["flat", "slope"])
def test_recording_does_not_affect_physics(terrain):
    policy = controller(np.random.default_rng(14).normal(size=SIZE))
    control = simulate(policy, 3, terrain)
    recorded = simulate(policy, 3, terrain, record=True)
    assert control.motion == {} and control.frames == []
    assert control.distance == recorded.distance
    assert control.seconds == recorded.seconds
    assert control.fell == recorded.fell
    assert control.effort == recorded.effort
    assert recorded == simulate(policy, 3, terrain, record=True)
    midpoint = 3 * RATE // 2
    expected = (
        recorded.distance - recorded.frames[midpoint][0]
        if len(recorded.frames) > midpoint
        else 0
    )
    assert recorded.motion["late_distance"] == pytest.approx(expected, abs=0.00001)


def test_interrupted_support_and_early_stop():
    tracker = Motion(0, 2)
    body = pm.Body(1, 1)
    for touch in [(0, 0), (1, 0), (1, 1), (1, 0), (0, 0), (0, 1)]:
        tracker.sample(touch, body)
    summary = tracker.summary(2)
    assert summary["support_switches"] == 1
    assert summary["airborne_fraction"] == pytest.approx(2 / 6)
    assert summary["both_contact_fraction"] == pytest.approx(1 / 6)
    assert summary["late_distance"] == 0
    assert summary["slip_speed"] is None
    for i in range(7, HZ + 1):
        body.position = (i / HZ, 0)
        tracker.sample((1, 1), body)
    assert tracker.summary(0.25)["late_distance"] == pytest.approx(-0.75)


def test_contact_speed_includes_rotation_and_slope_projection():
    # At (0, -1), rotation contributes +2 to x velocity.
    # The grade 3/4 has unit tangent (0.8, 0.6).
    leg = pm.Body(1, 1)
    leg.angular_velocity = 2
    leg.velocity = (-2, 5)
    arbiter = SimpleNamespace(
        shapes=[None, SimpleNamespace(body=leg)],
        contact_point_set=SimpleNamespace(points=[SimpleNamespace(point_b=(0, -1))]),
    )
    tracker = Motion(0.75, 2)
    tracker.sample((1, 0), leg)
    tracker.contact(arbiter, None, None)
    leg.velocity = (-7, 0)
    tracker.contact(arbiter, None, None)
    assert tracker.summary(0)["slip_speed"] == pytest.approx((3 + 4) / 2)
