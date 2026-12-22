"""Settings, system diagnostics, and demo data reset endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.config import settings
from app.database.connection import db_manager
from app.database.seed import seed_database
from app.schemas import SettingsUpdate
from app.services.audit_service import record_audit
from app.utils.auth import get_current_user, require_admin

router = APIRouter(prefix="/api/settings", tags=["Settings"])


@router.get("")
async def get_settings(user: dict = Depends(get_current_user)) -> dict:
    llm_key, llm_label = settings.active_llm_mode()
    return {
        "llm_provider": settings.llm_provider,
        "active_llm_provider": llm_key,
        "active_llm_label": llm_label,
        "gemini_configured": bool(settings.gemini_api_key),
        "openai_configured": bool(settings.openai_api_key),
        "gemini_model": settings.gemini_model,
        "openai_model": settings.openai_model,
        "max_crew_duty_hours": settings.max_crew_duty_hours,
        "min_crew_rest_hours": settings.min_crew_rest_hours,
        "db_mode": db_manager.mode,
        "mongodb_db_name": settings.mongodb_db_name,
        "notifications_live": settings.notifications_live(),
        "data_source": "simulated",
    }


@router.put("")
async def update_settings(body: SettingsUpdate, admin: dict = Depends(require_admin)) -> dict:
    if body.llm_provider is not None:
        settings.llm_provider = body.llm_provider
    if body.max_crew_duty_hours is not None:
        settings.max_crew_duty_hours = body.max_crew_duty_hours
    if body.min_crew_rest_hours is not None:
        settings.min_crew_rest_hours = body.min_crew_rest_hours
    await record_audit(
        event="Settings Updated",
        event_type="settings",
        actor=f"{admin['name']} (admin)",
        description=f"Updated runtime settings: llm={settings.llm_provider}, max_duty={settings.max_crew_duty_hours}h, min_rest={settings.min_crew_rest_hours}h.",
        status="Completed",
        severity="Info",
    )
    return await get_settings(admin)


@router.post("/reset-demo-data")
async def reset_demo_data(admin: dict = Depends(require_admin)) -> dict:
    result = await seed_database(force_reset=True)
    await record_audit(
        event="Demo Dataset Reset",
        event_type="settings",
        actor=f"{admin['name']} (admin)",
        description="Reset all simulated airport operational collections to default AI101 scenario baseline.",
        status="Completed",
        severity="Warning",
    )
    return result
