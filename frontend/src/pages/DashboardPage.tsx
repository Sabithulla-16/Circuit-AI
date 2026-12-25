import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Search, Trash2, ArrowUpRight, CircuitBoard } from "lucide-react";
import { AppLayout } from "@/components/layout/AppLayout";
import { apiRequest } from "@/lib/api";
import type { ProjectSummary } from "@/types";
import { Badge, Button, EmptyState, Input } from "@/components/ui/primitives";
import { formatRelativeDate } from "@/lib/utils";

const TEMPLATES = [
  {
    name: "Automatic Streetlight",
    board: "arduino_uno_r3",
    boardLabel: "Uno R3",
    prompt:
      "Create an automatic streetlight system using Arduino Uno and an LDR. Turn on an LED when the surrounding environment becomes dark.",
  },
  {
    name: "Smart Irrigation System",
    board: "arduino_uno_r3",
    boardLabel: "Uno R3",
    prompt:
      "Create an automatic irrigation system using Arduino Uno. Monitor soil moisture and automatically turn on a water pump when the soil becomes dry. Show the moisture level on an LCD and provide manual control.",
  },
  {
    name: "Climate Monitor (DHT22 + OLED)",
    board: "arduino_nano_classic",
    boardLabel: "Nano",
    prompt:
      "Build a temperature and humidity monitor using Arduino Nano, DHT22 sensor, and an OLED SSD1306 display with a buzzer alert.",
  },
  {
    name: "Parking Distance Sensor",
    board: "arduino_uno_r3",
    boardLabel: "Uno R3",
    prompt:
      "Build an ultrasonic distance monitor using Arduino Uno and HC-SR04 with an OLED display and active buzzer warning when an object is close.",
  },
  {
    name: "IR Obstacle Gate with Servo",
    board: "arduino_uno_r3",
    boardLabel: "Uno R3",
    prompt:
      "Create an automatic barrier gate using Arduino Uno, an IR obstacle sensor, and an SG90 servo motor with a status LED indicator.",
  },
  {
    name: "Bluetooth Relay Controller",
    board: "arduino_uno_r3",
    boardLabel: "Uno R3",
    prompt:
      "Design a wireless appliance controller using Arduino Uno, HC-05 Bluetooth module, a 5V relay module, and a manual override push button.",
  },
  {
    name: "Dual-Motor Robot Driver",
    board: "arduino_mega_2560",
    boardLabel: "Mega 2560",
    prompt:
      "Build a DC motor controller using Arduino Mega 2560, L298N motor driver module, DC motor, ultrasonic distance sensor, and status LED.",
  },
  {
    name: "Wi-Fi Greenhouse Sensor Node",
    board: "arduino_uno_r3",
    boardLabel: "Uno R3",
    prompt:
      "Create a greenhouse monitor using Arduino Uno, DHT11 temperature sensor, soil moisture sensor, ESP8266 Wi-Fi module, and an I2C 16x2 LCD.",
  },
];

export const DashboardPage: React.FC = () => {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const navigate = useNavigate();
  const qc = useQueryClient();

  const { data: projects = [], isLoading } = useQuery<ProjectSummary[]>({
    queryKey: ["projects", search, statusFilter],
    queryFn: () => {
      const qs = new URLSearchParams();
      if (search.trim()) qs.set("q", search.trim());
      if (statusFilter !== "all") qs.set("status", statusFilter);
      return apiRequest<ProjectSummary[]>(`/projects?${qs.toString()}`);
    },
  });

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.preventDefault();
    e.stopPropagation();
    if (!window.confirm("Delete this project and all generated artifacts?")) return;
    await apiRequest(`/projects/${id}`, { method: "DELETE" });
    qc.invalidateQueries({ queryKey: ["projects"] });
  };

  return (
    <AppLayout>
      <div className="space-y-8">
        <div className="flex flex-wrap items-end justify-between gap-4 border-b border-border-subtle pb-5">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-text-primary">
              Projects
            </h1>
            <p className="mt-1 text-sm text-text-secondary max-w-[60ch]">
              Open an existing engineering workspace or start a new circuit from a prompt or template.
            </p>
          </div>
          <Link to="/new">
            <Button size="md">
              <Plus className="h-4 w-4" />
              New project
            </Button>
          </Link>
        </div>

        {/* Filter Bar */}
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[220px] max-w-sm">
            <Search className="h-4 w-4 absolute left-3 top-2.5 text-text-muted" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search projects..."
              className="pl-9"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="h-9 rounded-md border border-border-strong bg-bg-surface px-3 text-sm text-text-primary"
          >
            <option value="all">All statuses</option>
            <option value="completed">Completed</option>
            <option value="analyzing">Analyzing</option>
            <option value="generating">Generating</option>
            <option value="failed">Failed</option>
          </select>
        </div>

        {/* Projects Table */}
        {isLoading ? (
          <div className="rounded-md border border-border-subtle bg-bg-surface p-8 text-center text-sm text-text-muted">
            Loading projects...
          </div>
        ) : projects.length === 0 ? (
          <EmptyState
            icon={<CircuitBoard className="h-5 w-5" />}
            title="No hardware projects yet"
            description="Describe a circuit idea or start from one of the ready-to-build templates below."
            action={
              <Link to="/new">
                <Button>
                  <Plus className="h-4 w-4" />
                  Create project
                </Button>
              </Link>
            }
          />
        ) : (
          <div className="rounded-md border border-border-subtle bg-bg-surface overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-border-subtle bg-bg-elevated text-xs text-text-muted">
                <tr>
                  <th className="px-4 py-2.5 font-medium">Project</th>
                  <th className="px-4 py-2.5 font-medium">Board</th>
                  <th className="px-4 py-2.5 font-medium">Status</th>
                  <th className="px-4 py-2.5 font-medium">Rev</th>
                  <th className="px-4 py-2.5 font-medium">Updated</th>
                  <th className="px-4 py-2.5 text-right font-medium">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-subtle">
                {projects.map((p) => (
                  <tr
                    key={p.id}
                    onClick={() => navigate(`/projects/${p.id}`)}
                    className="cursor-pointer hover:bg-bg-elevated/60 transition-colors"
                  >
                    <td className="px-4 py-3">
                      <div className="font-semibold text-text-primary">{p.name}</div>
                      <div className="text-xs text-text-muted line-clamp-1 max-w-lg">{p.original_prompt}</div>
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-text-secondary">
                      {p.board_id.replace(/_/g, " ")}
                    </td>
                    <td className="px-4 py-3">
                      <Badge status={p.status}>{p.status}</Badge>
                    </td>
                    <td className="px-4 py-3 font-mono text-xs tabular-nums text-text-secondary">
                      v{p.current_version}
                    </td>
                    <td className="px-4 py-3 text-xs text-text-muted tabular-nums">
                      {formatRelativeDate(p.updated_at)}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={(e) => {
                            e.stopPropagation();
                            navigate(`/projects/${p.id}`);
                          }}
                        >
                          <ArrowUpRight className="h-3.5 w-3.5" />
                        </Button>
                        <Button variant="ghost" size="sm" onClick={(e) => handleDelete(e, p.id)}>
                          <Trash2 className="h-3.5 w-3.5 text-text-muted hover:text-status-err" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Expanded Project Templates */}
        <section className="space-y-3">
          <div className="flex items-baseline justify-between gap-2">
            <h2 className="text-lg font-semibold tracking-tight text-text-primary">Starter templates</h2>
            <span className="text-xs text-text-muted">{TEMPLATES.length} verified blueprints</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 border border-border-subtle rounded-md overflow-hidden bg-bg-surface divide-y md:divide-y-0 md:divide-x divide-border-subtle">
            {TEMPLATES.map((t, idx) => (
              <button
                key={t.name}
                onClick={() => navigate(`/new?prompt=${encodeURIComponent(t.prompt)}&board=${t.board}`)}
                className={`text-left p-4 hover:bg-bg-elevated transition-colors space-y-2 ${
                  idx >= 4 ? "md:border-t border-border-subtle" : ""
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-text-primary leading-snug">{t.name}</span>
                  <span className="font-mono text-[10px] text-accent-primary shrink-0">{t.boardLabel}</span>
                </div>
                <p className="text-xs text-text-secondary line-clamp-3 leading-relaxed">{t.prompt}</p>
              </button>
            ))}
          </div>
        </section>
      </div>
    </AppLayout>
  );
};
