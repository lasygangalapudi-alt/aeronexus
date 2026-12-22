"""Hard safety and regulatory constraint validators for gates and crew.

These deterministic checks ALWAYS run independently of LLM recommendations so that
AI outputs can never violate aircraft-gate compatibility, overlapping gate reservations,
crew duty-time ceilings, minimum rest periods, or qualification requirements.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from app.config import settings
from app.models import aircraft_category


def _parse_iso(ts: Optional[str]) -> Optional[datetime]:
    if not ts:
        return None
    try:
        cleaned = ts.replace("Z", "+00:00")
        return datetime.fromisoformat(cleaned)
    except Exception:
        return None


def intervals_overlap(
    start_a: Optional[str], end_a: Optional[str], start_b: Optional[str], end_b: Optional[str]
) -> bool:
    sa, ea, sb, eb = _parse_iso(start_a), _parse_iso(end_a), _parse_iso(start_b), _parse_iso(end_b)
    if not (sa and ea and sb and eb):
        return False
    return sa < eb and sb < ea


def is_gate_compatible(gate: dict[str, Any], aircraft_type: str) -> tuple[bool, str]:
    category = aircraft_category(aircraft_type)
    compat = gate.get("aircraft_compatibility", [])
    if isinstance(compat, str):
        compat = [c.strip() for c in compat.split(",")]
    # Support explicit aircraft names or broad size categories
    if aircraft_type in compat or category in compat or "All" in compat:
        return True, f"Gate {gate['gate_number']} is certified for {category} ({aircraft_type})."
    return (
        False,
        f"Aircraft incompatibility: {aircraft_type} ({category}) is not certified for Gate {gate['gate_number']} (supports: {', '.join(compat)}).",
    )


def validate_gate_assignment(
    gate: dict[str, Any],
    flight_number: str,
    aircraft_type: str,
    start_time: str,
    end_time: str,
    all_flights: Optional[list[dict[str, Any]]] = None,
) -> dict[str, Any]:
    violations: list[str] = []
    if gate.get("status") == "Maintenance":
        violations.append(f"Gate {gate['gate_number']} is under maintenance and cannot be assigned.")

    compat_ok, compat_msg = is_gate_compatible(gate, aircraft_type)
    if not compat_ok:
        violations.append(compat_msg)

    # Check direct occupancy overlap with another flight
    assigned = gate.get("assigned_flight")
    if assigned and assigned != flight_number:
        if intervals_overlap(start_time, end_time, gate.get("occupied_from"), gate.get("occupied_until")):
            violations.append(
                f"Time overlap conflict: Gate {gate['gate_number']} is allocated to {assigned} from {gate.get('occupied_from')} to {gate.get('occupied_until')}."
            )
        elif gate.get("status") in ("Occupied", "Reserved") and not gate.get("occupied_from"):
            violations.append(f"Gate {gate['gate_number']} is currently {gate.get('status')} by {assigned}.")

    return {
        "valid": len(violations) == 0,
        "gate_number": gate["gate_number"],
        "aircraft_category": aircraft_category(aircraft_type),
        "violations": violations,
        "reason": "All gate safety and scheduling checks passed." if not violations else "; ".join(violations),
    }


def detect_gate_conflicts(gates: list[dict[str, Any]], flights: list[dict[str, Any]]) -> list[dict[str, Any]]:
    conflicts: list[dict[str, Any]] = []
    flight_map = {f["flight_number"]: f for f in flights}

    # Check compatibility & maintenance assignments
    for g in gates:
        fn = g.get("assigned_flight")
        if not fn:
            continue
        flight = flight_map.get(fn)
        if g.get("status") == "Maintenance":
            conflicts.append(
                {
                    "type": "Maintenance Conflict",
                    "severity": "Critical",
                    "gate_number": g["gate_number"],
                    "flight_number": fn,
                    "description": f"Flight {fn} is assigned to Gate {g['gate_number']} which is in Maintenance.",
                }
            )
        if flight:
            ok, msg = is_gate_compatible(g, flight["aircraft_type"])
            if not ok:
                conflicts.append(
                    {
                        "type": "Aircraft Compatibility Conflict",
                        "severity": "Critical",
                        "gate_number": g["gate_number"],
                        "flight_number": fn,
                        "description": msg,
                    }
                )

    # Check multiple flights claiming the same gate with overlapping slots
    by_gate: dict[str, list[dict[str, Any]]] = {}
    for f in flights:
        gn = f.get("gate")
        if gn and f.get("status") not in ("Cancelled", "Departed"):
            by_gate.setdefault(gn, []).append(f)

    for gn, gflights in by_gate.items():
        if len(gflights) > 1:
            for i in range(len(gflights)):
                for j in range(i + 1, len(gflights)):
                    fa, fb = gflights[i], gflights[j]
                    # Compute 90-min turnaround window around estimated_departure
                    sa = _parse_iso(fa.get("estimated_departure"))
                    sb = _parse_iso(fb.get("estimated_departure"))
                    if sa and sb and abs((sa - sb).total_seconds()) < 5400:
                        conflicts.append(
                            {
                                "type": "Overlapping Gate Slot",
                                "severity": "High",
                                "gate_number": gn,
                                "flight_number": f"{fa['flight_number']} / {fb['flight_number']}",
                                "description": (
                                    f"Flights {fa['flight_number']} and {fb['flight_number']} overlap on Gate {gn} "
                                    f"within 90 min turnaround buffer."
                                ),
                            }
                        )
    return conflicts


def validate_crew_assignment(
    member: dict[str, Any],
    aircraft_type: str,
    projected_flight_hours: float = 2.5,
) -> dict[str, Any]:
    """Strict regulatory safety validator for crew assignments. NEVER bypassed."""
    violations: list[str] = []
    max_duty = settings.max_crew_duty_hours
    min_rest = settings.min_crew_rest_hours

    duty_now = float(member.get("duty_hours", 0.0))
    projected_duty = round(duty_now + projected_flight_hours, 2)
    rest_hours = float(member.get("rest_hours", 0.0))
    availability = member.get("availability", "Unavailable")
    qual_status = member.get("qualification_status", "Unqualified")
    certs = member.get("certified_aircraft", [])

    if availability in ("Unavailable", "Rest Required"):
        violations.append(f"Availability constraint: {member['crew_id']} status is '{availability}'.")
    if projected_duty > max_duty:
        violations.append(
            f"Duty-time limit violation: {duty_now}h logged + {projected_flight_hours}h projected = {projected_duty}h exceeds max {max_duty}h."
        )
    if rest_hours < min_rest:
        violations.append(
            f"Rest-period violation: {rest_hours}h rest is below regulatory minimum {min_rest}h."
        )
    if qual_status == "Unqualified":
        violations.append(f"Qualification constraint: {member['crew_id']} is marked Unqualified.")
    if certs and aircraft_type not in certs and aircraft_category(aircraft_type) not in certs:
        violations.append(
            f"Type-rating mismatch: {member['crew_id']} is certified for {', '.join(certs)}, not {aircraft_type}."
        )

    return {
        "valid": len(violations) == 0,
        "crew_id": member["crew_id"],
        "projected_duty_hours": projected_duty,
        "max_duty_hours": max_duty,
        "rest_hours": rest_hours,
        "min_rest_hours": min_rest,
        "violations": violations,
        "reason": "Meets all duty-time, rest, and type-rating regulations." if not violations else "; ".join(violations),
    }
