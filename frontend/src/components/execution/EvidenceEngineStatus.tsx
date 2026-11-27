import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Database, ArrowRight } from 'lucide-react';
import type { ExecutionStageStatus } from './types';

interface Props {
  status: ExecutionStageStatus;
}

const flow = ['Result', 'Source Columns', 'Calculation', 'Validation', 'Evidence'];

export const EvidenceEngineStatus: React.FC<Props> = ({ status }) => {
  const isDone = status === 'completed';
  const isActive = status === 'active';

  return (
    <div className={`rounded-xl border p-4 transition-all duration-500 ${
      isActive ? 'border-blue-500/40 bg-blue-950/10' :
      isDone ? 'border-teal-500/30 bg-teal-950/10' :
      'border-slate-700/40 bg-slate-900/20'
    }`}>
      <div className="flex items-center gap-2 mb-3">
        <Database className={`w-4 h-4 ${isDone ? 'text-teal-400' : isActive ? 'text-blue-400' : 'text-slate-600'}`} />
        <span className={`text-xs font-bold ${isDone ? 'text-teal-300' : isActive ? 'text-blue-300' : 'text-slate-500'}`}>
          Evidence Engine
        </span>
      </div>

      {/* Flow visualization */}
      <div className="flex items-center gap-1 flex-wrap">
        {flow.map((step, i) => (
          <React.Fragment key={step}>
            <AnimatePresence>
              {(isActive || isDone) && (
                <motion.span
                  initial={{ opacity: 0, scale: 0.8 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ delay: i * 0.08 }}
                  className={`text-[9px] font-bold px-2 py-0.5 rounded border ${
                    isDone
                      ? 'bg-teal-500/10 border-teal-500/30 text-teal-300'
                      : 'bg-blue-500/10 border-blue-500/30 text-blue-300'
                  }`}
                >
                  {step}
                </motion.span>
              )}
            </AnimatePresence>
            {i < flow.length - 1 && (isActive || isDone) && (
              <ArrowRight className="w-2.5 h-2.5 text-slate-600 shrink-0" />
            )}
          </React.Fragment>
        ))}
      </div>

      <AnimatePresence>
        {isDone && (
          <motion.div
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            className="mt-3 text-center text-[10px] font-bold text-teal-300 uppercase tracking-wider"
          >
            ✓ ANALYSIS VERIFIED
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};
