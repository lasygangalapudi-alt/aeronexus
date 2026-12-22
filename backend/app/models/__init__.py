"""MongoDB collection names and shared constants for AeroNexus."""
from __future__ import annotations

from datetime import datetime, timezone

# 11 required MongoDB collections
COL_FLIGHTS = "flights"
COL_DISRUPTIONS = "disruptions"
COL_WEATHER = "weather_data"
COL_GATES = "gates"
COL_CREW = "crew_members"
COL_BAGGAGE = "baggage_records"
COL_AGENT_ACTIVITIES = "agent_activities"
COL_RECOVERY_PLANS = "recovery_plans"
COL_NOTIFICATIONS = "passenger_notifications"
COL_AUDIT_LOGS = "audit_logs"
COL_USERS = "users"

ALL_COLLECTIONS = [
    COL_FLIGHTS,
    COL_DISRUPTIONS,
    COL_WEATHER,
    COL_GATES,
    COL_CREW,
    COL_BAGGAGE,
    COL_AGENT_ACTIVITIES,
    COL_RECOVERY_PLANS,
    COL_NOTIFICATIONS,
    COL_AUDIT_LOGS,
    COL_USERS,
]

# Aircraft size categories for compatibility checks
WIDEBODY_AIRCRAFT = {"B777-300ER", "B787-8", "B787-9", "A350-900", "A330-300", "A380-800"}
NARROWBODY_AIRCRAFT = {"A320neo", "A321neo", "A320", "A321", "B737-800", "B737 MAX 8"}
REGIONAL_AIRCRAFT = {"ATR 72-600", "E175", "CRJ-900", "Dash 8 Q400"}


def aircraft_category(aircraft_type: str) -> str:
    norm = (aircraft_type or "").strip()
    if norm in WIDEBODY_AIRCRAFT or any(k in norm.upper() for k in ("B777", "B787", "A350", "A330", "A380")):
        return "Widebody"
    if norm in REGIONAL_AIRCRAFT or any(k in norm.upper() for k in ("ATR", "E175", "CRJ", "DASH")):
        return "Regional"
    return "Narrowbody"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
