import React, { useEffect, useState } from "react";
import Editor from "@monaco-editor/react";
import { Copy, Check, Download, Play, Save, Terminal, Usb } from "lucide-react";
import type { FirmwarePayload } from "@/types";
import { Badge, Button } from "@/components/ui/primitives";
import { useThemeStore } from "@/stores/themeStore";
import { UploadBoardModal } from "@/components/firmware/UploadBoardModal";

interface Props {
  projectId: string;
  firmware: FirmwarePayload;
  onSave: (source: string) => Promise<void>;
  onCompile: () => Promise<void>;
  compiling: boolean;
}

export const FirmwareWorkspace: React.FC<Props> = ({ projectId, firmware, onSave, onCompile, compiling }) => {
  const [code, setCode] = useState(firmware.source_code);
  const [copied, setCopied] = useState(false);
  const [saving, setSaving] = useState(false);
  const [uploadOpen, setUploadOpen] = useState(false);
  const { theme } = useThemeStore();

  useEffect(() => {
    setCode(firmware.source_code);
  }, [firmware.source_code]);

  const dirty = code !== firmware.source_code;

  const handleCopy = async () => {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const handleDownload = () => {
    const blob = new Blob([code], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = firmware.filename || "main.ino";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-4">
      <div className="rounded-md border border-border-subtle bg-bg-surface overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle bg-bg-elevated px-3 py-2">
          <div className="flex items-center gap-3">
            <span className="font-mono text-xs font-semibold text-text-primary">{firmware.filename}</span>
            <Badge>{firmware.board_fqbn}</Badge>
            <Badge status={firmware.compile_status}>{firmware.compile_status.replace("_", " ")}</Badge>
          </div>

          <div className="flex items-center gap-1.5">
            <Button variant="secondary" size="sm" onClick={handleCopy}>
              {copied ? <Check className="h-3.5 w-3.5 text-status-pass" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? "Copied" : "Copy"}
            </Button>
            <Button variant="secondary" size="sm" onClick={handleDownload}>
              <Download className="h-3.5 w-3.5" />
              .ino
            </Button>
            <Button
              variant="secondary"
              size="sm"
              disabled={!dirty || saving}
              onClick={async () => {
                setSaving(true);
                try {
                  await onSave(code);
                } finally {
                  setSaving(false);
                }
              }}
            >
              <Save className="h-3.5 w-3.5" />
              {saving ? "Saving..." : "Save"}
            </Button>
            <Button variant="primary" size="sm" disabled={compiling} onClick={onCompile}>
              <Play className="h-3.5 w-3.5" />
              {compiling ? "Compiling..." : "Compile"}
            </Button>
            <Button
              variant="secondary"
              size="sm"
              className="hidden md:inline-flex"
              onClick={() => setUploadOpen(true)}
              title="Flash compiled firmware directly to your Arduino via USB (desktop Chrome/Edge/Brave)"
            >
              <Usb className="h-3.5 w-3.5 text-accent-primary" />
              Upload
            </Button>
          </div>
        </div>

        <div className="h-[440px]">
          <Editor
            height="100%"
            language="cpp"
            theme={theme === "dark" ? "vs-dark" : "light"}
            value={code}
            onChange={(val) => setCode(val ?? "")}
            options={{
              fontSize: 13,
              fontFamily: "'JetBrains Mono', ui-monospace, monospace",
              minimap: { enabled: false },
              scrollBeyondLastLine: false,
              automaticLayout: true,
              tabSize: 2,
            }}
          />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 rounded-md border border-border-subtle bg-bg-surface p-4">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-text-muted mb-2">
            <Terminal className="h-3.5 w-3.5" />
            Arduino CLI Output
          </div>
          <pre className="whitespace-pre-wrap rounded border border-border-subtle bg-bg-base p-3 font-mono text-xs text-text-secondary max-h-48 overflow-auto">
            {firmware.compiler_output || "Click Compile to execute Arduino CLI on this sketch."}
          </pre>
        </div>

        <div className="rounded-md border border-border-subtle bg-bg-surface p-4">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-text-muted mb-2">
            Required Libraries
          </h4>
          {firmware.libraries.length === 0 ? (
            <p className="text-xs text-text-secondary">
              No external libraries required — uses built-in Arduino core only.
            </p>
          ) : (
            <ul className="space-y-1.5">
              {firmware.libraries.map((lib) => (
                <li
                  key={lib}
                  className="rounded border border-border-subtle bg-bg-elevated px-2.5 py-1.5 font-mono text-xs text-text-primary"
                >
                  {lib}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <UploadBoardModal
        open={uploadOpen}
        projectId={projectId}
        defaultFqbn={firmware.board_fqbn}
        onClose={() => setUploadOpen(false)}
      />
    </div>
  );
};
