import React, { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  CircuitBoard,
  Cpu,
  FolderKanban,
  LayoutDashboard,
  LayoutTemplate,
  LogOut,
  Menu,
  Moon,
  Settings,
  Sun,
  X,
} from "lucide-react";
import { useAuthStore } from "@/stores/authStore";
import { useThemeStore } from "@/stores/themeStore";
import { cn } from "@/lib/utils";

const GLOBAL_NAV = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/projects", label: "My Projects", icon: FolderKanban },
  { to: "/components", label: "Hardware Catalogue", icon: Cpu },
  { to: "/templates", label: "Templates", icon: LayoutTemplate },
  { to: "/settings", label: "Settings", icon: Settings },
];

interface GlobalLayoutProps {
  children: React.ReactNode;
  breadcrumb?: string;
  headerActions?: React.ReactNode;
}

export const GlobalLayout: React.FC<GlobalLayoutProps> = ({
  children,
  breadcrumb,
  headerActions,
}) => {
  const { user, logout } = useAuthStore();
  const { theme, toggleTheme } = useThemeStore();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const initials = (user?.full_name || user?.email || "U")
    .split(/\s+/)
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  const renderSidebarContent = () => (
    <div className="flex flex-col h-full bg-bg-surface">
      <div className="h-14 px-4 flex items-center justify-between border-b border-border-subtle shrink-0">
        <Link to="/dashboard" className="flex items-center gap-2.5 text-text-primary">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent-primary text-white">
            <CircuitBoard className="h-4 w-4" />
          </div>
          <span className="text-sm font-semibold tracking-tight">Prompt-to-Circuit</span>
        </Link>
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden rounded p-1 text-text-secondary hover:bg-bg-elevated"
          aria-label="Close navigation"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto p-3 space-y-1">
        {GLOBAL_NAV.map((item) => {
          const active =
            location.pathname === item.to ||
            (item.to === "/settings" && location.pathname === "/profile");
          const Icon = item.icon;
          return (
            <Link
              key={item.to}
              to={item.to}
              onClick={() => setMobileOpen(false)}
              className={cn(
                "relative flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm transition-colors",
                active
                  ? "bg-accent-soft text-accent-primary font-medium"
                  : "text-text-secondary hover:bg-bg-elevated hover:text-text-primary"
              )}
            >
              <Icon className="h-4 w-4 shrink-0" />
              {item.label}
            </Link>
          );
        })}
      </nav>

      {/* Bottom Account Section */}
      <div className="border-t border-border-subtle p-3 shrink-0">
        <div className="flex items-center gap-2.5 rounded-lg p-2 hover:bg-bg-elevated transition-colors">
          <Link
            to="/settings"
            onClick={() => setMobileOpen(false)}
            className="flex items-center gap-2.5 flex-1 min-w-0"
          >
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent-soft text-accent-primary text-xs font-semibold">
              {initials}
            </div>
            <div className="min-w-0">
              <div className="text-xs font-semibold text-text-primary truncate">
                {user?.full_name || "Engineer"}
              </div>
              <div className="text-[11px] text-text-secondary truncate">{user?.email}</div>
            </div>
          </Link>
          <button
            onClick={() => {
              logout();
              navigate("/");
            }}
            title="Sign out"
            className="rounded p-1.5 text-text-secondary hover:text-status-err hover:bg-status-err/10 transition-colors"
          >
            <LogOut className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-bg-base text-text-primary">
      {/* Desktop Persistent Sidebar (248px) */}
      <aside className="hidden lg:block w-[248px] shrink-0 border-r border-border-subtle sticky top-0 h-screen">
        {renderSidebarContent()}
      </aside>

      {/* Mobile Slide-Over Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/30" onClick={() => setMobileOpen(false)} />
          <aside className="relative w-[260px] max-w-[85vw] h-full border-r border-border-subtle shadow-xl z-10">
            {renderSidebarContent()}
          </aside>
        </div>
      )}

      {/* Main Column */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-30 h-14 border-b border-border-subtle bg-bg-surface/95 backdrop-blur px-4 lg:px-6 flex items-center justify-between gap-4 no-print">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden rounded-lg p-1.5 border border-border-subtle text-text-secondary hover:bg-bg-elevated"
              aria-label="Open menu"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="flex items-center gap-2 text-sm min-w-0">
              <span className="text-text-secondary hidden sm:inline">Prompt-to-Circuit</span>
              {breadcrumb && (
                <>
                  <span className="text-border-strong hidden sm:inline">/</span>
                  <span className="font-semibold text-text-primary truncate">{breadcrumb}</span>
                </>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            {headerActions}
            <button
              onClick={toggleTheme}
              title={`Switch to ${theme === "light" ? "dark" : "Arctic White"} theme`}
              className="flex h-8 w-8 items-center justify-center rounded-lg border border-border-subtle bg-bg-surface text-text-secondary hover:text-text-primary hover:bg-bg-elevated transition-colors"
            >
              {theme === "light" ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </button>
          </div>
        </header>

        <main className="flex-1 w-full max-w-[1400px] mx-auto px-4 py-6 lg:px-8">
          {children}
        </main>
      </div>
    </div>
  );
};
