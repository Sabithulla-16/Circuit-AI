export function cn(...classes: Array<string | false | null | undefined>): string {
  return classes.filter(Boolean).join(" ");
}

export function formatBytes(bytes: number): string {
  if (bytes === 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const idx = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / Math.pow(1024, idx)).toFixed(idx === 0 ? 0 : 1)} ${units[idx]}`;
}

export function formatIST(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  const formatted = new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  }).format(date);
  return `${formatted.replace(/\bam\b/gi, "AM").replace(/\bpm\b/gi, "PM")} IST`;
}

export function formatRelativeDate(iso: string): string {
  return formatIST(iso);
}

export function statusBadgeTone(status: string): string {
  const s = status.toLowerCase();
  if (["completed", "passed", "verified", "supported"].includes(s)) {
    return "border-status-pass/30 bg-status-pass/10 text-status-pass";
  }
  if (["warning", "partial", "unavailable", "awaiting_clarification", "queued", "not_compiled"].includes(s)) {
    return "border-status-warn/30 bg-status-warn/10 text-status-warn";
  }
  if (["failed", "error", "critical", "unsupported"].includes(s)) {
    return "border-status-err/30 bg-status-err/10 text-status-err";
  }
  return "border-border-strong bg-bg-elevated text-text-secondary";
}
