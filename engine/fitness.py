def fitness(trial):
    """One unit of distance is worth 20 seconds upright. A fall costs one unit."""
    return (
        trial.distance + 0.05 * trial.seconds - float(trial.fell) - 0.001 * trial.effort
    )
