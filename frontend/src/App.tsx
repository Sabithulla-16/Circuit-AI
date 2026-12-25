import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useAuthStore } from "@/stores/authStore";
import { Toaster } from "@/components/ui/Notifications";
import { LandingPage } from "@/pages/LandingPage";
import { AuthPage } from "@/pages/AuthPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { NewProjectPage } from "@/pages/NewProjectPage";
import { ComponentsPage } from "@/pages/ComponentsPage";
import { TemplatesPage } from "@/pages/TemplatesPage";
import { ProfilePage } from "@/pages/ProfilePage";
import { ProjectWorkspaceLayout } from "@/components/workspace/ProjectWorkspaceLayout";
import {
  ArchitectureView,
  AssemblyView,
  CircuitView,
  CompilationView,
  ComponentsBomView,
  ExportsView,
  FirmwareView,
  OverviewView,
  RequirementsView,
  SimulationView,
  ValidationView,
  VersionsView,
  WiringView,
} from "@/pages/workspace/WorkspaceViews";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10_000,
      retry: 1,
    },
  },
});

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const token = useAuthStore((s) => s.token);
  if (!token) {
    return <Navigate to="/auth" replace />;
  }
  return <>{children}</>;
};

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/auth" element={<AuthPage />} />
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <DashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects"
            element={
              <ProtectedRoute>
                <DashboardPage projectsOnly />
              </ProtectedRoute>
            }
          />
          <Route
            path="/new"
            element={
              <ProtectedRoute>
                <NewProjectPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/templates"
            element={
              <ProtectedRoute>
                <TemplatesPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/components"
            element={
              <ProtectedRoute>
                <ComponentsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/settings"
            element={
              <ProtectedRoute>
                <ProfilePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/profile"
            element={
              <ProtectedRoute>
                <ProfilePage />
              </ProtectedRoute>
            }
          />

          {/* Nested Project Workspace Routes */}
          <Route
            path="/projects/:projectId"
            element={
              <ProtectedRoute>
                <ProjectWorkspaceLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="overview" replace />} />
            <Route path="overview" element={<OverviewView />} />
            <Route path="requirements" element={<RequirementsView />} />
            <Route path="architecture" element={<ArchitectureView />} />
            <Route path="circuit" element={<CircuitView />} />
            <Route path="wiring" element={<WiringView />} />
            <Route path="components" element={<ComponentsBomView />} />
            <Route path="validation" element={<ValidationView />} />
            <Route path="firmware" element={<FirmwareView />} />
            <Route path="compilation" element={<CompilationView />} />
            <Route path="simulation" element={<SimulationView />} />
            <Route path="assembly" element={<AssemblyView />} />
            <Route path="versions" element={<VersionsView />} />
            <Route path="exports" element={<ExportsView />} />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
      <Toaster />
    </QueryClientProvider>
  );
}

export default App;
