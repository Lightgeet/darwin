import numpy as np

from engine.network import SIZE, controller, pack, unpack
from engine.physics import RATE, World, simulate


def test_genome_and_bounded_controls():
    g = np.random.default_rng(4).normal(size=SIZE)
    assert SIZE == 134
    np.testing.assert_array_equal(pack(*unpack(g)), g)
    act = controller(g)
    u = act(np.arange(8))
    assert u.shape == (2,) and np.all(abs(u) <= 1)
    np.testing.assert_array_equal(u, controller(g.copy())(np.arange(8)))


def test_motors_and_gravity():
    w = World()
    for _ in range(10):
        w.advance([0, 0])
    assert w.touch == [1, 1]
    before = w.observe()[2]
    w.advance([1, -1])
    assert w.observe()[2] > before


def test_trial_reset_and_replay():
    act = controller(np.zeros(SIZE))
    a = simulate(act, 2, record=True)
    assert a == simulate(act, 2, record=True)
    assert len(a.frames) == 2 * RATE + 1 and not a.fell
    assert abs(a.distance) < 0.01
