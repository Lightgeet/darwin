"""Local, single-user DARWIN server. Run from the repository root."""

import asyncio
import json
import logging
import multiprocessing
import re
from pathlib import Path
from threading import Lock
from uuid import uuid4

import anyio
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from api.traction import router as traction_router
from api.worker import train
from engine.train import Config

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
WEB = ROOT / "web" / "dist"
SLOT = Lock()
CTX = multiprocessing.get_context("spawn")
logger = logging.getLogger(__name__)
app = FastAPI(title="DARWIN")
app.include_router(traction_router)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.get("/api/health")
def health():
    return {"status": "ok", "training": SLOT.locked()}


def files(run_id):
    if not re.fullmatch("[0-9a-f]{32}", run_id):
        raise ValueError("Bad run ID")
    directory = RUNS / run_id
    config = directory / "config.json"
    log = directory / "generations.jsonl"
    if directory.resolve().parent != RUNS.resolve() or any(
        f.is_symlink() for f in (config, log, directory)
    ):
        raise ValueError("Unsafe path")
    return Config.model_validate_json(config.read_bytes()), log


def complete_lines(stream):
    """Ignore a partial final write. Reopen at the last complete byte next time."""
    for line in stream:
        if line.endswith(b"\n"):
            yield line


@app.get("/api/runs")
def history():
    items = []
    for directory in RUNS.glob("*"):
        try:
            config, log = files(directory.name)
            with log.open("rb") as stream:
                count = sum(1 for _ in complete_lines(stream))
            if count:
                items.append(
                    (
                        log.stat().st_mtime_ns,
                        {"id": directory.name, "config": config, "count": count},
                    )
                )
        except (ValueError, OSError):
            continue
    return [item for _, item in sorted(items, key=lambda pair: pair[0], reverse=True)]


@app.get("/api/runs/{run_id}")
def saved(run_id: str):
    try:
        config, log = files(run_id)
        with log.open("rb") as stream:
            rows = [json.loads(line) for line in complete_lines(stream)]
    except (ValueError, OSError):
        raise HTTPException(404, "Run unavailable") from None
    return {"id": run_id, "config": config, "rows": rows}


async def stream_run(ws, config, run_id):
    directory = RUNS / run_id
    log = directory / "generations.jsonl"
    stop = CTX.Event()
    process = CTX.Process(target=train, args=(config, directory, stop), daemon=True)
    process.start()
    receive = asyncio.create_task(ws.receive())
    try:
        await ws.send_json(
            {"type": "started", "id": run_id, "config": config.model_dump()}
        )
        offset = count = 0
        while True:
            # Read once more after exit to include the last flush.
            exited = not process.is_alive()
            if log.exists():
                with log.open("rb") as stream:
                    stream.seek(offset)
                    for line in complete_lines(stream):
                        await ws.send_json(
                            {"type": "generation", "row": json.loads(line)}
                        )
                        offset += len(line)
                        count += 1
            if exited:
                if process.exitcode or count != config.generations:
                    raise RuntimeError("Incomplete training run")
                return True
            done, _ = await asyncio.wait([receive], timeout=0.05)
            if done:
                if receive.result()["type"] == "websocket.disconnect":
                    return False
                raise ValueError("Open a new connection to start another run.")
    finally:
        receive.cancel()
        stop.set()
        with anyio.CancelScope(shield=True):
            await anyio.to_thread.run_sync(process.join, 2)
            if process.is_alive():
                process.terminate()
                await anyio.to_thread.run_sync(process.join)
            process.close()


@app.websocket("/api/train")
async def train_socket(ws: WebSocket):
    origin = ws.headers.get("origin")
    scheme = "https" if ws.url.scheme == "wss" else "http"
    if origin is not None and origin != f"{scheme}://{ws.headers['host']}":
        await ws.close(code=1008)
        return
    await ws.accept()
    try:
        try:
            data = await asyncio.wait_for(ws.receive_text(), timeout=10)
            if len(data) > 4096:
                raise ValueError("Configuration is too large.")
            config = Config.model_validate_json(data)
            if not SLOT.acquire(blocking=False):
                raise ValueError("A training run is already active.")
            try:
                run_id = uuid4().hex
                completed = await stream_run(ws, config, run_id)
            finally:
                SLOT.release()
            if not completed:
                return
            await ws.send_json({"type": "finished", "id": run_id})
        except ValidationError as exc:
            error = exc.errors()[0]
            field = ".".join(map(str, error["loc"])) or "config"
            await ws.send_json(
                {"type": "error", "message": f"{field} — {error['msg']}"}
            )
        except (TimeoutError, KeyError):
            await ws.send_json(
                {
                    "type": "error",
                    "message": "Send a JSON text configuration within 10 seconds.",
                }
            )
        except ValueError as exc:
            await ws.send_json({"type": "error", "message": str(exc)})
        except WebSocketDisconnect:
            return
        except Exception:
            logger.exception("Training failed")
            await ws.send_json(
                {"type": "error", "message": "Training failed. Check the server log."}
            )
        await ws.close()
    except WebSocketDisconnect:
        return


if WEB.is_dir():
    app.mount("/", StaticFiles(directory=WEB, html=True), name="dashboard")
