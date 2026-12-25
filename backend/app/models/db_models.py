from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    password_hash: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)  # Only used in local auth mode
    preferences: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    projects: Mapped[List["Project"]] = relationship(back_populates="owner", cascade="all, delete-orphan")


class Board(Base):
    __tablename__ = "boards"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    platform: Mapped[str] = mapped_column(String(64), default="arduino", nullable=False)
    fqbn: Mapped[str] = mapped_column(String(120), nullable=False)
    mcu: Mapped[str] = mapped_column(String(120), nullable=False)
    operating_voltage: Mapped[float] = mapped_column(Float, nullable=False)
    logic_voltage: Mapped[float] = mapped_column(Float, nullable=False)
    max_pin_current_ma: Mapped[float] = mapped_column(Float, nullable=False)
    recommended_pin_current_ma: Mapped[float] = mapped_column(Float, nullable=False)
    max_5v_rail_ma: Mapped[float] = mapped_column(Float, nullable=False)
    max_3v3_rail_ma: Mapped[float] = mapped_column(Float, nullable=False)
    kicad_symbol: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    kicad_footprint: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    datasheet_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(32), default="verified", nullable=False)
    last_verified: Mapped[str] = mapped_column(String(32), default="2025-01-15", nullable=False)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    pins: Mapped[List["BoardPin"]] = relationship(back_populates="board", cascade="all, delete-orphan")


class BoardPin(Base):
    __tablename__ = "board_pins"
    __table_args__ = (UniqueConstraint("board_id", "pin_name", name="uq_board_pin_name"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    board_id: Mapped[str] = mapped_column(ForeignKey("boards.id", ondelete="CASCADE"), index=True, nullable=False)
    pin_name: Mapped[str] = mapped_column(String(32), nullable=False)
    pin_type: Mapped[str] = mapped_column(String(32), nullable=False)  # digital, analog, power, ground, i2c, spi, uart
    capabilities: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    voltage: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)
    max_current_ma: Mapped[float] = mapped_column(Float, default=20.0, nullable=False)

    board: Mapped["Board"] = relationship(back_populates="pins")


class Component(Base):
    __tablename__ = "components"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    manufacturer: Mapped[str] = mapped_column(String(120), default="Generic / Verified", nullable=False)
    model_number: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    operating_voltage_min: Mapped[float] = mapped_column(Float, nullable=False)
    operating_voltage_max: Mapped[float] = mapped_column(Float, nullable=False)
    nominal_voltage: Mapped[float] = mapped_column(Float, nullable=False)
    typical_current_ma: Mapped[float] = mapped_column(Float, nullable=False)
    max_current_ma: Mapped[float] = mapped_column(Float, nullable=False)
    interface_type: Mapped[str] = mapped_column(String(64), default="digital", nullable=False)
    kicad_symbol: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    kicad_footprint: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    datasheet_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    simulation_support: Mapped[str] = mapped_column(String(32), default="unsupported", nullable=False)  # supported, partial, unsupported
    simulation_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), default="verified", nullable=False)
    last_verified: Mapped[str] = mapped_column(String(32), default="2025-01-15", nullable=False)
    requires_driver: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    required_libraries: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    pins_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    extra_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    original_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    platform: Mapped[str] = mapped_column(String(64), default="arduino", nullable=False)
    board_id: Mapped[str] = mapped_column(String(64), default="arduino_uno_r3", nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="draft", index=True, nullable=False)
    current_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    clarification_questions: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    clarification_answers: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    preferences: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    owner: Mapped["Profile"] = relationship(back_populates="projects")
    versions: Mapped[List["ProjectVersion"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    jobs: Mapped[List["ProjectJob"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    events: Mapped[List["ProjectEvent"]] = relationship(back_populates="project", cascade="all, delete-orphan")


class ProjectVersion(Base):
    __tablename__ = "project_versions"
    __table_args__ = (UniqueConstraint("project_id", "version_number", name="uq_project_version"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    change_summary: Mapped[str] = mapped_column(Text, default="Initial version", nullable=False)
    hps_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    validation_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    created_by: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    project: Mapped["Project"] = relationship(back_populates="versions")


class ProjectJob(Base):
    __tablename__ = "project_jobs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False)
    job_type: Mapped[str] = mapped_column(String(40), default="generate", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="queued", nullable=False)
    current_stage: Mapped[str] = mapped_column(String(64), default="queued", nullable=False)
    progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cancel_requested: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    project: Mapped["Project"] = relationship(back_populates="jobs")


class ProjectEvent(Base):
    __tablename__ = "project_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False)
    job_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    stage: Mapped[str] = mapped_column(String(64), nullable=False)
    level: Mapped[str] = mapped_column(String(16), default="info", nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    project: Mapped["Project"] = relationship(back_populates="events")


class HardwareSpecification(Base):
    __tablename__ = "hardware_specifications"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    schema_version: Mapped[str] = mapped_column(String(16), default="1.0", nullable=False)
    hps_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class ValidationReport(Base):
    __tablename__ = "validation_reports"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # passed, warning, error, critical
    checks_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    summary_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class FirmwareArtifact(Base):
    __tablename__ = "firmware_artifacts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    board_fqbn: Mapped[str] = mapped_column(String(120), nullable=False)
    filename: Mapped[str] = mapped_column(String(120), default="main.ino", nullable=False)
    source_code: Mapped[str] = mapped_column(Text, nullable=False)
    libraries_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    compile_status: Mapped[str] = mapped_column(String(32), default="not_compiled", nullable=False)  # not_compiled, unavailable, compiling, passed, failed
    compiler_output: Mapped[str] = mapped_column(Text, default="", nullable=False)
    binary_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class SimulationRun(Base):
    __tablename__ = "simulation_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    engine: Mapped[str] = mapped_column(String(32), default="ngspice", nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # available, running, completed, failed, unsupported, unavailable
    config_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    spice_netlist: Mapped[str] = mapped_column(Text, default="", nullable=False)
    measurements_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    waveforms_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    limitations_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    logs: Mapped[str] = mapped_column(Text, default="", nullable=False)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class ProjectArtifact(Base):
    __tablename__ = "project_artifacts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    artifact_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    path_key: Mapped[str] = mapped_column(String(512), nullable=False)
    content_type: Mapped[str] = mapped_column(String(120), default="text/plain", nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class ProjectExport(Base):
    __tablename__ = "project_exports"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    included_files_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class AssistantMessage(Base):
    __tablename__ = "assistant_messages"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user, assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    changes_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    new_version_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    provider: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    model: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class AIProviderLog(Base):
    __tablename__ = "ai_provider_logs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    project_id: Mapped[Optional[str]] = mapped_column(String(64), index=True, nullable=True)
    task: Mapped[str] = mapped_column(String(64), nullable=False)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)  # success, error, fallback
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
