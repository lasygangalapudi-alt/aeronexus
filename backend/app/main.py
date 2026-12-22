"""AeroNexus FastAPI application entrypoint."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database.connection import db_manager
from app.database.seed import seed_database
from app.routes import (
    agents,
    audit,
    auth,
    baggage,
    crew,
    dashboard,
    disruptions,
    flights,
    gates,
    notifications,
    recovery,
    settings as settings_route,
)
from app.utils.ws_manager import ws_manager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger("aeronexus")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db_manager.connect()
    await seed_database(force_reset=False)
    llm_key, llm_label = settings.active_llm_mode()
    logger.info("AeroNexus ready | DB=%s | LLM=%s", db_manager.mode, llm_label)
    yield
    await db_manager.close()


app = FastAPI(
    title="AeroNexus API",
    description=(
        "Generative AI-Powered Multi-Agent Airport Disruption Management System. "
        "Features 7 specialized agents coordinated via LangGraph, MongoDB persistence "
        "(with local JSON fallback for dev), hard safety constraint enforcement, "
        "human-in-the-loop approvals, real-time WebSockets, and audit trails."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(flights.router)
app.include_router(disruptions.router)
app.include_router(agents.router)
app.include_router(gates.router)
app.include_router(crew.router)
app.include_router(baggage.router)
app.include_router(notifications.router)
app.include_router(recovery.router)
app.include_router(recovery.recovery_alias_router)
app.include_router(audit.router)
app.include_router(settings_route.router)


@app.get("/", tags=["Health"])
async def root() -> dict:
    llm_key, llm_label = settings.active_llm_mode()
    return {
        "service": "AeroNexus Airport Disruption Management API",
        "version": "1.0.0",
        "status": "operational",
        "db_mode": db_manager.mode,
        "llm_mode": llm_label,
        "docs": "/docs",
    }


@app.websocket("/ws/ops")
async def websocket_ops(websocket: WebSocket) -> None:
    await ws_manager.connect(websocket)
    try:
        while True:
            # Keep connection alive; ignore incoming pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket)
    except Exception:
        await ws_manager.disconnect(websocket)
