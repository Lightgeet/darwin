"""The genome contains every weight and bias in row-major order."""

import numpy as np

SIZE = 8 * 12 + 12 + 12 * 2 + 2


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


def controller(genome):
    w1, b1, w2, b2 = unpack(genome)

    def act(sensors):
        hidden = np.tanh(sensors @ w1 + b1)
        return np.tanh(hidden @ w2 + b2)

    return act
