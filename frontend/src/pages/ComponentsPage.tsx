import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ExternalLink, Search } from "lucide-react";
import { AppLayout } from "@/components/layout/AppLayout";
import { apiRequest } from "@/lib/api";
import { Badge, Input } from "@/components/ui/primitives";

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

export const ComponentsPage: React.FC = () => {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("all");

  const { data: items = [], isLoading } = useQuery<CatalogueComponent[]>({
    queryKey: ["components", category, search],
    queryFn: () => {
      const qs = new URLSearchParams();
      if (category !== "all") qs.set("category", category);
      if (search.trim()) qs.set("q", search.trim());
      return apiRequest<CatalogueComponent[]>(`/components?${qs.toString()}`);
    },
  });

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="border-b border-border-subtle pb-4">
          <h1 className="text-2xl font-bold tracking-tight text-text-primary">Verified Component Catalogue</h1>
          <p className="mt-1 text-sm text-text-secondary">
            Electrical ratings, interfaces, and SPICE simulation availability used by the deterministic circuit engine.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[220px] max-w-sm">
            <Search className="h-4 w-4 absolute left-3 top-2.5 text-text-muted" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search name or model..."
              className="pl-9"
            />
          </div>
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="h-9 rounded-md border border-border-strong bg-bg-surface px-3 text-sm text-text-primary"
          >
            <option value="all">All categories</option>
            <option value="sensor">Sensors</option>
            <option value="actuator">Actuators</option>
            <option value="display">Displays</option>
            <option value="communication">Communication</option>
            <option value="control">Controls</option>
            <option value="passive">Passives & Discrete</option>
          </select>
        </div>

        <div className="rounded-md border border-border-subtle bg-bg-surface overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border-subtle bg-bg-elevated uppercase tracking-wider text-text-muted">
              <tr>
                <th className="px-4 py-2.5 font-medium">Component</th>
                <th className="px-4 py-2.5 font-medium">Category</th>
                <th className="px-4 py-2.5 font-medium">Ratings</th>
                <th className="px-4 py-2.5 font-medium">Interface</th>
                <th className="px-4 py-2.5 font-medium">SPICE Model</th>
                <th className="px-4 py-2.5 font-medium">Datasheet</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle">
              {isLoading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-text-muted">
                    Loading verified catalogue...
                  </td>
                </tr>
              ) : (
                items.map((c) => (
                  <tr key={c.id} className="hover:bg-bg-elevated/60">
                    <td className="px-4 py-3">
                      <div className="text-sm font-semibold text-text-primary">{c.name}</div>
                      <div className="text-text-muted font-mono">{c.manufacturer} · {c.model_number}</div>
                    </td>
                    <td className="px-4 py-3 uppercase text-[11px] text-text-secondary">{c.category}</td>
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
                        <span className="text-text-muted">—</span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </AppLayout>
  );
};
