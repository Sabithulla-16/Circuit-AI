import React from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  Cpu,
  FolderKanban,
  LogOut,
  Moon,
  Plus,
  Settings,
  Sun,
  CircuitBoard,
} from "lucide-react";
import { useAuthStore } from "@/stores/authStore";
import { useThemeStore } from "@/stores/themeStore";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/primitives";

export const AppLayout: React.FC<{ children: React.ReactNode; fullWidth?: boolean }> = ({
  children,
  fullWidth = false,
}) => {
  const { user, logout } = useAuthStore();
  const { theme, toggleTheme } = useThemeStore();
  const location = useLocation();
  const navigate = useNavigate();

  const navItems = [
    { to: "/dashboard", label: "Projects", icon: FolderKanban },
    { to: "/new", label: "New Circuit", icon: Plus },
    { to: "/components", label: "Components", icon: Cpu },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-bg-base text-text-primary">
      <header className="sticky top-0 z-30 h-14 border-b border-border-subtle bg-bg-surface no-print">
        <div className="flex h-full items-center justify-between px-4 lg:px-6">
          <div className="flex items-center gap-6">
            <Link to="/dashboard" className="flex items-center gap-2.5 text-text-primary">
              <div className="flex h-8 w-8 items-center justify-center rounded border border-border-strong bg-bg-elevated text-accent-primary">
                <CircuitBoard className="h-4 w-4" />
              </div>
              <span className="text-sm font-semibold tracking-tight">Prompt-to-Circuit AI</span>
            </Link>

            <nav className="hidden md:flex items-center gap-1">
              {navItems.map((item) => {
                const active = location.pathname.startsWith(item.to);
                const Icon = item.icon;
                return (
                  <Link
                    key={item.to}
                    to={item.to}
                    className={cn(
                      "inline-flex items-center gap-2 rounded-md px-3 py-1.5 text-sm transition-colors",
                      active
                        ? "bg-bg-elevated text-text-primary font-medium border border-border-subtle"
                        : "text-text-secondary hover:text-text-primary hover:bg-bg-hover border border-transparent"
                    )}
                  >
                    <Icon className="h-3.5 w-3.5" />
                    {item.label}
                  </Link>
                );
              })}
            </nav>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={toggleTheme}
              title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
              className="flex h-8 w-8 items-center justify-center rounded-md border border-border-subtle bg-bg-elevated text-text-secondary hover:text-text-primary hover:bg-bg-hover transition-colors"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            {user && (
              <div className="hidden sm:flex items-center gap-2 pl-2 border-l border-border-subtle">
                <Link
                  to="/profile"
                  className={cn(
                    "inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs transition-colors",
                    location.pathname === "/profile"
                      ? "bg-bg-elevated text-text-primary font-medium border border-border-subtle"
                      : "text-text-secondary hover:text-text-primary hover:bg-bg-hover border border-transparent"
                  )}
                >
                  <Settings className="h-3.5 w-3.5" />
                  <span className="max-w-[130px] truncate">{user.full_name || user.email}</span>
                </Link>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    logout();
                    navigate("/");
                  }}
                >
                  <LogOut className="h-3.5 w-3.5" />
                </Button>
              </div>
            )}
          </div>
        </div>
      </header>

      <main className={cn("flex-1", fullWidth ? "w-full" : "mx-auto w-full max-w-7xl px-4 py-6 lg:px-6")}>
        {children}
      </main>
    </div>
  );
};
