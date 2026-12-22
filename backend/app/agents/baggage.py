"""Agent 5: Baggage Management Agent."""
from __future__ import annotations

import json
import time
from typing import Any

from app.services.llm_client import call_llm_json


async def run_baggage_agent(
    disruption: dict[str, Any],
    baggage: list[dict[str, Any]],
    force_demo: bool = False,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    fn = disruption.get("flight_number", "UNKNOWN")
    duration = int(disruption.get("duration_minutes", 0))
    dtype = disruption.get("disruption_type", "Flight Delay")

    flight_bags = [b for b in baggage if b.get("flight_number") == fn]
    at_risk = [
        b
        for b in flight_bags
        if b.get("status") in ("Transfer Risk", "Delayed", "Held", "Rerouted")
        or (b.get("transfer_flight") and (b.get("transfer_window_minutes") or 999) < 45)
    ]

    parsed, mode_key, mode_label = await call_llm_json(
        system_prompt=(
            "You are the AeroNexus Baggage Management Agent. Assess delayed baggage and missed "
            "transfer risks. Return JSON with keys: summary (string), recommendations (list of strings), "
            "status ('Completed'|'Requires Attention')."
        ),
        user_prompt=json.dumps(
            {
                "flight_number": fn,
                "disruption_type": dtype,
                "duration_minutes": duration,
                "affected_bags": flight_bags,
                "at_risk_transfers": at_risk,
            },
            default=str,
        ),
        force_demo=force_demo,
    )

    if parsed:
        summary = str(parsed.get("summary", ""))
        recs = [str(r) for r in parsed.get("recommendations", [])]
        status = parsed.get("status", "Requires Attention" if at_risk else "Completed")
    else:
        if at_risk:
            transfers = sorted({b["transfer_flight"] for b in at_risk if b.get("transfer_flight")})
            ids = ", ".join(b["baggage_id"] for b in at_risk)
            summary = (
                f"Identified {len(at_risk)} at-risk baggage item(s) out of {len(flight_bags)} tracked on {fn} ({ids}). "
                f"Threatened transfer flights: {', '.join(transfers) or 'Local hold/claim'}."
            )
            recs = [
                f"Apply HOT/RUSH priority tags to {len(at_risk)} transfer bag(s) ({ids}) for direct tail-to-tail offload.",
                f"Alert Baggage Sortation to hold/re-tag bags connecting to {', '.join(transfers)}." if transfers else f"Route held bags for {fn} to passenger reclaim counter.",
                "Update BRS (Baggage Reconciliation System) immediately upon final gate confirmation.",
            ]
            status = "Requires Attention"
        else:
            summary = f"Tracked {len(flight_bags)} baggage record(s) for {fn}. No critical transfer window breaches detected."
            recs = [
                f"Keep automated sortation synchronized with {fn} updated departure time.",
                "Stage baggage carts near assigned gate 40 minutes prior to revised EOBT.",
            ]
            status = "Completed"

    ms = int((time.perf_counter() - t0) * 1000)
    return {
        "agent_id": "baggage",
        "agent_name": "Baggage Management Agent",
        "task": f"Identify delayed baggage & transfer risks for {fn}",
        "status": status,
        "progress": 100,
        "findings": summary,
        "recommendations": recs,
        "details": {
            "total_tracked": len(flight_bags),
            "at_risk_count": len(at_risk),
            "at_risk_bags": [b["baggage_id"] for b in at_risk],
            "impacted_transfers": sorted({b["transfer_flight"] for b in at_risk if b.get("transfer_flight")}),
        },
        "llm_mode": mode_key,
        "llm_mode_label": mode_label,
        "execution_ms": ms,
    }
