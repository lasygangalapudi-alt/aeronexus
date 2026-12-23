"""Pydantic v2 request and response schemas for AeroNexus."""
from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


# --- Auth ---
class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=4)


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=3)
    name: str = Field(..., min_length=2)
    password: str = Field(..., min_length=6)
    role: Literal["admin", "operator"] = "operator"


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., min_length=3)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict[str, Any]


# --- Flights ---
class FlightCreate(BaseModel):
    flight_number: str = Field(..., min_length=2, max_length=16)
    airline: str = "Air India"
    aircraft_type: str = Field(..., min_length=2)
    origin: str = Field(..., min_length=3, max_length=4)
    destination: str = Field(..., min_length=3, max_length=4)
    scheduled_departure: str
    estimated_departure: str
    scheduled_arrival: Optional[str] = None
    gate: Optional[str] = None
    terminal: Optional[str] = "T3"
    status: Literal["On Time", "Delayed", "Cancelled", "Diverted", "Boarding", "Departed"] = "On Time"
    delay_minutes: int = Field(default=0, ge=0)
    passengers_count: int = Field(default=160, ge=0)
    connecting_flights: list[str] = Field(default_factory=list)
    data_source: Literal["simulated", "live"] = "simulated"


class FlightUpdate(BaseModel):
    aircraft_type: Optional[str] = None
    estimated_departure: Optional[str] = None
    gate: Optional[str] = None
    terminal: Optional[str] = None
    status: Optional[Literal["On Time", "Delayed", "Cancelled", "Diverted", "Boarding", "Departed"]] = None
    delay_minutes: Optional[int] = Field(default=None, ge=0)
    passengers_count: Optional[int] = Field(default=None, ge=0)


# --- Disruptions ---
DisruptionType = Literal[
    "Flight Delay",
    "Flight Cancellation",
    "Weather Disruption",
    "Flight Diversion",
    "Gate Conflict",
    "Crew Unavailability",
    "Baggage Delay",
]
SeverityLevel = Literal["Low", "Medium", "High", "Critical"]


class DisruptionCreate(BaseModel):
    flight_number: str = Field(..., min_length=2, max_length=16)
    aircraft_type: str = Field(..., min_length=2)
    origin: str = Field(..., min_length=3, max_length=4)
    destination: str = Field(..., min_length=3, max_length=4)
    scheduled_departure: str
    actual_departure: str
    disruption_type: DisruptionType
    duration_minutes: int = Field(..., ge=0, le=2880)
    severity: SeverityLevel
    reason: str = Field(..., min_length=3)
    additional_info: Optional[str] = ""
    auto_run_agents: bool = True


# --- Agents ---
class RunAgentsRequest(BaseModel):
    disruption_id: Optional[str] = None
    flight_number: Optional[str] = None
    force_demo: bool = False


# --- Gates ---
class GateUpdate(BaseModel):
    status: Optional[Literal["Available", "Occupied", "Reserved", "Maintenance"]] = None
    assigned_flight: Optional[str] = None
    occupied_from: Optional[str] = None
    occupied_until: Optional[str] = None
    available_slot: Optional[str] = None
    notes: Optional[str] = None


class GateAssignRequest(BaseModel):
    flight_number: str
    aircraft_type: str
    start_time: str
    end_time: str
    override_note: Optional[str] = None


# --- Crew ---
class CrewUpdate(BaseModel):
    assigned_flight: Optional[str] = None
    availability: Optional[Literal["Available", "On Duty", "Rest Required", "Unavailable"]] = None
    duty_hours: Optional[float] = Field(default=None, ge=0, le=24)
    rest_hours: Optional[float] = Field(default=None, ge=0, le=72)
    qualification_status: Optional[Literal["Qualified", "Expiring Soon", "Unqualified"]] = None


class CrewAssignRequest(BaseModel):
    flight_number: str
    aircraft_type: str
    projected_flight_hours: float = Field(default=2.5, ge=0.5, le=18.0)


# --- Baggage ---
class BaggageUpdate(BaseModel):
    status: Optional[Literal["Checked In", "In Transit", "Transfer Risk", "Delayed", "Rerouted", "Loaded", "Held", "Delivered"]] = None
    current_location: Optional[str] = None
    transfer_flight: Optional[str] = None
    notes: Optional[str] = None


# --- Passenger Notifications ---
class NotificationCreate(BaseModel):
    flight_number: str
    channel: Literal["SMS", "Email", "App Push", "Terminal Display"] = "SMS"
    category: Literal[
        "Flight Delay",
        "Flight Cancellation",
        "Gate Change",
        "Boarding Update",
        "Flight Diversion",
        "Alternative Arrangement",
    ]
    title: str
    message: str
    recipient_group: str = "All Booked Passengers"
    disruption_id: Optional[str] = None


class NotificationEdit(BaseModel):
    title: Optional[str] = None
    message: Optional[str] = None
    channel: Optional[Literal["SMS", "Email", "App Push", "Terminal Display"]] = None
    recipient_group: Optional[str] = None


# --- Recovery Plan Human Actions ---
class RecommendationActionRequest(BaseModel):
    action: Literal["approve", "reject", "execute"]
    notes: Optional[str] = ""


# --- Settings ---
class SettingsUpdate(BaseModel):
    llm_provider: Optional[Literal["auto", "gemini", "openai", "demo"]] = None
    max_crew_duty_hours: Optional[float] = Field(default=None, ge=8.0, le=16.0)
    min_crew_rest_hours: Optional[float] = Field(default=None, ge=8.0, le=24.0)
