import React, { createContext, useContext } from "react";
import type {
  AssemblyGuidePayload,
  AssistantMessage,
  CircuitPayload,
  FirmwarePayload,
  HardwareProjectSpec,
  NetlistPayload,
  ProjectExport,
  ProjectStatus,
  ProjectSummary,
  ProjectVersion,
  SimulationPayload,
  WiringPayload,
} from "@/types";

export interface WorkspaceContextValue {
  projectId: string;
  project?: ProjectSummary;
  statusData?: ProjectStatus;
  ready: boolean;
  hps?: HardwareProjectSpec;
  circuit?: CircuitPayload;
  netlist?: NetlistPayload;
  wiring?: WiringPayload;
  firmware?: FirmwarePayload;
  simulation?: SimulationPayload;
  assembly?: AssemblyGuidePayload;
  exportsList: ProjectExport[];
  versions: ProjectVersion[];
  messages: AssistantMessage[];
  actionError: string | null;
  clearActionError: () => void;
  compiling: boolean;
  simulating: boolean;
  exporting: boolean;
  sendingMsg: boolean;
  regenerating: boolean;
  restoringId: string | null;
  onSaveFirmware: (source: string) => Promise<void>;
  onCompile: () => Promise<void>;
  onRunSim: (durationMs: number) => Promise<void>;
  onExportZip: () => Promise<void>;
  onSendAssistant: (text: string) => Promise<void>;
  onRestoreVersion: (versionId: string) => Promise<void>;
  onRegenerate: () => Promise<void>;
  onRefreshAll: () => void;
}

export const WorkspaceContext = createContext<WorkspaceContextValue | null>(null);

export function useWorkspace(): WorkspaceContextValue {
  const ctx = useContext(WorkspaceContext);
  if (!ctx) {
    throw new Error("useWorkspace must be used inside ProjectWorkspaceLayout.");
  }
  return ctx;
}
