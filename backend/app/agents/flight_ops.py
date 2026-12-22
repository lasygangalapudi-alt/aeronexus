"""Agent 1: Flight Operations Agent."""
from __future__ import annotations

import json
import time
from typing import Any

from app.services.llm_client import call_llm_json


async def run_flight_ops_agent(
    disruption: dict[str, Any],
    flights: list[dict[str, Any]],
    force_demo: bool = False,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    fn = disruption.get("flight_number", "UNKNOWN")
    duration = int(disruption.get("duration_minutes", 0))
    dtype = disruption.get("disruption_type", "Flight Delay")
    primary = next((f for f in flights if f["flight_number"] == fn), None)
    connecting_codes = (primary or {}).get("connecting_flights", [])
    affected = [fn]
    for code in connecting_codes:
        if any(f["flight_number"] == code for f in flights):
            affected.append(code)
    # Also detect flights sharing the same gate within turnaround window
    primary_gate = (primary or {}).get("gate")
    if primary_gate:
        for f in flights:
            if f["flight_number"] != fn and f.get("gate") == primary_gate and f["flight_number"] not in affected:
                affected.append(f["flight_number"])

    context = {
        "disruption": disruption,
        "primary_flight": primary,
        "affected_candidates": [f for f in flights if f["flight_number"] in affected],
    }

    parsed, mode_key, mode_label = await call_llm_json(
        system_prompt=(
            "You are the AeroNexus Flight Operations Agent. Analyze the disruption and cascading "
            "flight dependencies. Respond strictly as JSON with keys: "
            "summary (string), revised_departure_advice (string), affected_flights (list of strings), "
            "recommendations (list of concise strings), status ('Completed' or 'Requires Attention')."
        ),
        user_prompt=json.dumps(context, default=str),
        force_demo=force_demo,
    )

    if parsed:
        summary = str(parsed.get("summary", ""))
        recs = [str(r) for r in parsed.get("recommendations", [])]
        status = parsed.get("status", "Requires Attention" if duration >= 60 or dtype in ("Flight Cancellation", "Flight Diversion") else "Completed")
        affected_out = [str(x) for x in parsed.get("affected_flights", affected)]
        revised = str(parsed.get("revised_departure_advice", ""))
    else:
        pax = (primary or {}).get("passengers_count", 180)
        if dtype == "Flight Cancellation":
            summary = f"Flight {fn} ({pax} pax) is cancelled. {len(affected) - 1} downstream flights/connections require re-accommodation."
            revised = f"Cancel slot for {fn}; protect {pax} passengers across next available departures."
            recs = [
                f"Release departure slot and turnaround resources assigned to {fn}.",
                f"Re-accommodate {pax} passengers onto alternate hub services.",
                "Protect connecting banks by prioritizing international onward transfers.",
            ]
            status = "Requires Attention"
        elif dtype == "Flight Diversion":
            summary = f"Flight {fn} diverted ({duration} min impact). Repositioning slot and {len(affected) - 1} connecting services impacted."
            revised = f"Hold downstream connections for {fn} pending diversion clearance; allocate recovery slot."
            recs = [
                f"Coordinate ATC slot for {fn} repositioning leg once weather clears.",
                f"Flag onward flight(s) {', '.join(affected[1:]) or 'none'} for connection hold assessment.",
                "Update Airport Collaborative Decision Making (A-CDM) milestone timestamps.",
            ]
            status = "Requires Attention"
        else:
            summary = (
                f"Detected {duration}-minute {dtype.lower()} on {fn} ({(primary or {}).get('origin', disruption.get('origin'))}→"
                f"{(primary or {}).get('destination', disruption.get('destination'))}, {pax} pax). "
                f"Cascading dependency check flagged {len(affected) - 1} linked flight(s): {', '.join(affected[1:]) or 'None'}."
            )
            revised = f"Revise EOBT to {disruption.get('actual_departure')}; protect 25-min turnaround compression target."
            recs = [
                f"Update {fn} EOBT to {disruption.get('actual_departure')} across A-CDM and airline OCC feeds.",
                f"Evaluate turnaround overlap on downstream flight(s): {', '.join(affected[1:]) or 'No overlap'}.",
                "Request tactical ATFM departure slot priority to limit knock-on delay.",
            ]
            status = "Requires Attention" if duration >= 60 else "Completed"
        affected_out = affected

    ms = int((time.perf_counter() - t0) * 1000)
    return {
        "agent_id": "flight_ops",
        "agent_name": "Flight Operations Agent",
        "task": f"Analyze schedule & cascading impact for {fn}",
        "status": status,
        "progress": 100,
        "findings": summary,
        "recommendations": recs,
        "details": {
            "primary_flight": fn,
            "affected_flights": affected_out,
            "delay_minutes": duration,
            "revised_departure_advice": revised,
            "passengers_impacted": (primary or {}).get("passengers_count", 0),
        },
        "llm_mode": mode_key,
        "llm_mode_label": mode_label,
        "execution_ms": ms,
    }
