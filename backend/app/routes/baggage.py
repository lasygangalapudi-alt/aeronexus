"""Baggage tracking and recovery management routes."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.database.connection import clean_doc, clean_docs, db_manager
from app.models import COL_BAGGAGE
from app.schemas import BaggageUpdate
from app.services.audit_service import record_audit
from app.utils.auth import get_current_user

router = APIRouter(prefix="/api/baggage", tags=["Baggage"])


@router.get("")
async def list_baggage(
    status: Optional[str] = Query(default=None),
    flight_number: Optional[str] = Query(default=None),
    user: dict = Depends(get_current_user),
) -> dict:
    query: dict = {}
    if status and status != "All":
        query["status"] = status
    if flight_number:
        query["flight_number"] = flight_number.upper()
    rows = clean_docs(await db_manager.collection(COL_BAGGAGE).find(query).sort("baggage_id", 1).to_list(500))
    at_risk = sum(1 for r in rows if r.get("status") in ("Transfer Risk", "Delayed", "Held", "Rerouted"))
    return {"items": rows, "total": len(rows), "at_risk_count": at_risk}


@router.put("/{baggage_id}")
async def update_baggage(baggage_id: str, body: BaggageUpdate, user: dict = Depends(get_current_user)) -> dict:
    bid = baggage_id.strip().upper()
    updates = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields supplied.")
    res = await db_manager.collection(COL_BAGGAGE).update_one({"baggage_id": bid}, {"$set": updates})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail=f"Baggage record {bid} not found.")
    updated = clean_doc(await db_manager.collection(COL_BAGGAGE).find_one({"baggage_id": bid}))
    await record_audit(
        event="Baggage Recovery Updated",
        event_type="baggage",
        actor=f"{user['name']} ({user['role']})",
        description=f"Updated {bid}: {updates}",
        status="Executed",
        severity="Info",
        flight_number=(updated or {}).get("flight_number"),
    )
    return updated or {}
