import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Cpu, AlertCircle, RefreshCw, Zap } from 'lucide-react';
import { useEngineState } from './useEngineState';
import { ExecutionTimeline } from './ExecutionTimeline';
import { AgentExecutionStream } from './AgentExecutionStream';
import { LiveActivityConsole } from './LiveActivityConsole';
import { ProgressSignal } from './ProgressSignal';
import { ExecutionSummary } from './ExecutionSummary';
import type { DatasetItem } from '../../types';

interface Props {
  runId: string | null;
  dataset: DatasetItem | null;
  backendStage: string;
  backendProgress: number;
  backendMessage: string;
  backendStatus: 'queued' | 'running' | 'completed' | 'failed';
  errorMessage?: string;
  onViewDashboard: () => void;
  onRetry: () => void;
}

const ANALYST_OPS = [
  'Descriptive KPIs', 'Trend Analysis', 'Distribution Profiling', 'Segmentation',
  'Correlation Matrix', 'Diagnostic Drivers', 'Anomaly Detection',
  'Root Cause Analysis', 'Scenario Modelling', 'Prescriptive Recommendations', 'Evidence Attachment',
];

const DS_OPS = [
  'Problem Type Detection', 'Feature Engineering', 'Model Selection',
  'Training & Cross-Validation', 'Model Diagnostics', 'SHAP Explainability',
  'Predictive Scoring', 'Prescriptive Actions', 'Evidence Attachment',
];

export const AutonomousExecutionEngine: React.FC<Props> = ({
  runId, dataset, backendStage, backendProgress, backendMessage,
  backendStatus, errorMessage, onViewDashboard, onRetry,
}) => {
  const engine = useEngineState(
    runId, dataset, backendStage, backendProgress,
    backendMessage, backendStatus, errorMessage
  );

  const isCompleted = backendStatus === 'completed';
  const isFailed = backendStatus === 'failed';

  return (
    <div className="rounded-2xl border border-slate-700/60 bg-[#0B1120] overflow-hidden shadow-2xl">
      {/* ── Header ── */}
      <div className="relative px-6 py-5 border-b border-slate-700/50 bg-gradient-to-r from-slate-900/80 to-slate-950/80">
        {/* Data-grid background texture */}
        <div
          className="absolute inset-0 opacity-[0.03] pointer-events-none"
          style={{
            backgroundImage: 'linear-gradient(rgba(34,211,238,1) 1px, transparent 1px), linear-gradient(90deg, rgba(34,211,238,1) 1px, transparent 1px)',
            backgroundSize: '32px 32px',
          }}
        />
        <div className="relative flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500/20 to-blue-600/20 border border-cyan-500/30 flex items-center justify-center">
              <motion.div
                animate={!isCompleted && !isFailed ? { rotate: 360 } : {}}
                transition={{ duration: 8, repeat: Infinity, ease: 'linear' }}
              >
                <Cpu className="w-5 h-5 text-cyan-400" />
              </motion.div>
            </div>
            <div>
              <h2 className="text-base font-black text-white tracking-tight">AUTONOMOUS INTELLIGENCE ENGINE</h2>
              <div className="flex items-center gap-2 mt-0.5">
                {!isCompleted && !isFailed && (
                  <motion.div
                    className="w-1.5 h-1.5 rounded-full bg-cyan-400"
                    animate={{ opacity: [1, 0.3, 1] }}
                    transition={{ duration: 1, repeat: Infinity }}
                  />
                )}
                <span className="text-[10px] font-bold text-cyan-400 uppercase tracking-widest">
                  {isCompleted ? 'INTELLIGENCE READY' : isFailed ? 'PROCESSING INTERRUPTED' : 'LIVE • PROCESSING REAL DATA'}
                </span>
              </div>
            </div>
          </div>

          {/* Dataset metadata */}
          {dataset && (
            <div className="flex flex-wrap gap-x-4 gap-y-1 text-[10px] text-slate-400 font-mono">
              <span className="text-slate-300 font-semibold">{dataset.filename}</span>
              <span>{dataset.file_format}</span>
              <span>{(dataset.file_size / 1024).toFixed(1)} KB</span>
              <span>{dataset.cleaned_rows.toLocaleString()} rows</span>
              <span>{dataset.cleaned_cols} cols</span>
              <span className="text-cyan-400">Adaptive Engine</span>
              <span className="text-violet-400">2 Autonomous Agents</span>
            </div>
          )}
        </div>
      </div>

      {/* ── Failure state ── */}
      <AnimatePresence>
        {isFailed && (
          <motion.div
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            className="mx-6 mt-5 p-4 rounded-xl border border-red-500/40 bg-red-950/20"
          >
            <div className="flex items-start gap-3">
              <AlertCircle className="w-5 h-5 text-red-400 shrink-0 mt-0.5" />
              <div className="flex-1 min-w-0">
                <p className="text-xs font-bold text-red-300 uppercase tracking-wider mb-1">PROCESSING INTERRUPTION</p>
                <p className="text-[11px] text-slate-400">
                  <span className="text-slate-300">Stage:</span> {backendStage}
                </p>
                <p className="text-[11px] text-slate-400">
                  <span className="text-slate-300">Status:</span> Unable to complete
                </p>
                {errorMessage && (
                  <p className="text-[11px] text-red-300 mt-1">
                    <span className="text-slate-300">Reason:</span> {errorMessage}
                  </p>
                )}
              </div>
              <button
                onClick={onRetry}
                className="shrink-0 flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-red-500/40 text-[10px] font-bold text-red-300 hover:bg-red-950/40 transition"
              >
                <RefreshCw className="w-3 h-3" />
                Retry Analysis
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* ── Main body ── */}
      <div className="p-6">
        {/* Intelligence signals */}
        {engine.signals.length > 0 && (
          <div className="mb-4">
            <ProgressSignal signals={engine.signals} />
          </div>
        )}

        {/* Three-column layout: Timeline | Agents | Console */}
        <div className="grid grid-cols-1 lg:grid-cols-[1fr_1.4fr_1fr] gap-5">

          {/* Left: Pipeline timeline */}
          <div>
            <p className="text-[9px] font-bold text-slate-500 uppercase tracking-widest mb-3">Pipeline</p>
            <ExecutionTimeline stages={engine.stages} />
          </div>

          {/* Centre: Parallel agent streams */}
          <div>
            <p className="text-[9px] font-bold text-slate-500 uppercase tracking-widest mb-3">Parallel Agent Execution</p>
            <div className="space-y-4">
              <AgentExecutionStream
                name="Data Analyst Agent"
                purpose="What happened? Why? What should we do?"
                stream={ANALYST_OPS}
                state={engine.analyst}
                accent="cyan"
                finalLabel="DATA ANALYST INTELLIGENCE READY"
              />
              <AgentExecutionStream
                name="Data Science Agent"
                purpose="What will happen? Why does the model behave this way?"
                stream={DS_OPS}
                state={engine.dataScience}
                accent="violet"
                finalLabel="DATA SCIENCE INTELLIGENCE READY"
              />
            </div>
          </div>

          {/* Right: Activity console + overall progress */}
          <div className="space-y-4">
            <div>
              <p className="text-[9px] font-bold text-slate-500 uppercase tracking-widest mb-3">Engine State</p>
              {/* Overall progress */}
              <div className="rounded-xl border border-slate-700/50 bg-slate-900/40 p-4 mb-4">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Overall Progress</span>
                  <span className="text-xs font-black text-white font-mono">{backendProgress}%</span>
                </div>
                <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                  <motion.div
                    className="h-full rounded-full bg-gradient-to-r from-cyan-500 via-blue-500 to-violet-500"
                    animate={{ width: `${backendProgress}%` }}
                    transition={{ duration: 0.6, ease: 'easeOut' }}
                  />
                </div>
                {/* Stage indicators */}
                <div className="mt-3 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-[9px] text-slate-500">Data Analyst</span>
                    <span className={`text-[9px] font-bold ${
                      engine.analyst.status === 'completed' ? 'text-teal-400' :
                      engine.analyst.status === 'active' ? 'text-cyan-400' : 'text-slate-600'
                    }`}>
                      {engine.analyst.status === 'completed' ? 'COMPLETE' :
                       engine.analyst.status === 'active' ? 'RUNNING' : 'WAITING'}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[9px] text-slate-500">Data Science</span>
                    <span className={`text-[9px] font-bold ${
                      engine.dataScience.status === 'completed' ? 'text-teal-400' :
                      engine.dataScience.status === 'active' ? 'text-violet-400' : 'text-slate-600'
                    }`}>
                      {engine.dataScience.status === 'completed' ? 'COMPLETE' :
                       engine.dataScience.status === 'active' ? 'RUNNING' : 'WAITING'}
                    </span>
                  </div>
                </div>
              </div>
            </div>

            <LiveActivityConsole
              entries={engine.activityLog}
              currentMessage={!isCompleted && !isFailed ? backendMessage : ''}
            />

            {/* Run ID */}
            {runId && (
              <div className="flex items-center gap-1.5">
                <Zap className="w-3 h-3 text-slate-600" />
                <span className="text-[9px] font-mono text-slate-600 truncate">{runId}</span>
              </div>
            )}
          </div>
        </div>

        {/* Final state: Intelligence Ready */}
        <AnimatePresence>
          {isCompleted && (
            <motion.div
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2, duration: 0.4 }}
              className="mt-6"
            >
              <ExecutionSummary onViewDashboard={onViewDashboard} />
            </motion.div>
          )}

          {isFailed && (
            <motion.div
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.4 }}
              className="mt-6 rounded-2xl border border-red-500/40 bg-gradient-to-b from-red-950/25 to-slate-950/60 p-6 text-center shadow-xl shadow-red-950/30"
            >
              <div className="flex items-center justify-center gap-2 mb-2">
                <AlertCircle className="w-5 h-5 text-red-400" />
                <h3 className="text-lg font-bold text-white tracking-tight">ANALYSIS INTERRUPTED</h3>
              </div>
              <p className="text-xs text-slate-400 mb-4 max-w-md mx-auto">
                {errorMessage || 'Execution encountered an error. You can restart the dual-agent pipeline.'}
              </p>
              <button
                onClick={onRetry}
                className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-gradient-to-r from-red-600 to-rose-600 hover:from-red-500 hover:to-rose-500 text-white text-xs font-bold shadow-lg shadow-red-600/30 transition-all cursor-pointer active:scale-95"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                <span>Retry Analysis</span>
              </button>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
};
