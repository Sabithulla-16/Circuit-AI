import React, { useEffect, useState } from "react";
import { Check, Cpu, Moon, Save, Sun, User, LogOut } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { AppLayout } from "@/components/layout/AppLayout";
import { Button, Input } from "@/components/ui/primitives";
import { apiRequest } from "@/lib/api";
import { useAuthStore } from "@/stores/authStore";
import { useThemeStore } from "@/stores/themeStore";
import type { UserProfile } from "@/types";

const BOARDS = [
  { id: "arduino_uno_r3", label: "Arduino Uno R3" },
  { id: "arduino_nano_classic", label: "Arduino Nano Classic" },
  { id: "arduino_mega_2560", label: "Arduino Mega 2560" },
  { id: "arduino_leonardo", label: "Arduino Leonardo" },
];

export const ProfilePage: React.FC = () => {
  const { user, token, setSession, logout } = useAuthStore();
  const { theme, setTheme } = useThemeStore();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState(user?.full_name || "");
  const [defaultBoard, setDefaultBoard] = useState(
    (user?.preferences?.default_board as string) || "arduino_uno_r3"
  );
  const [defaultSimMs, setDefaultSimMs] = useState(
    Number(user?.preferences?.default_sim_duration_ms || 100)
  );
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      setFullName(user.full_name || "");
      setDefaultBoard((user.preferences?.default_board as string) || "arduino_uno_r3");
      setDefaultSimMs(Number(user.preferences?.default_sim_duration_ms || 100));
    }
  }, [user]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSaved(false);
    setError(null);
    try {
      const updated = await apiRequest<UserProfile>("/profile", {
        method: "PATCH",
        body: JSON.stringify({
          full_name: fullName.trim(),
          preferences: {
            default_board: defaultBoard,
            default_sim_duration_ms: defaultSimMs,
            theme,
          },
        }),
      });
      if (token) setSession(token, updated);
      setSaved(true);
      setTimeout(() => setSaved(false), 2400);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save profile settings.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppLayout>
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="border-b border-border-subtle pb-4">
          <h1 className="text-2xl font-bold tracking-tight text-text-primary">Profile & Settings</h1>
          <p className="mt-1 text-sm text-text-secondary">
            Manage your account details, default hardware preferences, and workspace appearance.
          </p>
        </div>

        <form onSubmit={handleSave} className="space-y-6">
          {/* Account Section */}
          <section className="rounded-md border border-border-subtle bg-bg-surface overflow-hidden">
            <div className="border-b border-border-subtle bg-bg-elevated px-4 py-2.5 flex items-center gap-2 text-xs font-semibold text-text-primary">
              <User className="h-3.5 w-3.5 text-accent-primary" />
              Account Information
            </div>
            <div className="p-5 grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-text-secondary">Full name</label>
                <Input
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Your name"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-text-secondary">Email address</label>
                <Input value={user?.email || ""} disabled className="opacity-70 cursor-not-allowed" />
              </div>
            </div>
          </section>

          {/* Engineering Defaults */}
          <section className="rounded-md border border-border-subtle bg-bg-surface overflow-hidden">
            <div className="border-b border-border-subtle bg-bg-elevated px-4 py-2.5 flex items-center gap-2 text-xs font-semibold text-text-primary">
              <Cpu className="h-3.5 w-3.5 text-accent-primary" />
              Engineering Defaults
            </div>
            <div className="p-5 grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-text-secondary">Default target board</label>
                <select
                  value={defaultBoard}
                  onChange={(e) => setDefaultBoard(e.target.value)}
                  className="h-9 w-full rounded-md border border-border-strong bg-bg-surface px-3 text-sm text-text-primary focus:border-accent-primary focus:outline-none"
                >
                  {BOARDS.map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-text-secondary">Default simulation window</label>
                <select
                  value={defaultSimMs}
                  onChange={(e) => setDefaultSimMs(Number(e.target.value))}
                  className="h-9 w-full rounded-md border border-border-strong bg-bg-surface px-3 text-sm text-text-primary focus:border-accent-primary focus:outline-none"
                >
                  <option value={50}>50 ms transient</option>
                  <option value={100}>100 ms transient</option>
                  <option value={250}>250 ms transient</option>
                  <option value={500}>500 ms transient</option>
                </select>
              </div>
            </div>
          </section>

          {/* Appearance */}
          <section className="rounded-md border border-border-subtle bg-bg-surface overflow-hidden">
            <div className="border-b border-border-subtle bg-bg-elevated px-4 py-2.5 flex items-center gap-2 text-xs font-semibold text-text-primary">
              <Sun className="h-3.5 w-3.5 text-accent-primary" />
              Workspace Appearance
            </div>
            <div className="p-5 flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() => setTheme("dark")}
                className={`inline-flex items-center gap-2 rounded-md border px-4 py-2.5 text-sm font-medium transition-colors ${
                  theme === "dark"
                    ? "border-accent-primary bg-accent-soft text-text-primary"
                    : "border-border-subtle bg-bg-elevated text-text-secondary hover:border-border-strong"
                }`}
              >
                <Moon className="h-4 w-4" />
                Dark Workbench
              </button>
              <button
                type="button"
                onClick={() => setTheme("light")}
                className={`inline-flex items-center gap-2 rounded-md border px-4 py-2.5 text-sm font-medium transition-colors ${
                  theme === "light"
                    ? "border-accent-primary bg-accent-soft text-text-primary"
                    : "border-border-subtle bg-bg-elevated text-text-secondary hover:border-border-strong"
                }`}
              >
                <Sun className="h-4 w-4" />
                Light Paper
              </button>
            </div>
          </section>

          {error && (
            <div className="rounded border border-status-err/40 bg-status-err/10 px-3.5 py-2 text-xs text-status-err">
              {error}
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-border-subtle">
            <Button
              type="button"
              variant="danger"
              size="sm"
              onClick={() => {
                logout();
                navigate("/");
              }}
            >
              <LogOut className="h-3.5 w-3.5" />
              Sign out
            </Button>
            <div className="flex items-center gap-3">
              {saved && (
                <span className="inline-flex items-center gap-1 text-xs font-medium text-status-pass">
                  <Check className="h-3.5 w-3.5" />
                  Saved
                </span>
              )}
              <Button type="submit" disabled={saving}>
                <Save className="h-3.5 w-3.5" />
                {saving ? "Saving..." : "Save Settings"}
              </Button>
            </div>
          </div>
        </form>
      </div>
    </AppLayout>
  );
};
