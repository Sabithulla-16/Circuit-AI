import React, { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { ArrowRight, Cpu } from "lucide-react";
import { AppLayout } from "@/components/layout/AppLayout";
import { apiRequest } from "@/lib/api";
import type { ProjectSummary } from "@/types";
import { Button, Input, Textarea } from "@/components/ui/primitives";

const BOARDS = [
  { id: "arduino_uno_r3", name: "Arduino Uno R3", detail: "ATmega328P · 5V · 14D / 6A" },
  { id: "arduino_nano_classic", name: "Arduino Nano Classic", detail: "ATmega328P · 5V · 14D / 8A" },
  { id: "arduino_mega_2560", name: "Arduino Mega 2560", detail: "ATmega2560 · 5V · 54D / 16A" },
  { id: "arduino_leonardo", name: "Arduino Leonardo", detail: "ATmega32U4 · 5V · 20D / 12A" },
];

export const NewProjectPage: React.FC = () => {
  const [params] = useSearchParams();
  const [name, setName] = useState("");
  const [prompt, setPrompt] = useState(
    params.get("prompt") ||
      "Create an automatic streetlight system using Arduino Uno and an LDR. Turn on an LED when the surrounding environment becomes dark."
  );
  const [boardId, setBoardId] = useState(params.get("board") || "arduino_uno_r3");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (prompt.trim().length < 10) {
      setError("Please describe your hardware project in at least 10 characters.");
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      const proj = await apiRequest<ProjectSummary>("/projects", {
        method: "POST",
        body: JSON.stringify({
          name: name.trim() || undefined,
          prompt: prompt.trim(),
          platform: "arduino",
          board_id: boardId,
          auto_generate: true,
        }),
      });
      navigate(`/projects/${proj.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create project.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppLayout>
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="border-b border-border-subtle pb-4">
          <h1 className="text-2xl font-bold tracking-tight text-text-primary">Create Hardware Project</h1>
          <p className="mt-1 text-sm text-text-secondary">
            Describe your circuit in natural language. Prompt-to-Circuit AI builds the canonical HPS, schematic,
            wiring graph, BOM, firmware, and validation report.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="space-y-2">
            <label className="text-xs font-semibold uppercase tracking-wide text-text-muted">
              Project Name (Optional)
            </label>
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Auto-generated from your prompt if left blank"
            />
          </div>

          <div className="space-y-2">
            <label className="text-xs font-semibold uppercase tracking-wide text-text-muted">
              Target Board
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {BOARDS.map((b) => (
                <button
                  key={b.id}
                  type="button"
                  onClick={() => setBoardId(b.id)}
                  className={`flex items-start gap-3 rounded-md border p-3.5 text-left transition-colors ${
                    boardId === b.id
                      ? "border-accent-primary bg-accent-soft"
                      : "border-border-subtle bg-bg-surface hover:border-border-strong"
                  }`}
                >
                  <Cpu
                    className={`h-4 w-4 mt-0.5 ${boardId === b.id ? "text-accent-primary" : "text-text-muted"}`}
                  />
                  <div>
                    <div className="text-sm font-semibold text-text-primary">{b.name}</div>
                    <div className="text-xs font-mono text-text-muted">{b.detail}</div>
                  </div>
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <label className="text-xs font-semibold uppercase tracking-wide text-text-muted">
              Hardware Description
            </label>
            <Textarea
              rows={7}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Example: Create an automatic irrigation system using Arduino Uno. Monitor soil moisture and automatically turn on a water pump when the soil becomes dry. Show the moisture level and provide manual control."
              required
            />
          </div>

          {error && (
            <div className="rounded border border-status-err/40 bg-status-err/10 px-3 py-2 text-xs text-status-err">
              {error}
            </div>
          )}

          <div className="flex items-center justify-end gap-3 pt-2 border-t border-border-subtle">
            <Button type="button" variant="secondary" onClick={() => navigate("/dashboard")}>
              Cancel
            </Button>
            <Button type="submit" size="lg" disabled={submitting}>
              {submitting ? "Starting pipeline..." : "Generate Complete Project"}
              <ArrowRight className="h-4 w-4" />
            </Button>
          </div>
        </form>
      </div>
    </AppLayout>
  );
};
