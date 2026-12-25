import React, { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  Archive,
  BookOpen,
  Bot,
  Cable,
  ChevronLeft,
  CircuitBoard,
  Cpu,
  Download,
  FileCode2,
  GitBranch,
  History,
  LayoutDashboard,
  ListChecks,
  Menu,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  PanelRightClose,
  PanelRightOpen,
  RefreshCw,
  ShieldCheck,
  Sun,
  Terminal,
  Wrench,
  X,
} from "lucide-react";
import { AssistantPanel } from "@/components/assistant/AssistantPanel";
import { Badge, Button, ErrorBanner } from "@/components/ui/primitives";
import { WorkspaceContext } from "@/components/workspace/WorkspaceContext";
import { API_BASE, apiRequest, downloadWithAuth } from "@/lib/api";
import { useAuthStore } from "@/stores/authStore";
import { toast } from "@/stores/toastStore";
import { useThemeStore } from "@/stores/themeStore";
import { cn } from "@/lib/utils";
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

const NAV_GROUPS = [
  {
    label: "Project",
    items: [
      { to: "overview", label: "Overview", icon: LayoutDashboard },
      { to: "requirements", label: "Requirements", icon: ListChecks },
      { to: "architecture", label: "Architecture", icon: GitBranch },
    ],
  },
  {
    label: "Design",
    items: [
      { to: "circuit", label: "Circuit Designer", icon: CircuitBoard },
      { to: "wiring", label: "Wiring Diagram", icon: Cable },
      { to: "components", label: "Components & BOM", icon: Cpu },
    ],
  },
  {
    label: "Engineering",
    items: [
      { to: "validation", label: "Validation", icon: ShieldCheck },
      { to: "firmware", label: "Firmware", icon: FileCode2 },
      { to: "compilation", label: "Compilation", icon: Wrench },
      { to: "simulation", label: "Simulation", icon: Activity },
    ],
  },
  {
    label: "Documentation",
    items: [
      { to: "assembly", label: "Assembly Guide", icon: BookOpen },
      { to: "versions", label: "Version History", icon: History },
      { to: "exports", label: "Export Center", icon: Archive },
    ],
  },
];

const ACTIVE_PIPELINE_STATUSES = [
  "analyzing",
  "planning",
  "validating",
  "generating",
  "compiling",
  "simulating",
];

export const ProjectWorkspaceLayout: React.FC = () => {
  const { projectId = "" } = useParams();
  const qc = useQueryClient();
  const { theme, toggleTheme } = useThemeStore();

  const [showLeftDesktop, setShowLeftDesktop] = useState(true);
  const [showRightDesktop, setShowRightDesktop] = useState(true);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [mobileAssistantOpen, setMobileAssistantOpen] = useState(false);
  const [showLogs, setShowLogs] = useState(false);

  const [compiling, setCompiling] = useState(false);
  const [simulating, setSimulating] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [sendingMsg, setSendingMsg] = useState(false);
  const [regenerating, setRegenerating] = useState(false);
  const [restoringId, setRestoringId] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const { data: project, error: projectLoadErr } = useQuery<ProjectSummary>({
    queryKey: ["project", projectId],
    queryFn: () => apiRequest<ProjectSummary>(`/projects/${projectId}`),
    refetchInterval: (q) => {
      const s = q.state.data?.status;
      return s && ACTIVE_PIPELINE_STATUSES.includes(s) ? 1500 : false;
    },
  });

  const { data: statusData } = useQuery<ProjectStatus>({
    queryKey: ["project-status", projectId],
    queryFn: () => apiRequest<ProjectStatus>(`/projects/${projectId}/status`),
    refetchInterval: () => {
      const s = project?.status;
      return s && ACTIVE_PIPELINE_STATUSES.includes(s) ? 1500 : false;
    },
  });

  const ready = project?.status === "completed";
  const isPipelineActive = Boolean(project?.status && ACTIVE_PIPELINE_STATUSES.includes(project.status));

  // Real SSE stream of persisted project_events while generation is active
  useEffect(() => {
    if (!isPipelineActive || !projectId) return;
    const token = useAuthStore.getState().token;
    if (!token) return;
    const ctrl = new AbortController();
    let cancelled = false;

    (async () => {
      try {
        const res = await fetch(`${API_BASE}/projects/${projectId}/events?after_id=0`, {
          headers: { Authorization: `Bearer ${token}` },
          signal: ctrl.signal,
        });
        if (!res.ok || !res.body) return;
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        while (!cancelled) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const blocks = buffer.split(/\r?\n\r?\n/);
          buffer = blocks.pop() || "";
          for (const block of blocks) {
            if (block.includes("event: progress")) {
              qc.invalidateQueries({ queryKey: ["project-status", projectId] });
              qc.invalidateQueries({ queryKey: ["project", projectId] });
            } else if (block.includes("event: status")) {
              qc.invalidateQueries({ queryKey: ["project-status", projectId] });
              qc.invalidateQueries({ queryKey: ["project", projectId] });
            } else if (block.includes("event: done")) {
              for (const key of [
                "project",
                "project-status",
                "circuit",
                "netlist",
                "wiring",
                "firmware",
                "simulation",
                "assembly",
                "versions",
                "exports",
              ]) {
                qc.invalidateQueries({ queryKey: [key, projectId] });
              }
            }
          }
        }
      } catch {
        // Fallback polling handled by React Query refetchInterval
      }
    })();

    return () => {
      cancelled = true;
      ctrl.abort();
    };
  }, [isPipelineActive, projectId, qc]);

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

  const hps = circuit?.hps;

  const onRefreshAll = () => {
    for (const key of [
      "project",
      "project-status",
      "circuit",
      "netlist",
      "wiring",
      "firmware",
      "simulation",
      "assembly",
      "versions",
      "exports",
    ]) {
      qc.invalidateQueries({ queryKey: [key, projectId] });
    }
  };

  const errText = (err: unknown, fallback: string) =>
    err instanceof Error ? err.message : fallback;

  const onSaveFirmware = async (source: string) => {
    setActionError(null);
    try {
      await apiRequest(`/projects/${projectId}/firmware`, {
        method: "PUT",
        body: JSON.stringify({ source_code: source }),
      });
      qc.invalidateQueries({ queryKey: ["firmware", projectId] });
      toast.success("Firmware saved.");
    } catch (err) {
      const msg = errText(err, "Failed to save firmware source.");
      setActionError(msg);
      toast.error(msg);
    }
  };

  const onCompile = async () => {
    setActionError(null);
    setCompiling(true);
    try {
      const res = await apiRequest<{ compile_status: string }>(`/projects/${projectId}/firmware/compile`, {
        method: "POST",
      });
      qc.invalidateQueries({ queryKey: ["firmware", projectId] });
      if (res.compile_status === "passed") toast.success("Firmware compiled successfully.");
      else toast.warning(`Compilation finished: ${res.compile_status}`);
    } catch (err) {
      const msg = errText(err, "Firmware compilation request failed.");
      setActionError(msg);
      toast.error(msg);
    } finally {
      setCompiling(false);
    }
  };

  const onRunSim = async (durationMs: number) => {
    setActionError(null);
    setSimulating(true);
    try {
      const res = await apiRequest<{ status: string }>(`/projects/${projectId}/simulation/run`, {
        method: "POST",
        body: JSON.stringify({ duration_ms: durationMs }),
      });
      qc.invalidateQueries({ queryKey: ["simulation", projectId] });
      if (res.status === "completed") toast.success("Simulation completed.");
      else toast.info(`Simulation status: ${res.status}`);
    } catch (err) {
      const msg = errText(err, "Simulation request failed.");
      setActionError(msg);
      toast.error(msg);
    } finally {
      setSimulating(false);
    }
  };

  const onExportZip = async () => {
    setActionError(null);
    setExporting(true);
    try {
      const exp = await apiRequest<ProjectExport>(`/projects/${projectId}/export`, { method: "POST" });
      qc.invalidateQueries({ queryKey: ["exports", projectId] });
      await downloadWithAuth(`/projects/${projectId}/exports/${exp.id}/download`, exp.filename);
      toast.success(`Exported ${exp.filename}`);
    } catch (err) {
      const msg = errText(err, "Failed to export project ZIP.");
      setActionError(msg);
      toast.error(msg);
    } finally {
      setExporting(false);
    }
  };

  const onSendAssistant = async (text: string) => {
    setActionError(null);
    setSendingMsg(true);
    try {
      const resp = await apiRequest<AssistantMessage>(`/projects/${projectId}/assistant`, {
        method: "POST",
        body: JSON.stringify({ message: text, apply_changes: true }),
      });
      await qc.refetchQueries({ queryKey: ["assistant", projectId] });
      if (resp.new_version_number) {
        onRefreshAll();
      }
    } catch (err) {
      setActionError(errText(err, "Assistant request failed."));
    } finally {
      setSendingMsg(false);
    }
  };

  const onRestoreVersion = async (versionId: string) => {
    setActionError(null);
    setRestoringId(versionId);
    try {
      await apiRequest(`/projects/${projectId}/versions/${versionId}/restore`, { method: "POST" });
      onRefreshAll();
      toast.success("Version restored as new revision.");
    } catch (err) {
      const msg = errText(err, "Failed to restore selected version.");
      setActionError(msg);
      toast.error(msg);
    } finally {
      setRestoringId(null);
    }
  };

  const onRegenerate = async () => {
    setActionError(null);
    setRegenerating(true);
    try {
      await apiRequest(`/projects/${projectId}/generate`, { method: "POST" });
      onRefreshAll();
      toast.info("Generation pipeline restarted.");
    } catch (err) {
      const msg = errText(err, "Failed to restart generation pipeline.");
      setActionError(msg);
      toast.error(msg);
    } finally {
      setRegenerating(false);
    }
  };

  const simSupport = simulation?.support_level || hps?.simulation.support_level;
  const showSimulationTab = Boolean(simSupport && simSupport !== "unsupported");

  const renderSidebarNav = (onSelect?: () => void) => (
    <div className="flex flex-col h-full bg-bg-surface">
      <div className="p-3.5 border-b border-border-subtle shrink-0">
        <Link
          to="/dashboard"
          className="inline-flex items-center gap-1.5 text-xs text-text-secondary hover:text-accent-primary mb-2"
        >
          <ChevronLeft className="h-3.5 w-3.5" />
          All projects
        </Link>
        <div className="text-sm font-semibold text-text-primary truncate">
          {project?.name || "Loading..."}
        </div>
        <div className="mt-1 flex items-center gap-1.5 text-[11px] text-text-secondary">
          <span className="font-mono truncate">
            {hps?.project.board_name || project?.board_id?.replace(/_/g, " ") || "Arduino"}
          </span>
          {project && (
            <Badge className="ml-auto shrink-0">v{project.current_version}</Badge>
          )}
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto overscroll-contain p-2.5 space-y-4">
        {NAV_GROUPS.map((group) => {
          const items = group.items.filter((item) => item.to !== "simulation" || showSimulationTab);
          return (
          <div key={group.label} className="space-y-0.5">
            <div className="px-2.5 pb-1 text-[10.5px] font-semibold uppercase tracking-wider text-text-muted">
              {group.label}
            </div>
            {items.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={`/projects/${projectId}/${item.to}`}
                  onClick={onSelect}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center gap-2.5 rounded-lg px-2.5 py-1.5 text-[13px] transition-colors",
                      isActive
                        ? "bg-accent-soft text-accent-primary font-medium"
                        : "text-text-secondary hover:bg-bg-elevated hover:text-text-primary"
                    )
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span className="truncate">{item.label}</span>
                </NavLink>
              );
            })}
          </div>
          );
        })}
      </nav>
    </div>
  );

  return (
    <WorkspaceContext.Provider
      value={{
        projectId,
        project,
        statusData,
        ready,
        hps,
        circuit,
        netlist,
        wiring,
        firmware,
        simulation,
        assembly,
        exportsList,
        versions,
        messages,
        actionError,
        clearActionError: () => setActionError(null),
        compiling,
        simulating,
        exporting,
        sendingMsg,
        regenerating,
        restoringId,
        onSaveFirmware,
        onCompile,
        onRunSim,
        onExportZip,
        onSendAssistant,
        onRestoreVersion,
        onRegenerate,
        onRefreshAll,
      }}
    >
      <div className="h-screen flex flex-col bg-bg-base text-text-primary overflow-hidden">
        {/* Workspace Top Header */}
        <header className="h-14 shrink-0 border-b border-border-subtle bg-bg-surface px-3 lg:px-4 flex items-center justify-between gap-2 no-print">
          <div className="flex items-center gap-2 min-w-0">
            <button
              onClick={() => setMobileNavOpen(true)}
              className="lg:hidden rounded-lg p-1.5 border border-border-subtle text-text-secondary hover:bg-bg-elevated"
              aria-label="Open workspace navigation"
            >
              <Menu className="h-4 w-4" />
            </button>
            <button
              onClick={() => setShowLeftDesktop((s) => !s)}
              className="hidden lg:flex h-8 w-8 items-center justify-center rounded-lg border border-border-subtle text-text-secondary hover:text-text-primary hover:bg-bg-elevated transition-colors"
              title={showLeftDesktop ? "Hide workspace sidebar" : "Show workspace sidebar"}
            >
              {showLeftDesktop ? <PanelLeftClose className="h-4 w-4" /> : <PanelLeftOpen className="h-4 w-4" />}
            </button>
            <div className="min-w-0 flex items-center gap-2">
              <span className="text-sm font-semibold text-text-primary truncate">
                {project?.name || "Workspace"}
              </span>
              {project && <Badge status={project.status} className="hidden sm:inline-flex">{project.status}</Badge>}
              {hps && (
                <Badge status={hps.validation.status} className="hidden md:inline-flex">
                  ERC: {hps.validation.status}
                </Badge>
              )}
            </div>
          </div>

          <div className="flex items-center gap-1.5 shrink-0">
            <Button
              variant="secondary"
              size="sm"
              disabled={regenerating}
              onClick={onRegenerate}
              className="hidden sm:inline-flex"
            >
              <RefreshCw className={cn("h-3.5 w-3.5", regenerating && "animate-spin")} />
              {regenerating ? "Starting..." : "Regenerate"}
            </Button>
            <Button variant="primary" size="sm" disabled={!ready || exporting} onClick={onExportZip}>
              <Download className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">{exporting ? "Packaging..." : "Export ZIP"}</span>
            </Button>
            <button
              onClick={toggleTheme}
              title={`Switch to ${theme === "light" ? "dark" : "Arctic White"} theme`}
              className="flex h-8 w-8 items-center justify-center rounded-lg border border-border-subtle text-text-secondary hover:text-text-primary hover:bg-bg-elevated transition-colors"
            >
              {theme === "light" ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </button>
            <button
              onClick={() => setMobileAssistantOpen(true)}
              className="xl:hidden flex h-8 items-center gap-1.5 rounded-lg border border-accent-copper/40 bg-accent-copper/10 px-2.5 text-xs font-medium text-accent-copper"
              aria-label="Open AI assistant"
            >
              <Bot className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">AI</span>
            </button>
            <button
              onClick={() => setShowRightDesktop((s) => !s)}
              className="hidden xl:flex h-8 w-8 items-center justify-center rounded-lg border border-border-subtle text-text-secondary hover:text-text-primary hover:bg-bg-elevated transition-colors"
              title={showRightDesktop ? "Hide AI assistant" : "Show AI assistant"}
            >
              {showRightDesktop ? <PanelRightClose className="h-4 w-4" /> : <PanelRightOpen className="h-4 w-4" />}
            </button>
          </div>
        </header>

        {/* Body 3-Pane IDE */}
        <div className="flex-1 min-h-0 flex overflow-hidden">
          {/* Desktop Workspace Sidebar */}
          <aside
            className={cn(
              "hidden lg:block shrink-0 border-r border-border-subtle transition-all duration-200 overflow-hidden no-print",
              showLeftDesktop ? "w-[236px]" : "w-0 border-r-0"
            )}
          >
            <div className="w-[236px] h-full">{renderSidebarNav()}</div>
          </aside>

          {/* Mobile/Tablet Workspace Nav Drawer */}
          {mobileNavOpen && (
            <div className="fixed inset-0 z-50 lg:hidden flex">
              <div className="fixed inset-0 bg-black/30" onClick={() => setMobileNavOpen(false)} />
              <aside className="relative w-[260px] max-w-[85vw] h-full border-r border-border-subtle shadow-xl z-10 flex flex-col bg-bg-surface">
                <button
                  onClick={() => setMobileNavOpen(false)}
                  className="absolute top-3 right-3 rounded p-1 text-text-secondary hover:bg-bg-elevated"
                  aria-label="Close sidebar"
                >
                  <X className="h-4 w-4" />
                </button>
                {renderSidebarNav(() => setMobileNavOpen(false))}
              </aside>
            </div>
          )}

          {/* Center Main Route Viewport */}
          <div className="flex-1 min-w-0 flex flex-col overflow-hidden">
            <div className="flex-1 min-h-0 overflow-y-auto overscroll-contain p-4 lg:p-6 space-y-4">
              {projectLoadErr && (
                <ErrorBanner
                  message={errText(projectLoadErr, "Unable to load project details.")}
                />
              )}
              {actionError && (
                <ErrorBanner message={actionError} onDismiss={() => setActionError(null)} />
              )}
              <Outlet />
            </div>

            {/* Bottom Execution Log Drawer */}
            <div className="border-t border-border-subtle bg-bg-surface shrink-0 no-print">
              <button
                onClick={() => setShowLogs((s) => !s)}
                className="w-full flex items-center justify-between px-4 py-1.5 text-[11px] font-mono text-text-secondary hover:text-text-primary bg-bg-elevated"
              >
                <span className="inline-flex items-center gap-1.5">
                  <Terminal className="h-3 w-3 text-accent-primary" />
                  Execution log ({statusData?.events?.length ?? 0} events)
                </span>
                <span>{showLogs ? "Hide" : "Show"}</span>
              </button>
              {showLogs && (
                <div className="max-h-32 overflow-y-auto overscroll-contain px-4 py-2 font-mono text-[11px] space-y-1 bg-bg-surface">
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

          {/* Desktop AI Assistant Panel */}
          <aside
            className={cn(
              "hidden xl:flex flex-col shrink-0 min-h-0 transition-all duration-200 overflow-hidden no-print",
              showRightDesktop ? "w-[348px]" : "w-0"
            )}
          >
            {showRightDesktop && (
              <div className="w-[348px] h-full min-h-0">
                <AssistantPanel
                  messages={messages}
                  hps={hps}
                  onSend={onSendAssistant}
                  sending={sendingMsg}
                  onClose={() => setShowRightDesktop(false)}
                />
              </div>
            )}
          </aside>

          {/* Mobile/Tablet AI Assistant Slide-Over Drawer */}
          {mobileAssistantOpen && (
            <div className="fixed inset-0 z-50 xl:hidden flex justify-end">
              <div className="fixed inset-0 bg-black/30" onClick={() => setMobileAssistantOpen(false)} />
              <aside className="relative w-[360px] max-w-[92vw] h-full shadow-xl z-10 flex flex-col bg-bg-surface">
                <AssistantPanel
                  messages={messages}
                  hps={hps}
                  onSend={onSendAssistant}
                  sending={sendingMsg}
                  onClose={() => setMobileAssistantOpen(false)}
                />
              </aside>
            </div>
          )}
        </div>
      </div>
    </WorkspaceContext.Provider>
  );
};
