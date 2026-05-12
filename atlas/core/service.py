from __future__ import annotations

import asyncio
import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from atlas.core.audit import AuditLog
from atlas.core.config import get_config
from atlas.core.orchestrator import Orchestrator

logger = logging.getLogger("atlas")

audit: AuditLog | None = None
orchestrator: Orchestrator | None = None


def _setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%H:%M:%S",
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    global audit, orchestrator
    cfg = get_config()
    data_dir = Path(cfg.memory.sqlite_path).parent
    data_dir.mkdir(parents=True, exist_ok=True)

    audit = AuditLog(data_dir / "audit.db")
    orchestrator = Orchestrator(audit=audit)
    audit.log("service.start", {"config": cfg.model_dump()})
    logger.info("Atlas service started")
    yield
    audit.log("service.stop")
    audit.close()
    logger.info("Atlas service stopped")


app = FastAPI(title="Atlas", lifespan=lifespan)


class ChatRequest(BaseModel):
    text: str


class ChatResponse(BaseModel):
    reply: str


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    assert orchestrator is not None
    reply = await orchestrator.handle(req.text)
    return ChatResponse(reply=reply)


@app.websocket("/ws")
async def ws_chat(websocket: WebSocket):
    await websocket.accept()
    assert orchestrator is not None
    try:
        while True:
            text = await websocket.receive_text()
            reply = await orchestrator.handle(text)
            await websocket.send_text(reply)
    except WebSocketDisconnect:
        pass


@app.get("/health")
async def health():
    return {"status": "ok"}


async def start_atlas():
    _setup_logging()
    cfg = get_config()
    logger.info("Atlas booting — LLM primary: %s", cfg.llm.primary)

    from atlas.ui.tray import run_tray

    server_task = asyncio.create_task(_run_server())
    tray_task = asyncio.create_task(asyncio.to_thread(run_tray))
    await asyncio.gather(server_task, tray_task)


async def _run_server():
    import uvicorn

    config = uvicorn.Config(app, host="127.0.0.1", port=7823, log_level="warning")
    server = uvicorn.Server(config)
    await server.serve()
