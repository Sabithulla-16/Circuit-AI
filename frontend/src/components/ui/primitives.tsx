import React from "react";
import { cn, statusBadgeTone } from "@/lib/utils";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost" | "danger";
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
      "bg-accent-primary text-white hover:bg-accent-hover border border-accent-primary font-medium",
    secondary:
      "bg-bg-elevated text-text-primary hover:bg-bg-hover border border-border-strong font-medium",
    ghost:
      "bg-transparent text-text-secondary hover:text-text-primary hover:bg-bg-hover border border-transparent",
    danger:
      "bg-status-err/10 text-status-err hover:bg-status-err/20 border border-status-err/30 font-medium",
  };
  const sizes = {
    sm: "h-8 px-3 text-xs gap-1.5",
    md: "h-9 px-4 text-sm gap-2",
    lg: "h-11 px-5 text-sm gap-2",
  };
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed whitespace-nowrap",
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
      "inline-flex items-center gap-1 rounded px-2 py-0.5 text-[11px] font-medium uppercase tracking-wide border tabular-nums",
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
      "h-9 w-full rounded-md border border-border-strong bg-bg-surface px-3 text-sm text-text-primary placeholder:text-text-muted focus:border-accent-primary focus:outline-none",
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
      "w-full rounded-md border border-border-strong bg-bg-surface px-3.5 py-2.5 text-sm text-text-primary placeholder:text-text-muted focus:border-accent-primary focus:outline-none resize-y",
      className
    )}
    {...props}
  />
);

export const EmptyState: React.FC<{
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ icon, title, description, action }) => (
  <div className="flex flex-col items-center justify-center rounded-md border border-dashed border-border-strong bg-bg-surface px-6 py-12 text-center">
    <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-md border border-border-subtle bg-bg-elevated text-text-muted">
      {icon}
    </div>
    <h3 className="text-sm font-semibold text-text-primary">{title}</h3>
    <p className="mt-1 max-w-md text-sm text-text-muted">{description}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);
