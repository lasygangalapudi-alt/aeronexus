"""AI Agent Control Center endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.agents.base import AGENT_DIRECTORY
from app.config import settings
from app.database.connection import clean_docs, db_manager
from app.models import COL_AGENT_ACTIVITIES
from app.schemas import RunAgentsRequest
from app.services.orchestrator import run_disruption_orchestration
from app.utils.auth import get_current_user

router = APIRouter(prefix="/api/agents", tags=["AI Agents"])


@router.get("")
async def get_agents_status(user: dict = Depends(get_current_user)) -> dict:
    latest_rows = clean_docs(
        await db_manager.collection(COL_AGENT_ACTIVITIES).find({}).sort("timestamp", -1).limit(100).to_list(100)
    )
    by_agent: dict[str, dict] = {}
    for row in latest_rows:
        aid = row.get("agent_id", "")
        if aid and aid not in by_agent:
            by_agent[aid] = row

    agents_out = []
    for meta in AGENT_DIRECTORY:
        last = by_agent.get(meta["agent_id"])
        agents_out.append(
            {
                **meta,
                "status": last.get("status", "Idle") if last else "Idle",
                "assigned_task": last.get("assigned_task", "Awaiting disruption trigger") if last else "Awaiting disruption trigger",
                "progress": last.get("progress", 0) if last else 0,
                "findings": last.get("findings", "") if last else "",
                "recommendations": last.get("recommendations", []) if last else [],
                "details": last.get("details", {}) if last else {},
                "execution_ms": last.get("execution_ms", 0) if last else 0,
                "llm_mode": last.get("llm_mode", "") if last else "",
                "flight_number": last.get("flight_number", "") if last else "",
                "last_updated": last.get("timestamp") if last else None,
                "run_id": last.get("run_id") if last else None,
            }
        )

    llm_key, llm_label = settings.active_llm_mode()
    return {
        "agents": agents_out,
        "llm_provider": llm_key,
        "llm_mode_label": llm_label,
        "orchestration_engine": "LangGraph StateGraph (7 specialized nodes)",
        "recent_runs": latest_rows[:21],
    }


@router.get("/status")
async def get_agents_status_alias(user: dict = Depends(get_current_user)) -> dict:
    return await get_agents_status(user)


@router.post("/run")
async def trigger_agents(body: RunAgentsRequest, user: dict = Depends(get_current_user)) -> dict:
    try:
        return await run_disruption_orchestration(
            disruption_id=body.disruption_id,
            flight_number=body.flight_number,
            actor=f"{user['name']} ({user['role']})",
            force_demo=body.force_demo,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Agent orchestration failed: {exc}")


@router.get("/activity")
async def agent_activity(limit: int = 40, user: dict = Depends(get_current_user)) -> dict:
    rows = clean_docs(
        await db_manager.collection(COL_AGENT_ACTIVITIES).find({}).sort("timestamp", -1).limit(limit).to_list(limit)
    )
    return {"items": rows, "total": len(rows)}
