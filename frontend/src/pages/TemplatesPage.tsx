import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { GlobalLayout } from "@/components/layout/GlobalLayout";
import { PROJECT_TEMPLATES } from "@/data/templates";
import { Badge, Button, Card } from "@/components/ui/primitives";

const CATEGORIES = ["All Templates", "IoT", "Robotics", "Home Automation", "Sensor Systems", "Industrial Automation"];

export const TemplatesPage: React.FC = () => {
  const [category, setCategory] = useState("All Templates");
  const navigate = useNavigate();

  const featured = PROJECT_TEMPLATES.find((t) => t.featured) || PROJECT_TEMPLATES[0];
  const filtered = PROJECT_TEMPLATES.filter(
    (t) => category === "All Templates" || t.category === category
  );

  const useTemplate = (prompt: string, board: string, name: string) => {
    navigate(
      `/new?prompt=${encodeURIComponent(prompt)}&board=${board}&name=${encodeURIComponent(name)}`
    );
  };

  return (
    <GlobalLayout breadcrumb="Templates">
      <div className="space-y-6">
        <div>
          <h1 className="text-[28px] font-semibold tracking-tight text-text-primary">
            Templates Library
          </h1>
          <p className="mt-1 text-sm text-text-secondary">
            Start from a verified engineering blueprint and customize requirements before generating.
          </p>
        </div>

        {/* Featured Template */}
        <Card className="p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-2 max-w-2xl">
            <div className="flex flex-wrap items-center gap-2">
              <Badge status="completed">Featured</Badge>
              <Badge>{featured.boardLabel}</Badge>
              <Badge>{featured.category}</Badge>
              <Badge>{featured.difficulty}</Badge>
            </div>
            <h2 className="text-xl font-semibold text-text-primary">{featured.name}</h2>
            <p className="text-sm text-text-secondary leading-relaxed">{featured.description}</p>
            <div className="flex flex-wrap gap-1.5 pt-1">
              {featured.components.map((c) => (
                <span
                  key={c}
                  className="rounded-md border border-border-subtle bg-bg-elevated px-2 py-0.5 text-[11px] text-text-secondary"
                >
                  {c}
                </span>
              ))}
            </div>
          </div>
          <Button
            size="lg"
            onClick={() => useTemplate(featured.prompt, featured.board, featured.name)}
            className="shrink-0"
          >
            Use Template
            <ArrowRight className="h-4 w-4" />
          </Button>
        </Card>

        {/* Category Filters */}
        <div className="flex flex-wrap gap-2">
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              onClick={() => setCategory(cat)}
              className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                category === cat
                  ? "border-accent-primary bg-accent-soft text-accent-primary"
                  : "border-border-subtle bg-bg-surface text-text-secondary hover:bg-bg-elevated"
              }`}
            >
              {cat}
            </button>
          ))}
        </div>

        {/* Template Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filtered.map((t) => (
            <Card key={t.id} className="p-5 flex flex-col justify-between gap-4">
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <h3 className="text-base font-semibold text-text-primary">{t.name}</h3>
                  <Badge>{t.difficulty}</Badge>
                </div>
                <div className="text-xs font-mono text-accent-primary">{t.boardLabel} · {t.category}</div>
                <p className="text-xs text-text-secondary leading-relaxed">{t.description}</p>
                <div className="flex flex-wrap gap-1 pt-1">
                  {t.components.map((c) => (
                    <span
                      key={c}
                      className="rounded border border-border-subtle bg-bg-elevated px-1.5 py-0.5 text-[10.5px] text-text-secondary"
                    >
                      {c}
                    </span>
                  ))}
                </div>
              </div>
              <Button
                variant="secondary"
                size="sm"
                className="w-full"
                onClick={() => useTemplate(t.prompt, t.board, t.name)}
              >
                Use Template
              </Button>
            </Card>
          ))}
        </div>
      </div>
    </GlobalLayout>
  );
};
