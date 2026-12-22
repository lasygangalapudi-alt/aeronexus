"""Orchestration service connecting the LangGraph multi-agent workflow to MongoDB,
WebSockets, passenger notification drafts, recovery plans, and audit logs.
"""
from __future__ import annotations

import asyncio
import uuid
from typing import Any, Optional

from app.agents.graph import DisruptionGraphState, execute_multi_agent_graph
from app.agents.base import make_agent_record
from app.database.connection import clean_doc, clean_docs, db_manager
from app.models import (
    COL_AGENT_ACTIVITIES,
    COL_BAGGAGE,
    COL_CREW,
    COL_DISRUPTIONS,
    COL_FLIGHTS,
    COL_GATES,
    COL_NOTIFICATIONS,
    COL_RECOVERY_PLANS,
    COL_WEATHER,
    utc_now_iso,
)
from app.services.audit_service import record_audit
from app.utils.ws_manager import ws_manager


async def run_disruption_orchestration(
    disruption_id: Optional[str] = None,
    flight_number: Optional[str] = None,
    actor: str = "Airport Operator",
    force_demo: bool = False,
) -> dict[str, Any]:
    dis_col = db_manager.collection(COL_DISRUPTIONS)
    disruption: Optional[dict[str, Any]] = None
    if disruption_id:
        disruption = clean_doc(await dis_col.find_one({"id": disruption_id}))
    if not disruption and flight_number:
        disruption = clean_doc(await dis_col.find_one({"flight_number": flight_number.upper()}))
    if not disruption:
        # Default to the built-in AI101 demonstration scenario
        disruption = clean_doc(await dis_col.find_one({"id": "dis-ai101-demo"}))
    if not disruption:
        rows = clean_docs(await dis_col.find({}).sort("created_at", -1).limit(1).to_list(1))
        disruption = rows[0] if rows else None
    if not disruption:
        raise ValueError("No disruption found to analyze. Please report a disruption first.")

    flights = clean_docs(await db_manager.collection(COL_FLIGHTS).find({}).to_list(200))
    gates = clean_docs(await db_manager.collection(COL_GATES).find({}).to_list(200))
    crew = clean_docs(await db_manager.collection(COL_CREW).find({}).to_list(200))
    baggage = clean_docs(await db_manager.collection(COL_BAGGAGE).find({}).to_list(500))
    wx_rows = clean_docs(await db_manager.collection(COL_WEATHER).find({}).limit(1).to_list(1))
    weather = wx_rows[0] if wx_rows else {
        "airport_code": "DEL",
        "condition": "Nominal",
        "visibility_km": 8.0,
        "wind_speed_kts": 12,
        "gusts_kts": 16,
        "risk_level": "Low",
        "data_source": "simulated",
    }

    run_id = f"run-{uuid.uuid4().hex[:8]}"
    fn = disruption.get("flight_number", "UNKNOWN")

    await record_audit(
        event="Multi-Agent Run Started",
        event_type="agent",
        actor=actor,
        description=f"Triggered 7-agent LangGraph orchestration (run {run_id}) for {fn} — {disruption.get('disruption_type')}.",
        status="Running",
        severity=disruption.get("severity", "Medium"),
        flight_number=fn,
    )
    await ws_manager.broadcast(
        "agent_run_started",
        {"run_id": run_id, "disruption_id": disruption["id"], "flight_number": fn},
    )

    activities_col = db_manager.collection(COL_AGENT_ACTIVITIES)
    recorded_activities: list[dict[str, Any]] = []

    async def on_start(agent_id: str, agent_name: str, payload: dict[str, Any]) -> None:
        rec = make_agent_record(
            run_id=run_id,
            agent_id=agent_id,
            agent_name=agent_name,
            task=payload.get("task", "Analyzing disruption"),
            status="Analysing",
            progress=35,
            disruption_id=disruption["id"],
            flight_number=fn,
        )
        await ws_manager.broadcast("agent_progress", rec)
        await record_audit(
            event="Agent Activated",
            event_type="agent",
            actor=agent_name,
            description=payload.get("task", f"Started analysis for {fn}"),
            status="Analysing",
            severity="Info",
            flight_number=fn,
        )
        # Brief yield so live WebSocket clients see smooth progressive animation
        await asyncio.sleep(0.22)

    async def on_complete(agent_id: str, agent_name: str, res: dict[str, Any]) -> None:
        rec = make_agent_record(
            run_id=run_id,
            agent_id=agent_id,
            agent_name=agent_name,
            task=res.get("task", ""),
            status=res.get("status", "Completed"),
            progress=100,
            findings_summary=res.get("findings", ""),
            recommendations=res.get("recommendations", []),
            details=res.get("details", {}),
            llm_mode=res.get("llm_mode_label", res.get("llm_mode", "demo")),
            execution_ms=res.get("execution_ms", 0),
            disruption_id=disruption["id"],
            flight_number=fn,
        )
        await activities_col.insert_one(rec)
        recorded_activities.append(rec)
        await ws_manager.broadcast("agent_progress", rec)
        await record_audit(
            event="Agent Analysis Completed",
            event_type="agent",
            actor=agent_name,
            description=res.get("findings", "")[:240],
            status=res.get("status", "Completed"),
            severity="Warning" if res.get("status") == "Requires Attention" else "Info",
            flight_number=fn,
        )

    initial: DisruptionGraphState = {
        "run_id": run_id,
        "disruption": disruption,
        "flights": flights,
        "gates": gates,
        "crew": crew,
        "baggage": baggage,
        "weather": weather,
        "force_demo": force_demo,
        "findings": {},
    }

    final_state = await execute_multi_agent_graph(
        initial,
        on_agent_start=on_start,
        on_agent_complete=on_complete,
    )

    plan = final_state.get("recovery_plan")
    if plan:
        await db_manager.collection(COL_RECOVERY_PLANS).insert_one(plan)
        await ws_manager.broadcast("recovery_plan_created", plan)
        await record_audit(
            event="Recovery Plan Created",
            event_type="recovery",
            actor="Central Coordinator Agent",
            description=(
                f"Generated structured recovery plan {plan['id']} for {fn} "
                f"with {len(plan.get('recommendations', []))} recommendations and {len(plan.get('conflicts_identified', []))} conflict(s)."
            ),
            status="Pending Approval",
            severity=plan.get("severity", "High"),
            flight_number=fn,
        )
        for conflict in plan.get("conflicts_identified", []):
            await record_audit(
                event="Conflict Identified",
                event_type="conflict",
                actor="Central Coordinator Agent",
                description=conflict,
                status="Requires Attention",
                severity="High",
                flight_number=fn,
            )

    drafts = final_state.get("notifications_drafted", [])
    if drafts:
        await db_manager.collection(COL_NOTIFICATIONS).insert_many(drafts)
        for d in drafts:
            await ws_manager.broadcast("notification_created", d)
        await record_audit(
            event="Passenger Notification Generated",
            event_type="notification",
            actor="Passenger Communication Agent",
            description=f"Drafted {len(drafts)} passenger advisory message(s) for {fn} (pending human approval).",
            status="Pending Approval",
            severity="Info",
            flight_number=fn,
        )

    await dis_col.update_one(
        {"id": disruption["id"]},
        {"$set": {"status": "Analysed — Plan Ready", "last_run_id": run_id, "updated_at": utc_now_iso()}},
    )
    await ws_manager.broadcast(
        "agent_run_completed",
        {"run_id": run_id, "disruption_id": disruption["id"], "flight_number": fn, "recovery_plan_id": plan["id"] if plan else None},
    )

    return {
        "run_id": run_id,
        "disruption": disruption,
        "agents": [clean_doc(a) for a in recorded_activities],
        "recovery_plan": clean_doc(plan),
        "notifications_drafted": [clean_doc(d) for d in drafts],
    }
