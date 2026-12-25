import React, { useState } from "react";
import { Link, Navigate } from "react-router-dom";
import {
  AlertTriangle,
  Archive,
  CheckCircle2,
  Circle,
  Download,
  ExternalLink,
  History,
  Loader2,
  Printer,
  Wrench,
  ArrowRight,
  Cpu,
  Terminal,
} from "lucide-react";
import { useWorkspace } from "@/components/workspace/WorkspaceContext";
import { SchematicViewer } from "@/components/schematic/SchematicViewer";
import { WiringDiagram } from "@/components/wiring/WiringDiagram";
import { FirmwareWorkspace } from "@/components/firmware/FirmwareWorkspace";
import { SimulationWorkspace } from "@/components/simulation/SimulationWorkspace";
import { MarkdownView } from "@/components/ui/MarkdownView";
import { Badge, Button, Card, EmptyState, LoadingState } from "@/components/ui/primitives";
import { downloadWithAuth } from "@/lib/api";
import { cn, formatBytes, formatRelativeDate } from "@/lib/utils";

const PIPELINE_STAGES = [
  { id: "analyzing", num: "01", label: "Requirement analysis", pct: 26 },
  { id: "planning", num: "02", label: "Component selection & pin allocation", pct: 48 },
  { id: "validating", num: "03", label: "Electrical validation (ERC)", pct: 58 },
  { id: "generating", num: "04", label: "Schematic & wiring generation", pct: 72 },
  { id: "compiling", num: "05", label: "Firmware generation & compilation", pct: 86 },
  { id: "simulating", num: "06", label: "Circuit simulation (ngspice)", pct: 95 },
  { id: "completed", num: "07", label: "Package HPS & artifacts", pct: 100 },
];

export const GenerationProgressCard: React.FC = () => {
  const { projectId, project, statusData, onRegenerate, regenerating, onRefreshAll } = useWorkspace();
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [submittingClar, setSubmittingClar] = useState(false);
  const currentPct = statusData?.job?.progress ?? 0;
  const currentStage = statusData?.job?.current_stage || "analyzing";

  const isClarifying = project?.status === "awaiting_clarification" && (project.clarification_questions?.length ?? 0) > 0;

  if (isClarifying && project) {
    const handleSubmit = async (e: React.FormEvent) => {
      e.preventDefault();
      setSubmittingClar(true);
      try {
        const { apiRequest } = await import("@/lib/api");
        await apiRequest(`/projects/${projectId}/clarifications`, {
          method: "POST",
          body: JSON.stringify({ answers, resume_generation: true }),
        });
        onRefreshAll();
      } finally {
        setSubmittingClar(false);
      }
    };
    return (
      <Card className="max-w-3xl mx-auto overflow-hidden">
        <div className="border-b border-border-subtle bg-bg-elevated px-6 py-4">
          <h2 className="text-lg font-semibold text-text-primary">Clarification needed</h2>
          <p className="text-xs text-text-secondary mt-0.5">
            Answer the required hardware details below so we can design an accurate circuit without guessing ratings.
          </p>
        </div>
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {project.clarification_questions.map((q) => (
            <div key={q.id} className="space-y-1.5">
              <label className="text-xs font-semibold text-text-primary">{q.question}</label>
              {Array.isArray(q.options) && q.options.length > 0 ? (
                <select
                  value={answers[q.id] || ""}
                  onChange={(e) => setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                  required
                  className="h-9 w-full rounded-lg border border-border-strong bg-bg-surface px-3 text-sm text-text-primary"
                >
                  <option value="">Select an option...</option>
                  {q.options.map((opt) => (
                    <option key={opt} value={opt}>
                      {opt}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="text"
                  required
                  value={answers[q.id] || ""}
                  onChange={(e) => setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                  placeholder="Enter specification..."
                  className="h-9 w-full rounded-lg border border-border-strong bg-bg-surface px-3 text-sm text-text-primary"
                />
              )}
            </div>
          ))}
          <div className="flex justify-end pt-2">
            <Button type="submit" variant="primary" disabled={submittingClar}>
              {submittingClar ? "Resuming..." : "Submit & Resume Generation"}
            </Button>
          </div>
        </form>
      </Card>
    );
  }

  return (
    <Card className="max-w-3xl mx-auto overflow-hidden">
      <div className="border-b border-border-subtle bg-bg-elevated px-6 py-4 flex items-center justify-between gap-4">
        <div className="min-w-0">
          <h2 className="text-lg font-semibold text-text-primary">
            {project?.status === "failed" ? "Generation stopped" : "Building your circuit..."}
          </h2>
          <p className="text-xs text-text-secondary mt-0.5 truncate">
            {project?.name} · {project?.board_id?.replace(/_/g, " ")}
          </p>
        </div>
        <span className="font-mono text-base font-bold tabular-nums text-accent-primary shrink-0">
          {currentPct}%
        </span>
      </div>

      <div className="h-1.5 w-full bg-bg-elevated overflow-hidden">
        <div
          className={cn(
            "h-full transition-all duration-500",
            project?.status === "failed" ? "bg-status-err" : "bg-accent-primary"
          )}
          style={{ width: `${Math.max(4, currentPct)}%` }}
        />
      </div>

      <div className="divide-y divide-border-subtle px-6 py-2">
        {PIPELINE_STAGES.map((stage) => {
          const isDone = currentPct >= stage.pct && currentStage !== stage.id;
          const isActive = currentStage === stage.id && project?.status !== "failed";
          const ev = [...(statusData?.events || [])].reverse().find((e) => e.stage === stage.id);

          return (
            <div key={stage.id} className="py-3 flex items-start gap-3.5">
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
                <div className="flex items-center gap-2">
                  <span className="font-mono text-[11px] text-text-muted">{stage.num}</span>
                  <span
                    className={cn(
                      "text-sm font-medium",
                      isDone ? "text-text-primary" : isActive ? "text-accent-primary" : "text-text-secondary"
                    )}
                  >
                    {stage.label}
                  </span>
                </div>
                {ev && (
                  <p className="mt-0.5 font-mono text-[11px] text-text-secondary truncate">{ev.message}</p>
                )}
              </div>
              <Badge status={isDone ? "completed" : isActive ? "partial" : undefined}>
                {isDone ? "Done" : isActive ? "Working" : "Waiting"}
              </Badge>
            </div>
          );
        })}
      </div>

      {project?.last_error && (
        <div className="border-t border-status-err/30 bg-status-err/10 px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <span className="text-xs font-mono text-status-err">{project.last_error}</span>
          <Button variant="primary" size="sm" disabled={regenerating} onClick={onRegenerate}>
            {regenerating ? "Retrying..." : "Retry Generation"}
          </Button>
        </div>
      )}
      {!project?.last_error && project?.status === "failed" && (
        <div className="border-t border-status-err/30 bg-status-err/10 px-6 py-3 flex items-center justify-end">
          <Button variant="primary" size="sm" disabled={regenerating} onClick={onRegenerate}>
            {regenerating ? "Retrying..." : "Retry Generation"}
          </Button>
        </div>
      )}
    </Card>
  );
};

function useReadyGuard() {
  const ctx = useWorkspace();
  // When opening a project initially, show a clean loading spinner — never flash the pipeline progress card.
  if (!ctx.project) return { ...ctx, fallback: <LoadingState label="Loading project..." /> };
  if (!ctx.ready) return { ...ctx, fallback: <GenerationProgressCard /> };
  return { ...ctx, fallback: null };
}

export const OverviewView: React.FC = () => {
  const { fallback, projectId, hps, firmware, simulation, circuit } = useReadyGuard();
  if (fallback) return fallback;
  if (!hps) return <LoadingState label="Loading project overview..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1 max-w-3xl">
          <h1 className="text-2xl font-semibold tracking-tight text-text-primary">{hps.project.name}</h1>
          <p className="text-sm text-text-secondary leading-relaxed">{hps.project.original_prompt}</p>
          <div className="flex flex-wrap gap-2 pt-2">
            <Badge>{hps.project.board_name}</Badge>
            <Badge status="completed">Generated</Badge>
            <Badge status={hps.validation.status}>ERC: {hps.validation.status}</Badge>
            {firmware && <Badge status={firmware.compile_status}>Firmware: {firmware.compile_status}</Badge>}
          </div>
        </div>
        <Link to={`/projects/${projectId}/circuit`}>
          <Button variant="primary" size="sm">
            Open Circuit Designer
            <ArrowRight className="h-3.5 w-3.5" />
          </Button>
        </Link>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Components", value: String(hps.components.length) },
          { label: "Connections", value: String(hps.connections.length) },
          {
            label: "Power (Typ / Peak)",
            value: `${hps.power_requirements.estimated_typical_ma} / ${hps.power_requirements.estimated_peak_ma} mA`,
          },
          (simulation?.support_level || hps.simulation.support_level) !== "unsupported"
            ? { label: "Simulation", value: simulation?.support_level || hps.simulation.support_level }
            : { label: "Logic Voltage", value: `${hps.project.logic_voltage}V DC` },
        ].map((m) => (
          <Card key={m.label} className="p-4">
            <div className="text-xs text-text-secondary">{m.label}</div>
            <div className="mt-1 text-xl font-semibold font-mono tabular-nums text-text-primary capitalize">
              {m.value}
            </div>
          </Card>
        ))}
      </div>

      {hps.power_requirements.external_supply_recommended && (
        <div className="rounded-xl border border-status-warn/30 bg-status-warn/10 p-4 text-xs flex items-start gap-2.5">
          <AlertTriangle className="h-4 w-4 text-status-warn shrink-0 mt-0.5" />
          <div>
            <div className="font-semibold text-status-warn">External power supply recommended</div>
            <p className="mt-0.5 text-text-secondary">{hps.power_requirements.external_supply_reason}</p>
          </div>
        </div>
      )}

      {circuit && (
        <Card className="overflow-hidden">
          <div className="border-b border-border-subtle bg-bg-elevated px-4 py-2.5 flex items-center justify-between">
            <span className="text-xs font-semibold text-text-primary">Schematic preview</span>
            <Link to={`/projects/${projectId}/circuit`} className="text-xs font-medium text-accent-primary hover:underline">
              Full viewer
            </Link>
          </div>
          <div className="bg-[#0a0f18] p-4 max-h-[380px] overflow-auto">
            <div dangerouslySetInnerHTML={{ __html: circuit.schematic_svg }} />
          </div>
        </Card>
      )}
    </div>
  );
};

export const RequirementsView: React.FC = () => {
  const { fallback, hps } = useReadyGuard();
  if (fallback) return fallback;
  if (!hps) return <LoadingState label="Loading requirements..." />;

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-text-primary">Requirements</h1>
        <p className="mt-1 text-sm text-text-secondary">
          Structured requirements extracted from your prompt and stored in HPS v{hps.schema_version}.
        </p>
      </div>

      <Card className="p-5 space-y-2">
        <div className="text-xs font-semibold text-text-secondary">Original idea</div>
        <p className="text-sm text-text-primary leading-relaxed">{hps.project.original_prompt}</p>
      </Card>

      <Card className="divide-y divide-border-subtle overflow-hidden">
        {hps.requirements.map((r) => (
          <div key={r.id} className="p-4 flex flex-wrap sm:flex-nowrap items-start gap-3">
            <span className="font-mono text-xs font-semibold text-accent-primary shrink-0">{r.id}</span>
            <Badge className="shrink-0 capitalize">{r.category}</Badge>
            <span className="text-sm text-text-primary flex-1">{r.description}</span>
            <Badge className="shrink-0 capitalize">{r.priority}</Badge>
          </div>
        ))}
      </Card>

      {hps.assumptions.length > 0 && (
        <Card className="p-5 space-y-2">
          <h2 className="text-sm font-semibold text-text-primary">Assumptions</h2>
          <ul className="list-disc pl-5 space-y-1 text-sm text-text-secondary">
            {hps.assumptions.map((a, i) => (
              <li key={i}>{a}</li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
};

export const ArchitectureView: React.FC = () => {
  const { fallback, hps } = useReadyGuard();
  if (fallback) return fallback;
  if (!hps) return <LoadingState label="Loading architecture..." />;

  const sensors = hps.components.filter((c) => c.category === "sensor");
  const actuators = hps.components.filter((c) => ["actuator", "display", "communication"].includes(c.category));

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-text-primary">System Architecture</h1>
        <p className="mt-1 text-sm text-text-secondary">
          High-level block flow and functional rules derived from HPS v{hps.schema_version}.
        </p>
      </div>

      {/* Block Diagram */}
      <Card className="p-6">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-center">
          <div className="space-y-2">
            <div className="text-xs font-semibold text-text-secondary">Inputs & sensors</div>
            {sensors.length > 0 ? (
              sensors.map((s) => (
                <div key={s.ref_des} className="rounded-lg border border-border-strong bg-bg-elevated p-3">
                  <div className="font-mono text-xs text-accent-primary font-semibold">{s.ref_des}</div>
                  <div className="text-sm font-medium text-text-primary">{s.name}</div>
                </div>
              ))
            ) : (
              <div className="text-xs text-text-muted italic">No external sensors</div>
            )}
          </div>

          <div className="rounded-xl border-2 border-accent-primary bg-accent-soft p-5 text-center space-y-1">
            <Cpu className="h-6 w-6 text-accent-primary mx-auto" />
            <div className="font-mono text-xs font-semibold text-accent-primary">U1</div>
            <div className="text-base font-semibold text-text-primary">{hps.project.board_name}</div>
            <div className="font-mono text-xs text-text-secondary">{hps.project.logic_voltage}V logic</div>
          </div>

          <div className="space-y-2">
            <div className="text-xs font-semibold text-text-secondary">Outputs & peripherals</div>
            {actuators.length > 0 ? (
              actuators.map((a) => (
                <div key={a.ref_des} className="rounded-lg border border-border-strong bg-bg-elevated p-3">
                  <div className="font-mono text-xs text-accent-copper font-semibold">{a.ref_des}</div>
                  <div className="text-sm font-medium text-text-primary">{a.name}</div>
                </div>
              ))
            ) : (
              <div className="text-xs text-text-muted italic">Indicator / passive outputs only</div>
            )}
          </div>
        </div>
      </Card>

      <Card className="p-5 space-y-3">
        <h2 className="text-sm font-semibold text-text-primary">Control logic rules</h2>
        <div className="divide-y divide-border-subtle">
          {hps.functional_rules.map((r) => (
            <div key={r.id} className="py-3 grid grid-cols-1 md:grid-cols-4 gap-2 text-xs">
              <span className="font-mono font-semibold text-accent-primary">{r.id}</span>
              <span className="font-medium text-text-primary">{r.trigger}</span>
              <span className="font-mono text-text-secondary">{r.condition}</span>
              <span className="text-text-secondary">{r.action}</span>
            </div>
          ))}
        </div>
      </Card>

      <Card className="overflow-hidden">
        <div className="border-b border-border-subtle bg-bg-elevated px-4 py-2 text-xs font-semibold text-text-secondary">
          Canonical HPS JSON (v{hps.schema_version}, rev {hps.project.version_number})
        </div>
        <pre className="p-4 max-h-[380px] overflow-auto bg-bg-base font-mono text-[11px] text-text-secondary">
          {JSON.stringify(hps, null, 2)}
        </pre>
      </Card>
    </div>
  );
};

export const CircuitView: React.FC = () => {
  const { fallback, circuit, netlist } = useReadyGuard();
  if (fallback) return fallback;
  if (!circuit) return <LoadingState label="Loading schematic..." />;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-text-primary">Circuit Designer</h1>
          <p className="text-sm text-text-secondary">
            Rendered schematic preview, KiCad source, SKiDL script, and netlist derived from the canonical HPS.
          </p>
        </div>
        <Badge status="unavailable">Interactive canvas editing: Not available yet</Badge>
      </div>
      <SchematicViewer circuit={circuit} netlist={netlist} />
    </div>
  );
};

export const WiringView: React.FC = () => {
  const { fallback, projectId, wiring, circuit } = useReadyGuard();
  if (fallback) return fallback;
  if (!wiring) return <LoadingState label="Loading wiring diagram..." />;

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-text-primary">Wiring Diagram</h1>
        <p className="text-sm text-text-secondary">
          Per-pin interactive connection map with wire isolation and PNG / SVG / CSV exports.
        </p>
      </div>
      <WiringDiagram projectId={projectId} wiring={wiring} schematicSvg={circuit?.schematic_svg} />
    </div>
  );
};

export const ComponentsBomView: React.FC = () => {
  const { fallback, projectId, hps } = useReadyGuard();
  if (fallback) return fallback;
  if (!hps) return <LoadingState label="Loading bill of materials..." />;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-text-primary">Components & BOM</h1>
          <p className="text-sm text-text-secondary">
            Verified hardware inventory for {hps.project.name}.
          </p>
        </div>
        <Button
          variant="secondary"
          size="sm"
          onClick={() =>
            downloadWithAuth(`/projects/${projectId}/bom?format=csv`, `bom-v${hps.project.version_number}.csv`)
          }
        >
          <Download className="h-3.5 w-3.5" />
          Export CSV
        </Button>
      </div>

      <Card className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-border-subtle bg-bg-elevated text-text-secondary">
            <tr>
              <th className="px-4 py-3 font-medium">Reference</th>
              <th className="px-4 py-3 font-medium">Component</th>
              <th className="px-4 py-3 font-medium">Model / Value</th>
              <th className="px-4 py-3 font-medium">Qty</th>
              <th className="px-4 py-3 font-medium">Ratings</th>
              <th className="px-4 py-3 font-medium">Status</th>
              <th className="px-4 py-3 font-medium">Datasheet</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border-subtle">
            {hps.components.map((c) => (
              <tr key={c.ref_des} className="hover:bg-bg-elevated/50">
                <td className="px-4 py-3 font-mono font-semibold text-accent-primary">{c.ref_des}</td>
                <td className="px-4 py-3">
                  <div className="font-semibold text-text-primary">{c.name}</div>
                  <div className="text-text-secondary">{c.manufacturer}</div>
                </td>
                <td className="px-4 py-3 font-mono text-text-secondary">{c.value || c.model_number}</td>
                <td className="px-4 py-3 font-mono tabular-nums">{c.quantity}</td>
                <td className="px-4 py-3 font-mono tabular-nums text-text-secondary">
                  {c.nominal_voltage}V · ~{c.typical_current_ma} mA
                </td>
                <td className="px-4 py-3">
                  <Badge status={c.verification_status}>{c.verification_status}</Badge>
                </td>
                <td className="px-4 py-3">
                  {c.datasheet_url ? (
                    <a
                      href={c.datasheet_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-accent-primary hover:underline"
                    >
                      PDF <ExternalLink className="h-3 w-3" />
                    </a>
                  ) : (
                    <span className="text-text-muted">Not specified</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
};

export const ValidationView: React.FC = () => {
  const { fallback, hps } = useReadyGuard();
  if (fallback) return fallback;
  if (!hps) return <LoadingState label="Loading validation report..." />;

  const passed = hps.validation.checks.filter((c) => c.status === "passed").length;
  const warns = hps.validation.checks.filter((c) => c.status === "warning").length;
  const errs = hps.validation.checks.filter((c) => c.status === "error" || c.status === "critical").length;

  return (
    <div className="space-y-5 max-w-5xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-text-primary">Electrical Validation</h1>
          <p className="text-sm text-text-secondary mt-0.5">{hps.validation.disclaimer}</p>
        </div>
        <Badge status={hps.validation.status}>{hps.validation.status}</Badge>
      </div>

      <div className="grid grid-cols-3 gap-4">
        <Card className="p-4">
          <div className="text-xs text-text-secondary">Passed</div>
          <div className="text-2xl font-semibold font-mono text-status-pass tabular-nums mt-1">{passed}</div>
        </Card>
        <Card className="p-4">
          <div className="text-xs text-text-secondary">Warnings</div>
          <div className="text-2xl font-semibold font-mono text-status-warn tabular-nums mt-1">{warns}</div>
        </Card>
        <Card className="p-4">
          <div className="text-xs text-text-secondary">Errors</div>
          <div className="text-2xl font-semibold font-mono text-status-err tabular-nums mt-1">{errs}</div>
        </Card>
      </div>

      <Card className="divide-y divide-border-subtle overflow-hidden">
        {hps.validation.checks.map((chk, idx) => (
          <div key={idx} className="p-4 flex items-start justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <CheckCircle2
                  className={cn(
                    "h-4 w-4 shrink-0",
                    chk.status === "passed"
                      ? "text-status-pass"
                      : chk.status === "warning"
                      ? "text-status-warn"
                      : "text-status-err"
                  )}
                />
                <span className="text-sm font-semibold text-text-primary">{chk.name}</span>
                <span className="text-[11px] font-mono text-text-muted capitalize">{chk.category}</span>
              </div>
              <p className="text-xs text-text-secondary pl-6">{chk.message}</p>
              {chk.recommendation && (
                <p className="text-xs text-accent-primary pl-6">Recommendation: {chk.recommendation}</p>
              )}
            </div>
            <Badge status={chk.status}>{chk.status}</Badge>
          </div>
        ))}
      </Card>
    </div>
  );
};

export const FirmwareView: React.FC = () => {
  const { fallback, projectId, firmware, onSaveFirmware, onCompile, compiling } = useReadyGuard();
  if (fallback) return fallback;
  if (!firmware) return <LoadingState label="Loading firmware editor..." />;

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-text-primary">Firmware Editor</h1>
        <p className="text-sm text-text-secondary">
          Edit, compile, and flash Arduino C++ firmware generated from canonical HPS pin definitions.
        </p>
      </div>
      <FirmwareWorkspace
        projectId={projectId}
        firmware={firmware}
        onSave={onSaveFirmware}
        onCompile={onCompile}
        compiling={compiling}
      />
    </div>
  );
};

export const CompilationView: React.FC = () => {
  const { fallback, firmware, onCompile, compiling } = useReadyGuard();
  if (fallback) return fallback;
  if (!firmware) return <LoadingState label="Loading compilation report..." />;

  return (
    <div className="space-y-5 max-w-5xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-text-primary">Compilation Results</h1>
          <p className="text-sm text-text-secondary">
            Real Arduino CLI build output. Compilation success does not imply physical bench testing.
          </p>
        </div>
        <Button variant="primary" size="sm" disabled={compiling} onClick={onCompile}>
          <Wrench className="h-3.5 w-3.5" />
          {compiling ? "Compiling..." : "Recompile"}
        </Button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <Card className="p-4">
          <div className="text-xs text-text-secondary">Build status</div>
          <div className="mt-2">
            <Badge status={firmware.compile_status}>{firmware.compile_status}</Badge>
          </div>
        </Card>
        <Card className="p-4">
          <div className="text-xs text-text-secondary">Target board (FQBN)</div>
          <div className="mt-1.5 font-mono text-xs font-semibold text-text-primary">{firmware.board_fqbn}</div>
        </Card>
        <Card className="p-4">
          <div className="text-xs text-text-secondary">Source file</div>
          <div className="mt-1.5 font-mono text-xs font-semibold text-text-primary">{firmware.filename}</div>
        </Card>
      </div>

      <Card className="overflow-hidden">
        <div className="border-b border-border-subtle bg-bg-elevated px-4 py-2.5 flex items-center gap-2 text-xs font-semibold text-text-primary">
          <Terminal className="h-3.5 w-3.5 text-accent-primary" />
          Arduino CLI output
        </div>
        <pre className="p-4 bg-bg-base font-mono text-xs text-text-secondary whitespace-pre-wrap max-h-[420px] overflow-auto">
          {firmware.compiler_output || "No compilation output recorded yet. Click Recompile to run Arduino CLI."}
        </pre>
      </Card>
    </div>
  );
};

export const SimulationView: React.FC = () => {
  const { fallback, simulation, onRunSim, simulating } = useReadyGuard();
  if (fallback) return fallback;
  if (!simulation) return <LoadingState label="Loading simulation workspace..." />;
  if (simulation.support_level === "unsupported") {
    return <Navigate to="../overview" replace />;
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-text-primary">Simulation Workspace</h1>
        <p className="text-sm text-text-secondary">
          ngspice simulates supported analog/discrete subcircuits only; it does not emulate Arduino firmware.
        </p>
      </div>
      <SimulationWorkspace simulation={simulation} onRun={onRunSim} running={simulating} />
    </div>
  );
};

export const AssemblyView: React.FC = () => {
  const { fallback, assembly } = useReadyGuard();
  if (fallback) return fallback;
  if (!assembly) return <LoadingState label="Loading assembly guide..." />;

  return (
    <div className="space-y-5 max-w-4xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-text-primary">Assembly Guide</h1>
          <p className="text-sm text-text-secondary">Step-by-step bench instructions matching your generated circuit.</p>
        </div>
        <Button variant="secondary" size="sm" className="no-print" onClick={() => window.print()}>
          <Printer className="h-3.5 w-3.5" />
          Print / PDF
        </Button>
      </div>

      <Card className="p-5">
        <h2 className="text-sm font-semibold text-text-primary mb-2">Required tools</h2>
        <ul className="list-disc pl-5 text-sm text-text-secondary space-y-1">
          {assembly.tools.map((t, i) => (
            <li key={i}>{t}</li>
          ))}
        </ul>
      </Card>

      <Card className="divide-y divide-border-subtle overflow-hidden">
        {assembly.steps.map((s) => (
          <div key={s.step} className="p-5 flex gap-4">
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-accent-primary/30 bg-accent-soft font-mono text-xs font-semibold text-accent-primary">
              {s.step}
            </div>
            <div className="space-y-1.5 min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                {s.phase && <Badge>{s.phase}</Badge>}
                <h3 className="text-sm font-semibold text-text-primary">{s.title}</h3>
              </div>
              {s.wire && (
                <div className="inline-flex rounded border border-border-subtle bg-bg-elevated px-2 py-0.5 font-mono text-[11px] text-text-secondary">
                  Wire: {s.wire}
                </div>
              )}
              <div className="text-sm text-text-secondary">
                <MarkdownView content={s.details} />
              </div>
              {s.warning && (
                <div className="text-xs text-status-warn">
                  <MarkdownView content={`**Caution:** ${s.warning}`} compact />
                </div>
              )}
            </div>
          </div>
        ))}
      </Card>

      {assembly.troubleshooting && assembly.troubleshooting.length > 0 && (
        <Card className="p-5 space-y-3">
          <h2 className="text-sm font-semibold text-text-primary inline-flex items-center gap-2">
            <Wrench className="h-4 w-4 text-accent-primary" />
            Troubleshooting
          </h2>
          <div className="divide-y divide-border-subtle text-sm">
            {assembly.troubleshooting.map((t, idx) => (
              <div key={idx} className="py-2.5 grid grid-cols-1 sm:grid-cols-3 gap-2">
                <div className="font-medium text-text-primary">{t.issue}</div>
                <div className="sm:col-span-2 text-text-secondary">
                  <MarkdownView content={t.fix} compact />
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
};

export const VersionsView: React.FC = () => {
  const { fallback, project, versions, onRestoreVersion, restoringId } = useReadyGuard();
  if (fallback) return fallback;

  return (
    <div className="space-y-5 max-w-4xl">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-text-primary">Version History</h1>
        <p className="text-sm text-text-secondary">
          Every generation and assistant revision creates an immutable HPS snapshot.
        </p>
      </div>

      {versions.length === 0 ? (
        <EmptyState
          icon={<History className="h-5 w-5" />}
          title="No versions recorded"
          description="Generate the project to record version v1."
        />
      ) : (
        <Card className="divide-y divide-border-subtle overflow-hidden">
          {versions.map((v) => (
            <div key={v.id} className="p-4 flex items-center justify-between gap-4">
              <div className="space-y-0.5">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-sm font-semibold text-text-primary">v{v.version_number}</span>
                  <Badge status={v.validation_status}>{v.validation_status}</Badge>
                  {v.version_number === project?.current_version && <Badge status="completed">Current</Badge>}
                </div>
                <div className="text-sm text-text-secondary">{v.change_summary}</div>
                <div className="text-xs text-text-muted">{formatRelativeDate(v.created_at)}</div>
              </div>
              {v.version_number !== project?.current_version && (
                <Button
                  variant="secondary"
                  size="sm"
                  disabled={restoringId === v.id}
                  onClick={() => onRestoreVersion(v.id)}
                >
                  {restoringId === v.id ? "Restoring..." : "Restore"}
                </Button>
              )}
            </div>
          ))}
        </Card>
      )}
    </div>
  );
};

export const ExportsView: React.FC = () => {
  const { fallback, projectId, exportsList, onExportZip, exporting } = useReadyGuard();
  if (fallback) return fallback;

  return (
    <div className="space-y-5 max-w-4xl">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-text-primary">Export Center</h1>
        <p className="text-sm text-text-secondary">
          Download your complete project archive containing only genuinely generated artifacts.
        </p>
      </div>

      <Card className="p-6 flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1 max-w-xl">
          <h2 className="text-base font-semibold text-text-primary">Complete project package (ZIP)</h2>
          <p className="text-sm text-text-secondary">
            Includes HPS JSON, KiCad schematic files, SKiDL script, SVG preview, wiring CSV, firmware source,
            BOM CSV, SPICE netlist, validation report, and assembly guide.
          </p>
        </div>
        <Button variant="primary" disabled={exporting} onClick={onExportZip}>
          <Download className="h-4 w-4" />
          {exporting ? "Packaging..." : "Download complete project"}
        </Button>
      </Card>

      <Card className="overflow-hidden">
        <div className="border-b border-border-subtle bg-bg-elevated px-4 py-2.5 text-xs font-semibold text-text-primary">
          Export history
        </div>
        {exportsList.length === 0 ? (
          <div className="p-8 text-center text-sm text-text-secondary">
            No exports created yet. Click Download complete project to build your first archive.
          </div>
        ) : (
          <div className="divide-y divide-border-subtle">
            {exportsList.map((e) => (
              <div key={e.id} className="px-4 py-3 flex items-center justify-between gap-4">
                <div className="min-w-0">
                  <div className="font-mono text-xs font-semibold text-text-primary truncate">{e.filename}</div>
                  <div className="text-xs text-text-muted">
                    {formatBytes(e.size_bytes)} · {e.included_files.length} files · {formatRelativeDate(e.created_at)}
                  </div>
                </div>
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() =>
                    downloadWithAuth(`/projects/${projectId}/exports/${e.id}/download`, e.filename)
                  }
                >
                  <Archive className="h-3.5 w-3.5" />
                  Download
                </Button>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};
