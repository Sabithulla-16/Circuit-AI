from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class HPSProjectMeta(BaseModel):
    name: str
    description: str
    original_prompt: str
    platform: str = "arduino"
    board: str = "arduino_uno_r3"
    board_name: str = "Arduino Uno R3"
    fqbn: str = "arduino:avr:uno"
    logic_voltage: float = 5.0
    version_number: int = 1


class HPSRequirement(BaseModel):
    id: str
    category: Literal["functional", "sensing", "actuation", "display", "control", "power", "safety"]
    description: str
    priority: Literal["required", "optional"] = "required"
    source: Literal["prompt", "clarification", "inferred"] = "prompt"


class HPSComponent(BaseModel):
    ref_des: str  # e.g., U1, S1, D1, R1, K1
    component_id: str  # references verified catalogue id
    name: str
    category: str
    manufacturer: str
    model_number: str
    quantity: int = 1
    role: str
    operating_voltage_min: float
    operating_voltage_max: float
    nominal_voltage: float
    typical_current_ma: float
    max_current_ma: float
    interface_type: str
    kicad_symbol: Optional[str] = None
    kicad_footprint: Optional[str] = None
    datasheet_url: Optional[str] = None
    simulation_support: Literal["supported", "partial", "unsupported"] = "unsupported"
    simulation_notes: str = ""
    verification_status: str = "verified"
    value: Optional[str] = None  # e.g. "220Ω", "10kΩ"
    pins: List[Dict[str, Any]] = Field(default_factory=list)


class HPSConnection(BaseModel):
    id: str
    net_name: str
    from_ref: str
    from_pin: str
    to_ref: str
    to_pin: str
    signal_type: Literal["power", "ground", "digital", "analog", "pwm", "i2c", "spi", "uart", "passive"]
    wire_color: str = "#38bdf8"
    notes: str = ""


class HPSPowerRequirements(BaseModel):
    logic_voltage: float = 5.0
    estimated_typical_ma: float = 0.0
    estimated_peak_ma: float = 0.0
    board_5v_limit_ma: float = 500.0
    external_supply_recommended: bool = False
    external_supply_reason: Optional[str] = None


class HPSFunctionalRule(BaseModel):
    id: str
    trigger: str
    condition: str
    action: str
    parameters: Dict[str, Any] = Field(default_factory=dict)


class HPSFirmwareConfig(BaseModel):
    board_fqbn: str = "arduino:avr:uno"
    libraries: List[str] = Field(default_factory=list)
    pin_definitions: Dict[str, str] = Field(default_factory=dict)  # e.g. {"LDR_PIN": "A0", "LED_PIN": "9"}
    thresholds: Dict[str, Any] = Field(default_factory=dict)
    serial_baud: int = 9600
    notes: List[str] = Field(default_factory=list)


class HPSSimulationConfig(BaseModel):
    engine: str = "ngspice"
    support_level: Literal["supported", "partial", "unsupported"] = "partial"
    simulatable_subcircuits: List[str] = Field(default_factory=list)
    unsupported_components: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)


class HPSValidationCheck(BaseModel):
    name: str
    status: Literal["passed", "warning", "error", "critical"]
    category: str = "electrical"
    message: str
    recommendation: Optional[str] = None


class HPSValidation(BaseModel):
    status: Literal["pending", "passed", "warning", "error", "critical"] = "pending"
    checks: List[HPSValidationCheck] = Field(default_factory=list)
    disclaimer: str = (
        "Automated electrical rule checks do not guarantee physical safety or functionality. "
        "Always verify ratings and power supplies before energizing hardware."
    )


class HardwareProjectSpec(BaseModel):
    """Canonical Versioned Hardware Project Specification (HPS v1.0)."""

    schema_version: str = "1.0"
    project: HPSProjectMeta
    requirements: List[HPSRequirement] = Field(default_factory=list)
    components: List[HPSComponent] = Field(default_factory=list)
    pin_assignments: Dict[str, Dict[str, str]] = Field(default_factory=dict)  # board_pin -> {ref_des, pin, signal}
    connections: List[HPSConnection] = Field(default_factory=list)
    power_requirements: HPSPowerRequirements = Field(default_factory=HPSPowerRequirements)
    functional_rules: List[HPSFunctionalRule] = Field(default_factory=list)
    firmware: HPSFirmwareConfig = Field(default_factory=HPSFirmwareConfig)
    simulation: HPSSimulationConfig = Field(default_factory=HPSSimulationConfig)
    validation: HPSValidation = Field(default_factory=HPSValidation)
    artifact_refs: Dict[str, str] = Field(default_factory=dict)
    assumptions: List[str] = Field(default_factory=list)
