import React, { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowUpRight,
  CircuitBoard,
  Plus,
  Search,
  Sparkles,
  Trash2,
} from "lucide-react";
import { GlobalLayout } from "@/components/layout/GlobalLayout";
import { PROJECT_TEMPLATES } from "@/data/templates";
import { apiRequest } from "@/lib/api";
import { ConfirmDialog } from "@/components/ui/Notifications";
import { toast } from "@/stores/toastStore";
import type { ProjectSummary } from "@/types";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorBanner,
  Input,
  LoadingState,
} from "@/components/ui/primitives";
import { formatRelativeDate } from "@/lib/utils";

const BOARDS = [
  { id: "arduino_uno_r3", label: "Arduino Uno R3" },
  { id: "arduino_nano_classic", label: "Arduino Nano Classic" },
  { id: "arduino_mega_2560", label: "Arduino Mega 2560" },
  { id: "arduino_leonardo", label: "Arduino Leonardo" },
];

export const DashboardPage: React.FC<{ projectsOnly?: boolean }> = ({ projectsOnly = false }) => {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [quickPrompt, setQuickPrompt] = useState("");
  const [quickBoard, setQuickBoard] = useState("arduino_uno_r3");
  const [quickLoading, setQuickLoading] = useState(false);
  const quickInputRef = useRef<HTMLTextAreaElement | null>(null);

  useEffect(() => {
    const el = quickInputRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${el.scrollHeight}px`;
  }, [quickPrompt]);
  const [actionError, setActionError] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<ProjectSummary | null>(null);
  const [deleting, setDeleting] = useState(false);
  const navigate = useNavigate();
  const qc = useQueryClient();

  const {
    data: projects = [],
    isLoading,
    error,
  } = useQuery<ProjectSummary[]>({
    queryKey: ["projects", search, statusFilter],
    queryFn: () => {
      const qs = new URLSearchParams();
      if (search.trim()) qs.set("q", search.trim());
      if (statusFilter !== "all") qs.set("status", statusFilter);
      return apiRequest<ProjectSummary[]>(`/projects?${qs.toString()}`);
    },
  });

  const stats = {
    total: projects.length,
    completed: projects.filter((p) => p.status === "completed").length,
    inProgress: projects.filter((p) =>
      ["analyzing", "planning", "validating", "generating", "compiling", "simulating"].includes(p.status)
    ).length,
    attention: projects.filter((p) => p.status === "failed" || p.status === "awaiting_clarification").length,
  };

  const handleQuickCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (quickPrompt.trim().length < 10) {
      setActionError("Describe your project in at least 10 characters.");
      return;
    }
    setActionError(null);
    setQuickLoading(true);
    try {
      const proj = await apiRequest<ProjectSummary>("/projects", {
        method: "POST",
        body: JSON.stringify({
          prompt: quickPrompt.trim(),
          platform: "arduino",
          board_id: quickBoard,
          auto_generate: true,
        }),
      });
      navigate(`/projects/${proj.id}/overview`);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to create project.");
    } finally {
      setQuickLoading(false);
    }
  };

  const handleDelete = (e: React.MouseEvent, proj: ProjectSummary) => {
    e.preventDefault();
    e.stopPropagation();
    setDeleteTarget(proj);
  };

  const confirmDelete = async () => {
    if (!deleteTarget) return;
    setActionError(null);
    setDeleting(true);
    try {
      await apiRequest(`/projects/${deleteTarget.id}`, { method: "DELETE" });
      qc.invalidateQueries({ queryKey: ["projects"] });
      toast.success(`Deleted "${deleteTarget.name}"`);
      setDeleteTarget(null);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to delete project.";
      setActionError(msg);
      toast.error(msg);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <GlobalLayout
      breadcrumb={projectsOnly ? "My Projects" : "Dashboard"}
      headerActions={
        <Link to="/new">
          <Button size="sm">
            <Plus className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Create New Project</span>
          </Button>
        </Link>
      }
    >
      <div className="space-y-6">
        {actionError && (
          <ErrorBanner message={actionError} onDismiss={() => setActionError(null)} />
        )}
        {error && (
          <ErrorBanner
            message={error instanceof Error ? error.message : "Failed to load projects."}
          />
        )}

        {!projectsOnly && (
          <>
            {/* Welcome Section */}
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div>
                <h1 className="text-[28px] font-semibold tracking-tight text-text-primary leading-tight">
                  Build your next hardware project.
                </h1>
                <p className="mt-1 text-sm text-text-secondary max-w-2xl">
                  Transform your ideas into validated circuits, firmware, and simulation-ready engineering projects.
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Link to="/templates">
                  <Button variant="secondary">Explore Templates</Button>
                </Link>
                <Link to="/new">
                  <Button>
                    <Plus className="h-4 w-4" />
                    Create New Project
                  </Button>
                </Link>
              </div>
            </div>

            {/* AI Quick Create Composer */}
            <Card className="p-5">
              <form onSubmit={handleQuickCreate} className="space-y-3">
                <div className="flex items-center gap-2 text-xs font-semibold text-accent-copper">
                  <Sparkles className="h-3.5 w-3.5" />
                  AI Quick Create
                </div>
                <div className="flex flex-col md:flex-row md:items-end gap-3">
                  <textarea
                    ref={quickInputRef}
                    rows={1}
                    value={quickPrompt}
                    onChange={(e) => setQuickPrompt(e.target.value)}
                    placeholder="Describe the electronics project you want to build..."
                    className="min-h-[44px] w-full md:flex-1 shrink-0 resize-none overflow-hidden rounded-lg border border-border-strong bg-bg-surface px-3.5 py-2.5 text-sm leading-relaxed text-text-primary placeholder:text-text-muted focus:border-accent-primary focus:outline-none"
                  />
                  <select
                    value={quickBoard}
                    onChange={(e) => setQuickBoard(e.target.value)}
                    className="h-11 w-full md:w-auto shrink-0 rounded-lg border border-border-strong bg-bg-surface px-3 text-sm text-text-primary"
                  >
                    {BOARDS.map((b) => (
                      <option key={b.id} value={b.id}>
                        {b.label}
                      </option>
                    ))}
                  </select>
                  <Button type="submit" size="lg" disabled={quickLoading} className="w-full md:w-auto shrink-0">
                    {quickLoading ? "Starting..." : "Generate Project"}
                  </Button>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {PROJECT_TEMPLATES.slice(0, 3).map((t) => (
                    <button
                      key={t.id}
                      type="button"
                      onClick={() => {
                        setQuickPrompt(t.prompt);
                        setQuickBoard(t.board);
                      }}
                      className="rounded-md border border-border-subtle bg-bg-elevated px-2.5 py-1 text-[11px] text-text-secondary hover:text-accent-primary hover:border-accent-primary/40 transition-colors"
                    >
                      {t.name}
                    </button>
                  ))}
                </div>
              </form>
            </Card>

            {/* 4 Compact Project Stat Cards */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              {[
                { label: "Total Projects", value: stats.total, tone: "text-text-primary" },
                { label: "Completed", value: stats.completed, tone: "text-status-pass" },
                { label: "In Progress", value: stats.inProgress, tone: "text-accent-primary" },
                { label: "Needs Attention", value: stats.attention, tone: "text-status-warn" },
              ].map((s) => (
                <Card key={s.label} className="p-4">
                  <div className="text-xs font-medium text-text-secondary">{s.label}</div>
                  <div className={`mt-1 text-2xl font-semibold tabular-nums ${s.tone}`}>{s.value}</div>
                </Card>
              ))}
            </div>
          </>
        )}

        {projectsOnly && (
          <div>
            <h1 className="text-[28px] font-semibold tracking-tight text-text-primary">My Projects</h1>
            <p className="mt-1 text-sm text-text-secondary">
              All generated hardware workspaces saved to your account.
            </p>
          </div>
        )}

        {/* Recent Projects Table */}
        <section className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-lg font-semibold text-text-primary">
              {projectsOnly ? "All Projects" : "Recent Projects"}
            </h2>
            <div className="flex flex-wrap items-center gap-2 w-full sm:w-auto">
              <div className="relative flex-1 sm:flex-none">
                <Search className="h-3.5 w-3.5 absolute left-3 top-2.5 text-text-muted" />
                <Input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search projects..."
                  className="pl-8 h-8 w-full sm:w-52 text-xs"
                />
              </div>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="h-8 rounded-lg border border-border-strong bg-bg-surface px-2.5 text-xs text-text-primary"
              >
                <option value="all">All statuses</option>
                <option value="completed">Completed</option>
                <option value="analyzing">Analyzing</option>
                <option value="failed">Failed</option>
              </select>
            </div>
          </div>

          {isLoading ? (
            <LoadingState label="Loading projects..." />
          ) : projects.length === 0 ? (
            <EmptyState
              icon={<CircuitBoard className="h-5 w-5" />}
              title="No hardware projects yet"
              description="Use AI Quick Create above or choose a verified starter template below."
              action={
                <Link to="/new">
                  <Button>
                    <Plus className="h-4 w-4" />
                    Create New Project
                  </Button>
                </Link>
              }
            />
          ) : (
            <Card className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-border-subtle bg-bg-elevated text-xs text-text-secondary">
                  <tr>
                    <th className="px-4 py-3 font-medium">Project Name</th>
                    <th className="px-4 py-3 font-medium">Hardware Board</th>
                    <th className="px-4 py-3 font-medium">Last Modified</th>
                    <th className="px-4 py-3 font-medium">Status</th>
                    <th className="px-4 py-3 font-medium">Rev</th>
                    <th className="px-4 py-3 text-right font-medium">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border-subtle">
                  {projects.map((p) => (
                    <tr
                      key={p.id}
                      onClick={() => navigate(`/projects/${p.id}/overview`)}
                      className="cursor-pointer hover:bg-bg-elevated/60 transition-colors"
                    >
                      <td className="px-4 py-3">
                        <div className="font-semibold text-text-primary">{p.name}</div>
                        <div className="text-xs text-text-secondary line-clamp-1 max-w-md">
                          {p.original_prompt}
                        </div>
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-text-secondary">
                        {p.board_id.replace(/_/g, " ")}
                      </td>
                      <td className="px-4 py-3 text-xs text-text-secondary tabular-nums">
                        {formatRelativeDate(p.updated_at)}
                      </td>
                      <td className="px-4 py-3">
                        <Badge status={p.status}>{p.status}</Badge>
                      </td>
                      <td className="px-4 py-3 font-mono text-xs tabular-nums text-text-secondary">
                        v{p.current_version}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <div className="inline-flex items-center gap-1">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={(e) => {
                              e.stopPropagation();
                              navigate(`/projects/${p.id}/overview`);
                            }}
                          >
                            <ArrowUpRight className="h-3.5 w-3.5" />
                          </Button>
                          <Button variant="ghost" size="sm" onClick={(e) => handleDelete(e, p)}>
                            <Trash2 className="h-3.5 w-3.5 text-text-muted hover:text-status-err" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
          )}
        </section>

        {/* Starter Templates Grid (Dashboard only) */}
        {!projectsOnly && (
          <section className="space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-text-primary">Starter Templates</h2>
              <Link to="/templates" className="text-xs font-medium text-accent-primary hover:underline">
                View all templates
              </Link>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {PROJECT_TEMPLATES.map((t) => (
                <button
                  key={t.id}
                  onClick={() =>
                    navigate(`/new?prompt=${encodeURIComponent(t.prompt)}&board=${t.board}&name=${encodeURIComponent(t.name)}`)
                  }
                  className="text-left rounded-xl border border-border-subtle bg-bg-surface p-4 hover:border-accent-primary/50 hover:shadow-xs transition-all space-y-2"
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-sm font-semibold text-text-primary">{t.name}</span>
                    <Badge>{t.difficulty}</Badge>
                  </div>
                  <p className="text-xs text-text-secondary line-clamp-2 leading-relaxed">
                    {t.description}
                  </p>
                  <div className="text-[11px] font-mono text-text-muted pt-1">{t.boardLabel}</div>
                </button>
              ))}
            </div>
          </section>
        )}
      </div>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete project?"
        description={
          deleteTarget
            ? `Permanently delete "${deleteTarget.name}" and all generated schematics, firmware, simulations, and exports?`
            : ""
        }
        confirmLabel="Delete project"
        destructive
        loading={deleting}
        onConfirm={confirmDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </GlobalLayout>
  );
};
