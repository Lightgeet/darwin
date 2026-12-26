"""Picklable entry point for a CPU-bound training process."""

from engine.train import run


def train(config, directory, stop):
    # run() flushes each complete row to disk before yielding. That log is
    # both the persistent replay and the source for live updates.
    for _ in run(config, directory, stop):
        pass
