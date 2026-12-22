"""Append-only operational audit logging service."""
from __future__ import annotations

import uuid
from typing import Any, Optional

from app.database.connection import db_manager
from app.models import COL_AUDIT_LOGS, utc_now_iso
from app.utils.ws_manager import ws_manager


async def record_audit(
    event: str,
    event_type: str,
    actor: str,
    description: str,
    status: str = "Completed",
    severity: str = "Info",
    flight_number: Optional[str] = None,
    metadata: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    doc = {
        "id": f"aud-{uuid.uuid4().hex[:10]}",
        "timestamp": utc_now_iso(),
        "event": event,
        "event_type": event_type,
        "severity": severity,
        "actor": actor,
        "description": description,
        "status": status,
        "flight_number": flight_number or "",
        "metadata": metadata or {},
    }
    await db_manager.collection(COL_AUDIT_LOGS).insert_one(doc)
    await ws_manager.broadcast("audit_log", doc)
    return doc
