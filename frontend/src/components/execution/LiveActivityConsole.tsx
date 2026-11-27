import React, { useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Terminal } from 'lucide-react';
import type { ActivityEntry } from './types';

interface Props {
  entries: ActivityEntry[];
  currentMessage: string;
}

export const LiveActivityConsole: React.FC<Props> = ({ entries, currentMessage }) => {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [entries.length]);

  return (
    <div className="rounded-xl border border-slate-700/50 bg-slate-950/60 overflow-hidden">
      {/* Header */}
      <div className="flex items-center gap-2 px-3 py-2 border-b border-slate-700/40 bg-slate-900/40">
        <Terminal className="w-3.5 h-3.5 text-slate-400" />
        <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">Live Engine Activity</span>
        <motion.div
          className="ml-auto w-1.5 h-1.5 rounded-full bg-teal-400"
          animate={{ opacity: [1, 0.3, 1] }}
          transition={{ duration: 1.5, repeat: Infinity }}
        />
      </div>

      {/* Log entries */}
      <div className="p-3 space-y-1.5 max-h-40 overflow-y-auto scrollbar-none font-mono">
        <AnimatePresence initial={false}>
          {entries.map((entry) => (
            <motion.div
              key={entry.id}
              initial={{ opacity: 0, x: -6 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.2 }}
              className="flex items-start gap-2"
            >
              <span className="text-teal-500 text-[10px] shrink-0 mt-px">›</span>
              <span className="text-[10px] text-slate-300">{entry.message}</span>
            </motion.div>
          ))}
        </AnimatePresence>

        {/* Current live message */}
        {currentMessage && (
          <motion.div
            key={currentMessage}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="flex items-start gap-2"
          >
            <motion.span
              className="text-cyan-400 text-[10px] shrink-0 mt-px"
              animate={{ opacity: [1, 0.3, 1] }}
              transition={{ duration: 0.8, repeat: Infinity }}
            >
              ▸
            </motion.span>
            <span className="text-[10px] text-cyan-300">{currentMessage}</span>
          </motion.div>
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  );
};
