import React, { useState } from "react";
import { AlertTriangle, CheckCircle2, Cpu, Loader2, Usb, X } from "lucide-react";
import { Button } from "@/components/ui/primitives";
import { apiRequest } from "@/lib/api";
import {
  FLASH_BOARDS,
  flashAvrHex,
  isDesktopWebSerialSupported,
  requestSerialPort,
  type BoardFlashOption,
} from "@/lib/avrFlasher";

interface Props {
  open: boolean;
  projectId: string;
  defaultFqbn: string;
  onClose: () => void;
}

export const UploadBoardModal: React.FC<Props> = ({ open, projectId, defaultFqbn, onClose }) => {
  const initialBoard =
    FLASH_BOARDS.find((b) => b.fqbn === defaultFqbn) || FLASH_BOARDS[0];
  const [selectedId, setSelectedId] = useState(initialBoard.id);
  const [status, setStatus] = useState<"idle" | "compiling" | "flashing" | "done" | "error">("idle");
  const [progress, setProgress] = useState(0);
  const [logs, setLogs] = useState<string[]>([]);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (!open) return null;

  const supported = isDesktopWebSerialSupported();
  const board: BoardFlashOption = FLASH_BOARDS.find((b) => b.id === selectedId) || FLASH_BOARDS[0];

  const appendLog = (msg: string) => setLogs((prev) => [...prev, msg]);

  const handleUpload = async () => {
    setErrorMsg(null);
    setLogs([]);
    setProgress(0);

    if (board.protocol !== "stk500v1") {
      setStatus("error");
      setErrorMsg(board.note || "Board bootloader not supported in browser.");
      return;
    }

    try {
      // Request USB serial port FIRST inside the click gesture so the browser
      // ALWAYS shows the permission prompt instead of blocking after await fetch().
      appendLog("Opening browser USB serial port permission dialog...");
      const port = await requestSerialPort();
      appendLog("USB serial port selected.");

      setStatus("compiling");
      appendLog(`Compiling firmware for ${board.label} (${board.fqbn})...`);
      const res = await apiRequest<{
        compile_status: string;
        compiler_output: string;
        hex_content?: string | null;
      }>(`/projects/${projectId}/firmware/compile`, {
        method: "POST",
        body: JSON.stringify({ board_fqbn: board.fqbn }),
      });

      if (res.compile_status !== "passed" || !res.hex_content) {
        throw new Error(
          res.compiler_output?.slice(0, 320) ||
            `Compilation did not produce a flashable HEX image (status: ${res.compile_status}).`
        );
      }

      appendLog("Compilation succeeded! Starting USB flash...");
      setStatus("flashing");
      await flashAvrHex(res.hex_content, board, appendLog, setProgress, port);
      setStatus("done");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Upload failed.";
      setErrorMsg(msg);
      appendLog(`Error: ${msg}`);
      setStatus("error");
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="w-full max-w-lg rounded-xl border border-border-subtle bg-bg-surface shadow-xl overflow-hidden">
        <div className="flex items-center justify-between border-b border-border-subtle bg-bg-elevated px-5 py-3.5">
          <div className="flex items-center gap-2 text-sm font-semibold text-text-primary">
            <Usb className="h-4 w-4 text-accent-primary" />
            Upload Firmware to Hardware
          </div>
          <button
            onClick={onClose}
            disabled={status === "compiling" || status === "flashing"}
            className="rounded p-1 text-text-secondary hover:bg-bg-surface disabled:opacity-40"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="p-5 space-y-4">
          {!supported ? (
            <div className="rounded-lg border border-status-warn/30 bg-status-warn/10 p-4 text-xs text-status-warn flex items-start gap-2.5">
              <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
              <div className="space-y-1">
                <div className="font-semibold">Desktop browser required</div>
                <p className="text-text-secondary">
                  Direct USB flashing uses the Web Serial API, which is only supported on desktop
                  Chromium browsers (Chrome, Edge, or Brave). On mobile or Firefox/Safari, download
                  the <code>.ino</code> file and upload via Arduino IDE.
                </p>
              </div>
            </div>
          ) : (
            <>
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-text-secondary">
                  Select Target Arduino Board
                </label>
                <div className="grid grid-cols-1 gap-2">
                  {FLASH_BOARDS.map((b) => (
                    <button
                      key={b.id}
                      type="button"
                      disabled={status === "compiling" || status === "flashing"}
                      onClick={() => setSelectedId(b.id)}
                      className={`flex items-center justify-between rounded-lg border px-3.5 py-2.5 text-left text-xs transition-colors ${
                        selectedId === b.id
                          ? "border-accent-primary bg-accent-soft text-text-primary"
                          : "border-border-subtle bg-bg-surface hover:border-border-strong text-text-secondary"
                      }`}
                    >
                      <span className="inline-flex items-center gap-2 font-medium">
                        <Cpu className="h-3.5 w-3.5 text-accent-primary" />
                        {b.label}
                      </span>
                      <span className="font-mono text-[10px] text-text-muted">
                        {b.baudRate} baud
                      </span>
                    </button>
                  ))}
                </div>
                {board.note && (
                  <p className="text-[11px] text-status-warn pt-1">{board.note}</p>
                )}
              </div>

              {(status === "compiling" || status === "flashing" || status === "done") && (
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-text-primary inline-flex items-center gap-1.5">
                      {status === "done" ? (
                        <CheckCircle2 className="h-3.5 w-3.5 text-status-pass" />
                      ) : (
                        <Loader2 className="h-3.5 w-3.5 text-accent-primary animate-spin" />
                      )}
                      {status === "compiling"
                        ? "Compiling .hex..."
                        : status === "flashing"
                        ? `Flashing... ${progress}%`
                        : "Upload complete!"}
                    </span>
                    <span className="font-mono text-text-muted">{progress}%</span>
                  </div>
                  <div className="h-1.5 w-full rounded-full bg-bg-elevated overflow-hidden">
                    <div
                      className={`h-full transition-all duration-200 ${
                        status === "done" ? "bg-status-pass" : "bg-accent-primary"
                      }`}
                      style={{ width: `${status === "compiling" ? 15 : progress}%` }}
                    />
                  </div>
                </div>
              )}

              {errorMsg && (
                <div className="rounded-lg border border-status-err/30 bg-status-err/10 p-3 text-xs font-mono text-status-err whitespace-pre-wrap max-h-28 overflow-auto">
                  {errorMsg}
                </div>
              )}

              {logs.length > 0 && (
                <pre className="rounded-lg border border-border-subtle bg-bg-base p-3 font-mono text-[11px] text-text-secondary max-h-36 overflow-auto whitespace-pre-wrap">
                  {logs.join("\n")}
                </pre>
              )}
            </>
          )}
        </div>

        <div className="flex items-center justify-end gap-2 border-t border-border-subtle bg-bg-elevated px-5 py-3">
          <Button
            variant="secondary"
            size="sm"
            onClick={onClose}
            disabled={status === "compiling" || status === "flashing"}
          >
            Close
          </Button>
          {supported && (
            <Button
              variant="primary"
              size="sm"
              disabled={
                status === "compiling" ||
                status === "flashing" ||
                board.protocol !== "stk500v1"
              }
              onClick={handleUpload}
            >
              <Usb className="h-3.5 w-3.5" />
              {status === "compiling"
                ? "Compiling..."
                : status === "flashing"
                ? "Flashing..."
                : "Select Port & Upload"}
            </Button>
          )}
        </div>
      </div>
    </div>
  );
};
