import React, { useState } from "react";
import { useParams, Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  Archive,
  BookOpen,
  Cable,
  CheckCircle2,
  ChevronLeft,
  CircuitBoard,
  Cpu,
  Download,
  FileCode2,
  History,
  LayoutDashboard,
  ListChecks,
  Loader2,
  PanelLeftClose,
  PanelLeftOpen,
  PanelRightClose,
  PanelRightOpen,
  Printer,
  RefreshCw,
  ShieldCheck,
  Terminal,
  AlertTriangle,
  ExternalLink,
  Wrench,
  Circle,
} from "lucide-react";
import { AppLayout } from "@/components/layout/AppLayout";
import { SchematicViewer } from "@/components/schematic/SchematicViewer";
import { WiringDiagram } from "@/components/wiring/WiringDiagram";
import { FirmwareWorkspace } from "@/components/firmware/FirmwareWorkspace";
import { SimulationWorkspace } from "@/components/simulation/SimulationWorkspace";
import { AssistantPanel } from "@/components/assistant/AssistantPanel";
import { Badge, Button, EmptyState } from "@/components/ui/primitives";
import { MarkdownView } from "@/components/ui/MarkdownView";
import { apiRequest, downloadWithAuth } from "@/lib/api";
import { cn, formatBytes, formatRelativeDate } from "@/lib/utils";
import type {
  AssemblyGuidePayload,
  AssistantMessage,
  CircuitPayload,
  FirmwarePayload,
  NetlistPayload,
  ProjectExport,
  ProjectStatus,
  ProjectSummary,
  ProjectVersion,
  SimulationPayload,
  WiringPayload,
} from "@/types";

type SectionId =
  | "overview"
  | "requirements"
  | "schematic"
  | "wiring"
  | "components"
  | "firmware"
  | "simulation"
  | "validation"
  | "assembly"
  | "exports";

const NAV_ITEMS: Array<{ id: SectionId; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "requirements", label: "Requirements & HPS", icon: ListChecks },
  { id: "schematic", label: "Circuit Schematic", icon: CircuitBoard },
  { id: "wiring", label: "Wiring Diagram", icon: Cable },
  { id: "components", label: "Components & BOM", icon: Cpu },
  { id: "firmware", label: "Firmware", icon: FileCode2 },
  { id: "simulation", label: "Simulation", icon: Activity },
  { id: "validation", label: "Validation (ERC)", icon: ShieldCheck },
  { id: "assembly", label: "Assembly Guide", icon: BookOpen },
  { id: "exports", label: "Files & Versions", icon: Archive },
];

export const ProjectWorkspacePage: React.FC = () => {
  const { projectId = "" } = useParams();
  const qc = useQueryClient();
  const [active, setActive] = useState<SectionId>("overview");
  const [compiling, setCompiling] = useState(false);
  const [simulating, setSimulating] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [sendingMsg, setSendingMsg] = useState(false);
  const [showLogs, setShowLogs] = useState(true);
  const [showLeftSidebar, setShowLeftSidebar] = useState(true);
  const [showRightSidebar, setShowRightSidebar] = useState(true);

  const { data: project } = useQuery<ProjectSummary>({
    queryKey: ["project", projectId],
    queryFn: () => apiRequest<ProjectSummary>(`/projects/${projectId}`),
    refetchInterval: (q) => {
      const s = q.state.data?.status;
      return s && ["analyzing", "planning", "validating", "generating", "compiling", "simulating"].includes(s)
        ? 1500
        : false;
    },
  });

  const { data: statusData } = useQuery<ProjectStatus>({
    queryKey: ["project-status", projectId],
    queryFn: () => apiRequest<ProjectStatus>(`/projects/${projectId}/status`),
    refetchInterval: () => {
      const s = project?.status;
      return s && ["analyzing", "planning", "validating", "generating", "compiling", "simulating"].includes(s)
        ? 1500
        : false;
    },
  });

  const ready = project?.status === "completed";

  const { data: circuit } = useQuery<CircuitPayload>({
    queryKey: ["circuit", projectId, project?.current_version],
    queryFn: () => apiRequest<CircuitPayload>(`/projects/${projectId}/circuit`),
    enabled: ready,
  });

  const { data: netlist } = useQuery<NetlistPayload>({
    queryKey: ["netlist", projectId, project?.current_version],
    queryFn: () => apiRequest<NetlistPayload>(`/projects/${projectId}/netlist`),
    enabled: ready,
  });

  const { data: wiring } = useQuery<WiringPayload>({
    queryKey: ["wiring", projectId, project?.current_version],
    queryFn: () => apiRequest<WiringPayload>(`/projects/${projectId}/wiring`),
    enabled: ready,
  });

  const { data: firmware } = useQuery<FirmwarePayload>({
    queryKey: ["firmware", projectId, project?.current_version],
    queryFn: () => apiRequest<FirmwarePayload>(`/projects/${projectId}/firmware`),
    enabled: ready,
  });

  const { data: simulation } = useQuery<SimulationPayload>({
    queryKey: ["simulation", projectId, project?.current_version],
    queryFn: () => apiRequest<SimulationPayload>(`/projects/${projectId}/simulation`),
    enabled: ready,
  });

  const { data: assembly } = useQuery<AssemblyGuidePayload>({
    queryKey: ["assembly", projectId, project?.current_version],
    queryFn: () => apiRequest<AssemblyGuidePayload>(`/projects/${projectId}/assembly`),
    enabled: ready,
  });

  const { data: exportsList = [] } = useQuery<ProjectExport[]>({
    queryKey: ["exports", projectId],
    queryFn: () => apiRequest<ProjectExport[]>(`/projects/${projectId}/exports`),
    enabled: ready,
  });

  const { data: versions = [] } = useQuery<ProjectVersion[]>({
    queryKey: ["versions", projectId, project?.current_version],
    queryFn: () => apiRequest<ProjectVersion[]>(`/projects/${projectId}/versions`),
    enabled: ready,
  });

  const { data: messages = [] } = useQuery<AssistantMessage[]>({
    queryKey: ["assistant", projectId],
    queryFn: () => apiRequest<AssistantMessage[]>(`/projects/${projectId}/assistant`),
    enabled: ready,
  });

  const invalidateProject = () => {
    qc.invalidateQueries({ queryKey: ["project", projectId] });
    qc.invalidateQueries({ queryKey: ["project-status", projectId] });
    qc.invalidateQueries({ queryKey: ["circuit", projectId] });
    qc.invalidateQueries({ queryKey: ["netlist", projectId] });
    qc.invalidateQueries({ queryKey: ["wiring", projectId] });
    qc.invalidateQueries({ queryKey: ["firmware", projectId] });
    qc.invalidateQueries({ queryKey: ["simulation", projectId] });
    qc.invalidateQueries({ queryKey: ["assembly", projectId] });
    qc.invalidateQueries({ queryKey: ["versions", projectId] });
    qc.invalidateQueries({ queryKey: ["exports", projectId] });
  };

  const handleSaveFirmware = async (source: string) => {
    await apiRequest(`/projects/${projectId}/firmware`, {
      method: "PUT",
      body: JSON.stringify({ source_code: source }),
    });
    qc.invalidateQueries({ queryKey: ["firmware", projectId] });
  };

  const handleCompile = async () => {
    setCompiling(true);
    try {
      await apiRequest(`/projects/${projectId}/firmware/compile`, { method: "POST" });
      qc.invalidateQueries({ queryKey: ["firmware", projectId] });
    } finally {
      setCompiling(false);
    }
  };

  const handleRunSim = async (durationMs: number) => {
    setSimulating(true);
    try {
      await apiRequest(`/projects/${projectId}/simulation/run`, {
        method: "POST",
        body: JSON.stringify({ duration_ms: durationMs }),
      });
      qc.invalidateQueries({ queryKey: ["simulation", projectId] });
    } finally {
      setSimulating(false);
    }
  };

  const handleExportZip = async () => {
    setExporting(true);
    try {
      const exp = await apiRequest<ProjectExport>(`/projects/${projectId}/export`, { method: "POST" });
      qc.invalidateQueries({ queryKey: ["exports", projectId] });
      await downloadWithAuth(`/projects/${projectId}/exports/${exp.id}/download`, exp.filename);
    } finally {
      setExporting(false);
    }
  };

  const handleAssistantSend = async (text: string) => {
    setSendingMsg(true);
    try {
      const resp = await apiRequest<AssistantMessage>(`/projects/${projectId}/assistant`, {
        method: "POST",
        body: JSON.stringify({ message: text, apply_changes: true }),
      });
      qc.invalidateQueries({ queryKey: ["assistant", projectId] });
      if (resp.new_version_number) {
        invalidateProject();
      }
    } finally {
      setSendingMsg(false);
    }
  };

  const handleRestore = async (versionId: string) => {
    await apiRequest(`/projects/${projectId}/versions/${versionId}/restore`, { method: "POST" });
    invalidateProject();
  };

  const handleRegenerate = async () => {
    await apiRequest(`/projects/${projectId}/generate`, { method: "POST" });
    invalidateProject();
  };

  const hps = circuit?.hps;

  return (
    <AppLayout fullWidth>
      <div className="flex flex-col h-[calc(100vh-3.5rem)]">
        {/* Project Header Bar */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border-subtle bg-bg-surface px-4 py-2.5 shrink-0 no-print">
          <div className="flex items-center gap-2.5 min-w-0">
            <button
              onClick={() => setShowLeftSidebar((s) => !s)}
              title={showLeftSidebar ? "Hide navigation sidebar" : "Show navigation sidebar"}
              className="hidden md:flex h-8 w-8 items-center justify-center rounded border border-border-subtle bg-bg-elevated text-text-secondary hover:text-text-primary hover:bg-bg-hover transition-colors"
            >
              {showLeftSidebar ? <PanelLeftClose className="h-4 w-4" /> : <PanelLeftOpen className="h-4 w-4" />}
            </button>
            <Link to="/dashboard" className="text-text-muted hover:text-text-primary">
              <ChevronLeft className="h-4 w-4" />
            </Link>
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <h1 className="text-sm font-bold text-text-primary truncate">
                  {project?.name || "Loading project..."}
                </h1>
                {project && <Badge status={project.status}>{project.status}</Badge>}
                {project && <Badge>v{project.current_version}</Badge>}
              </div>
              {hps && (
                <div className="text-[11px] font-mono text-text-muted truncate">
                  {hps.project.board_name} ({hps.project.fqbn}) · ERC: {hps.validation.status.toUpperCase()}
                </div>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Button variant="secondary" size="sm" onClick={handleRegenerate}>
              <RefreshCw className="h-3.5 w-3.5" />
              Regenerate
            </Button>
            <Button variant="primary" size="sm" disabled={!ready || exporting} onClick={handleExportZip}>
              <Download className="h-3.5 w-3.5" />
              {exporting ? "Packaging..." : "Download ZIP"}
            </Button>
            <button
              onClick={() => setShowRightSidebar((s) => !s)}
              title={showRightSidebar ? "Hide AI assistant" : "Show AI assistant"}
              className="hidden xl:flex h-8 w-8 items-center justify-center rounded border border-border-subtle bg-bg-elevated text-text-secondary hover:text-text-primary hover:bg-bg-hover transition-colors"
            >
              {showRightSidebar ? <PanelRightClose className="h-4 w-4" /> : <PanelRightOpen className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {/* Main 3-pane IDE Layout */}
        <div className="flex-1 min-h-0 flex overflow-hidden">
          {/* Collapsible Left Navigation Rail */}
          <aside
            className={cn(
              "shrink-0 border-r border-border-subtle bg-bg-surface overflow-y-auto overscroll-contain hidden md:block no-print transition-all duration-200",
              showLeftSidebar ? "w-52" : "w-0 border-r-0 overflow-hidden"
            )}
          >
            <nav className="p-2 space-y-0.5 w-52">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const isActive = active === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => setActive(item.id)}
                    className={cn(
                      "w-full flex items-center gap-2.5 rounded px-2.5 py-2 text-xs font-medium transition-colors text-left",
                      isActive
                        ? "bg-bg-elevated text-text-primary border border-border-strong"
                        : "text-text-secondary hover:text-text-primary hover:bg-bg-hover border border-transparent"
                    )}
                  >
                    <Icon className={cn("h-3.5 w-3.5", isActive && "text-accent-primary")} />
                    {item.label}
                  </button>
                );
              })}
            </nav>
          </aside>

          {/* Center Workspace */}
          <div className="flex-1 flex flex-col min-w-0 overflow-hidden bg-bg-base">
            {/* Mobile section switcher */}
            <div className="md:hidden border-b border-border-subtle bg-bg-surface px-3 py-2 no-print">
              <select
                value={active}
                onChange={(e) => setActive(e.target.value as SectionId)}
                className="h-8 w-full rounded border border-border-strong bg-bg-elevated px-2 text-xs"
              >
                {NAV_ITEMS.map((n) => (
                  <option key={n.id} value={n.id}>
                    {n.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex-1 min-h-0 overflow-y-auto overscroll-contain p-4 lg:p-6 space-y-4">
              {!ready && (
                <div className="max-w-2xl mx-auto rounded-md border border-border-strong bg-bg-surface overflow-hidden">
                  <div className="border-b border-border-subtle bg-bg-elevated px-5 py-4 flex items-center justify-between gap-4">
                    <div>
                      <h2 className="text-sm font-bold text-text-primary">
                        {project?.status === "failed"
                          ? "Generation Pipeline Failed"
                          : "Building Your Hardware Project"}
                      </h2>
                      <p className="text-xs text-text-secondary mt-0.5 line-clamp-1">
                        {project?.original_prompt}
                      </p>
                    </div>
                    <span className="font-mono text-sm font-bold tabular-nums text-accent-primary shrink-0">
                      {statusData?.job?.progress ?? 0}%
                    </span>
                  </div>

                  <div className="h-1.5 w-full bg-bg-elevated overflow-hidden">
                    <div
                      className={cn(
                        "h-full transition-all duration-500",
                        project?.status === "failed" ? "bg-status-err" : "bg-accent-primary"
                      )}
                      style={{ width: `${statusData?.job?.progress ?? 5}%` }}
                    />
                  </div>

                  {/* Step-by-step live stage checklist */}
                  <div className="divide-y divide-border-subtle px-5 py-2">
                    {[
                      { id: "analyzing", label: "Analyze prompt & extract requirements", pct: 26 },
                      { id: "planning", label: "Select verified parts & allocate pins", pct: 48 },
                      { id: "validating", label: "Run electrical rule checks (ERC)", pct: 58 },
                      { id: "generating", label: "Generate KiCad schematic, SVG & wiring", pct: 72 },
                      { id: "compiling", label: "Generate & compile Arduino firmware", pct: 86 },
                      { id: "simulating", label: "Run ngspice transient simulation", pct: 95 },
                      { id: "completed", label: "Save canonical HPS & package artifacts", pct: 100 },
                    ].map((stage) => {
                      const currentPct = statusData?.job?.progress ?? 0;
                      const currentStage = statusData?.job?.current_stage || "analyzing";
                      const isDone = currentPct >= stage.pct && currentStage !== stage.id;
                      const isActive = currentStage === stage.id && project?.status !== "failed";
                      const stageEvent = [...(statusData?.events || [])]
                        .reverse()
                        .find((ev) => ev.stage === stage.id);

                      return (
                        <div key={stage.id} className="py-3 flex items-start gap-3">
                          <div className="mt-0.5 shrink-0">
                            {isDone ? (
                              <CheckCircle2 className="h-4 w-4 text-status-pass" />
                            ) : isActive ? (
                              <Loader2 className="h-4 w-4 text-accent-primary animate-spin" />
                            ) : (
                              <Circle className="h-4 w-4 text-border-strong" />
                            )}
                          </div>
                          <div className="min-w-0 flex-1">
                            <div
                              className={cn(
                                "text-xs font-semibold",
                                isDone
                                  ? "text-text-primary"
                                  : isActive
                                  ? "text-accent-primary"
                                  : "text-text-muted"
                              )}
                            >
                              {stage.label}
                            </div>
                            {stageEvent && (
                              <div className="mt-0.5 text-[11px] font-mono text-text-secondary truncate">
                                {stageEvent.message}
                              </div>
                            )}
                          </div>
                          <span className="text-[10.5px] font-mono uppercase text-text-muted shrink-0">
                            {isDone ? "done" : isActive ? "working" : "pending"}
                          </span>
                        </div>
                      );
                    })}
                  </div>

                  {/* Submitted parameters */}
                  {project && (
                    <div className="border-t border-border-subtle bg-bg-base px-5 py-3 flex flex-wrap gap-x-5 gap-y-1 text-[11px] font-mono text-text-muted">
                      <span>Board: {project.board_id.replace(/_/g, " ")}</span>
                      <span>Platform: {project.platform}</span>
                      <span>Target Rev: v{project.current_version + (project.current_version === 0 ? 1 : 0)}</span>
                    </div>
                  )}

                  {project?.last_error && (
                    <div className="border-t border-status-err/30 bg-status-err/10 px-5 py-3 text-xs text-status-err font-mono">
                      {project.last_error}
                    </div>
                  )}
                </div>
              )}

              {ready && hps && active === "overview" && (
                <div className="space-y-5">
                  <div className="rounded-md border border-border-subtle bg-bg-surface p-5 space-y-2">
                    <h2 className="text-base font-bold text-text-primary">{hps.project.name}</h2>
                    <p className="text-sm text-text-secondary leading-relaxed">{hps.project.original_prompt}</p>
                  </div>

                  <div className="grid grid-cols-2 lg:grid-cols-4 border border-border-subtle divide-y lg:divide-y-0 lg:divide-x divide-border-subtle rounded-md bg-bg-surface overflow-hidden">
                    <div className="p-4">
                      <div className="text-xs text-text-muted">Components</div>
                      <div className="mt-1 text-2xl font-bold font-mono tabular-nums">{hps.components.length}</div>
                    </div>
                    <div className="p-4">
                      <div className="text-xs text-text-muted">Connections</div>
                      <div className="mt-1 text-2xl font-bold font-mono tabular-nums">{hps.connections.length}</div>
                    </div>
                    <div className="p-4">
                      <div className="text-xs text-text-muted">Est. Power (Typ / Peak)</div>
                      <div className="mt-1 text-lg font-bold font-mono tabular-nums">
                        {hps.power_requirements.estimated_typical_ma} / {hps.power_requirements.estimated_peak_ma} mA
                      </div>
                    </div>
                    <div className="p-4">
                      <div className="text-xs text-text-muted">ERC Validation</div>
                      <div className="mt-1">
                        <Badge status={hps.validation.status}>{hps.validation.status}</Badge>
                      </div>
                    </div>
                  </div>

                  {hps.power_requirements.external_supply_recommended && (
                    <div className="rounded-md border border-status-warn/30 bg-status-warn/10 p-4 text-xs text-text-primary flex items-start gap-2.5">
                      <AlertTriangle className="h-4 w-4 text-status-warn shrink-0 mt-0.5" />
                      <div>
                        <div className="font-semibold text-status-warn">External Power Supply Recommended</div>
                        <p className="mt-0.5 text-text-secondary">{hps.power_requirements.external_supply_reason}</p>
                      </div>
                    </div>
                  )}

                  <div className="rounded-md border border-border-subtle bg-bg-surface p-4 space-y-2">
                    <h3 className="text-xs font-semibold uppercase tracking-wide text-text-muted">
                      Functional Logic Rules
                    </h3>
                    <div className="divide-y divide-border-subtle">
                      {hps.functional_rules.map((r) => (
                        <div key={r.id} className="py-2.5 text-xs flex flex-col sm:flex-row sm:items-center gap-1 sm:gap-4">
                          <span className="font-mono font-semibold text-accent-primary shrink-0">{r.id}</span>
                          <span className="text-text-primary font-medium">{r.trigger}</span>
                          <span className="font-mono text-text-muted">{r.condition}</span>
                          <span className="text-text-secondary sm:ml-auto">{r.action}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {ready && hps && active === "requirements" && (
                <div className="space-y-4">
                  <div className="rounded-md border border-border-subtle bg-bg-surface p-4 space-y-3">
                    <h3 className="text-sm font-semibold text-text-primary">Structured Requirements</h3>
                    <div className="divide-y divide-border-subtle">
                      {hps.requirements.map((req) => (
                        <div key={req.id} className="py-2.5 flex items-start gap-3 text-xs">
                          <span className="font-mono text-accent-primary font-semibold shrink-0">{req.id}</span>
                          <Badge className="shrink-0">{req.category}</Badge>
                          <span className="text-text-primary">{req.description}</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  {hps.assumptions.length > 0 && (
                    <div className="rounded-md border border-border-subtle bg-bg-surface p-4 space-y-2">
                      <h3 className="text-xs font-semibold uppercase tracking-wide text-text-muted">
                        Engineering Assumptions
                      </h3>
                      <ul className="list-disc pl-5 space-y-1 text-xs text-text-secondary">
                        {hps.assumptions.map((a, i) => (
                          <li key={i}>{a}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <div className="rounded-md border border-border-subtle bg-bg-surface overflow-hidden">
                    <div className="border-b border-border-subtle bg-bg-elevated px-4 py-2 text-xs font-semibold text-text-secondary">
                      Canonical Hardware Project Specification (HPS v{hps.schema_version} — Rev {hps.project.version_number})
                    </div>
                    <pre className="p-4 max-h-[460px] overflow-auto bg-bg-base font-mono text-[11px] text-text-secondary">
                      {JSON.stringify(hps, null, 2)}
                    </pre>
                  </div>
                </div>
              )}

              {ready && circuit && active === "schematic" && (
                <SchematicViewer circuit={circuit} netlist={netlist} />
              )}

              {ready && wiring && active === "wiring" && (
                <WiringDiagram projectId={projectId} wiring={wiring} schematicSvg={circuit?.schematic_svg} />
              )}

              {ready && hps && active === "components" && (
                <div className="rounded-md border border-border-subtle bg-bg-surface overflow-hidden">
                  <div className="flex items-center justify-between border-b border-border-subtle bg-bg-elevated px-4 py-2.5">
                    <h3 className="text-sm font-semibold text-text-primary">Bill of Materials (BOM)</h3>
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => downloadWithAuth(`/projects/${projectId}/bom?format=csv`, `bom-v${hps.project.version_number}.csv`)}
                    >
                      <Download className="h-3.5 w-3.5" />
                      Download CSV
                    </Button>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="border-b border-border-subtle bg-bg-base uppercase tracking-wider text-text-muted">
                        <tr>
                          <th className="px-4 py-2.5">Ref</th>
                          <th className="px-4 py-2.5">Component</th>
                          <th className="px-4 py-2.5">Model / Value</th>
                          <th className="px-4 py-2.5">Qty</th>
                          <th className="px-4 py-2.5">Ratings</th>
                          <th className="px-4 py-2.5">Verification</th>
                          <th className="px-4 py-2.5">Datasheet</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border-subtle">
                        {hps.components.map((c) => (
                          <tr key={c.ref_des} className="hover:bg-bg-elevated/50">
                            <td className="px-4 py-2.5 font-mono font-bold text-accent-primary">{c.ref_des}</td>
                            <td className="px-4 py-2.5">
                              <div className="font-semibold text-text-primary">{c.name}</div>
                              <div className="text-text-muted">{c.manufacturer}</div>
                            </td>
                            <td className="px-4 py-2.5 font-mono text-text-secondary">{c.value || c.model_number}</td>
                            <td className="px-4 py-2.5 font-mono tabular-nums">{c.quantity}</td>
                            <td className="px-4 py-2.5 font-mono tabular-nums text-text-secondary">
                              {c.nominal_voltage}V · ~{c.typical_current_ma}mA
                            </td>
                            <td className="px-4 py-2.5">
                              <Badge status={c.verification_status}>{c.verification_status}</Badge>
                            </td>
                            <td className="px-4 py-2.5">
                              {c.datasheet_url ? (
                                <a href={c.datasheet_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-accent-primary hover:underline">
                                  PDF <ExternalLink className="h-3 w-3" />
                                </a>
                              ) : (
                                <span className="text-text-muted">—</span>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {ready && firmware && active === "firmware" && (
                <FirmwareWorkspace
                  projectId={projectId}
                  firmware={firmware}
                  onSave={handleSaveFirmware}
                  onCompile={handleCompile}
                  compiling={compiling}
                />
              )}

              {ready && simulation && active === "simulation" && (
                <SimulationWorkspace simulation={simulation} onRun={handleRunSim} running={simulating} />
              )}

              {ready && hps && active === "validation" && (
                <div className="space-y-4">
                  <div className="rounded-md border border-border-subtle bg-bg-surface p-4 flex items-center justify-between">
                    <div>
                      <h3 className="text-sm font-semibold text-text-primary">Deterministic Electrical Rule Checks</h3>
                      <p className="text-xs text-text-secondary mt-0.5">{hps.validation.disclaimer}</p>
                    </div>
                    <Badge status={hps.validation.status}>{hps.validation.status}</Badge>
                  </div>

                  <div className="rounded-md border border-border-subtle bg-bg-surface divide-y divide-border-subtle">
                    {hps.validation.checks.map((chk, idx) => (
                      <div key={idx} className="p-4 flex items-start justify-between gap-4">
                        <div className="space-y-1">
                          <div className="flex items-center gap-2">
                            <CheckCircle2
                              className={cn(
                                "h-4 w-4",
                                chk.status === "passed"
                                  ? "text-status-pass"
                                  : chk.status === "warning"
                                  ? "text-status-warn"
                                  : "text-status-err"
                              )}
                            />
                            <span className="text-sm font-semibold text-text-primary">{chk.name}</span>
                            <span className="text-[11px] font-mono text-text-muted uppercase">{chk.category}</span>
                          </div>
                          <p className="text-xs text-text-secondary pl-6">{chk.message}</p>
                          {chk.recommendation && (
                            <p className="text-xs text-accent-primary pl-6">Recommendation: {chk.recommendation}</p>
                          )}
                        </div>
                        <Badge status={chk.status}>{chk.status}</Badge>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {ready && assembly && active === "assembly" && (
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-base font-bold text-text-primary">Step-by-Step Assembly Guide</h3>
                    <Button variant="secondary" size="sm" className="no-print" onClick={() => window.print()}>
                      <Printer className="h-3.5 w-3.5" />
                      Print / PDF
                    </Button>
                  </div>

                  <div className="rounded-md border border-border-subtle bg-bg-surface p-4">
                    <h4 className="text-xs font-semibold uppercase tracking-wide text-text-muted mb-2">Required Tools</h4>
                    <ul className="list-disc pl-5 text-xs text-text-secondary space-y-1">
                      {assembly.tools.map((t, i) => (
                        <li key={i}>{t}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="rounded-md border border-border-subtle bg-bg-surface divide-y divide-border-subtle">
                    {assembly.steps.map((s) => (
                      <div key={s.step} className="p-4 flex gap-3.5">
                        <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded border border-border-strong bg-bg-elevated font-mono text-xs font-bold text-accent-primary">
                          {s.step}
                        </div>
                        <div className="space-y-1.5 min-w-0 flex-1">
                          <div className="flex flex-wrap items-center gap-2">
                            {s.phase && <Badge>{s.phase}</Badge>}
                            <h4 className="text-sm font-semibold text-text-primary">{s.title}</h4>
                          </div>
                          {s.wire && (
                            <div className="inline-flex items-center gap-1.5 rounded border border-border-subtle bg-bg-base px-2 py-0.5 font-mono text-[10.5px] text-text-secondary">
                              Wire: {s.wire}
                            </div>
                          )}
                          <div className="text-xs text-text-secondary leading-relaxed">
                            <MarkdownView content={s.details} compact />
                          </div>
                          {s.warning && (
                            <div className="text-xs text-status-warn font-medium">
                              <MarkdownView content={`**Caution:** ${s.warning}`} compact />
                            </div>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>

                  {assembly.troubleshooting && assembly.troubleshooting.length > 0 && (
                    <div className="rounded-md border border-border-subtle bg-bg-surface p-4 space-y-2.5">
                      <h4 className="text-xs font-semibold uppercase tracking-wide text-text-muted inline-flex items-center gap-1.5">
                        <Wrench className="h-3.5 w-3.5 text-accent-primary" />
                        Troubleshooting
                      </h4>
                      <div className="divide-y divide-border-subtle text-xs">
                        {assembly.troubleshooting.map((t, idx) => (
                          <div key={idx} className="py-2 grid grid-cols-1 sm:grid-cols-3 gap-2">
                            <div className="font-semibold text-text-primary">{t.issue}</div>
                            <div className="sm:col-span-2 text-text-secondary leading-relaxed">
                              <MarkdownView content={t.fix} compact />
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {ready && active === "exports" && (
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  <div className="rounded-md border border-border-subtle bg-bg-surface overflow-hidden">
                    <div className="flex items-center justify-between border-b border-border-subtle bg-bg-elevated px-4 py-2.5">
                      <span className="text-xs font-semibold text-text-primary inline-flex items-center gap-1.5">
                        <Archive className="h-3.5 w-3.5 text-accent-primary" />
                        Generated Project Exports
                      </span>
                      <Button size="sm" disabled={exporting} onClick={handleExportZip}>
                        <Download className="h-3.5 w-3.5" />
                        Build ZIP
                      </Button>
                    </div>
                    <div className="divide-y divide-border-subtle">
                      {exportsList.length === 0 ? (
                        <div className="p-6">
                          <EmptyState
                            icon={<Archive className="h-4 w-4" />}
                            title="No ZIP archives built yet"
                            description="Click Build ZIP to package the schematic, wiring CSV, firmware, BOM, SPICE netlist, and assembly guide."
                          />
                        </div>
                      ) : (
                        exportsList.map((e) => (
                          <div key={e.id} className="px-4 py-3 flex items-center justify-between gap-3">
                            <div className="min-w-0">
                              <div className="font-mono text-xs font-semibold text-text-primary truncate">{e.filename}</div>
                              <div className="text-[11px] text-text-muted">
                                {formatBytes(e.size_bytes)} · {e.included_files.length} files · {formatRelativeDate(e.created_at)}
                              </div>
                            </div>
                            <Button
                              variant="secondary"
                              size="sm"
                              onClick={() => downloadWithAuth(`/projects/${projectId}/exports/${e.id}/download`, e.filename)}
                            >
                              <Download className="h-3.5 w-3.5" />
                            </Button>
                          </div>
                        ))
                      )}
                    </div>
                  </div>

                  <div className="rounded-md border border-border-subtle bg-bg-surface overflow-hidden">
                    <div className="border-b border-border-subtle bg-bg-elevated px-4 py-2.5 text-xs font-semibold text-text-primary inline-flex items-center gap-1.5 w-full">
                      <History className="h-3.5 w-3.5 text-accent-primary" />
                      Version History (HPS Snapshots)
                    </div>
                    <div className="divide-y divide-border-subtle">
                      {versions.map((v) => (
                        <div key={v.id} className="px-4 py-3 flex items-center justify-between gap-3">
                          <div>
                            <div className="flex items-center gap-2">
                              <span className="font-mono text-xs font-bold text-text-primary">v{v.version_number}</span>
                              <Badge status={v.validation_status}>{v.validation_status}</Badge>
                            </div>
                            <div className="text-xs text-text-secondary mt-0.5">{v.change_summary}</div>
                            <div className="text-[11px] text-text-muted">{formatRelativeDate(v.created_at)}</div>
                          </div>
                          {v.version_number !== project?.current_version && (
                            <Button variant="secondary" size="sm" onClick={() => handleRestore(v.id)}>
                              Restore
                            </Button>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Bottom Logs Bar */}
            <div className="border-t border-border-subtle bg-bg-surface no-print">
              <button
                onClick={() => setShowLogs((s) => !s)}
                className="w-full flex items-center justify-between px-4 py-1.5 text-[11px] font-mono text-text-muted hover:text-text-primary bg-bg-elevated"
              >
                <span className="inline-flex items-center gap-1.5">
                  <Terminal className="h-3 w-3" />
                  Execution Log ({statusData?.events?.length ?? 0} events)
                </span>
                <span>{showLogs ? "Hide" : "Show"}</span>
              </button>
              {showLogs && (
                <div className="max-h-28 overflow-y-auto px-4 py-2 font-mono text-[11px] space-y-1">
                  {(statusData?.events || []).map((ev) => (
                    <div key={ev.id} className="flex gap-3">
                      <span className="text-text-muted shrink-0 uppercase w-24">{ev.stage}</span>
                      <span
                        className={
                          ev.level === "error"
                            ? "text-status-err"
                            : ev.level === "warning"
                            ? "text-status-warn"
                            : "text-text-secondary"
                        }
                      >
                        {ev.message}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Collapsible Right Assistant Panel */}
          <aside
            className={cn(
              "shrink-0 hidden xl:flex flex-col min-h-0 overflow-hidden no-print transition-all duration-200",
              showRightSidebar ? "w-[340px]" : "w-0"
            )}
          >
            {showRightSidebar && (
              <AssistantPanel
                messages={messages}
                hps={hps}
                onSend={handleAssistantSend}
                sending={sendingMsg}
                onClose={() => setShowRightSidebar(false)}
              />
            )}
          </aside>
        </div>
      </div>
    </AppLayout>
  );
};
