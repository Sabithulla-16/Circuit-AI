import React, { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Check, Cpu, KeyRound, LogOut, Moon, Save, Sun, Trash2, User, Wrench } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { GlobalLayout } from "@/components/layout/GlobalLayout";
import { Badge, Button, Card, ErrorBanner, Input } from "@/components/ui/primitives";
import { apiRequest } from "@/lib/api";
import { useAuthStore } from "@/stores/authStore";
import { useThemeStore } from "@/stores/themeStore";
import type { SystemCapabilities, UserProfile } from "@/types";

interface UserApiKeysStatus {
  groq: {
    user_key_set: boolean;
    masked_preview: string;
    system_model: string;
    system_key_available: boolean;
  };
  nvidia: {
    user_key_set: boolean;
    masked_preview: string;
    system_model: string;
    system_key_available: boolean;
  };
}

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

  // Per-user BYO LLM API keys (models remain locked to system defaults)
  const [groqInput, setGroqInput] = useState("");
  const [nvidiaInput, setNvidiaInput] = useState("");
  const [savingKeys, setSavingKeys] = useState(false);
  const [savedKeys, setSavedKeys] = useState(false);

  const { data: caps } = useQuery<SystemCapabilities>({
    queryKey: ["system-health"],
    queryFn: () => apiRequest<SystemCapabilities>("/system/health"),
  });

  const { data: apiKeys, refetch: refetchKeys } = useQuery<UserApiKeysStatus>({
    queryKey: ["profile-api-keys"],
    queryFn: () => apiRequest<UserApiKeysStatus>("/profile/api-keys"),
  });

  const saveApiKey = async (body: { groq_api_key?: string; nvidia_api_key?: string }) => {
    setSavingKeys(true);
    setSavedKeys(false);
    setError(null);
    try {
      await apiRequest("/profile/api-keys", {
        method: "PUT",
        body: JSON.stringify(body),
      });
      if ("groq_api_key" in body) setGroqInput("");
      if ("nvidia_api_key" in body) setNvidiaInput("");
      await refetchKeys();
      setSavedKeys(true);
      setTimeout(() => setSavedKeys(false), 2400);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save API key.");
    } finally {
      setSavingKeys(false);
    }
  };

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
      setError(err instanceof Error ? err.message : "Failed to save settings.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <GlobalLayout breadcrumb="Settings">
      <div className="max-w-3xl mx-auto space-y-6">
        <div>
          <h1 className="text-[28px] font-semibold tracking-tight text-text-primary">Settings</h1>
          <p className="mt-1 text-sm text-text-secondary">
            Manage your profile, default engineering configuration, appearance, and connected tool status.
          </p>
        </div>

        {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

        <form onSubmit={handleSave} className="space-y-5">
          <Card className="overflow-hidden">
            <div className="border-b border-border-subtle bg-bg-elevated px-5 py-3 flex items-center gap-2 text-xs font-semibold text-text-primary">
              <User className="h-3.5 w-3.5 text-accent-primary" />
              Profile
            </div>
            <div className="p-5 grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-text-secondary">Display name</label>
                <Input value={fullName} onChange={(e) => setFullName(e.target.value)} />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-text-secondary">Email</label>
                <Input value={user?.email || ""} disabled className="opacity-70 cursor-not-allowed" />
              </div>
            </div>
          </Card>

          <Card className="overflow-hidden">
            <div className="border-b border-border-subtle bg-bg-elevated px-5 py-3 flex items-center gap-2 text-xs font-semibold text-text-primary">
              <Cpu className="h-3.5 w-3.5 text-accent-primary" />
              General Defaults
            </div>
            <div className="p-5 grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-text-secondary">Default project board</label>
                <select
                  value={defaultBoard}
                  onChange={(e) => setDefaultBoard(e.target.value)}
                  className="h-9 w-full rounded-lg border border-border-strong bg-bg-surface px-3 text-sm text-text-primary"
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
                  className="h-9 w-full rounded-lg border border-border-strong bg-bg-surface px-3 text-sm text-text-primary"
                >
                  <option value={50}>50 ms transient</option>
                  <option value={100}>100 ms transient</option>
                  <option value={250}>250 ms transient</option>
                  <option value={500}>500 ms transient</option>
                </select>
              </div>
            </div>
          </Card>

          <Card className="overflow-hidden">
            <div className="border-b border-border-subtle bg-bg-elevated px-5 py-3 flex items-center gap-2 text-xs font-semibold text-text-primary">
              <Sun className="h-3.5 w-3.5 text-accent-primary" />
              Appearance
            </div>
            <div className="p-5 flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() => setTheme("light")}
                className={`inline-flex items-center gap-2 rounded-lg border px-4 py-2 text-sm font-medium transition-colors ${
                  theme === "light"
                    ? "border-accent-primary bg-accent-soft text-accent-primary"
                    : "border-border-subtle bg-bg-surface text-text-secondary hover:bg-bg-elevated"
                }`}
              >
                <Sun className="h-4 w-4" />
                Arctic White (Default)
              </button>
              <button
                type="button"
                onClick={() => setTheme("dark")}
                className={`inline-flex items-center gap-2 rounded-lg border px-4 py-2 text-sm font-medium transition-colors ${
                  theme === "dark"
                    ? "border-accent-primary bg-accent-soft text-accent-primary"
                    : "border-border-subtle bg-bg-surface text-text-secondary hover:bg-bg-elevated"
                }`}
              >
                <Moon className="h-4 w-4" />
                Dark Mode
              </button>
            </div>
          </Card>

          {/* Per-User AI Provider API Keys (System Models Locked) */}
          <Card className="overflow-hidden">
            <div className="border-b border-border-subtle bg-bg-elevated px-5 py-3 flex items-center justify-between gap-2">
              <span className="flex items-center gap-2 text-xs font-semibold text-text-primary">
                <KeyRound className="h-3.5 w-3.5 text-accent-primary" />
                Personal AI Provider Keys
              </span>
              {savedKeys && (
                <span className="inline-flex items-center gap-1 text-[11px] font-medium text-status-pass">
                  <Check className="h-3 w-3" />
                  Updated
                </span>
              )}
            </div>
            <div className="p-5 space-y-5">
              <p className="text-xs text-text-secondary">
                Use your own Groq and NVIDIA API keys for circuit planning, firmware generation, and the AI
                assistant. Keys are stored server-side and never returned in full. Models remain managed by the system.
              </p>

              {/* Groq */}
              <div className="space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <label className="text-xs font-semibold text-text-primary">Groq API Key (Primary)</label>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-[11px] text-text-muted">
                      Model: {apiKeys?.groq.system_model || "system default"}
                    </span>
                    <Badge status={apiKeys?.groq.user_key_set ? "verified" : "unavailable"}>
                      {apiKeys?.groq.user_key_set
                        ? `Personal: ${apiKeys.groq.masked_preview}`
                        : "Not set"}
                    </Badge>
                  </div>
                </div>
                <div className="flex flex-col sm:flex-row gap-2">
                  <Input
                    type="password"
                    value={groqInput}
                    onChange={(e) => setGroqInput(e.target.value)}
                    placeholder="gsk_..."
                    className="w-full sm:flex-1"
                  />
                  <div className="flex gap-2 shrink-0">
                    <Button
                      type="button"
                      size="sm"
                      disabled={savingKeys || !groqInput.trim()}
                      onClick={() => saveApiKey({ groq_api_key: groqInput.trim() })}
                      className="flex-1 sm:flex-none"
                    >
                      Save
                    </Button>
                    {apiKeys?.groq.user_key_set && (
                      <Button
                        type="button"
                        variant="danger"
                        size="sm"
                        disabled={savingKeys}
                        onClick={() => saveApiKey({ groq_api_key: "" })}
                        title="Remove saved Groq key"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </Button>
                    )}
                  </div>
                </div>
              </div>

              {/* NVIDIA */}
              <div className="space-y-2 pt-3 border-t border-border-subtle">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <label className="text-xs font-semibold text-text-primary">NVIDIA API Key (Fallback)</label>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-[11px] text-text-muted">
                      Model: {apiKeys?.nvidia.system_model || "system default"}
                    </span>
                    <Badge status={apiKeys?.nvidia.user_key_set ? "verified" : "unavailable"}>
                      {apiKeys?.nvidia.user_key_set
                        ? `Personal: ${apiKeys.nvidia.masked_preview}`
                        : "Not set"}
                    </Badge>
                  </div>
                </div>
                <div className="flex flex-col sm:flex-row gap-2">
                  <Input
                    type="password"
                    value={nvidiaInput}
                    onChange={(e) => setNvidiaInput(e.target.value)}
                    placeholder="nvapi-..."
                    className="w-full sm:flex-1"
                  />
                  <div className="flex gap-2 shrink-0">
                    <Button
                      type="button"
                      size="sm"
                      disabled={savingKeys || !nvidiaInput.trim()}
                      onClick={() => saveApiKey({ nvidia_api_key: nvidiaInput.trim() })}
                      className="flex-1 sm:flex-none"
                    >
                      Save
                    </Button>
                    {apiKeys?.nvidia.user_key_set && (
                      <Button
                        type="button"
                        variant="danger"
                        size="sm"
                        disabled={savingKeys}
                        onClick={() => saveApiKey({ nvidia_api_key: "" })}
                        title="Remove saved NVIDIA key"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </Button>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </Card>

          {caps && (
            <Card className="overflow-hidden">
              <div className="border-b border-border-subtle bg-bg-elevated px-5 py-3 flex items-center gap-2 text-xs font-semibold text-text-primary">
                <Wrench className="h-3.5 w-3.5 text-accent-primary" />
                AI Providers & Engineering Tools
              </div>
              <div className="divide-y divide-border-subtle text-xs">
                <div className="px-5 py-3 flex items-center justify-between">
                  <span className="text-text-secondary">Groq ({caps.providers.groq.model})</span>
                  <Badge status={caps.providers.groq.configured ? "verified" : "unavailable"}>
                    {caps.providers.groq.configured ? "Configured" : "Not configured"}
                  </Badge>
                </div>
                <div className="px-5 py-3 flex items-center justify-between">
                  <span className="text-text-secondary">NVIDIA ({caps.providers.nvidia.model})</span>
                  <Badge status={caps.providers.nvidia.configured ? "verified" : "unavailable"}>
                    {caps.providers.nvidia.configured ? "Configured" : "Not configured"}
                  </Badge>
                </div>
                <div className="px-5 py-3 flex items-center justify-between">
                  <span className="text-text-secondary">Arduino CLI</span>
                  <Badge status={caps.tools.arduino_cli.available ? "verified" : "unavailable"}>
                    {caps.tools.arduino_cli.available ? "Installed" : "Not installed"}
                  </Badge>
                </div>
                <div className="px-5 py-3 flex items-center justify-between">
                  <span className="text-text-secondary">ngspice</span>
                  <Badge status={caps.tools.ngspice.available ? "verified" : "unavailable"}>
                    {caps.tools.ngspice.available ? "Installed" : "Not installed"}
                  </Badge>
                </div>
                <div className="px-5 py-3 flex items-center justify-between">
                  <span className="text-text-secondary">KiCad CLI</span>
                  <Badge status={caps.tools.kicad_cli.available ? "verified" : "unavailable"}>
                    {caps.tools.kicad_cli.available ? "Installed" : "Not installed"}
                  </Badge>
                </div>
              </div>
            </Card>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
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
    </GlobalLayout>
  );
};
