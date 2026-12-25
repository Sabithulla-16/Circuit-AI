import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ExternalLink, Search } from "lucide-react";
import { GlobalLayout } from "@/components/layout/GlobalLayout";
import { apiRequest } from "@/lib/api";
import { Badge, Card, ErrorBanner, Input, LoadingState } from "@/components/ui/primitives";

interface CatalogueComponent {
  id: string;
  name: string;
  category: string;
  manufacturer: string;
  model_number: string;
  description: string;
  nominal_voltage: number;
  typical_current_ma: number;
  interface_type: string;
  simulation_support: string;
  verification_status: string;
  datasheet_url?: string | null;
}

const CATEGORIES = [
  { id: "all", label: "All" },
  { id: "sensor", label: "Sensors" },
  { id: "actuator", label: "Actuators" },
  { id: "display", label: "Displays" },
  { id: "communication", label: "Communication" },
  { id: "control", label: "Controls" },
  { id: "passive", label: "Passive" },
];

export const ComponentsPage: React.FC = () => {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("all");

  const { data: items = [], isLoading, error } = useQuery<CatalogueComponent[]>({
    queryKey: ["components", category, search],
    queryFn: () => {
      const qs = new URLSearchParams();
      if (category !== "all") qs.set("category", category);
      if (search.trim()) qs.set("q", search.trim());
      return apiRequest<CatalogueComponent[]>(`/components?${qs.toString()}`);
    },
  });

  return (
    <GlobalLayout breadcrumb="Hardware Catalogue">
      <div className="space-y-6">
        <div>
          <h1 className="text-[28px] font-semibold tracking-tight text-text-primary">
            Hardware Catalogue
          </h1>
          <p className="mt-1 text-sm text-text-secondary">
            Verified component specifications, electrical ratings, and SPICE model availability.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[240px] max-w-md">
            <Search className="h-4 w-4 absolute left-3 top-2.5 text-text-muted" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search components, models, or specifications..."
              className="pl-9"
            />
          </div>
          <div className="flex flex-wrap gap-1.5">
            {CATEGORIES.map((c) => (
              <button
                key={c.id}
                onClick={() => setCategory(c.id)}
                className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                  category === c.id
                    ? "border-accent-primary bg-accent-soft text-accent-primary"
                    : "border-border-subtle bg-bg-surface text-text-secondary hover:bg-bg-elevated"
                }`}
              >
                {c.label}
              </button>
            ))}
          </div>
        </div>

        {error && (
          <ErrorBanner
            message={error instanceof Error ? error.message : "Failed to load component catalogue."}
          />
        )}

        {isLoading ? (
          <LoadingState label="Loading verified catalogue..." />
        ) : (
          <Card className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-border-subtle bg-bg-elevated text-text-secondary">
                <tr>
                  <th className="px-4 py-3 font-medium">Component</th>
                  <th className="px-4 py-3 font-medium">Category</th>
                  <th className="px-4 py-3 font-medium">Ratings</th>
                  <th className="px-4 py-3 font-medium">Interface</th>
                  <th className="px-4 py-3 font-medium">SPICE Model</th>
                  <th className="px-4 py-3 font-medium">Datasheet</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-subtle">
                {items.map((c) => (
                  <tr key={c.id} className="hover:bg-bg-elevated/50">
                    <td className="px-4 py-3">
                      <div className="text-sm font-semibold text-text-primary">{c.name}</div>
                      <div className="text-text-secondary font-mono">
                        {c.manufacturer} · {c.model_number}
                      </div>
                    </td>
                    <td className="px-4 py-3 capitalize text-text-secondary">{c.category}</td>
                    <td className="px-4 py-3 font-mono tabular-nums text-text-primary">
                      {c.nominal_voltage}V · ~{c.typical_current_ma} mA
                    </td>
                    <td className="px-4 py-3 font-mono text-text-secondary">{c.interface_type}</td>
                    <td className="px-4 py-3">
                      <Badge status={c.simulation_support}>{c.simulation_support}</Badge>
                    </td>
                    <td className="px-4 py-3">
                      {c.datasheet_url ? (
                        <a
                          href={c.datasheet_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-accent-primary hover:underline"
                        >
                          PDF <ExternalLink className="h-3 w-3" />
                        </a>
                      ) : (
                        <span className="text-text-muted">Not specified</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        )}
      </div>
    </GlobalLayout>
  );
};
