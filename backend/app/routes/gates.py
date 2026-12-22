"""Gate management, conflict detection, and safe alternative recommendations."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.database.connection import clean_doc, clean_docs, db_manager
from app.models import COL_FLIGHTS, COL_GATES, utc_now_iso
from app.schemas import GateAssignRequest, GateUpdate
from app.services.audit_service import record_audit
from app.utils.auth import get_current_user
from app.utils.constraints import detect_gate_conflicts, is_gate_compatible, validate_gate_assignment
from app.utils.ws_manager import ws_manager

router = APIRouter(prefix="/api/gates", tags=["Gates"])


@router.get("")
async def list_gates(user: dict = Depends(get_current_user)) -> dict:
    gates = clean_docs(await db_manager.collection(COL_GATES).find({}).sort("gate_number", 1).to_list(200))
    flights = clean_docs(await db_manager.collection(COL_FLIGHTS).find({}).to_list(200))
    conflicts = detect_gate_conflicts(gates, flights)
    return {"items": gates, "conflicts": conflicts, "total": len(gates)}


@router.get("/recommendations/{flight_number}")
async def recommend_gates(flight_number: str, user: dict = Depends(get_current_user)) -> dict:
    fn = flight_number.strip().upper()
    flight = clean_doc(await db_manager.collection(COL_FLIGHTS).find_one({"flight_number": fn}))
    if not flight:
        raise HTTPException(status_code=404, detail=f"Flight {fn} not found.")
    gates = clean_docs(await db_manager.collection(COL_GATES).find({}).to_list(200))
    recs = []
    for g in gates:
        ok, msg = is_gate_compatible(g, flight["aircraft_type"])
        if ok and g.get("status") == "Available" and g["gate_number"] != flight.get("gate"):
            recs.append(
                {
                    "gate_number": g["gate_number"],
                    "terminal": g["terminal"],
                    "aircraft_compatibility": g.get("aircraft_compatibility", []),
                    "available_slot": g.get("available_slot"),
                    "validation": msg,
                }
            )
    return {
        "flight_number": fn,
        "aircraft_type": flight["aircraft_type"],
        "current_gate": flight.get("gate"),
        "recommendations": recs,
    }


@router.post("/{gate_number}/assign")
async def assign_gate(gate_number: str, body: GateAssignRequest, user: dict = Depends(get_current_user)) -> dict:
    gn = gate_number.strip().upper()
    fn = body.flight_number.strip().upper()
    gate = clean_doc(await db_manager.collection(COL_GATES).find_one({"gate_number": gn}))
    if not gate:
        raise HTTPException(status_code=404, detail=f"Gate {gn} not found.")
    flights = clean_docs(await db_manager.collection(COL_FLIGHTS).find({}).to_list(200))
    check = validate_gate_assignment(gate, fn, body.aircraft_type, body.start_time, body.end_time, flights)
    if not check["valid"]:
        await record_audit(
            event="Gate Assignment Blocked",
            event_type="conflict",
            actor=f"{user['name']} ({user['role']})",
            description=f"Blocked assignment of {fn} ({body.aircraft_type}) to {gn}: {check['reason']}",
            status="Blocked",
            severity="High",
            flight_number=fn,
        )
        raise HTTPException(status_code=409, detail=check)

    # Free any prior gate assigned to this flight
    await db_manager.collection(COL_GATES).update_one(
        {"assigned_flight": fn, "gate_number": {"$ne": gn}},
        {"$set": {"status": "Available", "assigned_flight": None, "occupied_from": None, "occupied_until": None}},
    )
    await db_manager.collection(COL_GATES).update_one(
        {"gate_number": gn},
        {
            "$set": {
                "status": "Reserved",
                "assigned_flight": fn,
                "occupied_from": body.start_time,
                "occupied_until": body.end_time,
                "available_slot": body.end_time,
            }
        },
    )
    await db_manager.collection(COL_FLIGHTS).update_one(
        {"flight_number": fn},
        {"$set": {"gate": gn, "terminal": gate["terminal"], "updated_at": utc_now_iso()}},
    )
    updated_gate = clean_doc(await db_manager.collection(COL_GATES).find_one({"gate_number": gn}))
    await ws_manager.broadcast("gate_updated", updated_gate or {})
    await record_audit(
        event="Gate Assigned",
        event_type="gate",
        actor=f"{user['name']} ({user['role']})",
        description=f"Assigned {fn} ({body.aircraft_type}) to verified compatible Gate {gn}.",
        status="Executed",
        severity="Info",
        flight_number=fn,
    )
    return {"gate": updated_gate, "validation": check}


@router.put("/{gate_number}")
async def update_gate(gate_number: str, body: GateUpdate, user: dict = Depends(get_current_user)) -> dict:
    gn = gate_number.strip().upper()
    updates = {k: v for k, v in body.model_dump(exclude_unset=True).items()}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields supplied.")
    res = await db_manager.collection(COL_GATES).update_one({"gate_number": gn}, {"$set": updates})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail=f"Gate {gn} not found.")
    updated = clean_doc(await db_manager.collection(COL_GATES).find_one({"gate_number": gn}))
    await ws_manager.broadcast("gate_updated", updated or {})
    await record_audit(
        event="Gate Status Updated",
        event_type="gate",
        actor=f"{user['name']} ({user['role']})",
        description=f"Updated Gate {gn}: {updates}.",
        status="Completed",
        severity="Info",
        flight_number=updates.get("assigned_flight"),
    )
    return updated or {}
