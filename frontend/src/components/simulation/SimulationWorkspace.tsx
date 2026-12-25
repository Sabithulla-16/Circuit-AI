import React, { useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import { AlertTriangle, Play, Activity, FileCode } from "lucide-react";
import type { SimulationPayload } from "@/types";
import { Badge, Button, EmptyState } from "@/components/ui/primitives";

interface Props {
  simulation: SimulationPayload;
  onRun: (durationMs: number) => Promise<void>;
  running: boolean;
}

export const SimulationWorkspace: React.FC<Props> = ({ simulation, onRun, running }) => {
  const [durationMs, setDurationMs] = useState(100);
  const latest = simulation.runs[0];
  const waveforms = latest?.waveforms || [];
  const dataKeys = waveforms.length > 0 ? Object.keys(waveforms[0]).filter((k) => k !== "time_ms") : [];
  const lineColors = ["#e08a24", "#38bdf8", "#22c55e", "#a78bfa"];

  return (
    <div className="space-y-4">
      {/* Control Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-border-subtle bg-bg-surface px-4 py-3">
        <div className="flex items-center gap-3">
          <span className="text-sm font-semibold text-text-primary">ngspice Transient Analysis</span>
          <Badge status={simulation.support_level}>Model Support: {simulation.support_level}</Badge>
          {latest && <Badge status={latest.status}>Last Run: {latest.status}</Badge>}
        </div>

        <div className="flex items-center gap-2">
          <select
            value={durationMs}
            onChange={(e) => setDurationMs(Number(e.target.value))}
            className="h-8 rounded-md border border-border-strong bg-bg-elevated px-2.5 text-xs text-text-primary"
          >
            <option value={50}>50 ms transient</option>
            <option value={100}>100 ms transient</option>
            <option value={250}>250 ms transient</option>
            <option value={500}>500 ms transient</option>
          </select>
          <Button variant="primary" size="sm" disabled={running} onClick={() => onRun(durationMs)}>
            <Play className="h-3.5 w-3.5" />
            {running ? "Running..." : "Run Simulation"}
          </Button>
        </div>
      </div>

      {/* Honest Limitations Banner */}
      {(latest?.limitations?.length ?? 0) > 0 && (
        <div className="rounded-md border border-status-warn/30 bg-status-warn/10 p-3.5 text-xs text-text-primary">
          <div className="flex items-center gap-2 font-semibold text-status-warn mb-1">
            <AlertTriangle className="h-4 w-4" />
            Simulation Scope & Limitations
          </div>
          <ul className="list-disc pl-5 space-y-1 text-text-secondary">
            {latest.limitations.map((lim, i) => (
              <li key={i}>{lim}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Waveform Plot or Honest Empty State */}
      <div className="rounded-md border border-border-subtle bg-bg-surface p-4">
        <h4 className="text-xs font-semibold uppercase tracking-wide text-text-muted mb-3">
          Signal Waveforms
        </h4>
        {waveforms.length > 0 && dataKeys.length > 0 ? (
          <div className="h-[320px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={waveforms}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" />
                <XAxis dataKey="time_ms" stroke="var(--text-muted)" fontSize={11} unit="ms" />
                <YAxis stroke="var(--text-muted)" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "var(--bg-surface)",
                    borderColor: "var(--border-strong)",
                    fontSize: 12,
                  }}
                />
                <Legend />
                {dataKeys.map((k, idx) => (
                  <Line
                    key={k}
                    type="monotone"
                    dataKey={k}
                    stroke={lineColors[idx % lineColors.length]}
                    strokeWidth={2}
                    dot={false}
                  />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <EmptyState
            icon={<Activity className="h-5 w-5" />}
            title={
              latest?.status === "unavailable"
                ? "ngspice binary not detected on this host"
                : latest?.status === "unsupported"
                ? "No SPICE-supported analog subcircuits"
                : "No waveform data recorded"
            }
            description={
              latest?.logs ||
              "Run simulation when ngspice is installed. Prompt-to-Circuit AI never fabricates waveform data."
            }
          />
        )}
      </div>

      {/* Measurements & SPICE Netlist */}
      {latest && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="rounded-md border border-border-subtle bg-bg-surface p-4">
            <h4 className="text-xs font-semibold uppercase tracking-wide text-text-muted mb-2">
              Measurements & Engine Log
            </h4>
            {Object.keys(latest.measurements || {}).length > 0 && (
              <div className="grid grid-cols-2 gap-2 mb-3">
                {Object.entries(latest.measurements).map(([k, v]) => (
                  <div key={k} className="rounded border border-border-subtle bg-bg-elevated px-3 py-2">
                    <div className="text-[11px] font-mono text-text-muted">{k}</div>
                    <div className="text-sm font-mono font-semibold tabular-nums text-text-primary">{v}</div>
                  </div>
                ))}
              </div>
            )}
            <pre className="whitespace-pre-wrap rounded border border-border-subtle bg-bg-base p-3 font-mono text-xs text-text-secondary max-h-56 overflow-auto">
              {latest.logs}
            </pre>
          </div>

          <div className="rounded-md border border-border-subtle bg-bg-surface p-4">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-text-muted mb-2">
              <FileCode className="h-3.5 w-3.5" />
              Generated SPICE Netlist (.cir)
            </div>
            <pre className="whitespace-pre-wrap rounded border border-border-subtle bg-bg-base p-3 font-mono text-xs text-text-secondary max-h-72 overflow-auto">
              {latest.spice_netlist}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
};
