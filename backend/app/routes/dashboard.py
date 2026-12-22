"""Dashboard metrics, weather, timeline, and system status routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.config import settings
from app.database.connection import clean_docs, db_manager
from app.models import (
    COL_AGENT_ACTIVITIES,
    COL_AUDIT_LOGS,
    COL_CREW,
    COL_DISRUPTIONS,
    COL_FLIGHTS,
    COL_GATES,
    COL_RECOVERY_PLANS,
    COL_WEATHER,
)
from app.utils.auth import get_current_user
from app.utils.constraints import detect_gate_conflicts

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("")
async def get_dashboard(user: dict = Depends(get_current_user)) -> dict:
    return await get_metrics(user)


@router.get("/metrics")
async def get_metrics(user: dict = Depends(get_current_user)) -> dict:
    flights = clean_docs(await db_manager.collection(COL_FLIGHTS).find({}).to_list(500))
    gates = clean_docs(await db_manager.collection(COL_GATES).find({}).to_list(500))
    crew = clean_docs(await db_manager.collection(COL_CREW).find({}).to_list(500))
    disruptions = clean_docs(await db_manager.collection(COL_DISRUPTIONS).find({}).sort("created_at", -1).to_list(200))
    plans = clean_docs(await db_manager.collection(COL_RECOVERY_PLANS).find({}).sort("created_at", -1).to_list(20))
    activities = clean_docs(await db_manager.collection(COL_AGENT_ACTIVITIES).find({}).sort("timestamp", -1).to_list(15))
    wx_rows = clean_docs(await db_manager.collection(COL_WEATHER).find({}).limit(1).to_list(1))

    total_flights = len(flights)
    on_time = sum(1 for f in flights if f.get("status") in ("On Time", "Boarding", "Departed"))
    delayed = sum(1 for f in flights if f.get("status") == "Delayed")
    cancelled = sum(1 for f in flights if f.get("status") == "Cancelled")
    diverted = sum(1 for f in flights if f.get("status") == "Diverted")
    avail_gates = sum(1 for g in gates if g.get("status") == "Available")
    avail_crew = sum(1 for c in crew if c.get("availability") == "Available")
    active_disruptions = sum(1 for d in disruptions if d.get("status") not in ("Resolved", "Closed"))

    severity_counts = {"Low": 0, "Medium": 0, "High": 0, "Critical": 0}
    for d in disruptions:
        sev = d.get("severity", "Low")
        if sev in severity_counts:
            severity_counts[sev] += 1

    conflicts = detect_gate_conflicts(gates, flights)
    llm_key, llm_label = settings.active_llm_mode()

    return {
        "kpis": {
            "total_flights": total_flights,
            "on_time_flights": on_time,
            "delayed_flights": delayed,
            "cancelled_flights": cancelled,
            "diverted_flights": diverted,
            "available_gates": avail_gates,
            "total_gates": len(gates),
            "available_crew": avail_crew,
            "total_crew": len(crew),
            "active_disruptions": active_disruptions,
            "gate_conflicts": len(conflicts),
        },
        "status_distribution": [
            {"name": "On Time", "value": on_time, "color": "#10b981"},
            {"name": "Delayed", "value": delayed, "color": "#f59e0b"},
            {"name": "Cancelled", "value": cancelled, "color": "#ef4444"},
            {"name": "Diverted", "value": diverted, "color": "#38bdf8"},
        ],
        "severity_distribution": [
            {"name": "Low", "value": severity_counts["Low"], "color": "#38bdf8"},
            {"name": "Medium", "value": severity_counts["Medium"], "color": "#facc15"},
            {"name": "High", "value": severity_counts["High"], "color": "#fb923c"},
            {"name": "Critical", "value": severity_counts["Critical"], "color": "#ef4444"},
        ],
        "recent_disruptions": disruptions[:6],
        "recent_agent_feed": activities[:10],
        "recovery_plan_summary": {
            "total": len(plans),
            "pending_approval": sum(1 for p in plans if p.get("status") == "Pending Approval"),
            "approved": sum(1 for p in plans if p.get("status") in ("Approved", "Partially Approved", "Executed")),
            "latest": plans[0] if plans else None,
        },
        "weather": wx_rows[0] if wx_rows else None,
        "system_status": {
            "db_mode": db_manager.mode,
            "data_source": "simulated",
            "llm_provider": llm_key,
            "llm_mode_label": llm_label,
            "notifications_live": settings.notifications_live(),
        },
    }


@router.get("/timeline")
async def get_timeline(user: dict = Depends(get_current_user)) -> dict:
    logs = clean_docs(await db_manager.collection(COL_AUDIT_LOGS).find({}).sort("timestamp", -1).limit(20).to_list(20))
    return {"items": logs}


@router.get("/status")
async def public_status() -> dict:
    llm_key, llm_label = settings.active_llm_mode()
    return {
        "app": settings.app_name,
        "db_mode": db_manager.mode,
        "llm_provider": llm_key,
        "llm_mode_label": llm_label,
        "data_source": "simulated",
        "notifications_live": settings.notifications_live(),
    }
