"""Passenger notifications workflow: draft, edit, approve, and simulated/live send."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException

from app.config import settings
from app.database.connection import clean_doc, clean_docs, db_manager
from app.models import COL_NOTIFICATIONS, utc_now_iso
from app.schemas import NotificationCreate, NotificationEdit
from app.services.audit_service import record_audit
from app.utils.auth import get_current_user
from app.utils.ws_manager import ws_manager

router = APIRouter(prefix="/api/notifications", tags=["Passenger Notifications"])


@router.get("")
async def list_notifications(user: dict = Depends(get_current_user)) -> dict:
    rows = clean_docs(
        await db_manager.collection(COL_NOTIFICATIONS).find({}).sort("created_at", -1).to_list(300)
    )
    return {
        "items": rows,
        "total": len(rows),
        "delivery_mode": "live" if settings.notifications_live() else "simulated",
    }


@router.post("", status_code=201)
async def create_notification(body: NotificationCreate, user: dict = Depends(get_current_user)) -> dict:
    doc = {
        "id": f"ntf-{uuid.uuid4().hex[:8]}",
        **body.model_dump(),
        "flight_number": body.flight_number.upper(),
        "status": "Draft",
        "delivery_mode": "live" if settings.notifications_live() else "simulated",
        "generated_by": f"{user['name']} ({user['role']})",
        "created_at": utc_now_iso(),
        "updated_at": utc_now_iso(),
    }
    await db_manager.collection(COL_NOTIFICATIONS).insert_one(doc)
    await ws_manager.broadcast("notification_created", doc)
    await record_audit(
        event="Notification Drafted",
        event_type="notification",
        actor=f"{user['name']} ({user['role']})",
        description=f"Drafted {body.category} ({body.channel}) notification for {doc['flight_number']}.",
        status="Draft",
        flight_number=doc["flight_number"],
    )
    return clean_doc(doc) or doc


@router.put("/{notification_id}")
async def edit_notification(notification_id: str, body: NotificationEdit, user: dict = Depends(get_current_user)) -> dict:
    updates = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="No updates provided.")
    updates["updated_at"] = utc_now_iso()
    res = await db_manager.collection(COL_NOTIFICATIONS).update_one({"id": notification_id}, {"$set": updates})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Notification not found.")
    doc = clean_doc(await db_manager.collection(COL_NOTIFICATIONS).find_one({"id": notification_id}))
    await record_audit(
        event="Notification Edited",
        event_type="notification",
        actor=f"{user['name']} ({user['role']})",
        description=f"Edited notification {notification_id} for {(doc or {}).get('flight_number', '')}.",
        status="Pending Approval",
        flight_number=(doc or {}).get("flight_number"),
    )
    return doc or {}


@router.post("/{notification_id}/approve")
async def approve_notification(notification_id: str, user: dict = Depends(get_current_user)) -> dict:
    existing = clean_doc(await db_manager.collection(COL_NOTIFICATIONS).find_one({"id": notification_id}))
    if not existing:
        raise HTTPException(status_code=404, detail="Notification not found.")
    await db_manager.collection(COL_NOTIFICATIONS).update_one(
        {"id": notification_id},
        {"$set": {"status": "Approved", "approved_by": user["name"], "updated_at": utc_now_iso()}},
    )
    updated = clean_doc(await db_manager.collection(COL_NOTIFICATIONS).find_one({"id": notification_id}))
    await record_audit(
        event="Human Approval — Notification",
        event_type="approval",
        actor=f"{user['name']} ({user['role']})",
        description=f"Approved passenger notification {notification_id} for {existing['flight_number']}.",
        status="Approved",
        flight_number=existing["flight_number"],
    )
    return updated or {}


@router.post("/{notification_id}/send")
async def send_notification(notification_id: str, user: dict = Depends(get_current_user)) -> dict:
    existing = clean_doc(await db_manager.collection(COL_NOTIFICATIONS).find_one({"id": notification_id}))
    if not existing:
        raise HTTPException(status_code=404, detail="Notification not found.")
    if existing.get("status") not in ("Approved", "Sent (Simulated)", "Sent"):
        raise HTTPException(
            status_code=400,
            detail="Human approval is required before sending passenger notifications.",
        )
    mode = "live" if settings.notifications_live() else "simulated"
    new_status = "Sent" if mode == "live" else "Sent (Simulated)"
    await db_manager.collection(COL_NOTIFICATIONS).update_one(
        {"id": notification_id},
        {"$set": {"status": new_status, "sent_by": user["name"], "sent_at": utc_now_iso(), "delivery_mode": mode, "updated_at": utc_now_iso()}},
    )
    updated = clean_doc(await db_manager.collection(COL_NOTIFICATIONS).find_one({"id": notification_id}))
    await ws_manager.broadcast("notification_sent", updated or {})
    await record_audit(
        event="Notification Dispatched",
        event_type="notification",
        actor=f"{user['name']} ({user['role']})",
        description=f"Dispatched {existing['channel']} notice for {existing['flight_number']} (mode={mode}).",
        status=new_status,
        flight_number=existing["flight_number"],
    )
    return updated or {}
