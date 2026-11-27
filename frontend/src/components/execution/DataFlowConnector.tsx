import React from 'react';
import { motion } from 'framer-motion';
import type { ExecutionStageStatus } from './types';

interface Props {
  status: ExecutionStageStatus;
  vertical?: boolean;
}

export const DataFlowConnector: React.FC<Props> = ({ status, vertical = true }) => {
  const active = status === 'active' || status === 'completed';

  if (vertical) {
    return (
      <div className="flex justify-center items-center h-5 relative w-full">
        <div className="w-px h-full bg-slate-700/60 relative overflow-hidden">
          {active && (
            <motion.div
              className="absolute top-0 left-0 w-full bg-gradient-to-b from-cyan-400/0 via-cyan-400 to-cyan-400/0"
              style={{ height: '60%' }}
              animate={{ y: ['0%', '200%'] }}
              transition={{ duration: 1.2, repeat: Infinity, ease: 'linear' }}
            />
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="flex items-center justify-center w-8 relative h-px">
      <div className="h-px w-full bg-slate-700/60 relative overflow-hidden">
        {active && (
          <motion.div
            className="absolute top-0 left-0 h-full bg-gradient-to-r from-cyan-400/0 via-cyan-400 to-cyan-400/0"
            style={{ width: '60%' }}
            animate={{ x: ['-100%', '200%'] }}
            transition={{ duration: 1.2, repeat: Infinity, ease: 'linear' }}
          />
        )}
      </div>
    </div>
  );
};
