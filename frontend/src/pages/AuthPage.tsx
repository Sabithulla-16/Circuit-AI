import React, { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { CircuitBoard } from "lucide-react";
import { apiRequest } from "@/lib/api";
import { useAuthStore } from "@/stores/authStore";
import type { UserProfile } from "@/types";
import { Button, Input } from "@/components/ui/primitives";

export const AuthPage: React.FC = () => {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const { setSession } = useAuthStore();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const nextUrl = params.get("next") || "/dashboard";

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const endpoint = mode === "login" ? "/auth/login" : "/auth/register";
      const body = mode === "login" ? { email, password } : { email, password, full_name: fullName };
      const res = await apiRequest<{ access_token: string; user: UserProfile }>(endpoint, {
        method: "POST",
        body: JSON.stringify(body),
      });
      setSession(res.access_token, res.user);
      navigate(nextUrl);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-bg-base flex flex-col items-center justify-center px-4 py-12">
      <Link to="/" className="mb-8 flex items-center gap-2.5 text-text-primary">
        <div className="flex h-9 w-9 items-center justify-center rounded border border-border-strong bg-bg-surface text-accent-primary">
          <CircuitBoard className="h-5 w-5" />
        </div>
        <span className="text-base font-semibold tracking-tight">Prompt-to-Circuit AI</span>
      </Link>

      <div className="w-full max-w-md rounded-md border border-border-strong bg-bg-surface p-6 space-y-5">
        <div className="space-y-1">
          <h1 className="text-xl font-bold text-text-primary">
            {mode === "login" ? "Sign in to workspace" : "Create engineering account"}
          </h1>
          <p className="text-xs text-text-secondary">
            {mode === "login"
              ? "Access your saved circuits, firmware, and exports."
              : "Start building validated hardware projects from natural language."}
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "register" && (
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-text-secondary">Full name</label>
              <Input
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Alex Rivera"
                required
              />
            </div>
          )}

          <div className="space-y-1.5">
            <label className="text-xs font-medium text-text-secondary">Email address</label>
            <Input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="engineer@example.com"
              required
            />
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-medium text-text-secondary">Password</label>
            <Input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              minLength={6}
              required
            />
          </div>

          {error && (
            <div className="rounded border border-status-err/40 bg-status-err/10 px-3 py-2 text-xs text-status-err">
              {error}
            </div>
          )}

          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? "Please wait..." : mode === "login" ? "Sign in" : "Create account"}
          </Button>
        </form>

        <div className="border-t border-border-subtle pt-4 text-center text-xs text-text-secondary">
          {mode === "login" ? (
            <>
              Need an account?{" "}
              <button
                type="button"
                onClick={() => {
                  setMode("register");
                  setError(null);
                }}
                className="font-medium text-accent-primary hover:underline"
              >
                Create one
              </button>
            </>
          ) : (
            <>
              Already have an account?{" "}
              <button
                type="button"
                onClick={() => {
                  setMode("login");
                  setError(null);
                }}
                className="font-medium text-accent-primary hover:underline"
              >
                Sign in
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
