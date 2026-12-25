export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  preferences: Record<string, unknown>;
  created_at: string;
}

export interface ProjectSummary {
  id: string;
  name: string;
  description: string;
  original_prompt: string;
  platform: string;
  board_id: string;
  status: string;
  current_version: number;
  clarification_questions: Array<{ id: string; question: string; options?: string[] }>;
  clarification_answers: Record<string, string>;
  last_error?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProjectEvent {
  id: number;
  stage: string;
  level: string;
  message: string;
  created_at: string;
}

export interface ProjectStatus {
  project_id: string;
  status: string;
  current_version: number;
  last_error?: string | null;
  job: {
    id: string;
    status: string;
    current_stage: string;
    progress: number;
    error_message?: string | null;
  } | null;
  events: ProjectEvent[];
}

export interface HPSComponent {
  ref_des: string;
  component_id: string;
  name: string;
  category: string;
  manufacturer: string;
  model_number: string;
  quantity: number;
  role: string;
  operating_voltage_min: number;
  operating_voltage_max: number;
  nominal_voltage: number;
  typical_current_ma: number;
  max_current_ma: number;
  interface_type: string;
  kicad_symbol?: string | null;
  kicad_footprint?: string | null;
  datasheet_url?: string | null;
  simulation_support: "supported" | "partial" | "unsupported";
  simulation_notes: string;
  verification_status: string;
  value?: string | null;
  pins: Array<{ name: string; type?: string; description?: string }>;
}

export interface HPSConnection {
  id: string;
  net_name: string;
  from_ref: string;
  from_pin: string;
  to_ref: string;
  to_pin: string;
  signal_type: string;
  wire_color: string;
  notes: string;
}

export interface HPSValidationCheck {
  name: string;
  status: "passed" | "warning" | "error" | "critical";
  category: string;
  message: string;
  recommendation?: string | null;
}

export interface HardwareProjectSpec {
  schema_version: string;
  project: {
    name: string;
    description: string;
    original_prompt: string;
    platform: string;
    board: string;
    board_name: string;
    fqbn: string;
    logic_voltage: number;
    version_number: number;
  };
  requirements: Array<{
    id: string;
    category: string;
    description: string;
    priority: string;
    source: string;
  }>;
  components: HPSComponent[];
  pin_assignments: Record<string, { ref_des: string; pin: string; signal: string }>;
  connections: HPSConnection[];
  power_requirements: {
    logic_voltage: number;
    estimated_typical_ma: number;
    estimated_peak_ma: number;
    board_5v_limit_ma: number;
    external_supply_recommended: boolean;
    external_supply_reason?: string | null;
  };
  functional_rules: Array<{
    id: string;
    trigger: string;
    condition: string;
    action: string;
    parameters: Record<string, unknown>;
  }>;
  firmware: {
    board_fqbn: string;
    libraries: string[];
    pin_definitions: Record<string, string>;
    thresholds: Record<string, unknown>;
    serial_baud: number;
    notes: string[];
  };
  simulation: {
    engine: string;
    support_level: "supported" | "partial" | "unsupported";
    simulatable_subcircuits: string[];
    unsupported_components: string[];
    limitations: string[];
  };
  validation: {
    status: "pending" | "passed" | "warning" | "error" | "critical";
    checks: HPSValidationCheck[];
    disclaimer: string;
  };
  assumptions: string[];
}

export interface CircuitPayload {
  hps: HardwareProjectSpec;
  schematic_svg: string;
  kicad_sch: string;
  kicad_pro: string;
  skidl_script: string;
}

export interface NetlistPayload {
  schema_version: string;
  board: string;
  net_count: number;
  component_count: number;
  nets: Array<{ name: string; nodes: Array<{ ref: string; pin: string }> }>;
  kicad_netlist: string;
}

export interface WiringPayload {
  nodes: Array<{
    id: string;
    type: string;
    position: { x: number; y: number };
    data: Record<string, unknown>;
  }>;
  edges: Array<{
    id: string;
    source: string;
    target: string;
    label: string;
    animated?: boolean;
    style?: Record<string, unknown>;
    data?: Record<string, unknown>;
  }>;
  connections: Array<{
    id: string;
    net: string;
    source: string;
    destination: string;
    signal_type: string;
    wire_color: string;
    notes: string;
  }>;
}

export interface FirmwarePayload {
  id: string;
  version_number: number;
  board_fqbn: string;
  filename: string;
  source_code: string;
  libraries: string[];
  compile_status: string;
  compiler_output: string;
  created_at: string;
}

export interface SimulationRun {
  id: string;
  version_number?: number;
  engine: string;
  status: string;
  spice_netlist: string;
  measurements: Record<string, number>;
  waveforms: Array<Record<string, number>>;
  limitations: string[];
  logs: string;
  duration_ms: number | null;
  created_at: string;
}

export interface SimulationPayload {
  support_level: "supported" | "partial" | "unsupported";
  simulatable_subcircuits: string[];
  unsupported_components: string[];
  runs: SimulationRun[];
}

export interface AssemblyGuidePayload {
  tools: string[];
  steps: Array<{
    step: number;
    phase?: string;
    title: string;
    details: string;
    wire?: string | null;
    warning?: string | null;
  }>;
  troubleshooting?: Array<{ issue: string; fix: string }>;
  markdown: string;
}

export interface ProjectExport {
  id: string;
  version_number: number;
  filename: string;
  size_bytes: number;
  included_files: string[];
  created_at: string;
}

export interface ProjectVersion {
  id: string;
  version_number: number;
  change_summary: string;
  validation_status: string;
  created_at: string;
}

export interface AssistantMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  changes_summary?: string | null;
  new_version_number?: number | null;
  provider?: string | null;
  model?: string | null;
  created_at: string;
}

export interface SystemCapabilities {
  status: string;
  auth_mode: string;
  database_backend: string;
  supabase_configured: boolean;
  storage_backend: string;
  providers: {
    primary: string;
    fallback: string;
    groq: { configured: boolean; model: string };
    nvidia: { configured: boolean; model: string };
  };
  tools: {
    arduino_cli: { available: boolean; version: string | null };
    ngspice: { available: boolean; version: string | null };
    kicad_cli: { available: boolean; version: string | null };
  };
}
