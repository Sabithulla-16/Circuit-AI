import React, { useEffect } from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, Info, X } from "lucide-react";
import { useToastStore } from "@/stores/toastStore";
import { Button } from "@/components/ui/primitives";
import { cn } from "@/lib/utils";

const TONE = {
  success: "border-status-pass/35 bg-bg-surface text-text-primary",
  error: "border-status-err/40 bg-bg-surface text-text-primary",
  warning: "border-status-warn/40 bg-bg-surface text-text-primary",
  info: "border-accent-primary/35 bg-bg-surface text-text-primary",
};

const ICONS = {
  success: <CheckCircle2 className="h-4 w-4 text-status-pass shrink-0 mt-0.5" />,
  error: <AlertCircle className="h-4 w-4 text-status-err shrink-0 mt-0.5" />,
  warning: <AlertTriangle className="h-4 w-4 text-status-warn shrink-0 mt-0.5" />,
  info: <Info className="h-4 w-4 text-accent-primary shrink-0 mt-0.5" />,
};

export const Toaster: React.FC = () => {
  const toasts = useToastStore((s) => s.toasts);
  const dismiss = useToastStore((s) => s.dismiss);

  if (toasts.length === 0) return null;

  return (
    <div
      aria-live="polite"
      className="fixed bottom-4 right-4 z-[100] flex flex-col gap-2 w-[340px] max-w-[calc(100vw-2rem)] no-print"
    >
      {toasts.map((t) => (
        <div
          key={t.id}
          role="status"
          className={cn(
            "flex items-start gap-2.5 rounded-xl border px-3.5 py-3 text-xs shadow-lg",
            TONE[t.type]
          )}
        >
          {ICONS[t.type]}
          <span className="flex-1 leading-relaxed">{t.message}</span>
          <button
            onClick={() => dismiss(t.id)}
            className="rounded p-0.5 text-text-muted hover:text-text-primary hover:bg-bg-elevated"
            aria-label="Dismiss notification"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      ))}
    </div>
  );
};

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  cancelLabel?: string;
  destructive?: boolean;
  loading?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export const ConfirmDialog: React.FC<ConfirmDialogProps> = ({
  open,
  title,
  description,
  confirmLabel = "Confirm",
  cancelLabel = "Cancel",
  destructive = false,
  loading = false,
  onConfirm,
  onCancel,
}) => {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onCancel();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onCancel]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-[110] flex items-center justify-center p-4 no-print">
      <div className="fixed inset-0 bg-black/35" onClick={onCancel} />
      <div
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="confirm-dialog-title"
        className="relative z-10 w-full max-w-md rounded-xl border border-border-strong bg-bg-surface p-5 shadow-xl space-y-4"
      >
        <div className="space-y-1.5">
          <h3 id="confirm-dialog-title" className="text-base font-semibold text-text-primary">
            {title}
          </h3>
          <p className="text-sm text-text-secondary leading-relaxed">{description}</p>
        </div>
        <div className="flex items-center justify-end gap-2 pt-2">
          <Button variant="secondary" size="sm" onClick={onCancel} disabled={loading}>
            {cancelLabel}
          </Button>
          <Button
            variant={destructive ? "danger" : "primary"}
            size="sm"
            onClick={onConfirm}
            disabled={loading}
          >
            {loading ? "Working..." : confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  );
};
