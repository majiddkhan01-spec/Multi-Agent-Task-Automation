from __future__ import annotations

import os
from typing import Iterable

import requests

from config import get_settings


def groq_is_configured() -> bool:
    return bool(get_settings().groq_api_key or os.getenv("GROQ_API_KEY"))


def gemini_is_configured() -> bool:
    return bool(get_settings().gemini_api_key or os.getenv("GEMINI_API_KEY"))


def provider_status() -> dict[str, str | bool]:
    settings = get_settings()
    provider = (settings.llm_provider or "auto").lower()
    gemini_ready = gemini_is_configured()
    groq_ready = groq_is_configured()

    if provider in {"gemini", "google"}:
        active = "gemini" if gemini_ready else "local fallback"
        model = settings.gemini_model if gemini_ready else "none"
    elif provider == "groq":
        active = "groq" if groq_ready else "local fallback"
        model = settings.groq_model if groq_ready else "none"
    elif gemini_ready:
        active = "gemini"
        model = settings.gemini_model
    elif groq_ready:
        active = "groq"
        model = settings.groq_model
    else:
        active = "local fallback"
        model = "none"

    return {
        "configured_provider": provider,
        "active_provider": active,
        "model": model,
        "gemini_configured": gemini_ready,
        "groq_configured": groq_ready,
    }


def _call_groq(system_prompt: str, user_prompt: str, fallback: str) -> str:
    settings = get_settings()
    api_key = settings.groq_api_key or os.getenv("GROQ_API_KEY")
    if not api_key:
        return fallback

    from groq import Groq

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=settings.groq_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
    )
    return response.choices[0].message.content or fallback


def _call_gemini(system_prompt: str, user_prompt: str, fallback: str) -> str:
    settings = get_settings()
    api_key = settings.gemini_api_key or os.getenv("GEMINI_API_KEY")
    if not api_key:
        return fallback

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent"
    response = requests.post(
        url,
        headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
        json={
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.3},
        },
        timeout=60,
    )
    response.raise_for_status()
    data = response.json()
    candidates = data.get("candidates") or []
    if not candidates:
        return fallback
    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(part.get("text", "") for part in parts).strip()
    return text or fallback


def call_llm(system_prompt: str, user_prompt: str, fallback: str) -> str:
    """Call the configured LLM provider; otherwise return a deterministic local fallback."""
    settings = get_settings()
    provider = (settings.llm_provider or "auto").lower()

    provider_order = []
    if provider in {"gemini", "google"}:
        provider_order = ["gemini"]
    elif provider == "groq":
        provider_order = ["groq"]
    else:
        provider_order = ["gemini", "groq"]

    errors = []
    for selected in provider_order:
        if selected == "gemini" and gemini_is_configured():
            try:
                return _call_gemini(system_prompt, user_prompt, fallback)
            except Exception as exc:
                errors.append(f"Gemini failed: {exc}")
        if selected == "groq" and groq_is_configured():
            try:
                return _call_groq(system_prompt, user_prompt, fallback)
            except Exception as exc:
                errors.append(f"Groq failed: {exc}")

    if errors:
        return f"{fallback}\n\n[Local fallback used because {'; '.join(errors)}]"
    return fallback


def numbered_fallback(goal: str, verbs: Iterable[str]) -> str:
    lines = []
    for index, verb in enumerate(verbs, start=1):
        lines.append(f"{index}. {verb} for: {goal}")
    return "\n".join(lines)
