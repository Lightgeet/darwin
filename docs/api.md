# Run the local training server

From the repository root, activate the Python environment and install the pinned dependencies. To serve the dashboard from FastAPI, build the frontend **before** starting the server.

```sh
npm --prefix web ci
npm --prefix web run build
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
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
  "terrain": "flat"
}
```

Omitted fields inherit the [engine defaults](../engine/train.py). An empty object uses mutation alone and seed 7. The server accepts `random`, `mutation` or `crossover` for the search and `flat` or `slope` for terrain. The population range is 4–100, generation count 1–100, trial duration 1–30 whole seconds, mutation probability 0–1 and seed 0–4,294,967,295. Unknown fields and numeric strings are rejected.

| Event type | Fields | What the client does |
| --- | --- | --- |
| `started` | `id`, `config` | Store the run ID and resolved settings. |
| `generation` | `row` | Append one generation winner and update the chart. |
| `finished` | `id` | Mark the run complete. The server closes the connection. |
| `error` | `message` | Show the message and open a new connection to retry. |

Close the socket to stop training. The worker checks the stop flag between candidate trials. Previously saved generations remain available. A second simultaneous request gets an error. If you just stopped a run, check the health endpoint before starting another.

## Read a replay

Each row contains the one-based `generation`, the generation's `best` and `mean` fitness, the winning `genome` and its `replay`. A replay contains terrain, grade, frames per second (`fps`), frames, signed distance, elapsed seconds, whether the body fell, effort and score. Each frame is ordered as follows.

| Index | Value |
| --- | --- |
| 0–1 | Torso centre x and y in simulation units, with y increasing upward |
| 2 | Torso angle in radians |
| 3–4 | Absolute rear and front leg angles in radians |
| 5–6 | Rear and front ground-contact flags, each 0 or 1 |

Frame zero is the starting pose. Frame `i` occurs at `i / fps` seconds. Recording a champion at 20 frames per second keeps files smaller than recording all 40 robots at 60 physics steps per second.

## Find saved runs

| Request | Response |
| --- | --- |
| `GET /api/health` | `status` and a boolean `training` flag |
| `GET /api/runs` | Newest first by log modification time. Each item has `id`, `config` and `count` of complete generations. |
| `GET /api/runs/{id}` | `id`, `config` and `rows`. Unknown or invalid IDs return HTTP 404. |

The [worker](../api/worker.py) runs the same training loop as the CLI in a separate process. CPU-heavy physics can continue while the server answers requests. The engine writes `runs/<id>/config.json` and appends to `generations.jsonl` after every generation. The [server](../api/main.py) streams each completed line once, skipping unfinished writes. The history endpoint can also read CLI runs created from the repository root. It ignores benchmark subdirectories and runs without a complete generation. Logs stay on the local filesystem and are ignored by Git.
