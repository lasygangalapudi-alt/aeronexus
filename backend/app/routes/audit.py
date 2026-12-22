"""Audit log retrieval, filtering, and CSV/JSON export."""
from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response

from app.database.connection import clean_docs, db_manager
from app.models import COL_AUDIT_LOGS
from app.utils.auth import get_current_user
from app.utils.pdf_export import generate_audit_csv

router = APIRouter(prefix="/api/audit-logs", tags=["Audit Logs"])


async def _query_logs(
    event_type: Optional[str] = None,
    severity: Optional[str] = None,
    actor: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    limit: int = 300,
) -> list[dict]:
    query: dict = {}
    if event_type and event_type != "All":
        query["event_type"] = event_type
    if severity and severity != "All":
        query["severity"] = severity
    rows = clean_docs(
        await db_manager.collection(COL_AUDIT_LOGS).find(query).sort("timestamp", -1).limit(limit).to_list(limit)
    )
    if actor:
        q = actor.lower()
        rows = [r for r in rows if q in str(r.get("actor", "")).lower()]
    if date_from:
        rows = [r for r in rows if str(r.get("timestamp", "")) >= date_from]
    if date_to:
        rows = [r for r in rows if str(r.get("timestamp", "")) <= date_to + "T23:59:59"]
    return rows


@router.get("")
async def list_audit_logs(
    event_type: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    actor: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    user: dict = Depends(get_current_user),
) -> dict:
    rows = await _query_logs(event_type, severity, actor, date_from, date_to)
    return {"items": rows, "total": len(rows)}


@router.get("/export/csv")
async def export_audit_csv(
    event_type: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    user: dict = Depends(get_current_user),
) -> Response:
    rows = await _query_logs(event_type=event_type, severity=severity, limit=1000)
    csv_data = generate_audit_csv(rows)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="aeronexus-audit-logs.csv"'},
    )


@router.get("/export/json")
async def export_audit_json(
    event_type: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    user: dict = Depends(get_current_user),
) -> Response:
    rows = await _query_logs(event_type=event_type, severity=severity, limit=1000)
    return Response(
        content=json.dumps(rows, indent=2, default=str),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="aeronexus-audit-logs.json"'},
    )
