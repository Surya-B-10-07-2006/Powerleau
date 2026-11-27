import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { 
  ShieldCheck, 
  BarChart3, 
  Cpu, 
  Zap, 
  TrendingUp, 
  FileSpreadsheet, 
  Layers, 
  CheckCircle2, 
  ArrowRight, 
  Sparkles,
  GitFork,
  Target,
  FileCheck
} from 'lucide-react';

export const Home: React.FC = () => {
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();

  const handleProtectedCTA = (path: string) => {
    if (isAuthenticated) {
      navigate(path);
    } else {
      navigate(`/auth?redirect=${encodeURIComponent(path)}`);
    }
  };
  return (
    <div className="relative overflow-hidden">
      
      {/* Background Decorative Ambient Gradients */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-full max-w-7xl h-[600px] pointer-events-none -z-10">
        <div className="absolute top-10 left-1/4 w-96 h-96 bg-blue-400/15 dark:bg-blue-600/10 rounded-full blur-3xl" />
        <div className="absolute top-20 right-1/4 w-96 h-96 bg-cyan-400/15 dark:bg-indigo-600/10 rounded-full blur-3xl" />
      </div>

      {/* Hero Section */}
      <section className="pt-20 pb-16 md:pt-28 md:pb-24 max-w-6xl mx-auto px-4 sm:px-6 text-center">
        
        {/* Verification Badge */}
        <div className="inline-flex items-center space-x-2 px-3.5 py-1.5 rounded-full bg-blue-100/70 dark:bg-blue-950/60 border border-blue-200 dark:border-blue-800 text-blue-700 dark:text-blue-300 text-xs font-semibold uppercase tracking-wider mb-6 shadow-xs animate-fade-in">
          <ShieldCheck className="w-4 h-4 text-blue-600 dark:text-blue-400" />
          <span>Verified Intelligence Analytics Platform</span>
        </div>

        {/* Hero Title */}
        <h1 className="text-4xl sm:text-5xl md:text-6xl font-extrabold tracking-tight text-slate-900 dark:text-white max-w-4xl mx-auto leading-tight md:leading-tight">
          Transform Raw Datasets Into <br />
          <span className="bg-gradient-to-r from-blue-600 via-indigo-600 to-cyan-500 bg-clip-text text-transparent">
            Mathematically Verified
          </span>{' '}
          Intelligence
        </h1>

        {/* Hero Subtitle */}
        <p className="mt-6 text-lg sm:text-xl text-slate-600 dark:text-slate-300 max-w-2xl mx-auto font-normal leading-relaxed">
          Zero manual configuration. Universal column understanding. Two autonomous agents run in parallel to deliver rigorous descriptive, diagnostic, predictive, and prescriptive intelligence with end-to-end evidence lineage.
        </p>

        {/* CTA Actions */}
        <div className="mt-9 flex flex-col sm:flex-row items-center justify-center gap-4">
          <button
            onClick={() => handleProtectedCTA('/dashboard')}
            className="w-full sm:w-auto px-7 py-3.5 rounded-xl text-base font-semibold text-white bg-blue-600 hover:bg-blue-700 shadow-lg shadow-blue-500/25 transition-all flex items-center justify-center gap-2 group active:scale-95"
          >
            <span>Upload & Analyze Dataset</span>
            <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
          </button>
          <button
            onClick={() => handleProtectedCTA('/intelligence')}
            className="w-full sm:w-auto px-7 py-3.5 rounded-xl text-base font-semibold text-slate-700 dark:text-slate-200 bg-white dark:bg-slate-800 hover:bg-slate-50 dark:hover:bg-slate-700 border border-slate-200 dark:border-slate-700 shadow-xs transition-all flex items-center justify-center gap-2"
          >
            <BarChart3 className="w-4 h-4 text-blue-600 dark:text-blue-400" />
            <span>Explore Intelligence Cockpit</span>
          </button>
        </div>

        {/* Quick Trust Highlights */}
        <div className="mt-12 pt-8 border-t border-slate-200/80 dark:border-slate-800/80 grid grid-cols-2 md:grid-cols-4 gap-6 text-left">
          <div className="flex items-start gap-3">
            <div className="p-2 rounded-lg bg-blue-50 dark:bg-blue-950/40 text-blue-600 dark:text-blue-400">
              <FileSpreadsheet className="w-4 h-4" />
            </div>
            <div>
              <h4 className="text-xs font-bold text-slate-900 dark:text-white uppercase tracking-wider">Universal Ingestion</h4>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">CSV, XLSX, JSON, Parquet</p>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <div className="p-2 rounded-lg bg-indigo-50 dark:bg-indigo-950/40 text-indigo-600 dark:text-indigo-400">
              <Cpu className="w-4 h-4" />
            </div>
            <div>
              <h4 className="text-xs font-bold text-slate-900 dark:text-white uppercase tracking-wider">Dual Autonomous</h4>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Analyst & Data Scientist</p>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <div className="p-2 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-600 dark:text-emerald-400">
              <ShieldCheck className="w-4 h-4" />
            </div>
            <div>
              <h4 className="text-xs font-bold text-slate-900 dark:text-white uppercase tracking-wider">Zero Hallucination</h4>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Formula-backed evidence</p>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <div className="p-2 rounded-lg bg-cyan-50 dark:bg-cyan-950/40 text-cyan-600 dark:text-cyan-400">
              <FileCheck className="w-4 h-4" />
            </div>
            <div>
              <h4 className="text-xs font-bold text-slate-900 dark:text-white uppercase tracking-wider">5 Export Formats</h4>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">PDF, PPTX, XLSX, Power BI</p>
            </div>
          </div>
        </div>

      </section>

      {/* Dual Autonomous Agents Spotlight */}
      <section className="py-16 bg-white/70 dark:bg-slate-900/70 border-y border-slate-200 dark:border-slate-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          
          <div className="text-center max-w-3xl mx-auto mb-14">
            <span className="text-xs font-bold text-blue-600 dark:text-blue-400 uppercase tracking-widest">
              Autonomous Dual-Agent Architecture
            </span>
            <h2 className="text-3xl font-extrabold text-slate-900 dark:text-white mt-2">
              Two Specialized Agents Running in Parallel
            </h2>
            <p className="text-slate-600 dark:text-slate-300 text-sm mt-3">
              Neither agent replaces the other. One reconstructs the past with mathematical precision, while the other maps out the optimal future with machine learning and prescriptive intelligence.
            </p>
          </div>

          <div className="grid md:grid-cols-2 gap-8">
            
            {/* Agent 1: Data Analyst */}
            <div className="p-8 rounded-2xl bg-gradient-to-br from-white to-blue-50/50 dark:from-slate-800 dark:to-slate-850 border border-slate-200 dark:border-slate-700 shadow-sm relative overflow-hidden group hover:border-blue-400 transition-all">
              <div className="flex items-center justify-between mb-6">
                <div className="w-12 h-12 rounded-xl bg-blue-600/10 dark:bg-blue-400/10 text-blue-600 dark:text-blue-400 flex items-center justify-center font-bold text-lg">
                  <BarChart3 className="w-6 h-6" />
                </div>
                <span className="px-3 py-1 rounded-full text-xs font-semibold bg-blue-100 text-blue-700 dark:bg-blue-900/60 dark:text-blue-300">
                  Agent 1 — Analyst
                </span>
              </div>
              <h3 className="text-xl font-bold text-slate-900 dark:text-white">
                Descriptive & Diagnostic Intelligence
              </h3>
              <p className="text-xs font-semibold text-blue-600 dark:text-blue-400 uppercase tracking-wider mt-1 mb-4">
                Core Questions: "What happened? Why did it happen?"
              </p>
              <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed mb-6">
                Computes verified KPIs, temporal trends, distributions, rankings, pairwise Pearson & Spearman correlation heatmaps, ANOVA variance drivers, and anomaly highlights. Every metric traces directly to source cells with mathematical formulas.
              </p>
              <ul className="space-y-2.5 text-xs text-slate-700 dark:text-slate-300 border-t border-slate-200 dark:border-slate-700 pt-5">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-blue-500 shrink-0" />
                  <span>Automated KPI & Period-over-Period Performance Cards</span>
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-blue-500 shrink-0" />
                  <span>Key Driver Analysis & Variance Decomposition</span>
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-blue-500 shrink-0" />
                  <span>Full Calculation Lineage & Provenance Registry</span>
                </li>
              </ul>
            </div>

            {/* Agent 2: Data Scientist */}
            <div className="p-8 rounded-2xl bg-gradient-to-br from-white to-indigo-50/50 dark:from-slate-800 dark:to-slate-850 border border-slate-200 dark:border-slate-700 shadow-sm relative overflow-hidden group hover:border-indigo-400 transition-all">
              <div className="flex items-center justify-between mb-6">
                <div className="w-12 h-12 rounded-xl bg-indigo-600/10 dark:bg-indigo-400/10 text-indigo-600 dark:text-indigo-400 flex items-center justify-center font-bold text-lg">
                  <Cpu className="w-6 h-6" />
                </div>
                <span className="px-3 py-1 rounded-full text-xs font-semibold bg-indigo-100 text-indigo-700 dark:bg-indigo-900/60 dark:text-indigo-300">
                  Agent 2 — Data Science
                </span>
              </div>
              <h3 className="text-xl font-bold text-slate-900 dark:text-white">
                Predictive & Prescriptive Intelligence
              </h3>
              <p className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 uppercase tracking-wider mt-1 mb-4">
                Core Questions: "What will happen? What should be done?"
              </p>
              <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed mb-6">
                Automatically detects problem types (Classification, Regression, Clustering, Anomaly Detection), trains real Scikit-Learn candidate models, benchmarks accuracy/F1/R², runs leakage checks, computes real SHAP importance, and simulates what-if scenarios.
              </p>
              <ul className="space-y-2.5 text-xs text-slate-700 dark:text-slate-300 border-t border-slate-200 dark:border-slate-700 pt-5">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-indigo-500 shrink-0" />
                  <span>Real Out-of-Sample Machine Learning Benchmarking</span>
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-indigo-500 shrink-0" />
                  <span>Feature Importances & Permutation Explainability</span>
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-indigo-500 shrink-0" />
                  <span>Interactive What-If Scenario Simulations & Ranked Actions</span>
                </li>
              </ul>
            </div>

          </div>

        </div>
      </section>

      {/* End-to-End Workflow Pipeline */}
      <section className="py-20 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-3xl mx-auto mb-14">
          <span className="text-xs font-bold text-blue-600 dark:text-blue-400 uppercase tracking-widest">
            Pipeline Architecture
          </span>
          <h2 className="text-3xl font-extrabold text-slate-900 dark:text-white mt-2">
            The Verified Intelligence Pipeline
          </h2>
          <p className="text-slate-600 dark:text-slate-300 text-sm mt-3">
            Every step is recorded in an immutable audit ledger, ensuring zero simulation and complete reproducibility.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          
          <div className="p-6 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-xs">
            <span className="text-xs font-mono text-blue-600 dark:text-blue-400 font-bold">STAGE 01</span>
            <h4 className="text-base font-bold text-slate-900 dark:text-white mt-2">Universal Ingestion</h4>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-2 leading-relaxed">
              Detects physical types, semantic roles (monetary, percentage, target candidate, identifier), and encoding without altering the raw file.
            </p>
          </div>

          <div className="p-6 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-xs">
            <span className="text-xs font-mono text-blue-600 dark:text-blue-400 font-bold">STAGE 02</span>
            <h4 className="text-base font-bold text-slate-900 dark:text-white mt-2">Automated Cleaning</h4>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-2 leading-relaxed">
              Deduplication, IQR winsorization, type coercion, and median/mode imputation with granular before/after transformation lineage.
            </p>
          </div>

          <div className="p-6 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-xs">
            <span className="text-xs font-mono text-blue-600 dark:text-blue-400 font-bold">STAGE 03</span>
            <h4 className="text-base font-bold text-slate-900 dark:text-white mt-2">Dual-Agent Execution</h4>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-2 leading-relaxed">
              Data Analyst executes descriptive & diagnostic routines while Data Science executes model benchmarks and prescriptive optimization in parallel.
            </p>
          </div>

          <div className="p-6 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-xs">
            <span className="text-xs font-mono text-blue-600 dark:text-blue-400 font-bold">STAGE 04</span>
            <h4 className="text-base font-bold text-slate-900 dark:text-white mt-2">Evidence & Verification</h4>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-2 leading-relaxed">
              Every KPI, correlation, and driver is registered with sample values and mathematical formulas for one-click audit verification.
            </p>
          </div>

        </div>

        {/* Action Banner */}
        <div className="mt-16 p-8 rounded-2xl bg-gradient-to-r from-blue-600 to-indigo-700 text-white shadow-xl flex flex-col md:flex-row items-center justify-between gap-6">
          <div>
            <h3 className="text-2xl font-bold">Ready to analyze your dataset?</h3>
            <p className="text-blue-100 text-sm mt-1">
              Upload any CSV, XLSX, JSON, or Parquet file and experience autonomous verified intelligence.
            </p>
          </div>
          <button
            onClick={() => handleProtectedCTA('/dashboard')}
            className="px-6 py-3 rounded-xl bg-white text-blue-600 font-semibold text-sm hover:bg-blue-50 transition shadow-md whitespace-nowrap active:scale-95"
          >
            Go to Upload Center
          </button>
        </div>

      </section>

    </div>
  );
};
