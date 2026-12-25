from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class LLMResponse:
    text: str
    provider: str
    model: str
    latency_ms: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    raw: Dict[str, Any] = field(default_factory=dict)


class LLMProviderError(Exception):
    def __init__(self, message: str, provider: str, recoverable: bool = True, status_code: Optional[int] = None):
        super().__init__(message)
        self.provider = provider
        self.recoverable = recoverable
        self.status_code = status_code


class LLMProvider(ABC):
    name: str

    @abstractmethod
    def is_configured(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def generate(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 1500,
        json_mode: bool = False,
        api_key_override: Optional[str] = None,
    ) -> LLMResponse:
        raise NotImplementedError

    def health(self) -> Dict[str, Any]:
        return {"provider": self.name, "configured": self.is_configured()}
