import React, { useState } from "react";
import { Download, Maximize2, ZoomIn, ZoomOut, Code2, Eye, Network, Image as ImageIcon } from "lucide-react";
import type { CircuitPayload, NetlistPayload } from "@/types";
import { Button } from "@/components/ui/primitives";
import { cn } from "@/lib/utils";
import { downloadSvgAsPng, downloadTextFile } from "@/lib/svgExport";

interface Props {
  circuit: CircuitPayload;
  netlist?: NetlistPayload;
}

export const SchematicViewer: React.FC<Props> = ({ circuit, netlist }) => {
  const [zoom, setZoom] = useState(1);
  const [subTab, setSubTab] = useState<"preview" | "netlist" | "kicad" | "skidl">("preview");
  const [exportingPng, setExportingPng] = useState(false);

  const handlePng = async () => {
    setExportingPng(true);
    try {
      await downloadSvgAsPng(circuit.schematic_svg, "schematic.png", 2);
    } finally {
      setExportingPng(false);
    }
  };

  return (
    <div className="flex flex-col border border-border-subtle rounded-md bg-bg-surface overflow-hidden">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle bg-bg-elevated px-3 py-2">
        <div className="flex flex-wrap items-center gap-1">
          {[
            { id: "preview", label: "Rendered Schematic", icon: Eye },
            { id: "netlist", label: "Netlist", icon: Network },
            { id: "kicad", label: "KiCad (.kicad_sch)", icon: Code2 },
            { id: "skidl", label: "SKiDL (.py)", icon: Code2 },
          ].map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                onClick={() => setSubTab(tab.id as typeof subTab)}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded px-2.5 py-1 text-xs font-medium transition-colors",
                  subTab === tab.id
                    ? "bg-bg-surface text-text-primary border border-border-strong"
                    : "text-text-secondary hover:text-text-primary"
                )}
              >
                <Icon className="h-3.5 w-3.5" />
                {tab.label}
              </button>
            );
          })}
        </div>

        <div className="flex items-center gap-1.5">
          {subTab === "preview" && (
            <>
              <Button variant="secondary" size="sm" onClick={() => setZoom((z) => Math.max(0.5, z - 0.15))}>
                <ZoomOut className="h-3.5 w-3.5" />
              </Button>
              <span className="w-12 text-center text-xs font-mono text-text-secondary tabular-nums">
                {Math.round(zoom * 100)}%
              </span>
              <Button variant="secondary" size="sm" onClick={() => setZoom((z) => Math.min(2.2, z + 0.15))}>
                <ZoomIn className="h-3.5 w-3.5" />
              </Button>
              <Button variant="secondary" size="sm" onClick={() => setZoom(1)}>
                <Maximize2 className="h-3.5 w-3.5" />
              </Button>
              <Button variant="secondary" size="sm" disabled={exportingPng} onClick={handlePng}>
                <ImageIcon className="h-3.5 w-3.5" />
                {exportingPng ? "Rendering..." : "PNG"}
              </Button>
            </>
          )}
          <Button
            variant="secondary"
            size="sm"
            onClick={() => {
              if (subTab === "preview") downloadTextFile(circuit.schematic_svg, "schematic.svg", "image/svg+xml");
              else if (subTab === "kicad") downloadTextFile(circuit.kicad_sch, "project.kicad_sch");
              else if (subTab === "skidl") downloadTextFile(circuit.skidl_script, "circuit_skidl.py");
              else if (netlist) downloadTextFile(netlist.kicad_netlist, "netlist.net");
            }}
          >
            <Download className="h-3.5 w-3.5" />
            {subTab === "preview" ? "SVG" : "Download"}
          </Button>
        </div>
      </div>

      {/* Viewport */}
      {subTab === "preview" && (
        <div className="overflow-auto overscroll-contain bg-[#0a0f18] p-3 sm:p-4 min-h-[300px] sm:min-h-[460px] max-h-[680px]">
          <div
            style={{
              transform: `scale(${zoom})`,
              transformOrigin: "top left",
              transition: "transform 120ms ease-out",
            }}
            dangerouslySetInnerHTML={{ __html: circuit.schematic_svg }}
          />
        </div>
      )}

      {subTab === "netlist" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 divide-y lg:divide-y-0 lg:divide-x divide-border-subtle">
          <div className="p-4 overflow-auto max-h-[560px]">
            <h4 className="text-xs font-semibold uppercase tracking-wide text-text-muted mb-3">
              Structured Nets ({netlist?.net_count ?? 0})
            </h4>
            <div className="space-y-2">
              {netlist?.nets.map((net) => (
                <div key={net.name} className="rounded border border-border-subtle bg-bg-elevated px-3 py-2">
                  <div className="font-mono text-xs font-semibold text-accent-primary">{net.name}</div>
                  <div className="mt-1 flex flex-wrap gap-1.5">
                    {net.nodes.map((n, i) => (
                      <span
                        key={`${n.ref}-${n.pin}-${i}`}
                        className="rounded border border-border-strong bg-bg-surface px-1.5 py-0.5 font-mono text-[11px] text-text-secondary"
                      >
                        {n.ref}.{n.pin}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
          <pre className="p-4 overflow-auto max-h-[560px] bg-bg-base font-mono text-xs text-text-secondary leading-relaxed">
            {netlist?.kicad_netlist}
          </pre>
        </div>
      )}

      {subTab === "kicad" && (
        <pre className="p-4 overflow-auto max-h-[560px] bg-bg-base font-mono text-xs text-text-secondary leading-relaxed">
          {circuit.kicad_sch}
        </pre>
      )}

      {subTab === "skidl" && (
        <pre className="p-4 overflow-auto max-h-[560px] bg-bg-base font-mono text-xs text-text-secondary leading-relaxed">
          {circuit.skidl_script}
        </pre>
      )}
    </div>
  );
};
