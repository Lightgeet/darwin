"""Replay frozen pairs from the traction study without any new selection."""

import json
from math import isclose
from pathlib import Path

import numpy as np
from fastapi import APIRouter, HTTPException

from engine.train import Config, replay

router = APIRouter()
STUDY = Path(__file__).resolve().parents[1] / "experiments" / "friction.json"


def consistent(actual, archived):
    """Don't present divergent local re-simulations as the published motion."""
    motion = actual["motion"]
    expected = archived["motion"]

    def close(a, b):
        return a == b if None in (a, b) else isclose(a, b, abs_tol=1e-5)

    return (
        actual["fell"] == archived["fell"]
        and all(close(actual[k], archived[k]) for k in ("distance", "seconds"))
        and all(close(motion[k], expected[k]) for k in expected)
    )


@router.get("/api/traction/{seed}")
def pair(seed: int, friction: float = 1.15):
    study = json.loads(STUDY.read_text(encoding="utf-8"))
    if seed not in study["seeds"] or friction not in study["frictions"]:
        raise HTTPException(404, "Unknown seed or friction level")
    runs = sorted(
        (r for r in study["runs"] if r["seed"] == seed), key=lambda r: r["slip_weight"]
    )
    results = []
    for run in runs:
        cfg = Config(**{**run["config"], "friction": friction})
        saved = next(s for s in run["surfaces"] if s["friction"] == friction)
        trial = replay(np.array(run["genome"]), cfg, cfg.terrain)
        if not consistent(trial, saved):
            raise HTTPException(
                409,
                "Local physics differs from the archived measurements. The table shows the original study.",
            )
        results.append(
            {key: trial[key] for key in ("frames", "fps", "grade", "seconds", "fell")}
        )
    return results
