"""Crew management with strict regulatory duty-time, rest, and qualification checks."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.config import settings
from app.database.connection import clean_doc, clean_docs, db_manager
from app.models import COL_CREW, COL_FLIGHTS
from app.schemas import CrewAssignRequest, CrewUpdate
from app.services.audit_service import record_audit
from app.utils.auth import get_current_user
from app.utils.constraints import validate_crew_assignment

router = APIRouter(prefix="/api/crew", tags=["Crew"])


@router.get("")
async def list_crew(user: dict = Depends(get_current_user)) -> dict:
    rows = clean_docs(await db_manager.collection(COL_CREW).find({}).sort("crew_id", 1).to_list(200))
    flights = {f["flight_number"]: f for f in clean_docs(await db_manager.collection(COL_FLIGHTS).find({}).to_list(200))}
    enriched = []
    for m in rows:
        ac = (flights.get(m.get("assigned_flight") or "") or {}).get("aircraft_type", "B787-8")
        check = validate_crew_assignment(m, ac, projected_flight_hours=2.5)
        issues = [v for v in check["violations"] if "Availability constraint" not in v and "Type-rating" not in v]
        enriched.append(
            {
                **m,
                "duty_limit_ratio": round((float(m.get("duty_hours", 0)) / settings.max_crew_duty_hours) * 100, 1),
                "has_conflict": len(issues) > 0,
                "safety_issues": issues,
            }
        )
    return {
        "items": enriched,
        "total": len(enriched),
        "limits": {
            "max_duty_hours": settings.max_crew_duty_hours,
            "min_rest_hours": settings.min_crew_rest_hours,
        },
    }


@router.post("/{crew_id}/assign")
async def assign_crew(crew_id: str, body: CrewAssignRequest, user: dict = Depends(get_current_user)) -> dict:
    cid = crew_id.strip().upper()
    member = clean_doc(await db_manager.collection(COL_CREW).find_one({"crew_id": cid}))
    if not member:
        raise HTTPException(status_code=404, detail=f"Crew member {cid} not found.")

    check = validate_crew_assignment(member, body.aircraft_type, body.projected_flight_hours)
    if not check["valid"]:
        await record_audit(
            event="Crew Assignment Blocked (Safety)",
            event_type="conflict",
            actor=f"{user['name']} ({user['role']})",
            description=f"SAFETY BLOCK: Prevented assigning {cid} to {body.flight_number}: {check['reason']}",
            status="Blocked",
            severity="Critical",
            flight_number=body.flight_number.upper(),
        )
        raise HTTPException(status_code=409, detail=check)

    await db_manager.collection(COL_CREW).update_one(
        {"crew_id": cid},
        {"$set": {"assigned_flight": body.flight_number.upper(), "availability": "On Duty"}},
    )
    updated = clean_doc(await db_manager.collection(COL_CREW).find_one({"crew_id": cid}))
    await record_audit(
        event="Crew Assigned",
        event_type="crew",
        actor=f"{user['name']} ({user['role']})",
        description=f"Assigned compliant crew {cid} ({member['name']}) to {body.flight_number.upper()}.",
        status="Executed",
        severity="Info",
        flight_number=body.flight_number.upper(),
    )
    return {"crew": updated, "validation": check}


@router.put("/{crew_id}")
async def update_crew(crew_id: str, body: CrewUpdate, user: dict = Depends(get_current_user)) -> dict:
    cid = crew_id.strip().upper()
    updates = {k: v for k, v in body.model_dump(exclude_unset=True).items()}
    if not updates:
        raise HTTPException(status_code=400, detail="No updates provided.")
    res = await db_manager.collection(COL_CREW).update_one({"crew_id": cid}, {"$set": updates})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail=f"Crew member {cid} not found.")
    updated = clean_doc(await db_manager.collection(COL_CREW).find_one({"crew_id": cid}))
    await record_audit(
        event="Crew Record Updated",
        event_type="crew",
        actor=f"{user['name']} ({user['role']})",
        description=f"Updated {cid}: {updates}",
        status="Completed",
        severity="Info",
    )
    return updated or {}
