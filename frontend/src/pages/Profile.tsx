import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { apiService } from '../services/api';
import { 
  User as UserIcon, 
  Mail, 
  ShieldCheck, 
  Sun, 
  Moon, 
  Monitor, 
  Database, 
  FileSpreadsheet, 
  BarChart3, 
  Download, 
  Trash2, 
  Play, 
  ExternalLink,
  Cpu,
  Sparkles,
  PhoneCall,
  CheckCircle2,
  AlertCircle
} from 'lucide-react';

export const Profile: React.FC = () => {
  const { user, logout } = useAuth();
  const { theme, setTheme } = useTheme();
  const navigate = useNavigate();

  const [activity, setActivity] = useState<any>(null);
  const [historyRuns, setHistoryRuns] = useState<any[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [healthInfo, setHealthInfo] = useState<any>(null);

  useEffect(() => {
    const loadProfileData = async () => {
      setLoading(true);
      try {
        const [actRes, histRes, healthRes] = await Promise.all([
          apiService.getProfileActivity().catch(() => ({ stats: {}, recent_datasets: [], recent_runs: [] })),
          apiService.getHistory().catch(() => ({ history: [] })) as Promise<any>,
          fetch('/api/health').then(r => r.json()).catch(() => null)
        ]);

        setActivity(actRes);
        setHistoryRuns(histRes.history || []);
        setHealthInfo(healthRes);
      } finally {
        setLoading(false);
      }
    };

    loadProfileData();
  }, []);

  const handleDeleteRun = async (runId: string) => {
    try {
      await apiService.deleteHistoryRun(runId);
      setHistoryRuns(prev => prev.filter(r => r.id !== runId));
    } catch (e) {
      alert('Failed to delete run from history');
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-10">
      
      {/* Profile Header Card */}
      <div className="p-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex flex-col md:flex-row items-center md:items-start justify-between gap-6">
        <div className="flex flex-col md:flex-row items-center gap-5 text-center md:text-left">
          <img
            src={user?.avatar || `https://api.dicebear.com/7.x/initials/svg?seed=${user?.name || 'Analyst'}`}
            alt="Profile Avatar"
            className="w-20 h-20 rounded-2xl border-2 border-blue-500/40 shadow-md"
          />
          <div>
            <div className="flex flex-wrap items-center justify-center md:justify-start gap-2">
              <h2 className="text-2xl font-black text-slate-900 dark:text-white">
                {user?.name || 'Enterprise Analyst'}
              </h2>
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300">
                Verified Member
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 flex items-center justify-center md:justify-start gap-1.5">
              <Mail className="w-3.5 h-3.5" />
              <span>{user?.email || 'analyst@enterprise.com'}</span>
            </p>
            <p className="text-[11px] text-slate-400 mt-1">
              Member since {user?.created_at ? new Date(user.created_at).toLocaleDateString() : '2026'}
            </p>
          </div>
        </div>

        <button
          onClick={() => { logout(); navigate('/auth'); }}
          className="px-5 py-2.5 rounded-xl text-xs font-semibold border border-red-200 dark:border-red-900 text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/30 transition"
        >
          Sign Out
        </button>
      </div>

      {/* Activity Statistics Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
        <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-blue-50 dark:bg-blue-950 text-blue-600 dark:text-blue-400 flex items-center justify-center font-bold">
            <FileSpreadsheet className="w-6 h-6" />
          </div>
          <div>
            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Datasets Uploaded</span>
            <span className="text-2xl font-black text-slate-900 dark:text-white">
              {activity?.stats?.datasets_uploaded || 0}
            </span>
          </div>
        </div>

        <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-indigo-50 dark:bg-indigo-950 text-indigo-600 dark:text-indigo-400 flex items-center justify-center font-bold">
            <BarChart3 className="w-6 h-6" />
          </div>
          <div>
            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Analyses Completed</span>
            <span className="text-2xl font-black text-slate-900 dark:text-white">
              {activity?.stats?.analyses_completed || 0}
            </span>
          </div>
        </div>

        <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-emerald-50 dark:bg-emerald-950 text-emerald-600 dark:text-emerald-400 flex items-center justify-center font-bold">
            <Download className="w-6 h-6" />
          </div>
          <div>
            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Exports Generated</span>
            <span className="text-2xl font-black text-slate-900 dark:text-white">
              {activity?.stats?.exports_generated || 0}
            </span>
          </div>
        </div>
      </div>

      {/* Row: System Health & Global Theme Settings */}
      <div className="grid md:grid-cols-2 gap-8">
        
        {/* Global Theme Settings */}
        <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">
            Global Theme Preferences
          </h3>
          <p className="text-xs text-slate-500">
            Control the appearance across all 5 pages. Saved automatically in localStorage.
          </p>

          <div className="grid grid-cols-3 gap-3 pt-2">
            <button
              onClick={() => setTheme('light')}
              className={`p-4 rounded-xl border flex flex-col items-center justify-center gap-2 transition ${
                theme === 'light'
                  ? 'border-blue-500 bg-blue-50/50 dark:bg-blue-950/40 text-blue-600 font-bold'
                  : 'border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'
              }`}
            >
              <Sun className="w-5 h-5" />
              <span className="text-xs">Light Mode</span>
            </button>

            <button
              onClick={() => setTheme('dark')}
              className={`p-4 rounded-xl border flex flex-col items-center justify-center gap-2 transition ${
                theme === 'dark'
                  ? 'border-blue-500 bg-blue-50/50 dark:bg-blue-950/40 text-blue-600 font-bold'
                  : 'border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'
              }`}
            >
              <Moon className="w-5 h-5" />
              <span className="text-xs">Dark Mode</span>
            </button>

            <button
              onClick={() => setTheme('system')}
              className={`p-4 rounded-xl border flex flex-col items-center justify-center gap-2 transition ${
                theme === 'system'
                  ? 'border-blue-500 bg-blue-50/50 dark:bg-blue-950/40 text-blue-600 font-bold'
                  : 'border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'
              }`}
            >
              <Monitor className="w-5 h-5" />
              <span className="text-xs">System Match</span>
            </button>
          </div>
        </div>

        {/* Backend & Integration Telemetry */}
        <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">
            Platform Engine Telemetry
          </h3>
          <p className="text-xs text-slate-500">
            Current connection status of storage and external analytical intelligence services.
          </p>

          <div className="space-y-2.5 pt-2 text-xs">
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Database className="w-4 h-4 text-emerald-500" />
                <span className="font-semibold text-slate-800 dark:text-slate-200">MongoDB Persistence</span>
              </div>
              <span className="text-emerald-600 dark:text-emerald-400 font-bold">
                {healthInfo?.database_connected ? 'Connected (Port 27017)' : 'Memory Cache Active'}
              </span>
            </div>

            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-blue-500" />
                <span className="font-semibold text-slate-800 dark:text-slate-200">Groq Reasoning Engine</span>
              </div>
              <span className="text-blue-600 dark:text-blue-400 font-bold">
                {healthInfo?.groq_configured ? 'API Connected' : 'Deterministic Fallback Ready'}
              </span>
            </div>

            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <PhoneCall className="w-4 h-4 text-cyan-500" />
                <span className="font-semibold text-slate-800 dark:text-slate-200">Twilio WhatsApp Dispatch</span>
              </div>
              <span className="text-cyan-600 dark:text-cyan-400 font-bold">
                {healthInfo?.twilio_configured ? 'Operational' : 'Simulated Ready'}
              </span>
            </div>
          </div>
        </div>

      </div>

      {/* Analysis History & Reproducibility Table */}
      <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">
              Analysis History & Reproducibility Ledger
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Review, re-run, or inspect previous analytical intelligence runs.
            </p>
          </div>
          <Link
            to="/dashboard"
            className="px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-blue-600 text-white hover:bg-blue-700 transition"
          >
            New Analysis
          </Link>
        </div>

        {historyRuns.length === 0 ? (
          <p className="text-xs text-slate-400 text-center py-6">
            No analysis runs recorded yet. Upload a dataset on the Dashboard to create your first intelligence run.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 dark:bg-slate-800 text-slate-500 font-semibold border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="py-3 px-4">Run ID</th>
                  <th className="py-3 px-4">Dataset</th>
                  <th className="py-3 px-4">Date</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800 text-slate-700 dark:text-slate-300">
                {historyRuns.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/40">
                    <td className="py-3 px-4 font-mono font-bold text-slate-900 dark:text-white">
                      {r.id}
                    </td>
                    <td className="py-3 px-4">{r.dataset_name || 'Dataset'}</td>
                    <td className="py-3 px-4 text-slate-400">
                      {new Date(r.created_at).toLocaleString()}
                    </td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-0.5 rounded text-[11px] font-semibold ${
                        r.status === 'completed' ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300' :
                        r.status === 'running' ? 'bg-blue-100 text-blue-700 dark:bg-blue-950/60 dark:text-blue-300' :
                        'bg-red-100 text-red-700 dark:bg-red-950/60 dark:text-red-300'
                      }`}>
                        {r.status}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right">
                      <div className="flex items-center justify-end gap-3">
                        {r.status === 'completed' && (
                          <Link
                            to={`/intelligence/${r.id}`}
                            className="text-blue-600 dark:text-blue-400 hover:underline font-semibold flex items-center gap-1"
                          >
                            <span>Open</span>
                            <ExternalLink className="w-3.5 h-3.5" />
                          </Link>
                        )}
                        <button
                          onClick={() => handleDeleteRun(r.id)}
                          title="Delete from history"
                          className="text-slate-400 hover:text-red-500 transition"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

    </div>
  );
};
