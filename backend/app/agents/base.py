"""Shared base structures for the AeroNexus 7-agent LangGraph system."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Coroutine, Optional

from app.models import utc_now_iso

StatusCallback = Callable[[dict[str, Any]], Coroutine[Any, Any, None]]


AGENT_DIRECTORY: list[dict[str, str]] = [
    {
        "agent_id": "flight_ops",
        "name": "Flight Operations Agent",
        "role": "Monitors schedules, delays, cancellations, diversions, and cascading flight dependencies.",
        "department": "Flight Dispatch",
    },
    {
        "agent_id": "weather",
        "name": "Weather Analysis Agent",
        "role": "Evaluates meteorological hazards, runway spacing impacts, and operational recovery windows.",
        "department": "Meteorology & ATC Liaison",
    },
    {
        "agent_id": "gate_mgmt",
        "name": "Gate Management Agent",
        "role": "Checks gate occupancy, aircraft compatibility, and recommends conflict-free alternative gates.",
        "department": "Stand & Gate Control",
    },
    {
        "agent_id": "crew_mgmt",
        "name": "Crew Management Agent",
        "role": "Enforces crew duty-time limits, rest periods, and type-rating rules; suggests eligible replacements.",
        "department": "Crew Scheduling",
    },
    {
        "agent_id": "baggage",
        "name": "Baggage Management Agent",
        "role": "Tracks baggage delays, transfer risks, and coordinates rush-tagging and rerouting plans.",
        "department": "Baggage Services",
    },
    {
        "agent_id": "passenger_comm",
        "name": "Passenger Communication Agent",
        "role": "Drafts clear, empathetic passenger delay, cancellation, diversion, and rebooking notices.",
        "department": "Passenger Experience",
    },
    {
        "agent_id": "coordinator",
        "name": "Central Coordinator Agent",
        "role": "Resolves inter-agent conflicts, prioritizes safety, and builds the structured recovery plan.",
        "department": "Airport Operations Command",
    },
]


@dataclass
class AgentExecutionState:
    run_id: str
    disruption: dict[str, Any]
    flights: list[dict[str, Any]]
    gates: list[dict[str, Any]]
    crew: list[dict[str, Any]]
    baggage: list[dict[str, Any]]
    weather: dict[str, Any]
    force_demo: bool = False
    actor: str = "AI Multi-Agent System"
    findings: dict[str, dict[str, Any]] = field(default_factory=dict)
    recovery_plan: Optional[dict[str, Any]] = None
    notifications_drafted: list[dict[str, Any]] = field(default_factory=list)
    llm_mode: str = "demo"
    llm_mode_label: str = "Deterministic Demo Mode (No LLM Key)"


def make_agent_record(
    run_id: str,
    agent_id: str,
    agent_name: str,
    task: str,
    status: str,
    progress: int,
    findings_summary: str = "",
    recommendations: Optional[list[str]] = None,
    details: Optional[dict[str, Any]] = None,
    llm_mode: str = "demo",
    execution_ms: int = 0,
    disruption_id: str = "",
    flight_number: str = "",
) -> dict[str, Any]:
    return {
        "id": f"act-{uuid.uuid4().hex[:10]}",
        "run_id": run_id,
        "agent_id": agent_id,
        "agent_name": agent_name,
        "disruption_id": disruption_id,
        "flight_number": flight_number,
        "assigned_task": task,
        "status": status,  # Idle | Analysing | Completed | Requires Attention | Failed
        "progress": progress,
        "findings": findings_summary,
        "recommendations": recommendations or [],
        "details": details or {},
        "llm_mode": llm_mode,
        "execution_ms": execution_ms,
        "timestamp": utc_now_iso(),
    }
