from __future__ import annotations

import logging
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.db_models import AIProviderLog
from app.services.llm.base import LLMProvider, LLMProviderError, LLMResponse
from app.services.llm.groq_provider import GroqProvider
from app.services.llm.nvidia_provider import NvidiaProvider

logger = logging.getLogger(__name__)


class ModelRouter:
    """Routes LLM tasks across Groq (primary) and NVIDIA (secondary) with safe fallback."""

    def __init__(self, user_keys: Optional[Dict[str, str]] = None) -> None:
        self.settings = get_settings()
        self.user_keys: Dict[str, str] = {
            k.lower(): (v or "").strip() for k, v in (user_keys or {}).items() if v and str(v).strip()
        }
        self.providers: Dict[str, LLMProvider] = {
            "groq": GroqProvider(),
            "nvidia": NvidiaProvider(),
        }

    def _key_for(self, provider_name: str) -> str:
        # Prefer the user's own API key over the system key when provided.
        return self.user_keys.get(provider_name, "") or (
            self.settings.GROQ_API_KEY.strip()
            if provider_name == "groq"
            else self.settings.NVIDIA_API_KEY.strip()
        )

    def any_configured(self) -> bool:
        return any(bool(self._key_for(name)) for name in self.providers)

    def _ordered_providers(self) -> List[LLMProvider]:
        primary = self.settings.LLM_PROVIDER.lower()
        fallback = self.settings.LLM_FALLBACK_PROVIDER.lower()
        order = []
        if primary in self.providers:
            order.append(self.providers[primary])
        if fallback in self.providers and fallback != primary:
            order.append(self.providers[fallback])
        return order

    def _model_for_task(self, provider_name: str, task: str) -> str:
        if provider_name == "groq":
            if task in ("clarification", "explanation"):
                return self.settings.GROQ_FAST_MODEL
            return self.settings.GROQ_MODEL
        return self.settings.NVIDIA_MODEL

    def _log(
        self,
        db: Optional[Session],
        project_id: Optional[str],
        task: str,
        provider: str,
        model: str,
        status: str,
        latency_ms: int = 0,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        error_message: Optional[str] = None,
    ) -> None:
        if db is None:
            return
        try:
            db.add(
                AIProviderLog(
                    project_id=project_id,
                    task=task,
                    provider=provider,
                    model=model,
                    status=status,
                    latency_ms=latency_ms,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    error_message=error_message,
                )
            )
            db.commit()
        except Exception:
            db.rollback()

    async def generate(
        self,
        task: str,
        messages: List[Dict[str, str]],
        db: Optional[Session] = None,
        project_id: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 1500,
        json_mode: bool = False,
    ) -> Optional[LLMResponse]:
        """Try primary provider, then secondary on recoverable error. Returns None if none configured."""
        ordered = [p for p in self._ordered_providers() if self._key_for(p.name)]
        if not ordered:
            return None

        last_err: Optional[Exception] = None
        for idx, provider in enumerate(ordered):
            model = self._model_for_task(provider.name, task)
            key_override = self.user_keys.get(provider.name) or None
            try:
                res = await provider.generate(
                    messages=messages,
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    json_mode=json_mode,
                    api_key_override=key_override,
                )
                self._log(
                    db,
                    project_id,
                    task,
                    provider.name,
                    model,
                    "fallback" if idx > 0 else "success",
                    res.latency_ms,
                    res.prompt_tokens,
                    res.completion_tokens,
                )
                return res
            except LLMProviderError as exc:
                last_err = exc
                logger.warning("LLM provider %s failed for task %s: %s", provider.name, task, exc)
                self._log(db, project_id, task, provider.name, model, "error", error_message=str(exc))
                if not exc.recoverable:
                    break
        if last_err:
            raise last_err
        return None
