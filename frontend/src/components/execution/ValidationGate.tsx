import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ShieldCheck, Loader2 } from 'lucide-react';
import type { ExecutionStageStatus } from './types';

interface Props {
  status: ExecutionStageStatus;
}

const checks = [
  'Calculation lineage',
  'Chart integrity',
  'Model evaluation',
  'Evidence provenance',
  'Unsupported analyses flagged',
];

export const ValidationGate: React.FC<Props> = ({ status }) => {
  const isActive = status === 'active';
  const isDone = status === 'completed';

  return (
    <div className={`rounded-xl border p-4 transition-all duration-500 ${
      isActive ? 'border-amber-500/40 bg-amber-950/10 shadow-[0_0_16px_rgba(245,158,11,0.08)]' :
      isDone ? 'border-teal-500/30 bg-teal-950/10' :
      'border-slate-700/40 bg-slate-900/20'
    }`}>
      <div className="flex items-center gap-2 mb-3">
        {isActive ? (
          <motion.div animate={{ rotate: 360 }} transition={{ duration: 2, repeat: Infinity, ease: 'linear' }}>
            <Loader2 className="w-4 h-4 text-amber-400" />
          </motion.div>
        ) : (
          <ShieldCheck className={`w-4 h-4 ${isDone ? 'text-teal-400' : 'text-slate-600'}`} />
        )}
        <span className={`text-xs font-bold ${isActive ? 'text-amber-300' : isDone ? 'text-teal-300' : 'text-slate-500'}`}>
          Validation Gate
        </span>
        {isDone && (
          <motion.span
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            className="ml-auto text-[9px] font-bold uppercase tracking-widest px-2 py-0.5 rounded border bg-teal-500/10 text-teal-400 border-teal-500/30"
          >
            EVIDENCE READY
          </motion.span>
        )}
      </div>

      <div className="space-y-1">
        {checks.map((check, i) => (
          <div key={check} className="flex items-center gap-2">
            <AnimatePresence>
              {isDone ? (
                <motion.div
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ delay: i * 0.06, type: 'spring', stiffness: 400 }}
                >
                  <div className="w-2 h-2 rounded-full bg-teal-400 shrink-0" />
                </motion.div>
              ) : (
                <div className={`w-2 h-2 rounded-full shrink-0 ${isActive ? 'bg-amber-400/60' : 'bg-slate-700'}`} />
              )}
            </AnimatePresence>
            <span className={`text-[10px] ${isDone ? 'text-teal-300' : isActive ? 'text-amber-300/70' : 'text-slate-600'}`}>
              {check}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
};
