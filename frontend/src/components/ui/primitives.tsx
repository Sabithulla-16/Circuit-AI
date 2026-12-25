import React from "react";
import { AlertCircle, X } from "lucide-react";
import { cn, statusBadgeTone } from "@/lib/utils";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost" | "danger" | "ai";
  size?: "sm" | "md" | "lg";
}

export const Button: React.FC<ButtonProps> = ({
  variant = "primary",
  size = "md",
  className,
  ...props
}) => {
  const variants = {
    primary:
      "bg-accent-primary text-white hover:bg-accent-hover border border-accent-primary font-medium shadow-xs",
    secondary:
      "bg-bg-surface text-text-primary hover:bg-bg-elevated border border-border-strong font-medium",
    ghost:
      "bg-transparent text-text-secondary hover:text-text-primary hover:bg-bg-elevated border border-transparent",
    danger:
      "bg-status-err/10 text-status-err hover:bg-status-err/20 border border-status-err/30 font-medium",
    ai:
      "bg-accent-copper/10 text-accent-copper hover:bg-accent-copper/20 border border-accent-copper/30 font-medium",
  };
  const sizes = {
    sm: "h-8 px-3 text-xs gap-1.5",
    md: "h-9 px-4 text-sm gap-2",
    lg: "h-11 px-5 text-sm gap-2",
  };
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed whitespace-nowrap",
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    />
  );
};

export const Badge: React.FC<{ status?: string; children: React.ReactNode; className?: string }> = ({
  status,
  children,
  className,
}) => (
  <span
    className={cn(
      "inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-medium border tabular-nums",
      status ? statusBadgeTone(status) : "border-border-subtle bg-bg-elevated text-text-secondary",
      className
    )}
  >
    {children}
  </span>
);

export const Input: React.FC<React.InputHTMLAttributes<HTMLInputElement>> = ({ className, ...props }) => (
  <input
    className={cn(
      "h-9 w-full rounded-lg border border-border-strong bg-bg-surface px-3 text-sm text-text-primary placeholder:text-text-muted focus:border-accent-primary focus:outline-none",
      className
    )}
    {...props}
  />
);

export const Textarea: React.FC<React.TextareaHTMLAttributes<HTMLTextAreaElement>> = ({
  className,
  ...props
}) => (
  <textarea
    className={cn(
      "w-full rounded-lg border border-border-strong bg-bg-surface px-3.5 py-2.5 text-sm text-text-primary placeholder:text-text-muted focus:border-accent-primary focus:outline-none resize-y",
      className
    )}
    {...props}
  />
);

export const Card: React.FC<{ children: React.ReactNode; className?: string }> = ({
  children,
  className,
}) => (
  <div className={cn("rounded-xl border border-border-subtle bg-bg-surface", className)}>
    {children}
  </div>
);

export const EmptyState: React.FC<{
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ icon, title, description, action }) => (
  <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-border-strong bg-bg-surface px-6 py-12 text-center">
    <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-lg border border-border-subtle bg-bg-elevated text-text-muted">
      {icon}
    </div>
    <h3 className="text-sm font-semibold text-text-primary">{title}</h3>
    <p className="mt-1 max-w-md text-sm text-text-secondary">{description}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export const ErrorBanner: React.FC<{ message: string; onDismiss?: () => void; className?: string }> = ({
  message,
  onDismiss,
  className,
}) => (
  <div
    role="alert"
    className={cn(
      "flex items-start gap-2.5 rounded-lg border border-status-err/30 bg-status-err/10 px-3.5 py-2.5 text-xs text-status-err",
      className
    )}
  >
    <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
    <span className="flex-1 leading-relaxed">{message}</span>
    {onDismiss && (
      <button onClick={onDismiss} className="rounded p-0.5 hover:bg-status-err/15" aria-label="Dismiss error">
        <X className="h-3.5 w-3.5" />
      </button>
    )}
  </div>
);

export const LoadingState: React.FC<{ label?: string }> = ({ label = "Loading..." }) => (
  <div className="rounded-xl border border-border-subtle bg-bg-surface p-10 text-center text-sm text-text-secondary">
    {label}
  </div>
);
