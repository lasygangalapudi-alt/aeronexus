"""Flight operations CRUD and flight disruption history."""
from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.database.connection import clean_doc, clean_docs, db_manager
from app.models import COL_DISRUPTIONS, COL_FLIGHTS, utc_now_iso
from app.schemas import FlightCreate, FlightUpdate
from app.services.audit_service import record_audit
from app.utils.auth import get_current_user
from app.utils.ws_manager import ws_manager

router = APIRouter(prefix="/api/flights", tags=["Flights"])


@router.get("")
async def list_flights(
    status: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    user: dict = Depends(get_current_user),
) -> dict:
    query: dict = {}
    if status and status != "All":
        query["status"] = status
    rows = clean_docs(await db_manager.collection(COL_FLIGHTS).find(query).sort("scheduled_departure", 1).to_list(500))
    if search:
        q = search.lower()
        rows = [
            r for r in rows
            if q in r.get("flight_number", "").lower()
            or q in r.get("airline", "").lower()
            or q in r.get("origin", "").lower()
            or q in r.get("destination", "").lower()
            or q in str(r.get("gate", "")).lower()
        ]
    return {"items": rows, "total": len(rows), "data_source": "simulated"}


@router.post("", status_code=201)
async def create_flight(body: FlightCreate, user: dict = Depends(get_current_user)) -> dict:
    fn = body.flight_number.strip().upper()
    existing = await db_manager.collection(COL_FLIGHTS).find_one({"flight_number": fn})
    if existing:
        raise HTTPException(status_code=400, detail=f"Flight {fn} already exists.")
    doc = body.model_dump()
    doc.update(
        {
            "id": f"flt-{uuid.uuid4().hex[:8]}",
            "flight_number": fn,
            "origin": body.origin.upper(),
            "destination": body.destination.upper(),
            "created_at": utc_now_iso(),
            "updated_at": utc_now_iso(),
        }
    )
    await db_manager.collection(COL_FLIGHTS).insert_one(doc)
    await ws_manager.broadcast("flight_updated", doc)
    await record_audit(
        event="Flight Added",
        event_type="flight",
        actor=f"{user['name']} ({user['role']})",
        description=f"Added flight {fn} ({doc['origin']}→{doc['destination']}, {doc['aircraft_type']}).",
        status="Completed",
        flight_number=fn,
    )
    return clean_doc(doc) or doc


@router.put("/{flight_number}")
async def update_flight(flight_number: str, body: FlightUpdate, user: dict = Depends(get_current_user)) -> dict:
    fn = flight_number.strip().upper()
    updates = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields provided for update.")
    updates["updated_at"] = utc_now_iso()
    res = await db_manager.collection(COL_FLIGHTS).update_one({"flight_number": fn}, {"$set": updates})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail=f"Flight {fn} not found.")
    updated = clean_doc(await db_manager.collection(COL_FLIGHTS).find_one({"flight_number": fn}))
    await ws_manager.broadcast("flight_updated", updated or {})
    await record_audit(
        event="Flight Updated",
        event_type="flight",
        actor=f"{user['name']} ({user['role']})",
        description=f"Updated {fn}: {', '.join(f'{k}={v}' for k, v in updates.items() if k != 'updated_at')}.",
        status="Completed",
        flight_number=fn,
    )
    return updated or {}


@router.delete("/{flight_number}")
async def delete_flight(flight_number: str, user: dict = Depends(get_current_user)) -> dict:
    fn = flight_number.strip().upper()
    existing = clean_doc(await db_manager.collection(COL_FLIGHTS).find_one({"flight_number": fn}))
    if not existing:
        raise HTTPException(status_code=404, detail=f"Flight {fn} not found.")
    res = await db_manager.collection(COL_FLIGHTS).delete_one({"flight_number": fn})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail=f"Flight {fn} not found.")
    await ws_manager.broadcast("flight_deleted", {"flight_number": fn})
    await record_audit(
        event="Flight Deleted",
        event_type="flight",
        actor=f"{user['name']} ({user['role']})",
        description=f"Deleted flight {fn} ({existing.get('origin')}→{existing.get('destination')}).",
        status="Completed",
        flight_number=fn,
    )
    return {"deleted": True, "flight_number": fn}


@router.get("/{flight_number}/history")
async def flight_history(flight_number: str, user: dict = Depends(get_current_user)) -> dict:
    fn = flight_number.strip().upper()
    flight = clean_doc(await db_manager.collection(COL_FLIGHTS).find_one({"flight_number": fn}))
    if not flight:
        raise HTTPException(status_code=404, detail=f"Flight {fn} not found.")
    disruptions = clean_docs(
        await db_manager.collection(COL_DISRUPTIONS).find({"flight_number": fn}).sort("created_at", -1).to_list(100)
    )
    return {"flight": flight, "disruptions": disruptions}
