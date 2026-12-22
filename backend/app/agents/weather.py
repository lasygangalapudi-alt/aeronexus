"""Agent 2: Weather Analysis Agent."""
from __future__ import annotations

import json
import time
from typing import Any

from app.services.llm_client import call_llm_json


async def run_weather_agent(
    disruption: dict[str, Any],
    weather: dict[str, Any],
    force_demo: bool = False,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    fn = disruption.get("flight_number", "UNKNOWN")
    is_wx = "weather" in disruption.get("disruption_type", "").lower() or "weather" in disruption.get("reason", "").lower() or "storm" in disruption.get("reason", "").lower()

    parsed, mode_key, mode_label = await call_llm_json(
        system_prompt=(
            "You are the AeroNexus Weather Analysis Agent. Evaluate meteorological conditions, "
            "runway capacity impact, and operational risk. Return JSON with keys: "
            "summary (string), risk_level ('Low'|'Medium'|'High'|'Critical'), "
            "recommendations (list of strings), recovery_window (string), status ('Completed'|'Requires Attention')."
        ),
        user_prompt=json.dumps({"disruption": disruption, "airport_weather": weather}, default=str),
        force_demo=force_demo,
    )

    if parsed:
        summary = str(parsed.get("summary", ""))
        recs = [str(r) for r in parsed.get("recommendations", [])]
        risk = str(parsed.get("risk_level", weather.get("risk_level", "Medium")))
        status = parsed.get("status", "Requires Attention" if risk in ("High", "Critical") else "Completed")
        recovery_window = str(parsed.get("recovery_window", weather.get("forecast_next_2h", "")))
    else:
        cond = weather.get("condition", "Marginal VFR")
        vis = weather.get("visibility_km", 4.0)
        wind = weather.get("wind_speed_kts", 18)
        gusts = weather.get("gusts_kts", 24)
        risk = weather.get("risk_level", "High" if is_wx else "Medium")
        recovery_window = weather.get("forecast_next_2h", "Conditions expected to moderate over next 60-90 minutes.")
        summary = (
            f"Current {weather.get('airport_code', 'DEL')} weather: {cond}. Visibility {vis} km, "
            f"wind {wind} kt (gusts {gusts} kt), ceiling {weather.get('ceiling_ft', 800)} ft. "
            f"Operational weather risk rated {risk}. {weather.get('runway_advisory', '')}"
        )
        recs = [
            f"Apply extended runway spacing advisory during peak gust window (gusts {gusts} kt).",
            "Confirm de-icing/lightning ramp safety hold clearance before ground crew turnaround resumes.",
            f"Target {fn} pushback inside improving forecast window: {recovery_window}",
        ]
        status = "Requires Attention" if risk in ("High", "Critical") else "Completed"

    ms = int((time.perf_counter() - t0) * 1000)
    return {
        "agent_id": "weather",
        "agent_name": "Weather Analysis Agent",
        "task": f"Evaluate meteorological risk & runway impact for {fn}",
        "status": status,
        "progress": 100,
        "findings": summary,
        "recommendations": recs,
        "details": {
            "airport_code": weather.get("airport_code", "DEL"),
            "risk_level": risk,
            "visibility_km": weather.get("visibility_km"),
            "wind_speed_kts": weather.get("wind_speed_kts"),
            "gusts_kts": weather.get("gusts_kts"),
            "recovery_window": recovery_window,
            "weather_data_source": weather.get("data_source", "simulated"),
        },
        "llm_mode": mode_key,
        "llm_mode_label": mode_label,
        "execution_ms": ms,
    }
