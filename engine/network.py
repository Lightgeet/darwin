"""The genome contains every weight and bias in row-major order."""

import numpy as np

SIZE = 8 * 12 + 12 + 12 * 2 + 2
CLOCK_INPUTS = slice(4, 6)
CLOCK_WEIGHTS = slice(CLOCK_INPUTS.start * 12, CLOCK_INPUTS.stop * 12)


def unpack(genome):
    if genome.shape != (SIZE,):
        raise ValueError(f"Expected a vector of {SIZE} parameters")
    return (
        genome[:96].reshape(8, 12),
        genome[96:108],
        genome[108:132].reshape(12, 2),
        genome[132:],
    )


def pack(*layers):
    return np.concatenate([layer.ravel() for layer in layers])


def controller(genome, *, clock=True, trace=None):
    """Optionally capture the actual decisions made at each control tick."""
    w1, b1, w2, b2 = unpack(genome)

    def act(sensors):
        if not clock:
            sensors = sensors.copy()
            sensors[CLOCK_INPUTS] = 0
        hidden = np.tanh(sensors @ w1 + b1)
        action = np.tanh(hidden @ w2 + b2)
        if trace is not None:
            trace.append(np.concatenate((sensors, hidden, action)))
        return action

    return act
