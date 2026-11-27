import React from 'react';
import { ShieldCheck, Database, Cpu, Lock, Sparkles } from 'lucide-react';

export const Footer: React.FC = () => {
  return (
    <footer className="border-t border-slate-200 dark:border-slate-800 bg-white/60 dark:bg-slate-900/60 backdrop-blur-sm py-10 transition-colors">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col md:flex-row items-center justify-between gap-6">
          
          <div className="flex items-center space-x-3">
            <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center text-white shadow-sm">
              <ShieldCheck className="w-4 h-4" />
            </div>
            <div>
              <p className="text-sm font-bold text-slate-800 dark:text-slate-100">
                PowerLeau Analytics Platform
              </p>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Verified Intelligence for Descriptive, Diagnostic, Predictive & Prescriptive Analytics
              </p>
            </div>
          </div>

          {/* Core Trust Indicators */}
          <div className="flex flex-wrap items-center gap-6 text-xs text-slate-500 dark:text-slate-400">
            <span className="flex items-center gap-1.5">
              <ShieldCheck className="w-3.5 h-3.5 text-green-500" /> Mathematical Provenance
            </span>
            <span className="flex items-center gap-1.5">
              <Cpu className="w-3.5 h-3.5 text-blue-500" /> Dual Autonomous Agents
            </span>
            <span className="flex items-center gap-1.5">
              <Lock className="w-3.5 h-3.5 text-indigo-500" /> Zero Hallucination AI
            </span>
          </div>

          <p className="text-xs text-slate-400 dark:text-slate-500">
            © {new Date().getFullYear()} PowerLeau Inc. Enterprise-Grade.
          </p>

        </div>
      </div>
    </footer>
  );
};
