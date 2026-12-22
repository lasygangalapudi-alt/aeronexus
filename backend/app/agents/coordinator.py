"""Agent 7: Central Coordinator Agent.

Collects all 6 specialist agent findings, detects cross-department conflicts,
enforces safety/feasibility priority, and generates the structured 10-section
recovery plan with human-in-the-loop approval tracking.
"""
from __future__ import annotations

import json
import time
import uuid
from typing import Any

from app.models import utc_now_iso
from app.services.llm_client import call_llm_json


async def run_coordinator_agent(
    disruption: dict[str, Any],
    specialist_findings: dict[str, dict[str, Any]],
    force_demo: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    t0 = time.perf_counter()
    fn = disruption.get("flight_number", "UNKNOWN")
    duration = int(disruption.get("duration_minutes", 0))
    severity = disruption.get("severity", "High")

    fl = specialist_findings.get("flight_ops", {})
    wx = specialist_findings.get("weather", {})
    gt = specialist_findings.get("gate_mgmt", {})
    cr = specialist_findings.get("crew_mgmt", {})
    bg = specialist_findings.get("baggage", {})
    px = specialist_findings.get("passenger_comm", {})

    conflicts_identified: list[str] = []
    for c in (gt.get("details") or {}).get("conflicts", []):
        conflicts_identified.append(f"[GATE] {c.get('description')}")
    for a in (cr.get("details") or {}).get("duty_alerts", []):
        conflicts_identified.append(
            f"[CREW SAFETY] {a['crew_id']} ({a['name']}) projected {a['projected_duty_hours']}h exceeds legal FDP limit."
        )
    if (bg.get("details") or {}).get("at_risk_count", 0) > 0:
        conflicts_identified.append(
            f"[BAGGAGE] {(bg['details']['at_risk_count'])} connecting bag(s) at risk of misconnection on {', '.join(bg['details'].get('impacted_transfers', [])) or fn}."
        )
    if (wx.get("details") or {}).get("risk_level") in ("High", "Critical"):
        conflicts_identified.append(
            f"[WEATHER] Active {wx['details'].get('risk_level')} weather risk impacts runway spacing & ramp safety."
        )

    affected_flights = (fl.get("details") or {}).get("affected_flights", [fn])
    partner_realloc = (gt.get("details") or {}).get("partner_reallocation", [])
    eligible_crew = (cr.get("details") or {}).get("eligible_replacements", [])
    duty_alerts = (cr.get("details") or {}).get("duty_alerts", [])

    # Build deterministic, safety-first structured recommendations
    recommendations: list[dict[str, Any]] = []
    if duty_alerts:
        rep = eligible_crew[0] if eligible_crew else None
        action_text = (
            f"Replace {duty_alerts[0]['crew_id']} ({duty_alerts[0]['name']}) with compliant standby {rep['crew_id']} ({rep['name']}, {rep['rest_hours']}h rest)"
            if rep
            else f"Stand down {duty_alerts[0]['crew_id']} prior to FDP breach and escalate reserve call-out"
        )
        recommendations.append(
            {
                "id": f"rec-{uuid.uuid4().hex[:8]}",
                "action": action_text,
                "responsible_department": "Crew Scheduling",
                "priority": "Critical",
                "estimated_completion_time": "20 min",
                "dependencies": "Safety constraint verification",
                "expected_outcome": "100% regulatory duty-time compliance; avoids crew legality cancellation.",
                "confidence_level": 96 if rep else 78,
                "constraint_validation": "Validated — Meets duty-time, rest & type-rating limits",
                "approval_status": "AI Recommended",
                "approved_by": None,
                "executed_at": None,
            }
        )

    if (gt.get("details") or {}).get("conflicts"):
        if partner_realloc:
            pr = partner_realloc[0]
            gate_action = f"Reassign {pr['flight']} to verified compatible Gate {pr['recommended_gate']} ({pr['terminal']}) to preserve {fn} stand"
        else:
            alt = (gt.get("details") or {}).get("recommended_gate", "standby compatible stand")
            gate_action = f"Relocate {fn} to verified compatible Gate {alt}"
        recommendations.append(
            {
                "id": f"rec-{uuid.uuid4().hex[:8]}",
                "action": gate_action,
                "responsible_department": "Gate Control",
                "priority": "High",
                "estimated_completion_time": "10 min",
                "dependencies": "Stand readiness check",
                "expected_outcome": "Eliminates overlapping turnaround conflict on primary gate.",
                "confidence_level": 93,
                "constraint_validation": "Validated — Compatible aircraft size & zero overlap",
                "approval_status": "AI Recommended",
                "approved_by": None,
                "executed_at": None,
            }
        )

    if (bg.get("details") or {}).get("at_risk_count", 0) > 0:
        bags = ", ".join((bg.get("details") or {}).get("at_risk_bags", []))
        recommendations.append(
            {
                "id": f"rec-{uuid.uuid4().hex[:8]}",
                "action": f"Apply priority RUSH tags & direct tail-to-tail transfer for bag(s) {bags}",
                "responsible_department": "Baggage Services",
                "priority": "High",
                "estimated_completion_time": "25 min",
                "dependencies": "Gate confirmation & ramp lightning clearance",
                "expected_outcome": "Reduces missed-connection baggage risk by up to 80%.",
                "confidence_level": 88,
                "constraint_validation": "Validated — Ramp safety window respected",
                "approval_status": "AI Recommended",
                "approved_by": None,
                "executed_at": None,
            }
        )

    recommendations.append(
        {
            "id": f"rec-{uuid.uuid4().hex[:8]}",
            "action": f"Dispatch approved passenger delay/gate advisories for {', '.join(affected_flights[:2])}",
            "responsible_department": "Passenger Experience",
            "priority": "High",
            "estimated_completion_time": "5 min",
            "dependencies": "Human approval of drafted messages",
            "expected_outcome": "Keeps passengers informed and lowers gate-desk congestion.",
            "confidence_level": 94,
            "constraint_validation": "Validated — Requires operator approval before send (simulated)",
            "approval_status": "AI Recommended",
            "approved_by": None,
            "executed_at": None,
        }
    )

    recommendations.append(
        {
            "id": f"rec-{uuid.uuid4().hex[:8]}",
            "action": f"Lock revised EOBT ({disruption.get('actual_departure')}) and request ATFM recovery slot",
            "responsible_department": "Flight Dispatch",
            "priority": "Medium",
            "estimated_completion_time": "15 min",
            "dependencies": "Weather cell clearing & crew confirmation",
            "expected_outcome": f"Stabilizes downstream schedule recovery within {duration + 25} min window.",
            "confidence_level": 86,
            "constraint_validation": "Validated — Aligned with ATC runway spacing advisory",
            "approval_status": "AI Recommended",
            "approved_by": None,
            "executed_at": None,
        }
    )

    # Optionally enrich executive prose using configured LLM
    parsed, mode_key, mode_label = await call_llm_json(
        system_prompt=(
            "You are the AeroNexus Central Coordinator Agent. Synthesize the 6 specialist agent findings "
            "into an executive disruption recovery narrative. Never override crew safety or gate compatibility rules. "
            "Respond strictly as JSON with keys: disruption_summary (string), root_cause_analysis (string), "
            "risk_assessment (string), expected_recovery_impact (string), coordinator_note (string)."
        ),
        user_prompt=json.dumps(
            {
                "disruption": disruption,
                "conflicts_identified": conflicts_identified,
                "agent_findings": {k: v.get("findings") for k, v in specialist_findings.items()},
            },
            default=str,
        ),
        force_demo=force_demo,
    )

    plan_id = f"pln-{uuid.uuid4().hex[:8]}"
    recovery_plan = {
        "id": plan_id,
        "disruption_id": disruption.get("id", ""),
        "flight_number": fn,
        "severity": severity,
        "status": "Pending Approval",
        "llm_mode": mode_label,
        "llm_provider": mode_key,
        "disruption_summary": (parsed or {}).get("disruption_summary")
        or (
            f"Coordinated recovery plan for {fn} ({disruption.get('disruption_type')}, {duration} min impact, "
            f"severity {severity}). Across 6 specialized agents, AeroNexus identified {len(conflicts_identified)} "
            f"cross-department conflict(s) spanning {', '.join(affected_flights)}."
        ),
        "root_cause_analysis": (parsed or {}).get("root_cause_analysis")
        or f"Primary trigger: {disruption.get('reason')} Secondary amplification from runway spacing reduction, turnaround gate contention, and tight crew/baggage margins.",
        "affected_flights": affected_flights,
        "gate_recommendations_summary": gt.get("findings", ""),
        "crew_analysis_summary": cr.get("findings", ""),
        "baggage_recovery_summary": bg.get("findings", ""),
        "passenger_comm_summary": px.get("findings", ""),
        "risk_assessment": (parsed or {}).get("risk_assessment")
        or (
            f"Safety Risk: {'High (mitigated by mandatory crew replacement & ramp hold)' if duty_alerts else 'Controlled'}. "
            f"Network Ripple Risk: {severity}. Financial/Passenger Impact: {len(affected_flights)} flight(s) protected by proactive gating and rush baggage handling."
        ),
        "expected_recovery_impact": (parsed or {}).get("expected_recovery_impact")
        or f"Executing approved steps eliminates hard gate/crew violations, protects connecting baggage transfers, and contains total network delay within ~{max(duration, 45) + 20} min.",
        "conflicts_identified": conflicts_identified,
        "recommendations": recommendations,
        "agent_reasoning_chain": [
            {"agent": v.get("agent_name"), "status": v.get("status"), "summary": v.get("findings")}
            for v in specialist_findings.values()
        ],
        "data_source": "simulated",
        "created_at": utc_now_iso(),
        "updated_at": utc_now_iso(),
    }

    coord_note = (parsed or {}).get("coordinator_note") or (
        f"Synthesized 6 specialist findings, flagged {len(conflicts_identified)} conflict(s), "
        f"enforced all safety constraints, and published Recovery Plan {plan_id} with {len(recommendations)} actionable steps awaiting human approval."
    )
    ms = int((time.perf_counter() - t0) * 1000)
    coord_result = {
        "agent_id": "coordinator",
        "agent_name": "Central Coordinator Agent",
        "task": f"Synthesize specialist findings & generate recovery plan for {fn}",
        "status": "Requires Attention" if conflicts_identified else "Completed",
        "progress": 100,
        "findings": coord_note,
        "recommendations": [r["action"] for r in recommendations[:4]],
        "details": {
            "recovery_plan_id": plan_id,
            "conflicts_count": len(conflicts_identified),
            "recommendations_count": len(recommendations),
        },
        "llm_mode": mode_key,
        "llm_mode_label": mode_label,
        "execution_ms": ms,
    }
    return coord_result, recovery_plan
