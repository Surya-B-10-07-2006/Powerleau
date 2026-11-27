import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import type { IntelligenceSignal } from './types';

interface Props {
  signals: IntelligenceSignal[];
}

const colorMap = {
  cyan: 'bg-cyan-500/10 border-cyan-500/30 text-cyan-300',
  violet: 'bg-violet-500/10 border-violet-500/30 text-violet-300',
  teal: 'bg-teal-500/10 border-teal-500/30 text-teal-300',
  amber: 'bg-amber-500/10 border-amber-500/30 text-amber-300',
};

export const ProgressSignal: React.FC<Props> = ({ signals }) => {
  if (signals.length === 0) return null;

  return (
    <div className="flex flex-wrap gap-1.5">
      <AnimatePresence>
        {signals.map((sig) => (
          <motion.span
            key={sig.id}
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.8 }}
            transition={{ type: 'spring', stiffness: 400, damping: 25 }}
            className={`px-2 py-0.5 rounded border text-[9px] font-bold uppercase tracking-widest ${colorMap[sig.color]}`}
          >
            ✓ {sig.label}
          </motion.span>
        ))}
      </AnimatePresence>
    </div>
  );
};
