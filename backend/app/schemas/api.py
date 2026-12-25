from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


# --- Auth & Profile ---
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(default="", max_length=160)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "ProfileResponse"


class ProfileResponse(BaseModel):
    id: str
    email: str
    full_name: str
    preferences: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, max_length=160)
    preferences: Optional[Dict[str, Any]] = None


# --- Projects ---
class ProjectCreateRequest(BaseModel):
    name: Optional[str] = Field(default=None, max_length=200)
    prompt: str = Field(min_length=10, max_length=5000)
    platform: str = "arduino"
    board_id: str = "arduino_uno_r3"
    preferences: Dict[str, Any] = Field(default_factory=dict)
    auto_generate: bool = True


class ProjectUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    board_id: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None


class ClarificationSubmitRequest(BaseModel):
    answers: Dict[str, str]
    resume_generation: bool = True


class ProjectSummaryResponse(BaseModel):
    id: str
    name: str
    description: str
    original_prompt: str
    platform: str
    board_id: str
    status: str
    current_version: int
    clarification_questions: List[Dict[str, Any]] = Field(default_factory=list)
    clarification_answers: Dict[str, Any] = Field(default_factory=dict)
    last_error: Optional[str] = None
    created_at: datetime
    updated_at: datetime


# --- Firmware ---
class FirmwareUpdateRequest(BaseModel):
    source_code: str = Field(min_length=1, max_length=200_000)
    change_summary: str = "Manual firmware edit"


# --- Simulation ---
class SimulationRunRequest(BaseModel):
    duration_ms: int = Field(default=100, ge=10, le=5000)
    scenario: str = "default"


# --- Assistant ---
class AssistantRequest(BaseModel):
    message: str = Field(min_length=2, max_length=4000)
    apply_changes: bool = True


class AssistantMessageResponse(BaseModel):
    id: str
    role: str
    content: str
    changes_summary: Optional[str] = None
    new_version_number: Optional[int] = None
    provider: Optional[str] = None
    model: Optional[str] = None
    created_at: datetime
