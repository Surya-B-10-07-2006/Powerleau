import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { CheckCircle2, Loader2, Clock } from 'lucide-react';
import type { AgentState } from './types';

interface Props {
  name: string;
  purpose: string;
  stream: string[];
  state: AgentState;
  accent: 'cyan' | 'violet';
  finalLabel: string;
}

const accentMap = {
  cyan: {
    border: 'border-cyan-500/40',
    bg: 'bg-cyan-950/15',
    glow: 'shadow-[0_0_24px_rgba(34,211,238,0.10)]',
    activeBorder: 'border-cyan-400/50',
    title: 'text-cyan-300',
    badge: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/30',
    dot: 'bg-cyan-400',
    opActive: 'text-cyan-300',
    opDone: 'text-teal-400',
    ring: 'border-cyan-500/60',
    ringGlow: 'shadow-[0_0_12px_rgba(34,211,238,0.25)]',
    finalBg: 'bg-cyan-500/10 border-cyan-500/30 text-cyan-300',
  },
  violet: {
    border: 'border-violet-500/40',
    bg: 'bg-violet-950/15',
    glow: 'shadow-[0_0_24px_rgba(139,92,246,0.10)]',
    activeBorder: 'border-violet-400/50',
    title: 'text-violet-300',
    badge: 'bg-violet-500/20 text-violet-300 border-violet-500/30',
    dot: 'bg-violet-400',
    opActive: 'text-violet-300',
    opDone: 'text-teal-400',
    ring: 'border-violet-500/60',
    ringGlow: 'shadow-[0_0_12px_rgba(139,92,246,0.25)]',
    finalBg: 'bg-violet-500/10 border-violet-500/30 text-violet-300',
  },
};

export const AgentExecutionStream: React.FC<Props> = ({
  name, purpose, stream, state, accent, finalLabel,
}) => {
  const a = accentMap[accent];
  const isActive = state.status === 'active';
  const isDone = state.status === 'completed';
  const isWaiting = state.status === 'waiting';

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className={`rounded-2xl border p-4 transition-all duration-500 ${
        isActive ? `${a.activeBorder} ${a.bg} ${a.glow}` :
        isDone ? `${a.border} ${a.bg}` :
        'border-slate-700/40 bg-slate-900/20'
      }`}
    >
      {/* Header */}
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="flex items-center gap-2.5">
          {/* Status ring */}
          <div className={`w-8 h-8 rounded-lg border-2 flex items-center justify-center shrink-0 transition-all duration-500 ${
            isActive ? `${a.ring} ${a.ringGlow}` :
            isDone ? 'border-teal-500/50' :
            'border-slate-700/50'
          }`}>
            {isActive && (
              <motion.div
                className={`w-2 h-2 rounded-full ${a.dot}`}
                animate={{ scale: [1, 1.4, 1], opacity: [1, 0.6, 1] }}
                transition={{ duration: 1.2, repeat: Infinity }}
              />
            )}
            {isDone && <CheckCircle2 className="w-4 h-4 text-teal-400" />}
            {isWaiting && <Clock className="w-3.5 h-3.5 text-slate-600" />}
          </div>
          <div>
            <p className={`text-xs font-bold ${isActive || isDone ? a.title : 'text-slate-500'}`}>{name}</p>
            <p className="text-[10px] text-slate-500 leading-tight">{purpose}</p>
          </div>
        </div>
        {isActive && (
          <motion.span
            animate={{ opacity: [1, 0.4, 1] }}
            transition={{ duration: 1.2, repeat: Infinity }}
            className={`text-[9px] font-bold uppercase tracking-widest px-2 py-0.5 rounded border ${a.badge}`}
          >
            EXECUTING
          </motion.span>
        )}
        {isDone && (
          <span className="text-[9px] font-bold uppercase tracking-widest px-2 py-0.5 rounded border bg-teal-500/10 text-teal-400 border-teal-500/30">
            COMPLETE
          </span>
        )}
      </div>

      {/* Operations stream */}
      {!isWaiting && (
        <div className="space-y-1 max-h-48 overflow-y-auto scrollbar-none">
          <AnimatePresence initial={false}>
            {stream.map((op, i) => {
              const done = state.completedOps.includes(op);
              const current = state.currentOp === op && isActive;
              if (isWaiting) return null;
              return (
                <motion.div
                  key={op}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.03, duration: 0.25 }}
                  className="flex items-center gap-2"
                >
                  {done ? (
                    <CheckCircle2 className="w-3 h-3 text-teal-400 shrink-0" />
                  ) : current ? (
                    <motion.div animate={{ rotate: 360 }} transition={{ duration: 1.5, repeat: Infinity, ease: 'linear' }}>
                      <Loader2 className={`w-3 h-3 ${a.opActive} shrink-0`} />
                    </motion.div>
                  ) : (
                    <div className="w-3 h-3 shrink-0 flex items-center justify-center">
                      <div className="w-1 h-1 rounded-full bg-slate-700" />
                    </div>
                  )}
                  <span className={`text-[10px] ${done ? a.opDone : current ? a.opActive : 'text-slate-600'} transition-colors duration-300`}>
                    {op}
                  </span>
                </motion.div>
              );
            })}
          </AnimatePresence>
        </div>
      )}

      {/* Final label */}
      <AnimatePresence>
        {isDone && (
          <motion.div
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            className={`mt-3 px-3 py-2 rounded-lg border text-[10px] font-bold uppercase tracking-wider text-center ${a.finalBg}`}
          >
            ✓ {finalLabel}
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
};
