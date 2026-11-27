export type ExecutionStageStatus = 'waiting' | 'active' | 'completed' | 'failed' | 'skipped';

export interface ExecutionStage {
  id: string;
  title: string;
  description: string;
  status: ExecutionStageStatus;
  progress?: number;
  startedAt?: string;
  completedAt?: string;
  duration?: number;
  details?: string;
  evidence?: string;
  reason?: string;
}

export interface AgentState {
  status: ExecutionStageStatus;
  currentOp?: string;
  completedOps: string[];
}

export interface EngineState {
  runId: string | null;
  datasetName: string;
  fileFormat: string;
  fileSize: number;
  rows: number;
  cols: number;
  backendStage: string;
  backendProgress: number;
  backendMessage: string;
  backendStatus: 'queued' | 'running' | 'completed' | 'failed';
  errorMessage?: string;
  stages: ExecutionStage[];
  analyst: AgentState;
  dataScience: AgentState;
  activityLog: ActivityEntry[];
  signals: IntelligenceSignal[];
}

export interface ActivityEntry {
  id: string;
  message: string;
  ts: number;
}

export interface IntelligenceSignal {
  id: string;
  label: string;
  color: 'cyan' | 'violet' | 'teal' | 'amber';
}
