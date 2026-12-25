from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import get_settings
from app.services.llm.base import LLMProvider, LLMProviderError, LLMResponse


class GroqProvider(LLMProvider):
    name = "groq"
    BASE_URL = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self) -> None:
        self.settings = get_settings()

    def is_configured(self) -> bool:
        return bool(self.settings.GROQ_API_KEY.strip())

    async def generate(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 1500,
        json_mode: bool = False,
        api_key_override: Optional[str] = None,
    ) -> LLMResponse:
        effective_key = (api_key_override or self.settings.GROQ_API_KEY).strip()
        if not effective_key:
            raise LLMProviderError("GROQ_API_KEY is not configured.", provider=self.name, recoverable=True)

        target_model = model or self.settings.GROQ_MODEL
        payload: Dict[str, Any] = {
            "model": target_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {effective_key}",
            "Content-Type": "application/json",
        }

        t0 = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=self.settings.GROQ_TIMEOUT_SECONDS) as client:
                resp = await client.post(self.BASE_URL, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise LLMProviderError(f"Groq request timed out: {exc}", provider=self.name, recoverable=True) from exc
        except httpx.RequestError as exc:
            raise LLMProviderError(f"Groq network error: {exc}", provider=self.name, recoverable=True) from exc

        latency_ms = int((time.perf_counter() - t0) * 1000)

        if resp.status_code in (429, 500, 502, 503, 504):
            raise LLMProviderError(
                f"Groq transient error {resp.status_code}",
                provider=self.name,
                recoverable=True,
                status_code=resp.status_code,
            )
        if resp.status_code >= 400:
            raise LLMProviderError(
                f"Groq request rejected ({resp.status_code})",
                provider=self.name,
                recoverable=False,
                status_code=resp.status_code,
            )

        data = resp.json()
        choices = data.get("choices") or []
        if not choices:
            raise LLMProviderError("Groq returned empty choices.", provider=self.name, recoverable=True)
        text = choices[0].get("message", {}).get("content", "")
        usage = data.get("usage", {})
        return LLMResponse(
            text=text,
            provider=self.name,
            model=target_model,
            latency_ms=latency_ms,
            prompt_tokens=int(usage.get("prompt_tokens", 0)),
            completion_tokens=int(usage.get("completion_tokens", 0)),
            raw=data,
        )
