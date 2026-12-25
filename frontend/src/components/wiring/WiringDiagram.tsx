import React, { useMemo, useState } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  Handle,
  Position,
  MarkerType,
  ConnectionMode,
  type NodeProps,
  type Node,
  type Edge,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { Download, Search, Image as ImageIcon, Cable } from "lucide-react";
import type { WiringPayload } from "@/types";
import { Button, Input } from "@/components/ui/primitives";
import { API_BASE } from "@/lib/api";
import { useAuthStore } from "@/stores/authStore";
import { downloadSvgAsPng, downloadTextFile } from "@/lib/svgExport";

interface HardwareNodeData {
  ref_des: string;
  name: string;
  model: string;
  category: string;
  voltage: string;
  current_ma?: string;
  pins: string[];
  pinColors?: Record<string, string>;
  pinNets?: Record<string, string>;
}

function HardwareNode({ data, selected }: NodeProps) {
  const d = data as unknown as HardwareNodeData;
  const isBoard = d.category === "board";
  const accentBorder = selected
    ? "border-accent-primary ring-2 ring-accent-primary/25"
    : isBoard
    ? "border-sky-500/80"
    : "border-border-strong";

  const pins = d.pins || [];

  return (
    <div className={`w-[260px] rounded-md border bg-bg-surface shadow-sm ${accentBorder}`}>
      <div className="border-b border-border-subtle bg-bg-elevated px-3 py-2 flex items-center justify-between gap-2 rounded-t-md">
        <span className="font-mono text-[11px] font-bold text-accent-primary">
          {d.ref_des} {isBoard ? "[MCU]" : `[${d.category.toUpperCase()}]`}
        </span>
        <span className="font-mono text-[10px] text-text-muted tabular-nums">
          {d.voltage} {d.current_ma ? `· ${d.current_ma}` : ""}
        </span>
      </div>

      <div className="px-3 py-2 border-b border-border-subtle">
        <div className="text-xs font-semibold text-text-primary leading-snug">{d.name}</div>
        <div className="mt-0.5 font-mono text-[10px] text-text-muted truncate">{d.model}</div>
      </div>

      {/* Dedicated per-pin rows with their own positioned Handles so wires NEVER stack on one dot */}
      <div className="divide-y divide-border-subtle/60">
        {pins.map((pin) => {
          const pColor = d.pinColors?.[pin] || (isBoard ? "#38bdf8" : "#94a3b8");
          return (
            <div
              key={pin}
              className="relative flex items-center justify-between px-3 py-1.5 text-[11px] font-mono"
            >
              {!isBoard && (
                <Handle
                  type="target"
                  position={Position.Left}
                  id={`in-${pin}`}
                  style={{
                    background: pColor,
                    width: 8,
                    height: 8,
                    left: -5,
                    border: "1.5px solid var(--bg-surface)",
                  }}
                />
              )}
              <span className="inline-flex items-center gap-1.5 font-semibold text-text-primary">
                <span
                  className="inline-block w-2 h-2 rounded-full shrink-0"
                  style={{ backgroundColor: pColor }}
                />
                {pin}
              </span>
              <span className="text-[9.5px] font-mono truncate max-w-[120px] text-right" style={{ color: pColor }}>
                {d.pinNets?.[pin] || (pin === "GND" ? "GND" : pin === "5V" || pin === "3V3" || pin === "VCC" ? "PWR" : "SIG")}
              </span>
              {isBoard && (
                <Handle
                  type="source"
                  position={Position.Right}
                  id={`out-${pin}`}
                  style={{
                    background: pColor,
                    width: 8,
                    height: 8,
                    right: -5,
                    border: "1.5px solid var(--bg-surface)",
                  }}
                />
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

const nodeTypes = { hardwareNode: HardwareNode };

interface Props {
  projectId: string;
  wiring: WiringPayload;
  schematicSvg?: string;
}

export const WiringDiagram: React.FC<Props> = ({ projectId, wiring, schematicSvg }) => {
  const [query, setQuery] = useState("");
  const [selectedRef, setSelectedRef] = useState<string | null>(null);
  const [activeEdgeId, setActiveEdgeId] = useState<string | null>(null);
  const [exportingPng, setExportingPng] = useState(false);

  const activeConnection = useMemo(
    () => wiring.connections.find((c) => c.id === activeEdgeId) || null,
    [wiring.connections, activeEdgeId]
  );

  const filteredConnections = useMemo(() => {
    const q = query.toLowerCase().trim();
    return wiring.connections.filter((c) => {
      if (selectedRef && !c.source.startsWith(selectedRef + " ") && !c.destination.startsWith(selectedRef + " ")) {
        return false;
      }
      if (!q) return true;
      return (
        c.net.toLowerCase().includes(q) ||
        c.source.toLowerCase().includes(q) ||
        c.destination.toLowerCase().includes(q) ||
        c.notes.toLowerCase().includes(q)
      );
    });
  }, [wiring.connections, query, selectedRef]);

  // Compute pin color & net name maps per node (matching Circuit Designer SVG 1:1)
  const { pinColorsByNode, pinNetsByNode } = useMemo(() => {
    const colors: Record<string, Record<string, string>> = {};
    const nets: Record<string, Record<string, string>> = {};
    for (const edge of wiring.edges) {
      const stroke = (edge.style?.stroke as string) || "#38bdf8";
      const d = (edge.data || {}) as { from_pin?: string; to_pin?: string; net_name?: string };
      if (d.from_pin) {
        colors[edge.source] = colors[edge.source] || {};
        colors[edge.source][d.from_pin] = stroke;
        if (d.net_name) {
          nets[edge.source] = nets[edge.source] || {};
          nets[edge.source][d.from_pin] = d.net_name;
        }
      }
      if (d.to_pin) {
        colors[edge.target] = colors[edge.target] || {};
        colors[edge.target][d.to_pin] = stroke;
        if (d.net_name) {
          nets[edge.target] = nets[edge.target] || {};
          nets[edge.target][d.to_pin] = d.net_name;
        }
      }
    }
    return { pinColorsByNode: colors, pinNetsByNode: nets };
  }, [wiring.edges]);

  // Clean vertical staggered layout with generous gaps so wires never cross over node headers or overlap
  const rfNodes: Node[] = useMemo(() => {
    const peripherals = wiring.nodes.filter((n) => n.id !== "U1");
    const mcu = wiring.nodes.find((n) => n.id === "U1");

    const laidOut: Node[] = [];
    if (mcu) {
      const mcuPins = ((mcu.data.pins as string[]) || []).length;
      laidOut.push({
        ...(mcu as unknown as Node),
        position: { x: 40, y: Math.max(60, (peripherals.length * 105) / 2 - mcuPins * 16) },
        data: {
          ...mcu.data,
          pinColors: pinColorsByNode[mcu.id] || {},
          pinNets: pinNetsByNode[mcu.id] || {},
        },
      });
    }

    // Single clean vertical column for peripherals — wires exit into the open left channel
    // so NO wire ever runs behind or across a component card!
    const channelW = Math.max(240, wiring.edges.length * 22 + 100);
    const periphX = 40 + 260 + channelW;
    let curY = 40;
    peripherals.forEach((n) => {
      const pinCount = ((n.data.pins as string[]) || []).length;
      const estimatedH = 108 + pinCount * 30;
      laidOut.push({
        ...(n as unknown as Node),
        position: { x: periphX, y: curY },
        data: {
          ...n.data,
          pinColors: pinColorsByNode[n.id] || {},
          pinNets: pinNetsByNode[n.id] || {},
        },
      });
      curY += estimatedH + 44;
    });

    return laidOut;
  }, [wiring.nodes, wiring.edges.length, pinColorsByNode, pinNetsByNode]);

  // Clean pin-to-pin edges with unique channel offset & wire index matching Circuit Designer 1:1
  const rfEdges: Edge[] = useMemo(() => {
    return wiring.edges.map((edge, idx) => {
      const d = (edge.data || {}) as { from_pin?: string; to_pin?: string; net_name?: string; wire_index?: number };
      const stroke = (edge.style?.stroke as string) || "#38bdf8";
      const wireNum = d.wire_index ?? idx + 1;
      const isHighlighted =
        activeEdgeId === edge.id ||
        (!activeEdgeId && (!selectedRef || edge.source === selectedRef || edge.target === selectedRef));

      // Always route through the open channel on the left side of peripheral nodes
      const isU1Src = edge.source === "U1";
      const isU1Tgt = edge.target === "U1";
      const flip = isU1Tgt && !isU1Src;
      const srcNode = flip ? edge.target : edge.source;
      const tgtNode = flip ? edge.source : edge.target;
      const srcPin = flip ? d.to_pin : d.from_pin;
      const tgtPin = flip ? d.from_pin : d.to_pin;
      const peripheralToPeripheral = !isU1Src && !isU1Tgt;

      return {
        id: edge.id,
        source: srcNode,
        target: tgtNode,
        sourceHandle: srcPin ? (peripheralToPeripheral ? `in-${srcPin}` : `out-${srcPin}`) : undefined,
        targetHandle: tgtPin ? `in-${tgtPin}` : undefined,
        label: String(wireNum),
        labelStyle: {
          fill: stroke,
          fontWeight: 700,
          fontSize: 10,
          fontFamily: "ui-monospace, SFMono-Regular, monospace",
        },
        labelBgStyle: {
          fill: "var(--bg-surface)",
          stroke,
          strokeWidth: 1,
          fillOpacity: isHighlighted ? 0.96 : 0.35,
        },
        labelBgPadding: [4, 2] as [number, number],
        labelBgBorderRadius: 10,
        type: "smoothstep",
        animated: isHighlighted && Boolean(edge.animated),
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: stroke,
          width: 12,
          height: 12,
        },
        style: {
          stroke,
          strokeWidth: activeEdgeId === edge.id ? 3.2 : isHighlighted ? 2.2 : 1.1,
          opacity: isHighlighted ? 0.95 : 0.14,
        },
        pathOptions: { borderRadius: 6, offset: 28 + idx * 18 },
      } as Edge;
    });
  }, [wiring.edges, selectedRef, activeEdgeId]);

  const downloadCsv = async () => {
    const token = useAuthStore.getState().token;
    const res = await fetch(`${API_BASE}/projects/${projectId}/wiring?format=csv`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    const text = await res.text();
    downloadTextFile(text, "connections.csv", "text/csv");
  };

  const handleDownloadPng = async () => {
    if (!schematicSvg) return;
    setExportingPng(true);
    try {
      await downloadSvgAsPng(schematicSvg, "wiring-diagram.png", 2);
    } finally {
      setExportingPng(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border-subtle bg-bg-surface px-4 py-2.5">
        <div className="flex flex-wrap items-center gap-3 text-xs text-text-secondary">
          <span className="font-semibold text-text-primary inline-flex items-center gap-1.5">
            <Cable className="h-3.5 w-3.5 text-accent-primary" />
            Interactive Wiring Topology
          </span>
          {activeConnection ? (
            <span className="font-mono text-[11px] rounded border border-border-strong bg-bg-elevated px-2 py-0.5 text-text-primary">
              <span
                className="inline-block w-2 h-2 rounded-full mr-1.5 align-middle"
                style={{ backgroundColor: activeConnection.wire_color }}
              />
              {activeConnection.net}: {activeConnection.source} → {activeConnection.destination}
              {activeConnection.notes ? ` · ${activeConnection.notes}` : ""}
            </span>
          ) : (
            <span>Click any pin node or wire to inspect & highlight its route.</span>
          )}
        </div>
        <div className="flex items-center gap-2">
          {(selectedRef || activeEdgeId) && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setSelectedRef(null);
                setActiveEdgeId(null);
              }}
            >
              Reset highlight
            </Button>
          )}
          {schematicSvg && (
            <>
              <Button variant="secondary" size="sm" disabled={exportingPng} onClick={handleDownloadPng}>
                <ImageIcon className="h-3.5 w-3.5" />
                {exportingPng ? "Rendering..." : "PNG"}
              </Button>
              <Button
                variant="secondary"
                size="sm"
                onClick={() => downloadTextFile(schematicSvg, "wiring-diagram.svg", "image/svg+xml")}
              >
                <Download className="h-3.5 w-3.5" />
                SVG
              </Button>
            </>
          )}
        </div>
      </div>

      <div className="h-[520px] rounded-md border border-border-subtle bg-bg-base overflow-hidden">
        <ReactFlow
          nodes={rfNodes}
          edges={rfEdges}
          nodeTypes={nodeTypes}
          connectionMode={ConnectionMode.Loose}
          fitView
          fitViewOptions={{ padding: 0.2 }}
          onNodeClick={(_, node) => {
            setActiveEdgeId(null);
            setSelectedRef((prev) => (prev === node.id ? null : node.id));
          }}
          onEdgeClick={(_, edge) => {
            setSelectedRef(null);
            setActiveEdgeId((prev) => (prev === edge.id ? null : edge.id));
          }}
          onPaneClick={() => {
            setSelectedRef(null);
            setActiveEdgeId(null);
          }}
        >
          <Background gap={22} size={1} color="var(--border-subtle)" />
          <Controls />
        </ReactFlow>
      </div>

      <div className="rounded-md border border-border-subtle bg-bg-surface overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border-subtle bg-bg-elevated px-4 py-2.5">
          <h3 className="text-sm font-semibold text-text-primary">
            Exact Pin-to-Pin Connections ({filteredConnections.length})
          </h3>
          <div className="flex flex-wrap items-center gap-2 w-full sm:w-auto">
            <div className="relative flex-1 sm:flex-none">
              <Search className="h-3.5 w-3.5 absolute left-2.5 top-2.5 text-text-muted" />
              <Input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search pin or net..."
                className="pl-8 h-8 w-full sm:w-52 text-xs"
              />
            </div>
            <Button variant="secondary" size="sm" onClick={downloadCsv}>
              <Download className="h-3.5 w-3.5" />
              CSV
            </Button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border-subtle bg-bg-base text-text-muted uppercase tracking-wider">
              <tr>
                <th className="px-4 py-2.5 font-medium">#</th>
                <th className="px-4 py-2.5 font-medium">Net</th>
                <th className="px-4 py-2.5 font-medium">Source</th>
                <th className="px-4 py-2.5 font-medium">Destination</th>
                <th className="px-4 py-2.5 font-medium">Type</th>
                <th className="px-4 py-2.5 font-medium">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle">
              {filteredConnections.map((c, idx) => {
                const rowActive = activeEdgeId === c.id;
                return (
                  <tr
                    key={c.id}
                    onClick={() => {
                      setSelectedRef(null);
                      setActiveEdgeId((prev) => (prev === c.id ? null : c.id));
                    }}
                    className={`cursor-pointer transition-colors ${
                      rowActive ? "bg-accent-soft" : "hover:bg-bg-elevated/60"
                    }`}
                  >
                    <td className="px-4 py-2 font-mono text-text-muted tabular-nums">{idx + 1}</td>
                    <td className="px-4 py-2 font-mono font-semibold text-text-primary">
                      <span
                        className="inline-block w-2.5 h-2.5 rounded-full mr-2 align-middle"
                        style={{ backgroundColor: c.wire_color }}
                      />
                      {c.net}
                    </td>
                    <td className="px-4 py-2 font-mono text-text-primary">{c.source}</td>
                    <td className="px-4 py-2 font-mono text-text-primary">{c.destination}</td>
                    <td className="px-4 py-2 uppercase text-[11px] text-text-muted">{c.signal_type}</td>
                    <td className="px-4 py-2 text-text-secondary">{c.notes}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
