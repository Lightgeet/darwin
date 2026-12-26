"""Reproduction is independent of the simulator and the objective."""

import numpy as np

from .network import CLOCK_WEIGHTS, SIZE


def initialize(rng, n):
    return rng.normal(0, 0.55, (n, SIZE))


def diversity(population, *, clock=True):
    """RMS deviation about the population centroid, excluding disabled inputs."""
    variances = population.var(axis=0)
    if not clock:
        variances = np.delete(variances, CLOCK_WEIGHTS)
    return float(np.sqrt(variances.mean()))


def breed(population, scores, rng, mutation=0.1, crossover=False, crossover_rate=1.0):
    n = len(population)
    elites = max(1, n // 10)
    next_gen = np.empty_like(population)
    next_gen[:elites] = population[np.argsort(-scores, kind="stable")[:elites]]

    def parents():
        choices = rng.integers(n, size=(n - elites, 3))
        winners = np.argmax(scores[choices], axis=1)
        return population[choices[np.arange(n - elites), winners]]

    children = parents()
    if crossover and crossover_rate > 0:
        # Rate applies per child. Within a participating child the mix stays
        # uniform. Avoid extra random draws at 0 and 1 for exact reproducibility.
        mixed = np.where(rng.random(children.shape) < 0.5, children, parents())
        if crossover_rate == 1:
            children = mixed
        else:
            selected = rng.random((len(children), 1)) < crossover_rate
            children = np.where(selected, mixed, children)
    mask = rng.random(children.shape) < mutation
    children[mask] += rng.normal(0, 0.1, mask.sum())
    next_gen[elites:] = children
    return next_gen
