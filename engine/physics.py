"""Rigid body world. Positions are in simulation units, angles in radians."""

from dataclasses import dataclass, field
from math import atan, cos, hypot, isfinite, sin, tau

import numpy as np
import pymunk as pm

HZ = 60
SUBSTEPS = 3
RATE = HZ // SUBSTEPS
GRADES = {"flat": 0.0, "slope": 0.06}
DEFAULT_FRICTION = 1.15
HIPS = (-0.38, 0.38)
LENGTH = 0.95


@dataclass
class Trial:
    distance: float
    seconds: float
    fell: bool
    effort: float
    frames: list
    motion: dict = field(default_factory=dict)


class Motion:
    """Measure movement for replays and optional slip-aware selection."""

    def __init__(self, grade, seconds):
        self.grade = grade
        self.midpoint = seconds * HZ // 2
        self.mid_x = None
        self.steps = self.air = self.both = self.switches = 0
        self.previous_single = None
        self.slip_sum = 0.0
        self.contacts = 0

    def contact(self, arbiter, _space, _data):
        # Registered as (floor, leg), so point_b is on the moving capsule.
        leg = arbiter.shapes[1].body
        for point in arbiter.contact_point_set.points:
            velocity = leg.velocity_at_world_point(point.point_b)
            tangent = (velocity.x + self.grade * velocity.y) / hypot(1, self.grade)
            self.slip_sum += abs(tangent)
            self.contacts += 1

    def sample(self, touch, body):
        self.steps += 1
        if self.steps == self.midpoint:
            self.mid_x = body.position.x
        if not any(touch):
            self.air += 1
        elif all(touch):
            self.both += 1
        else:
            if self.previous_single is not None and self.previous_single != touch[0]:
                self.switches += 1
            self.previous_single = touch[0]

    def summary(self, distance):
        return {
            "airborne_fraction": self.air / self.steps,
            "both_contact_fraction": self.both / self.steps,
            "support_switches": self.switches,
            "slip_speed": self.slip_sum / self.contacts if self.contacts else None,
            "late_distance": distance - self.mid_x if self.mid_x is not None else 0.0,
        }


class World:
    def __init__(self, terrain="flat", *, motion=None, friction=DEFAULT_FRICTION):
        if not isfinite(friction) or not 0.1 <= friction <= 2:
            raise ValueError("Floor friction must be between 0.1 and 2.")
        self.tick = 0
        self.motion = motion
        self.grade = GRADES[terrain]
        space = self.space = pm.Space()
        space.gravity = (0, -9.81)
        space.collision_slop = 0.002
        floor = pm.Segment(
            space.static_body, (-500, -500 * self.grade), (500, 500 * self.grade), 0.01
        )
        floor.friction = friction
        floor.collision_type = 1
        space.add(floor)

        body = self.body = pm.Body(2, pm.moment_for_box(2, (1.12, 0.56)))
        body.position = (0, 1.24)
        body.angle = atan(self.grade)
        box = pm.Poly.create_box(body, (1.12, 0.56))
        box.filter = pm.ShapeFilter(group=1)
        space.add(body, box)
        self.legs, self.motors = [], []
        self.touch = [0, 0]
        for i, x in enumerate(HIPS):
            hip = body.local_to_world((x, -0.18))
            leg = pm.Body(
                0.45,
                pm.moment_for_segment(0.45, (0, -LENGTH / 2), (0, LENGTH / 2), 0.08),
            )
            leg.angle = body.angle + (-0.2 if i == 0 else 0.2)
            leg.position = hip + (
                sin(leg.angle) * LENGTH / 2,
                -cos(leg.angle) * LENGTH / 2,
            )
            shape = pm.Segment(leg, (0, -LENGTH / 2), (0, LENGTH / 2), 0.09)
            shape.friction = 1.0
            shape.collision_type = i + 2
            shape.filter = pm.ShapeFilter(group=1)
            pivot = pm.PivotJoint(body, leg, hip)
            limit = pm.RotaryLimitJoint(body, leg, -0.6, 0.6)
            motor = pm.SimpleMotor(body, leg, 0)
            motor.max_force = 22.0
            space.add(leg, shape, pivot, limit, motor)
            self.legs.append(leg)
            self.motors.append(motor)
            # Capture only the flags, avoiding a reference cycle through Space.
            flags = self.touch
            space.on_collision(
                1,
                i + 2,
                begin=lambda *_, k=i, flags=flags: flags.__setitem__(k, 1),
                separate=lambda *_, k=i, flags=flags: flags.__setitem__(k, 0),
                post_solve=motion.contact if motion else None,
            )

    def observe(self):
        b = self.body
        a, c = self.legs
        phase = tau * 1.0 * self.tick / RATE
        return np.array(
            [
                b.angle,
                b.angular_velocity / 6,
                (a.angle - b.angle) / 0.6,
                (c.angle - b.angle) / 0.6,
                sin(phase),
                cos(phase),
                *self.touch,
            ]
        ).clip(-1, 1)

    def advance(self, action):
        self.tick += 1
        for motor, u in zip(self.motors, action, strict=True):
            motor.rate = -5 * max(-1, min(1, float(u)))
        for _ in range(SUBSTEPS):
            self.space.step(1 / HZ)
            if self.motion:
                self.motion.sample(self.touch, self.body)

    def frame(self):
        return [
            round(v, 5)
            for v in (
                *self.body.position,
                self.body.angle,
                self.legs[0].angle,
                self.legs[1].angle,
                *self.touch,
            )
        ]


def simulate(
    policy,
    seconds=15,
    terrain="flat",
    record=False,
    *,
    friction=DEFAULT_FRICTION,
    measure_motion=False,
):
    """Collect diagnostics independently of pose storage for slip-aware training."""
    motion = Motion(GRADES[terrain], seconds) if record or measure_motion else None
    world = World(terrain, motion=motion, friction=friction)
    frames = [world.frame()] if record else []
    effort = 0.0
    for tick in range(1, seconds * RATE + 1):
        u = policy(world.observe())
        world.advance(u)
        effort += (abs(float(u[0])) + abs(float(u[1]))) / (2 * RATE)
        if record:
            frames.append(world.frame())
        x, y = world.body.position
        fell = y - x * world.grade < 0.62 or abs(world.body.angle) > 1.25
        if fell:
            break
    return Trial(
        x, tick / RATE, fell, effort, frames, motion.summary(x) if motion else {}
    )
