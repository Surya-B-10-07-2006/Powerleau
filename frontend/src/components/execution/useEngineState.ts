import { useMemo, useRef } from 'react';
import type { EngineState, ExecutionStage, AgentState, ActivityEntry, IntelligenceSignal } from './types';
import type { DatasetItem } from '../../types';

// Maps backend stage string → which pipeline stage indices are completed/active
const STAGE_MAP: Record<string, number> = {
  queued: -1,
  initializing: 0,
  planning: 1,
  running: 5,        // parallel agents
  validating: 6,
  generating_evidence: 7,
  completed: 8,
  failed: -2,
};

const ANALYST_OPS = [
  'Descriptive KPIs',
  'Trend Analysis',
  'Distribution Profiling',
  'Segmentation',
  'Correlation Matrix',
  'Diagnostic Drivers',
  'Anomaly Detection',
  'Root Cause Analysis',
  'Scenario Modelling',
  'Prescriptive Recommendations',
  'Evidence Attachment',
];

const DS_OPS = [
  'Problem Type Detection',
  'Feature Engineering',
  'Model Selection',
  'Training & Cross-Validation',
  'Model Diagnostics',
  'SHAP Explainability',
  'Predictive Scoring',
  'Prescriptive Actions',
  'Evidence Attachment',
];

function buildStages(backendStage: string, backendProgress: number, backendStatus: string): ExecutionStage[] {
  const activeIdx = STAGE_MAP[backendStage] ?? -1;
  const failed = backendStatus === 'failed';

  const defs = [
    { id: 'ingestion',    title: 'Data Ingestion',           description: 'Load & parse raw dataset' },
    { id: 'schema',       title: 'Schema Discovery',         description: 'Detect types & semantic roles' },
    { id: 'quality',      title: 'Data Quality',             description: 'Profile completeness & validity' },
    { id: 'cleaning',     title: 'Cleaning & Transformation', description: 'Normalise, impute, deduplicate' },
    { id: 'semantic',     title: 'Semantic Understanding',   description: 'Map columns to analytical roles' },
    { id: 'agents',       title: 'Parallel Agent Execution', description: 'Data Analyst + Data Science' },
    { id: 'validation',   title: 'Validation Gate',          description: 'Verify calculations & models' },
    { id: 'evidence',     title: 'Evidence Engine',          description: 'Attach lineage & provenance' },
    { id: 'intelligence', title: 'Intelligence Ready',       description: 'Verified intelligence assembled' },
  ];

  return defs.map((def, i) => {
    let status: ExecutionStage['status'] = 'waiting';
    if (failed && i === activeIdx) {
      status = 'failed';
    } else if (i < activeIdx) {
      status = 'completed';
    } else if (i === activeIdx) {
      status = 'active';
    }
    // ingestion/schema/quality/cleaning/semantic are pre-done (dataset already profiled)
    if (backendStage !== 'queued' && i <= 4) status = 'completed';
    if (backendStage === 'completed') status = 'completed';

    return { ...def, status };
  });
}

function buildAgentState(backendStage: string, backendProgress: number, ops: string[]): AgentState {
  if (backendStage === 'queued' || backendStage === 'initializing' || backendStage === 'planning') {
    return { status: 'waiting', completedOps: [] };
  }
  if (backendStage === 'running') {
    // Distribute ops across 45→75 progress window
    const window = backendProgress - 45;
    const fraction = Math.max(0, Math.min(1, window / 30));
    const doneCount = Math.floor(fraction * (ops.length - 1));
    return {
      status: 'active',
      currentOp: ops[doneCount] ?? ops[ops.length - 1],
      completedOps: ops.slice(0, doneCount),
    };
  }
  if (backendStage === 'completed') {
    return { status: 'completed', completedOps: ops };
  }
  if (backendStage === 'failed') {
    return { status: 'failed', completedOps: [] };
  }
  // validating / generating_evidence
  return { status: 'completed', completedOps: ops };
}

function buildActivityLog(backendStage: string, existingLog: ActivityEntry[]): ActivityEntry[] {
  const stageMessages: Record<string, string> = {
    initializing: 'Execution context initialised',
    planning: 'Dynamic execution plan synthesised',
    running: 'Autonomous agents activated in parallel',
    validating: 'Mathematical verification in progress',
    generating_evidence: 'Evidence registry compiling',
    completed: 'Verified intelligence assembled',
  };
  const msg = stageMessages[backendStage];
  if (!msg) return existingLog;
  if (existingLog.some(e => e.message === msg)) return existingLog;
  return [
    ...existingLog,
    { id: `${backendStage}-${Date.now()}`, message: msg, ts: Date.now() },
  ];
}

function buildSignals(backendStage: string, backendProgress: number): IntelligenceSignal[] {
  const signals: IntelligenceSignal[] = [];
  if (backendProgress >= 25) signals.push({ id: 'validated', label: 'DATA VALIDATED', color: 'teal' });
  if (backendProgress >= 45) signals.push({ id: 'pattern', label: 'PATTERN DETECTED', color: 'cyan' });
  if (backendProgress >= 60) signals.push({ id: 'driver', label: 'DRIVER IDENTIFIED', color: 'cyan' });
  if (backendProgress >= 70) signals.push({ id: 'model', label: 'MODEL VALIDATED', color: 'violet' });
  if (backendProgress >= 85) signals.push({ id: 'evidence', label: 'EVIDENCE ATTACHED', color: 'teal' });
  return signals;
}

export function useEngineState(
  runId: string | null,
  dataset: DatasetItem | null,
  backendStage: string,
  backendProgress: number,
  backendMessage: string,
  backendStatus: 'queued' | 'running' | 'completed' | 'failed',
  errorMessage?: string,
  prevLogRef?: React.MutableRefObject<ActivityEntry[]>
): EngineState {
  const logRef = useRef<ActivityEntry[]>([
    { id: 'start', message: 'Dataset loaded', ts: Date.now() },
    { id: 'schema', message: 'Schema detected', ts: Date.now() },
    { id: 'quality', message: 'Quality validated', ts: Date.now() },
    { id: 'semantic', message: 'Semantic mapping initialised', ts: Date.now() },
  ]);

  const updatedLog = buildActivityLog(backendStage, logRef.current);
  logRef.current = updatedLog;

  return useMemo(() => ({
    runId,
    datasetName: dataset?.filename ?? '',
    fileFormat: dataset?.file_format ?? '',
    fileSize: dataset?.file_size ?? 0,
    rows: dataset?.cleaned_rows ?? 0,
    cols: dataset?.cleaned_cols ?? 0,
    backendStage,
    backendProgress,
    backendMessage,
    backendStatus,
    errorMessage,
    stages: buildStages(backendStage, backendProgress, backendStatus),
    analyst: buildAgentState(backendStage, backendProgress, ANALYST_OPS),
    dataScience: buildAgentState(backendStage, backendProgress, DS_OPS),
    activityLog: updatedLog,
    signals: buildSignals(backendStage, backendProgress),
  }), [runId, dataset, backendStage, backendProgress, backendMessage, backendStatus, errorMessage, updatedLog]);
}
