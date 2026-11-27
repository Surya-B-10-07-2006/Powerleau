import React from 'react';
import { motion } from 'framer-motion';
import { ArrowRight, Sparkles } from 'lucide-react';

interface Props {
  onViewDashboard: () => void;
}

const convergenceSteps = [
  'Data', 'Analysis', 'Diagnostics', 'Prediction',
  'Prescriptive', 'Validation', 'Evidence', 'Intelligence',
];

export const ExecutionSummary: React.FC<Props> = ({ onViewDashboard }) => {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.97 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.5, ease: 'easeOut' }}
      className="rounded-2xl border border-teal-500/30 bg-gradient-to-b from-teal-950/20 to-slate-950/40 p-8 text-center shadow-[0_0_40px_rgba(20,184,166,0.08)]"
    >
      {/* Convergence flow */}
      <div className="flex items-center justify-center flex-wrap gap-1 mb-6">
        {convergenceSteps.map((step, i) => (
          <React.Fragment key={step}>
            <motion.span
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.08, duration: 0.3 }}
              className="text-[9px] font-bold text-slate-400 uppercase tracking-wider"
            >
              {step}
            </motion.span>
            {i < convergenceSteps.length - 1 && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: i * 0.08 + 0.04 }}
              >
                <ArrowRight className="w-2.5 h-2.5 text-slate-600" />
              </motion.div>
            )}
          </React.Fragment>
        ))}
      </div>

      {/* Main headline */}
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2, duration: 0.4 }}
        className="flex items-center justify-center gap-2 mb-2"
      >
        <Sparkles className="w-6 h-6 text-teal-400" />
        <h2 className="text-2xl sm:text-3xl font-black text-white tracking-tight">INTELLIGENCE READY</h2>
        <Sparkles className="w-6 h-6 text-teal-400" />
      </motion.div>

      <motion.p
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.35 }}
        className="text-xs sm:text-sm text-slate-300 mb-6 max-w-lg mx-auto"
      >
        Dual-agent parallel analysis, statistical validation, and verified intelligence synthesis are complete.
      </motion.p>

      <motion.button
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.5 }}
        whileHover={{ scale: 1.03 }}
        whileTap={{ scale: 0.98 }}
        onClick={onViewDashboard}
        className="inline-flex items-center gap-3 px-8 py-3.5 rounded-xl bg-gradient-to-r from-teal-500 via-cyan-500 to-blue-600 text-white text-sm sm:text-base font-extrabold shadow-xl shadow-teal-500/30 hover:shadow-teal-500/50 hover:from-teal-400 hover:via-cyan-400 hover:to-blue-500 transition-all active:scale-95 cursor-pointer ring-2 ring-teal-400/40 tracking-wide"
      >
        <span>VIEW INTELLIGENCE OUTPUT →</span>
      </motion.button>
    </motion.div>
  );
};
