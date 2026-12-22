"""AeroNexus runtime configuration."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR.parent / ".env")


@dataclass
class Settings:
    app_name: str = os.getenv("APP_NAME", "AeroNexus")
    app_env: str = os.getenv("APP_ENV", "development")
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))
    cors_origins: list[str] = field(
        default_factory=lambda: [
            o.strip()
            for o in os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173",
            ).split(",")
            if o.strip()
        ]
    )

    jwt_secret: str = os.getenv(
        "JWT_SECRET", "aeronexus-dev-secret-change-in-production-9f4e2a1b"
    )
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = int(os.getenv("JWT_EXPIRE_MINUTES", "720"))

    mongodb_uri: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    mongodb_db_name: str = os.getenv("MONGODB_DB_NAME", "aeronexus")
    fallback_db_path: Path = BASE_DIR / "data" / "db_snapshot.json"

    # LLM configuration ("auto" | "gemini" | "openai" | "demo")
    llm_provider: str = os.getenv("LLM_PROVIDER", "auto").lower()
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "").strip()
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

    # Safety & regulatory constraints (hard floors/ceilings)
    max_crew_duty_hours: float = float(os.getenv("MAX_CREW_DUTY_HOURS", "14.0"))
    min_crew_rest_hours: float = float(os.getenv("MIN_CREW_REST_HOURS", "10.0"))

    # Notification delivery
    smtp_host: str = os.getenv("SMTP_HOST", "").strip()
    smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
    smtp_user: str = os.getenv("SMTP_USER", "").strip()
    smtp_password: str = os.getenv("SMTP_PASSWORD", "").strip()
    notification_webhook_url: str = os.getenv("NOTIFICATION_WEBHOOK_URL", "").strip()

    def active_llm_mode(self) -> tuple[str, str]:
        """Returns (provider_key, display_label)."""
        pref = self.llm_provider.lower()
        if pref == "gemini" and self.gemini_api_key:
            return "gemini", f"Gemini Live ({self.gemini_model})"
        if pref == "openai" and self.openai_api_key:
            return "openai", f"OpenAI Live ({self.openai_model})"
        if pref == "demo":
            return "demo", "Deterministic Demo Mode (No LLM Key)"
        # auto
        if self.gemini_api_key:
            return "gemini", f"Gemini Live ({self.gemini_model})"
        if self.openai_api_key:
            return "openai", f"OpenAI Live ({self.openai_model})"
        return "demo", "Deterministic Demo Mode (No LLM Key)"

    def notifications_live(self) -> bool:
        return bool(self.smtp_host or self.notification_webhook_url)


settings = Settings()
