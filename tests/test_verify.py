import json

import numpy as np
import pytest

from engine.train import Config, replay
from experiments.verify import ROOT, verify_example, verify_study, verify_traction


def test_detects_mismatched_example_activations():
    sample = json.loads((ROOT / "web/public/example.json").read_text())
    # Generate the first trace locally so a platform-dependent physics
    # difference does not hide the deliberately corrupted value.
    row = sample["rows"][0]
    row["replay"] = replay(np.array(row["genome"]), Config(**sample["config"]), "flat")
    row["replay"]["activations"][0][0] += 0.1
    with pytest.raises(ValueError, match="Generation 1 replay mismatch in activations"):
        verify_example(sample, [])


def test_detects_modified_aggregate_and_pairing():
    study = json.loads((ROOT / "experiments/study.json").read_text())
    verify_study(study)
    study["summary"][2]["score"]["mean"] += 1
    with pytest.raises(ValueError, match="score statistics mismatch"):
        verify_study(study)
    study["summary"][2]["score"]["mean"] -= 1
    study["contrasts"][0]["wins"] += 1
    with pytest.raises(ValueError, match="wins or ties mismatch"):
        verify_study(study)


def test_rejects_reversed_even_when_numerically_consistent():
    study = json.loads((ROOT / "experiments/study.json").read_text())
    pair = study["contrasts"][0]
    pair["a"], pair["b"] = pair["b"], pair["a"]
    pair["delta"] = [-x for x in pair["delta"]]
    pair["mean"] *= -1
    pair["median"] *= -1
    pair["wins"] = pair["n"] - pair["wins"] - pair["ties"]
    with pytest.raises(ValueError, match="contrast labels or direction"):
        verify_study(study)


def test_detects_altered_surface_outcome():
    data = json.loads((ROOT / "experiments/friction.json").read_text())
    data["runs"][0]["surfaces"][0]["distance"] += 1
    with pytest.raises(ValueError, match="replay mismatch at friction 0.75"):
        verify_traction(data)
