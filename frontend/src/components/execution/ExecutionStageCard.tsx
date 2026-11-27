import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { CheckCircle2, AlertCircle, Clock, SkipForward, Loader2 } from 'lucide-react';
import type { ExecutionStage as ExecutionStageType } from './types';

interface Props {
  stage: ExecutionStageType;
  index: number;
  isParallel?: boolean;
}

const statusConfig = {
  waiting: {
    border: 'border-slate-700/50',
    bg: 'bg-slate-900/40',
    text: 'text-slate-500',
    dot: 'bg-slate-600',
  },
  active: {
    border: 'border-cyan-500/60',
    bg: 'bg-cyan-950/20',
    text: 'text-cyan-300',
    dot: 'bg-cyan-400',
  },
  completed: {
    border: 'border-teal-500/40',
    bg: 'bg-teal-950/10',
    text: 'text-teal-300',
    dot: 'bg-teal-400',
  },
  failed: {
    border: 'border-red-500/60',
    bg: 'bg-red-950/20',
    text: 'text-red-300',
    dot: 'bg-red-400',
  },
  skipped: {
    border: 'border-slate-600/40',
    bg: 'bg-slate-900/20',
    text: 'text-slate-500',
    dot: 'bg-slate-500',
  },
};

export const ExecutionStageCard: React.FC<Props> = ({ stage, index, isParallel }) => {
  const cfg = statusConfig[stage.status];

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.04, duration: 0.3 }}
      className={`relative rounded-xl border px-4 py-3 ${cfg.border} ${cfg.bg} transition-all duration-500 ${
        stage.status === 'active' ? 'shadow-[0_0_16px_rgba(34,211,238,0.12)]' : ''
      }`}
    >
      {/* Active glow border animation */}
      {stage.status === 'active' && (
        <motion.div
          className="absolute inset-0 rounded-xl border border-cyan-400/30 pointer-events-none"
          animate={{ opacity: [0.3, 0.8, 0.3] }}
          transition={{ duration: 2, repeat: Infinity, ease: 'easeInOut' }}
        />
      )}

      <div className="flex items-center gap-3">
        {/* Status icon */}
        <div className="shrink-0">
          {stage.status === 'completed' && (
            <motion.div
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              transition={{ type: 'spring', stiffness: 400, damping: 20 }}
            >
              <CheckCircle2 className="w-4 h-4 text-teal-400" />
            </motion.div>
          )}
          {stage.status === 'active' && (
            <motion.div
              animate={{ rotate: 360 }}
              transition={{ duration: 2, repeat: Infinity, ease: 'linear' }}
            >
              <Loader2 className="w-4 h-4 text-cyan-400" />
            </motion.div>
          )}
          {stage.status === 'failed' && <AlertCircle className="w-4 h-4 text-red-400" />}
          {stage.status === 'skipped' && <SkipForward className="w-4 h-4 text-slate-500" />}
          {stage.status === 'waiting' && <Clock className="w-4 h-4 text-slate-600" />}
        </div>

        {/* Title + description */}
        <div className="flex-1 min-w-0">
          <p className={`text-xs font-bold truncate ${cfg.text}`}>{stage.title}</p>
          <p className="text-[10px] text-slate-500 truncate">{stage.description}</p>
        </div>

        {/* Status badge */}
        <div className="shrink-0">
          {stage.status === 'active' && (
            <motion.span
              animate={{ opacity: [1, 0.4, 1] }}
              transition={{ duration: 1.2, repeat: Infinity }}
              className="text-[9px] font-bold text-cyan-400 uppercase tracking-widest"
            >
              LIVE
            </motion.span>
          )}
          {stage.status === 'completed' && (
            <span className="text-[9px] font-bold text-teal-500 uppercase tracking-widest">DONE</span>
          )}
          {stage.status === 'failed' && (
            <span className="text-[9px] font-bold text-red-400 uppercase tracking-widest">FAIL</span>
          )}
        </div>
      </div>

      {/* Details / reason */}
      <AnimatePresence>
        {(stage.details || stage.reason) && stage.status !== 'waiting' && (
          <motion.p
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="text-[10px] text-slate-400 mt-2 pl-7 leading-relaxed"
          >
            {stage.details || stage.reason}
          </motion.p>
        )}
      </AnimatePresence>
    </motion.div>
  );
};
