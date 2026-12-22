"""Disruption reporting, listing, and AI101 built-in demonstration trigger."""
from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.database.connection import clean_doc, clean_docs, db_manager
from app.database.seed import seed_database
from app.models import COL_DISRUPTIONS, COL_FLIGHTS, utc_now_iso
from app.schemas import DisruptionCreate
from app.services.audit_service import record_audit
from app.services.orchestrator import run_disruption_orchestration
from app.utils.auth import get_current_user
from app.utils.ws_manager import ws_manager

router = APIRouter(prefix="/api/disruptions", tags=["Disruptions"])


@router.get("")
async def list_disruptions(
    severity: Optional[str] = Query(default=None),
    disruption_type: Optional[str] = Query(default=None),
    user: dict = Depends(get_current_user),
) -> dict:
    query: dict = {}
    if severity and severity != "All":
        query["severity"] = severity
    if disruption_type and disruption_type != "All":
        query["disruption_type"] = disruption_type
    rows = clean_docs(await db_manager.collection(COL_DISRUPTIONS).find(query).sort("created_at", -1).to_list(200))
    return {"items": rows, "total": len(rows)}


@router.post("", status_code=201)
async def report_disruption(body: DisruptionCreate, user: dict = Depends(get_current_user)) -> dict:
    fn = body.flight_number.strip().upper()
    doc = {
        "id": f"dis-{uuid.uuid4().hex[:8]}",
        "flight_number": fn,
        "aircraft_type": body.aircraft_type.strip(),
        "origin": body.origin.strip().upper(),
        "destination": body.destination.strip().upper(),
        "scheduled_departure": body.scheduled_departure,
        "actual_departure": body.actual_departure,
        "disruption_type": body.disruption_type,
        "duration_minutes": body.duration_minutes,
        "severity": body.severity,
        "reason": body.reason.strip(),
        "additional_info": (body.additional_info or "").strip(),
        "status": "Active",
        "is_demo_scenario": False,
        "data_source": "simulated",
        "reported_by": user["name"],
        "created_at": utc_now_iso(),
        "updated_at": utc_now_iso(),
    }
    await db_manager.collection(COL_DISRUPTIONS).insert_one(doc)

    # Reflect operational status on flight record if present
    new_status = "Delayed"
    if body.disruption_type == "Flight Cancellation":
        new_status = "Cancelled"
    elif body.disruption_type == "Flight Diversion":
        new_status = "Diverted"
    await db_manager.collection(COL_FLIGHTS).update_one(
        {"flight_number": fn},
        {
            "$set": {
                "status": new_status,
                "delay_minutes": body.duration_minutes,
                "estimated_departure": body.actual_departure,
                "updated_at": utc_now_iso(),
            }
        },
    )

    await ws_manager.broadcast("disruption_alert", doc)
    await record_audit(
        event="Disruption Reported",
        event_type="disruption",
        actor=f"{user['name']} ({user['role']})",
        description=f"{body.disruption_type} reported on {fn} ({body.duration_minutes} min, {body.severity}): {body.reason}",
        status="Active",
        severity=body.severity,
        flight_number=fn,
    )

    orchestration = None
    if body.auto_run_agents:
        orchestration = await run_disruption_orchestration(
            disruption_id=doc["id"],
            actor=f"{user['name']} (Auto-triggered)",
        )

    return {
        "disruption": clean_doc(doc),
        "orchestration": orchestration,
    }


@router.post("/demo-ai101")
async def run_ai101_demo(user: dict = Depends(get_current_user)) -> dict:
    """Runs the built-in AI101 90-minute weather delay demonstration scenario."""
    existing = await db_manager.collection(COL_DISRUPTIONS).find_one({"id": "dis-ai101-demo"})
    if not existing:
        await seed_database(force_reset=False)
    result = await run_disruption_orchestration(
        disruption_id="dis-ai101-demo",
        actor=f"{user['name']} (AI101 Demo Scenario)",
    )
    return result


@router.post("/{disruption_id}/resolve")
async def resolve_disruption(disruption_id: str, user: dict = Depends(get_current_user)) -> dict:
    res = await db_manager.collection(COL_DISRUPTIONS).update_one(
        {"id": disruption_id},
        {"$set": {"status": "Resolved", "updated_at": utc_now_iso()}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Disruption not found.")
    doc = clean_doc(await db_manager.collection(COL_DISRUPTIONS).find_one({"id": disruption_id}))
    await ws_manager.broadcast("disruption_updated", doc or {})
    await record_audit(
        event="Disruption Resolved",
        event_type="disruption",
        actor=f"{user['name']} ({user['role']})",
        description=f"Disruption {disruption_id} ({(doc or {}).get('flight_number', '')}) marked Resolved.",
        status="Resolved",
        severity="Info",
        flight_number=(doc or {}).get("flight_number"),
    )
    return doc or {}
