"""Unified async LLM client supporting Gemini REST API, OpenAI REST API,
and an explicitly labeled Deterministic Demo Mode when no API key is configured.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Optional

import httpx

from app.config import settings

logger = logging.getLogger("aeronexus.llm")


def _extract_json(text: str) -> Optional[dict[str, Any]]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        match = re.search(r"\{[\s\S]*\}", cleaned)
        if match:
            try:
                parsed = json.loads(match.group(0))
                return parsed if isinstance(parsed, dict) else None
            except Exception:
                return None
    return None


async def call_llm_json(
    system_prompt: str,
    user_prompt: str,
    force_demo: bool = False,
) -> tuple[Optional[dict[str, Any]], str, str]:
    """Calls the configured LLM provider and returns (parsed_json_or_None, mode_key, mode_label)."""
    if force_demo:
        return None, "demo", "Deterministic Demo Mode (Selected)"

    mode_key, mode_label = settings.active_llm_mode()
    if mode_key == "demo":
        return None, mode_key, mode_label

    if mode_key == "gemini":
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
        )
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.25,
                "responseMimeType": "application/json",
            },
        }
        try:
            async with httpx.AsyncClient(timeout=35.0) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = (
                    data.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text", "")
                )
                parsed = _extract_json(text)
                if parsed:
                    return parsed, mode_key, mode_label
                logger.warning("Gemini returned non-JSON payload; falling back to structured computation.")
        except Exception as exc:
            logger.warning("Gemini API call failed (%s); falling back to deterministic mode.", exc)
            return None, "demo_fallback", f"Deterministic Fallback (Gemini error: {exc.__class__.__name__})"

    if mode_key == "openai":
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": settings.openai_model,
            "temperature": 0.25,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=35.0) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                parsed = _extract_json(text)
                if parsed:
                    return parsed, mode_key, mode_label
                logger.warning("OpenAI returned non-JSON payload; falling back to structured computation.")
        except Exception as exc:
            logger.warning("OpenAI API call failed (%s); falling back to deterministic mode.", exc)
            return None, "demo_fallback", f"Deterministic Fallback (OpenAI error: {exc.__class__.__name__})"

    return None, "demo", "Deterministic Demo Mode (No LLM Key)"
