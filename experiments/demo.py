"""Generate the dashboard's example using the median-distance crossover seed."""

import json
from pathlib import Path

from engine.train import Config, generations

if __name__ == "__main__":
    cfg = Config(seed=104, method="crossover")
    data = {"config": cfg.model_dump(), "rows": list(generations(cfg))}
    Path("web/public/example.json").write_text(
        json.dumps(data, separators=(",", ":")) + "\n"
    )
