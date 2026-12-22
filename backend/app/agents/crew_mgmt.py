"""Agent 4: Crew Management Agent (strict duty-time, rest, and type-rating enforcement)."""
from __future__ import annotations

import json
import time
from typing import Any

from app.config import settings
from app.services.llm_client import call_llm_json
from app.utils.constraints import validate_crew_assignment


async def run_crew_agent(
    disruption: dict[str, Any],
    crew: list[dict[str, Any]],
    force_demo: bool = False,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    fn = disruption.get("flight_number", "UNKNOWN")
    ac_type = disruption.get("aircraft_type", "A320neo")
    delay_hours = round(float(disruption.get("duration_minutes", 0)) / 60.0, 2)
    projected_leg_hours = round(2.2 + delay_hours, 2)

    assigned = [c for c in crew if c.get("assigned_flight") == fn]
    duty_alerts: list[dict[str, Any]] = []
    for member in assigned:
        check = validate_crew_assignment(member, ac_type, projected_flight_hours=projected_leg_hours)
        # For on-duty assigned crew, ignore 'On Duty' status and focus on duty-time/rest/qualification
        real_violations = [v for v in check["violations"] if "Availability constraint" not in v]
        if real_violations:
            duty_alerts.append(
                {
                    "crew_id": member["crew_id"],
                    "name": member["name"],
                    "role": member["role"],
                    "duty_hours": member["duty_hours"],
                    "projected_duty_hours": check["projected_duty_hours"],
                    "rest_hours": member["rest_hours"],
                    "violations": real_violations,
                }
            )

    # Find strictly compliant replacement crew ONLY
    eligible_replacements: list[dict[str, Any]] = []
    rejected_candidates: list[dict[str, Any]] = []
    for member in crew:
        if member.get("assigned_flight") == fn:
            continue
        check = validate_crew_assignment(member, ac_type, projected_flight_hours=2.5)
        if check["valid"] and member.get("availability") == "Available":
            eligible_replacements.append(
                {
                    "crew_id": member["crew_id"],
                    "name": member["name"],
                    "role": member["role"],
                    "duty_hours": member["duty_hours"],
                    "rest_hours": member["rest_hours"],
                    "projected_duty_hours": check["projected_duty_hours"],
                }
            )
        elif member.get("availability") in ("Rest Required", "Available") and member.get("role") in ("Captain", "First Officer"):
            if check["violations"]:
                rejected_candidates.append(
                    {"crew_id": member["crew_id"], "name": member["name"], "reasons": check["violations"]}
                )

    parsed, mode_key, mode_label = await call_llm_json(
        system_prompt=(
            "You are the AeroNexus Crew Management Agent. Safety regulations are ABSOLUTE and "
            "cannot be overridden. NEVER recommend any crew member not in 'eligible_replacements'. "
            "Return JSON with keys: summary (string), recommendations (list of strings), "
            "status ('Completed'|'Requires Attention')."
        ),
        user_prompt=json.dumps(
            {
                "flight_number": fn,
                "aircraft_type": ac_type,
                "max_duty_hours": settings.max_crew_duty_hours,
                "min_rest_hours": settings.min_crew_rest_hours,
                "assigned_crew": assigned,
                "duty_alerts": duty_alerts,
                "eligible_replacements": eligible_replacements,
                "rejected_for_safety": rejected_candidates,
            },
            default=str,
        ),
        force_demo=force_demo,
    )

    if parsed:
        summary = str(parsed.get("summary", ""))
        recs = [str(r) for r in parsed.get("recommendations", [])]
        status = parsed.get("status", "Requires Attention" if duty_alerts else "Completed")
    else:
        if duty_alerts:
            flagged = ", ".join(f"{a['crew_id']} ({a['projected_duty_hours']}h/{settings.max_crew_duty_hours}h max)" for a in duty_alerts)
            rep_names = ", ".join(f"{r['crew_id']} ({r['role']}, {r['rest_hours']}h rest)" for r in eligible_replacements[:2])
            summary = (
                f"REGULATORY DUTY-TIME ALERT on {fn}: {flagged} exceeds max {settings.max_crew_duty_hours}h FDP limit "
                f"with {delay_hours}h delay. Identified {len(eligible_replacements)} compliant standby replacement(s)."
            )
            recs = [
                f"Stand down {a['crew_id']} ({a['name']}) before exceeding {settings.max_crew_duty_hours}h regulatory limit — safety constraint cannot be overridden."
                for a in duty_alerts
            ]
            if rep_names:
                recs.append(f"Assign compliant standby crew: {rep_names}.")
            else:
                recs.append("No compliant standby crew available for immediate swap; escalate to Crew Operations for reserve call-out.")
            if rejected_candidates:
                recs.append(
                    f"Excluded {len(rejected_candidates)} candidate(s) ({', '.join(c['crew_id'] for c in rejected_candidates)}) due to rest/qualification limits."
                )
            status = "Requires Attention"
        else:
            summary = (
                f"All {len(assigned)} crew members assigned to {fn} remain within {settings.max_crew_duty_hours}h duty-time "
                f"and {settings.min_crew_rest_hours}h rest regulations. {len(eligible_replacements)} standby crew available."
            )
            recs = [
                f"Maintain current crew roster on {fn}; continue monitoring rolling FDP margins.",
                "Place compliant standby crew on warm alert in case delay extends beyond 60 minutes.",
            ]
            status = "Completed"

    ms = int((time.perf_counter() - t0) * 1000)
    return {
        "agent_id": "crew_mgmt",
        "agent_name": "Crew Management Agent",
        "task": f"Validate duty-time, rest & type ratings for {fn}",
        "status": status,
        "progress": 100,
        "findings": summary,
        "recommendations": recs,
        "details": {
            "assigned_count": len(assigned),
            "duty_alerts": duty_alerts,
            "eligible_replacements": eligible_replacements,
            "rejected_for_safety": rejected_candidates,
            "regulatory_limits": {
                "max_duty_hours": settings.max_crew_duty_hours,
                "min_rest_hours": settings.min_crew_rest_hours,
            },
            "safety_enforced": True,
        },
        "llm_mode": mode_key,
        "llm_mode_label": mode_label,
        "execution_ms": ms,
    }
