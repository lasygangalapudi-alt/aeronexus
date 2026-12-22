"""Agent 6: Passenger Communication Agent."""
from __future__ import annotations

import json
import time
import uuid
from typing import Any

from app.models import utc_now_iso
from app.services.llm_client import call_llm_json


async def run_passenger_comm_agent(
    disruption: dict[str, Any],
    flights: list[dict[str, Any]],
    gate_finding: dict[str, Any],
    force_demo: bool = False,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    fn = disruption.get("flight_number", "UNKNOWN")
    duration = int(disruption.get("duration_minutes", 0))
    dtype = disruption.get("disruption_type", "Flight Delay")
    reason = disruption.get("reason", "operational constraints")
    primary = next((f for f in flights if f["flight_number"] == fn), None)
    pax = (primary or {}).get("passengers_count", 180)
    partner_realloc = (gate_finding.get("details") or {}).get("partner_reallocation", [])

    parsed, mode_key, mode_label = await call_llm_json(
        system_prompt=(
            "You are the AeroNexus Passenger Communication Agent. Craft clear, empathetic, accurate "
            "passenger notifications. Return JSON with keys: summary (string), "
            "recommendations (list of strings), notifications (list of objects with "
            "flight_number, channel, category, title, message, recipient_group)."
        ),
        user_prompt=json.dumps(
            {
                "disruption": disruption,
                "passengers_count": pax,
                "partner_gate_reallocation": partner_realloc,
            },
            default=str,
        ),
        force_demo=force_demo,
    )

    drafted: list[dict[str, Any]] = []
    if parsed and isinstance(parsed.get("notifications"), list) and parsed["notifications"]:
        summary = str(parsed.get("summary", f"Prepared {len(parsed['notifications'])} passenger notification draft(s) for {fn}."))
        recs = [str(r) for r in parsed.get("recommendations", [])]
        for n in parsed["notifications"][:3]:
            drafted.append(
                {
                    "id": f"ntf-{uuid.uuid4().hex[:8]}",
                    "flight_number": str(n.get("flight_number", fn)),
                    "disruption_id": disruption.get("id", ""),
                    "channel": n.get("channel", "SMS") if n.get("channel") in ("SMS", "Email", "App Push", "Terminal Display") else "SMS",
                    "category": n.get("category", "Flight Delay") if n.get("category") in (
                        "Flight Delay", "Flight Cancellation", "Gate Change", "Boarding Update", "Flight Diversion", "Alternative Arrangement"
                    ) else "Flight Delay",
                    "title": str(n.get("title", f"Update for Flight {fn}")),
                    "message": str(n.get("message", "")),
                    "recipient_group": str(n.get("recipient_group", f"All Booked Passengers ({pax} pax)")),
                    "status": "Pending Approval",
                    "delivery_mode": "simulated",
                    "generated_by": "Passenger Communication Agent",
                    "created_at": utc_now_iso(),
                    "updated_at": utc_now_iso(),
                }
            )
    else:
        if dtype == "Flight Cancellation":
            cat = "Flight Cancellation"
            title = f"Flight {fn} Cancelled — Assistance Available"
            msg = (
                f"Dear Passenger, we sincerely apologize that Flight {fn} has been cancelled due to {reason} "
                f"Our team is arranging complimentary rebooking and meal vouchers. Please visit the airport "
                f"service desk or airline app to select your alternative flight."
            )
        elif dtype == "Flight Diversion":
            cat = "Flight Diversion"
            title = f"Flight {fn} Diverted — Live Updates"
            msg = (
                f"Dear Passenger, Flight {fn} has been diverted due to {reason} Passenger safety is our highest "
                f"priority. Updated arrival and onward connection details will be shared shortly via SMS and gate displays."
            )
        else:
            cat = "Flight Delay"
            title = f"Flight {fn} Delayed by {duration} min"
            msg = (
                f"Dear Passenger, Flight {fn} has been delayed by approximately {duration} minutes due to {reason} "
                f"Our airport operations team is working to minimize inconvenience. Please check the latest departure "
                f"information through the airport information desk or terminal displays."
            )

        drafted.append(
            {
                "id": f"ntf-{uuid.uuid4().hex[:8]}",
                "flight_number": fn,
                "disruption_id": disruption.get("id", ""),
                "channel": "SMS",
                "category": cat,
                "title": title,
                "message": msg,
                "recipient_group": f"All Booked Passengers ({pax} pax)",
                "status": "Pending Approval",
                "delivery_mode": "simulated",
                "generated_by": "Passenger Communication Agent",
                "created_at": utc_now_iso(),
                "updated_at": utc_now_iso(),
            }
        )
        if partner_realloc:
            pr = partner_realloc[0]
            drafted.append(
                {
                    "id": f"ntf-{uuid.uuid4().hex[:8]}",
                    "flight_number": pr["flight"],
                    "disruption_id": disruption.get("id", ""),
                    "channel": "Terminal Display",
                    "category": "Gate Change",
                    "title": f"Gate Reassignment Advisory — {pr['flight']} to {pr['recommended_gate']}",
                    "message": (
                        f"Attention passengers on Flight {pr['flight']}: to prevent departure delays, your boarding gate "
                        f"is proposed to move to Gate {pr['recommended_gate']} ({pr['terminal']}). Please confirm on "
                        f"terminal screens before boarding."
                    ),
                    "recipient_group": f"{pr['terminal']} Departure Pier",
                    "status": "Pending Approval",
                    "delivery_mode": "simulated",
                    "generated_by": "Passenger Communication Agent",
                    "created_at": utc_now_iso(),
                    "updated_at": utc_now_iso(),
                }
            )
        summary = f"Prepared {len(drafted)} empathetic passenger notification draft(s) covering {pax} booked passengers on {fn} (awaiting human approval)."
        recs = [
            "Review and approve drafted SMS/Email notice before dispatching to passengers.",
            "Synchronize terminal display announcements with approved gate changes.",
            "Offer proactive rebooking guidance for passengers with tight connecting flights.",
        ]

    ms = int((time.perf_counter() - t0) * 1000)
    return {
        "agent_id": "passenger_comm",
        "agent_name": "Passenger Communication Agent",
        "task": f"Draft empathetic passenger advisories for {fn}",
        "status": "Completed",
        "progress": 100,
        "findings": summary,
        "recommendations": recs,
        "details": {"draft_count": len(drafted), "drafts": drafted, "delivery_mode": "simulated"},
        "llm_mode": mode_key,
        "llm_mode_label": mode_label,
        "execution_ms": ms,
    }
