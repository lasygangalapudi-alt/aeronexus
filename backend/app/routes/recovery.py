"""Recovery plans retrieval, human-in-the-loop approval/execution, and PDF export."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from app.database.connection import clean_doc, clean_docs, db_manager
from app.models import COL_RECOVERY_PLANS, utc_now_iso
from app.schemas import RecommendationActionRequest
from app.services.audit_service import record_audit
from app.utils.auth import get_current_user
from app.utils.pdf_export import generate_recovery_plan_pdf
from app.utils.ws_manager import ws_manager

router = APIRouter(prefix="/api/recovery-plans", tags=["Recovery Plans"])
recovery_alias_router = APIRouter(prefix="/api/recovery", tags=["Recovery Plans"])


@recovery_alias_router.get("")
async def list_plans_alias(user: dict = Depends(get_current_user)) -> dict:
    return await list_plans(user)


@recovery_alias_router.post("/generate")
async def generate_plan_alias(user: dict = Depends(get_current_user)) -> dict:
    raise HTTPException(
        status_code=400,
        detail="Recovery plans are generated automatically by the agent orchestrator. "
        "Submit a disruption via POST /api/disruptions or run agents via POST /api/agents/run.",
    )


@router.get("")
async def list_plans(user: dict = Depends(get_current_user)) -> dict:
    rows = clean_docs(
        await db_manager.collection(COL_RECOVERY_PLANS).find({}).sort("created_at", -1).to_list(100)
    )
    return {"items": rows, "total": len(rows)}


@router.get("/{plan_id}")
async def get_plan(plan_id: str, user: dict = Depends(get_current_user)) -> dict:
    plan = clean_doc(await db_manager.collection(COL_RECOVERY_PLANS).find_one({"id": plan_id}))
    if not plan:
        raise HTTPException(status_code=404, detail="Recovery plan not found.")
    return plan


@router.post("/{plan_id}/recommendations/{rec_id}/action")
async def act_on_recommendation(
    plan_id: str,
    rec_id: str,
    body: RecommendationActionRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    plan = clean_doc(await db_manager.collection(COL_RECOVERY_PLANS).find_one({"id": plan_id}))
    if not plan:
        raise HTTPException(status_code=404, detail="Recovery plan not found.")

    recs = plan.get("recommendations", [])
    target = next((r for r in recs if r.get("id") == rec_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="Recommendation not found in recovery plan.")

    if body.action == "approve":
        target["approval_status"] = "Approved"
        target["approved_by"] = user["name"]
        target["approved_at"] = utc_now_iso()
        event = "Human Approval"
        desc = f"Approved recommendation '{target['action']}' on plan {plan_id}."
    elif body.action == "reject":
        target["approval_status"] = "Rejected"
        target["approved_by"] = user["name"]
        event = "Recommendation Rejected"
        desc = f"Rejected recommendation '{target['action']}' on plan {plan_id}."
    else:
        if target.get("approval_status") != "Approved":
            raise HTTPException(
                status_code=400,
                detail="Human approval is required before executing a critical operational recommendation.",
            )
        target["approval_status"] = "Executed"
        target["executed_by"] = user["name"]
        target["executed_at"] = utc_now_iso()
        event = "Action Executed"
        desc = f"Executed approved action '{target['action']}' on plan {plan_id}."

    if body.notes:
        target["operator_notes"] = body.notes

    statuses = {r.get("approval_status") for r in recs}
    if statuses == {"Executed"}:
        plan_status = "Executed"
    elif "Approved" in statuses or "Executed" in statuses:
        plan_status = "Partially Approved" if "AI Recommended" in statuses else "Approved"
    elif statuses == {"Rejected"}:
        plan_status = "Rejected"
    else:
        plan_status = "Pending Approval"

    await db_manager.collection(COL_RECOVERY_PLANS).update_one(
        {"id": plan_id},
        {"$set": {"recommendations": recs, "status": plan_status, "updated_at": utc_now_iso()}},
    )
    updated = clean_doc(await db_manager.collection(COL_RECOVERY_PLANS).find_one({"id": plan_id}))
    await ws_manager.broadcast("recovery_plan_updated", updated or {})
    await record_audit(
        event=event,
        event_type="approval" if body.action != "execute" else "execution",
        actor=f"{user['name']} ({user['role']})",
        description=desc,
        status=target["approval_status"],
        severity="Info",
        flight_number=plan.get("flight_number"),
    )
    return updated or {}


@router.get("/{plan_id}/export/pdf")
async def export_plan_pdf(plan_id: str, user: dict = Depends(get_current_user)) -> Response:
    plan = clean_doc(await db_manager.collection(COL_RECOVERY_PLANS).find_one({"id": plan_id}))
    if not plan:
        raise HTTPException(status_code=404, detail="Recovery plan not found.")
    pdf_bytes = generate_recovery_plan_pdf(plan)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="AeroNexus-{plan.get("flight_number", "plan")}-{plan_id}.pdf"'},
    )
