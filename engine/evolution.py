"""Reproduction is independent of the simulator and the objective."""

import numpy as np

from .network import SIZE


def initialize(rng, n):
    return rng.normal(0, 0.55, (n, SIZE))


def breed(population, scores, rng, mutation=0.1, crossover=False):
    n = len(population)
    elites = max(1, n // 10)
    next_gen = np.empty_like(population)
    next_gen[:elites] = population[np.argsort(-scores, kind="stable")[:elites]]

    def parents():
        choices = rng.integers(n, size=(n - elites, 3))
        winners = np.argmax(scores[choices], axis=1)
        return population[choices[np.arange(n - elites), winners]]

    children = parents()
    if crossover:
        children = np.where(rng.random(children.shape) < 0.5, children, parents())
    mask = rng.random(children.shape) < mutation
    children[mask] += rng.normal(0, 0.1, mask.sum())
    next_gen[elites:] = children
    return next_gen
