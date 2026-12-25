import React, { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { ArrowRight, Cpu } from "lucide-react";
import { GlobalLayout } from "@/components/layout/GlobalLayout";
import { apiRequest } from "@/lib/api";
import type { ProjectSummary } from "@/types";
import { Button, Card, ErrorBanner, Input, Textarea } from "@/components/ui/primitives";

const BOARDS = [
  { id: "arduino_uno_r3", name: "Arduino Uno R3", detail: "ATmega328P · 5V · 14D / 6A" },
  { id: "arduino_nano_classic", name: "Arduino Nano Classic", detail: "ATmega328P · 5V · 14D / 8A" },
  { id: "arduino_mega_2560", name: "Arduino Mega 2560", detail: "ATmega2560 · 5V · 54D / 16A" },
  { id: "arduino_leonardo", name: "Arduino Leonardo", detail: "ATmega32U4 · 5V · 20D / 12A" },
];

export const NewProjectPage: React.FC = () => {
  const [params] = useSearchParams();
  const [name, setName] = useState(params.get("name") || "");
  const [prompt, setPrompt] = useState(
    params.get("prompt") ||
      "Create an automatic streetlight system using Arduino Uno and an LDR. Turn on an LED when the surrounding environment becomes dark."
  );
  const [boardId, setBoardId] = useState(params.get("board") || "arduino_uno_r3");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const submitProject = async (autoGenerate: boolean) => {
    if (prompt.trim().length < 10) {
      setError("Describe your electronics project in at least 10 characters.");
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
          auto_generate: autoGenerate,
        }),
      });
      navigate(`/projects/${proj.id}/overview`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create project.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <GlobalLayout breadcrumb="Create New Project">
      <div className="max-w-3xl mx-auto space-y-6">
        <div>
          <h1 className="text-[28px] font-semibold tracking-tight text-text-primary">
            Create New Project
          </h1>
          <p className="mt-1 text-sm text-text-secondary">
            Describe how your circuit should work. We will generate requirements, schematic, wiring diagram,
            BOM, firmware, validation report, and assembly instructions.
          </p>
        </div>

        {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

        <Card className="p-6 space-y-6">
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-text-secondary">Project Name (optional)</label>
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Auto-generated from your prompt if left blank"
            />
          </div>

          <div className="space-y-2">
            <label className="text-xs font-semibold text-text-secondary">Idea Description</label>
            <Textarea
              rows={6}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Describe how your electronics project should work. Mention sensors, outputs, automation logic, and expected behavior..."
            />
          </div>

          <div className="space-y-2">
            <label className="text-xs font-semibold text-text-secondary">Hardware Board</label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {BOARDS.map((b) => (
                <button
                  key={b.id}
                  type="button"
                  onClick={() => setBoardId(b.id)}
                  className={`flex items-start gap-3 rounded-xl border p-3.5 text-left transition-colors ${
                    boardId === b.id
                      ? "border-accent-primary bg-accent-soft"
                      : "border-border-subtle bg-bg-surface hover:border-border-strong"
                  }`}
                >
                  <Cpu
                    className={`h-4 w-4 mt-0.5 ${
                      boardId === b.id ? "text-accent-primary" : "text-text-muted"
                    }`}
                  />
                  <div>
                    <div className="text-sm font-semibold text-text-primary">{b.name}</div>
                    <div className="text-xs font-mono text-text-secondary">{b.detail}</div>
                  </div>
                </button>
              ))}
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-end gap-3 pt-4 border-t border-border-subtle">
            <Button
              type="button"
              variant="secondary"
              disabled={submitting}
              onClick={() => submitProject(false)}
            >
              Save as Draft
            </Button>
            <Button
              type="button"
              size="lg"
              disabled={submitting}
              onClick={() => submitProject(true)}
            >
              {submitting ? "Starting pipeline..." : "Generate Circuit"}
              <ArrowRight className="h-4 w-4" />
            </Button>
          </div>
        </Card>
      </div>
    </GlobalLayout>
  );
};
