def slip_cost(trial, weight):
    """Charge for contact slip, capped at a fraction of positive progress."""
    if not weight:
        return 0.0
    if "slip_speed" not in trial.motion:
        raise ValueError("Slip scoring requires motion measurements")
    forward = max(0.0, trial.distance)
    speed = trial.motion["slip_speed"]
    # No sampled contacts means unknown slip. Apply the cap, not a free pass.
    amount = forward if speed is None else min(forward, trial.seconds * speed)
    return weight * amount


def fitness(trial, slip_weight=0.0):
    """One unit of distance is worth 20 seconds upright. A fall costs one unit."""
    base = (
        trial.distance + 0.05 * trial.seconds - float(trial.fell) - 0.001 * trial.effort
    )
    return base - slip_cost(trial, slip_weight)
