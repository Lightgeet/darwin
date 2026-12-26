# Run the local training server

## Launch on Windows

With Python 3.14 and Node.js 24 on your PATH, open PowerShell in the repository root. Run [the launcher](../start.ps1).

```powershell
.\start.ps1
```

The first start creates a local `.venv` if needed and installs Python and web dependencies from the pinned lists. npm refreshes `web/node_modules`. Later launches skip installation when the corresponding dependency file is unchanged. Each launch builds the dashboard and starts one foreground process on the loopback interface. Press Ctrl+C to stop it. If port 8000 is busy, use `.\start.ps1 -Port 8001` and open port 8001 instead.

If PowerShell blocks local scripts, use the manual commands below. No execution policy change is required. The virtual environment's Python executable can be called directly.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd --prefix web ci
npm.cmd --prefix web run build
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

## Launch on macOS or Linux

From the repository root, build the frontend **before** starting the server.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm --prefix web ci
npm --prefix web run build
.venv/bin/python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Open [the dashboard](http://127.0.0.1:8000) or [the HTTP API explorer](http://127.0.0.1:8000/docs). The API also works without a frontend build. In that case the root URL returns HTTP 404.

The server is designed for a single local user. Keep it on loopback with one Uvicorn worker. There is one training slot per server process. Browser WebSocket requests must have a matching origin. The app accepts `localhost` and `127.0.0.1` hosts and has no authentication for public use.

## Start a run

Open a WebSocket at `ws://127.0.0.1:8000/api/train` and send one JSON text message within ten seconds. This complete example uses the same settings as the bundled crossover demonstration.

```json
{
  "method": "crossover",
  "seed": 104,
  "population": 40,
  "generations": 20,
  "seconds": 15,
  "mutation": 0.1,
  "crossover_rate": 1.0,
  "clock": true,
  "terrain": "flat"
}
```

Omitted fields inherit the [engine defaults](../engine/train.py). An empty object uses mutation alone and seed 7. The server accepts `random`, `mutation` or `crossover` for the search and `flat` or `slope` for terrain. The population range is 4–100, generation count 1–100, trial duration 1–30 whole seconds, mutation probability 0–1 and seed 0–4,294,967,295. Unknown fields and numeric strings are rejected.

`crossover_rate` is the probability from 0 to 1 that a non-elite child mixes two parents in crossover mode. The mutation probability applies to each parameter. Random search ignores both probabilities. Set the JSON boolean `clock` to `false` to mask the two periodic inputs for training and replay. The dashboard shows probabilities as percentages. Send 0.1 over the API for 10%.

Two optional fields control traction. `friction` sets the floor coefficient from 0.1 to 2, default 1.15. `slip_weight` sets the [slip penalty](motion.md) from 0 to 1, default 0. These are direct values in both the API and the dashboard. A default-valued field may be absent from the saved configuration or server response. Use `--friction` and `--slip-weight` for the CLI.

| Event type | Fields | What the client does |
| --- | --- | --- |
| `started` | `id`, `config` | Store the run ID and resolved settings. |
| `generation` | `row` | Append one generation winner and update the chart. |
| `finished` | `id` | Mark the run complete. The server closes the connection. |
| `error` | `message` | Show the message and open a new connection to retry. |

Close the socket to stop training. The worker checks the stop flag between candidate trials. Previously saved generations remain available. A second simultaneous request gets an error. If you just stopped a run, check the health endpoint before starting another.

### Try a small run from Python

With the local server running, execute this code in a Python shell using the project's virtual environment. It creates a two-generation run and opens the saved result. For a different port, change `host`.

```python
import json
from urllib.request import urlopen
from websockets.sync.client import connect

host = "127.0.0.1:8000"
config = {"generations": 2, "population": 4, "seconds": 1, "clock": False}
with connect(f"ws://{host}/api/train") as socket:
    socket.send(json.dumps(config))
    for raw in socket:
        event = json.loads(raw)
        if event["type"] == "error":
            raise RuntimeError(event["message"])
        if event["type"] == "generation":
            row = event["row"]
            print(row["generation"], row["best"], row["diversity"])
        if event["type"] == "finished":
            run_id = event["id"]
            break
    else:
        raise RuntimeError("The run ended without a finished event")

with urlopen(f"http://{host}/api/runs/{run_id}") as response:
    saved_run = json.load(response)
print(saved_run["rows"][-1]["replay"]["motion"])
```

## Read a replay

Each row contains the one-based `generation`, the generation's `best` and `mean` fitness, [genetic diversity](research.md), the winning `genome` and its `replay`. A replay contains `terrain`, `grade`, frames per second (`fps`), `frames`, signed `distance`, elapsed `seconds`, `fell`, `effort`, `score`, `motion` and `activations`. Each frame is ordered as follows.

| Index | Value |
| --- | --- |
| 0–1 | Torso centre x and y in simulation units, with y increasing upward |
| 2 | Torso angle in radians |
| 3–4 | Absolute rear and front leg angles in radians |
| 5–6 | Rear and front ground-contact flags, each 0 or 1 |

Frame zero is the starting pose. Frame `i` occurs at `i / fps` seconds. Recording a champion at 20 frames per second keeps files smaller than recording all 40 robots at 60 physics steps per second.

- `activations[i]` contains eight inputs, twelve hidden activations and two motor outputs, in that order. Each value is rounded to six decimal places. The last pose has no outgoing command, so there is one fewer activation vector than frames.
- `motion` contains `airborne_fraction`, `both_contact_fraction`, `support_switches`, `slip_speed` and `late_distance`. Slip is JSON `null` when no contacts were sampled. See the [measurement guide](motion.md).
- Runs with a nonstandard floor or a positive slip weight include `friction`, `base_score` and `slip_cost` in each winner's replay. The training score equals `base_score - slip_cost`. For runs using both defaults, the original `score` is the base score and the cost is zero.
- Earlier saved rows may omit `diversity`, `activations` or `motion`. Keep absent values distinct from measured zero. Older configurations inherit the default enabled clock and full crossover rate when read.

## Find saved runs

| Request | Response |
| --- | --- |
| `GET /api/health` | `status` and a boolean `training` flag |
| `GET /api/runs` | Newest first by log modification time. Each item has `id`, `config` and `count` of complete generations. |
| `GET /api/runs/{id}` | `id`, `config` and `rows`. Unknown or invalid IDs return HTTP 404. |
| `GET /api/traction/{seed}?friction=1.15` | Two replays from the archived genomes, original objective first and slip penalty second. Each includes `frames`, `fps`, `grade`, `seconds` and `fell`. Unsupported seeds or surfaces return HTTP 404. A local simulation mismatch with the archived measurements returns HTTP 409. |

The [worker](../api/worker.py) runs the same training loop as the CLI in a separate process. CPU-heavy physics can continue while the server answers requests. The engine writes `runs/<id>/config.json` and appends to `generations.jsonl` after every generation. The [server](../api/main.py) streams each completed line once, skipping unfinished writes. The history endpoint can also read CLI runs created from the repository root. It ignores benchmark subdirectories and runs without a complete generation. Logs stay on the local filesystem and are ignored by Git.
