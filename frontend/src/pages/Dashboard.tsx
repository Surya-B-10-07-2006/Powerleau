import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { DatasetItem } from '../types';
import { AutonomousExecutionEngine } from '../components/execution';
import { 
  UploadCloud, 
  FileSpreadsheet, 
  ShieldCheck, 
  CheckCircle2, 
  Cpu, 
  BarChart3, 
  AlertCircle, 
  Play, 
  Search
} from 'lucide-react';

export const Dashboard: React.FC = () => {
  const [dragActive, setDragActive] = useState<boolean>(false);
  const [isUploading, setIsUploading] = useState<boolean>(false);
  const [currentDataset, setCurrentDataset] = useState<DatasetItem | null>(null);
  const [activeTab, setActiveTab] = useState<'schema' | 'quality' | 'lineage' | 'preview'>('schema');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState<string>('');

  // Analysis execution state
  const [isAnalyzing, setIsAnalyzing] = useState<boolean>(false);
  const [activeRunId, setActiveRunId] = useState<string | null>(null);
  const [analysisStage, setAnalysisStage] = useState<string>('queued');
  const [analysisProgress, setAnalysisProgress] = useState<number>(0);
  const [stageMessage, setStageMessage] = useState<string>('');

  const fileInputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  // Handle Drag & Drop
  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileUpload(e.dataTransfer.files[0]);
    }
  };

  const handleFileUpload = async (file: File) => {
    setIsUploading(true);
    setErrorMsg(null);
    try {
      const res: any = await apiService.uploadDataset(file);
      setCurrentDataset(res.dataset);
    } catch (err: any) {
      setErrorMsg(err.message || 'Dataset upload and profiling failed.');
    } finally {
      setIsUploading(false);
    }
  };

  // Launch Dual-Agent Analysis Pipeline
  const handleStartAnalysis = async () => {
    if (!currentDataset) return;
    setIsAnalyzing(true);
    setErrorMsg(null);
    try {
      const startRes: any = await apiService.startAnalysis(currentDataset.id);
      setActiveRunId(startRes.run_id);
      setAnalysisStage('initializing');
      setAnalysisProgress(15);
      setStageMessage('Initializing execution telemetry...');
    } catch (err: any) {
      setErrorMsg(err.message || 'Could not launch dual-agent pipeline.');
      setIsAnalyzing(false);
    }
  };

  // Poll analysis status
  useEffect(() => {
    if (!isAnalyzing || !activeRunId) return;

    const interval = setInterval(async () => {
      try {
        const statusRes: any = await apiService.getAnalysisStatus(activeRunId);
        setAnalysisStage(statusRes.stage);
        setAnalysisProgress(statusRes.progress_pct);
        setStageMessage(statusRes.current_message);

        if (statusRes.status === 'completed') {
          clearInterval(interval);
          setAnalysisStage('completed');
          setAnalysisProgress(100);
          setStageMessage('Verified intelligence assembled and ready.');
          // Do NOT automatically navigate to /intelligence.
          // Keep user on the execution screen showing INTELLIGENCE READY.
          // Navigation occurs only when user clicks "VIEW INTELLIGENCE OUTPUT →".
        } else if (statusRes.status === 'failed') {
          clearInterval(interval);
          setAnalysisStage('failed');
          setErrorMsg(statusRes.current_message || statusRes.error || 'Autonomous execution stopped before completion.');
          // Keep isAnalyzing true so the engine shows the failure state with Retry Analysis
        }
      } catch (e) {
        // Continue polling
      }
    }, 1000);

    return () => clearInterval(interval);
  }, [isAnalyzing, activeRunId, navigate]);

  // Filter columns by search term
  const filteredColumns = (currentDataset?.columns || []).filter(c =>
    c.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    c.physical_type.toLowerCase().includes(searchTerm.toLowerCase()) ||
    c.semantic_role.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      
      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white tracking-tight">
              Operational Analytics Center
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300">
              Dual-Agent Ready
            </span>
          </div>
          <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-1">
            Universal ingestion for any CSV, XLSX, JSON, or Parquet dataset with automated quality scoring.
          </p>
        </div>

        {/* Action Button: Run Analysis when dataset is loaded */}
        {currentDataset && !isAnalyzing && (
          <button
            onClick={handleStartAnalysis}
            className="px-6 py-3 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold shadow-lg shadow-blue-500/25 flex items-center justify-center gap-2 transition active:scale-95"
          >
            <Play className="w-4 h-4 fill-white" />
            <span>Run Parallel Dual-Agent Analysis</span>
          </button>
        )}
      </div>

      {/* Error Alert */}
      {errorMsg && (
        <div className="mb-6 p-4 rounded-xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 text-red-700 dark:text-red-300 text-xs flex items-center gap-3">
          <AlertCircle className="w-5 h-5 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Autonomous Execution Engine */}
      {isAnalyzing && (
        <div className="mb-10">
          <AutonomousExecutionEngine
            runId={activeRunId}
            dataset={currentDataset}
            backendStage={analysisStage}
            backendProgress={analysisProgress}
            backendMessage={stageMessage}
            backendStatus={
              analysisStage === 'completed' ? 'completed' :
              analysisStage === 'failed' ? 'failed' :
              analysisStage === 'queued' ? 'queued' : 'running'
            }
            errorMessage={errorMsg ?? undefined}
            onViewDashboard={() => navigate(`/intelligence/${activeRunId}`)}
            onRetry={async () => {
              if (!activeRunId) return;
              setIsAnalyzing(false);
              setErrorMsg(null);
              try {
                const res: any = await apiService.rerunAnalysis(activeRunId);
                setActiveRunId(res.run_id);
                setAnalysisStage('initializing');
                setAnalysisProgress(10);
                setStageMessage('Reinitialising execution context...');
                setIsAnalyzing(true);
              } catch (err: any) {
                setErrorMsg(err.message || 'Retry failed.');
              }
            }}
          />
        </div>
      )}

      {/* If No Dataset Loaded: Upload Area */}
      {!currentDataset && (
        <div className="space-y-8">
          
          {/* Main Dropzone */}
          <div
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            className={`border-2 border-dashed rounded-3xl p-12 text-center cursor-pointer transition-all ${
              dragActive
                ? 'border-blue-500 bg-blue-50/50 dark:bg-blue-950/30 scale-[1.01]'
                : 'border-slate-300 dark:border-slate-700 hover:border-blue-400 bg-white/70 dark:bg-slate-900/70'
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,.xlsx,.xls,.json,.parquet"
              onChange={(e) => e.target.files?.[0] && handleFileUpload(e.target.files[0])}
              className="hidden"
            />
            
            <div className="w-16 h-16 rounded-2xl bg-blue-50 dark:bg-blue-950/50 text-blue-600 dark:text-blue-400 flex items-center justify-center mx-auto mb-4 shadow-xs">
              {isUploading ? (
                <div className="w-8 h-8 border-3 border-blue-500/30 border-t-blue-600 rounded-full animate-spin" />
              ) : (
                <UploadCloud className="w-8 h-8" />
              )}
            </div>

            <h3 className="text-xl font-bold text-slate-900 dark:text-white">
              {isUploading ? 'Ingesting & Profiling Dataset...' : 'Drag & Drop Your Dataset Here'}
            </h3>
            <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-2 max-w-md mx-auto">
              Drop any CSV, Excel (.xlsx), JSON, or Parquet file with arbitrary columns, case, and formatting.
            </p>

            <div className="mt-6 flex flex-wrap items-center justify-center gap-2">
              <span className="px-2.5 py-1 rounded-md text-[11px] font-semibold bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700">CSV</span>
              <span className="px-2.5 py-1 rounded-md text-[11px] font-semibold bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700">XLSX</span>
              <span className="px-2.5 py-1 rounded-md text-[11px] font-semibold bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700">JSON</span>
              <span className="px-2.5 py-1 rounded-md text-[11px] font-semibold bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700">PARQUET</span>
            </div>
          </div>

        </div>
      )}

      {/* If Dataset is Loaded: Dataset Overview, Quality, Schema, Lineage */}
      {currentDataset && (
        <div className="space-y-6">
          
          {/* Top Dataset Metrics Card */}
          <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs flex flex-wrap items-center justify-between gap-6">
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 rounded-xl bg-blue-100 dark:bg-blue-950 text-blue-600 dark:text-blue-400 flex items-center justify-center font-bold">
                <FileSpreadsheet className="w-6 h-6" />
              </div>
              <div>
                <h3 className="text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  {currentDataset.filename}
                  <span className="px-2 py-0.5 rounded-md text-xs font-semibold bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                    {currentDataset.file_format}
                  </span>
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  {currentDataset.cleaned_rows.toLocaleString()} verified rows • {currentDataset.cleaned_cols} attributes • {(currentDataset.file_size / 1024).toFixed(1)} KB
                </p>
              </div>
            </div>

            {/* Quality Score Indicator */}
            <div className="flex items-center gap-6">
              <div className="text-right">
                <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">Data Quality Score</span>
                <span className="text-2xl font-black text-slate-900 dark:text-white">
                  {currentDataset.quality_score.overall_score}
                  <span className="text-sm font-semibold text-slate-400">/100</span>
                </span>
              </div>
              <div className={`w-12 h-12 rounded-xl flex items-center justify-center font-black text-xl text-white ${
                currentDataset.quality_score.grade === 'A' ? 'bg-emerald-500' :
                currentDataset.quality_score.grade === 'B' ? 'bg-blue-500' :
                currentDataset.quality_score.grade === 'C' ? 'bg-amber-500' : 'bg-red-500'
              }`}>
                {currentDataset.quality_score.grade}
              </div>
              <button
                onClick={() => setCurrentDataset(null)}
                className="px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-semibold text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition"
              >
                Change Dataset
              </button>
            </div>
          </div>

          {/* Tab Navigation */}
          <div className="flex border-b border-slate-200 dark:border-slate-800 text-sm font-semibold">
            <button
              onClick={() => setActiveTab('schema')}
              className={`pb-3 px-4 border-b-2 transition-all ${activeTab === 'schema' ? 'border-blue-600 text-blue-600 dark:text-blue-400' : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-300'}`}
            >
              Schema & Semantic Roles ({currentDataset.columns.length})
            </button>
            <button
              onClick={() => setActiveTab('quality')}
              className={`pb-3 px-4 border-b-2 transition-all ${activeTab === 'quality' ? 'border-blue-600 text-blue-600 dark:text-blue-400' : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-300'}`}
            >
              Quality Assessment
            </button>
            <button
              onClick={() => setActiveTab('lineage')}
              className={`pb-3 px-4 border-b-2 transition-all ${activeTab === 'lineage' ? 'border-blue-600 text-blue-600 dark:text-blue-400' : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-300'}`}
            >
              Cleaning Lineage ({currentDataset.cleaning_lineage.length})
            </button>
            <button
              onClick={() => setActiveTab('preview')}
              className={`pb-3 px-4 border-b-2 transition-all ${activeTab === 'preview' ? 'border-blue-600 text-blue-600 dark:text-blue-400' : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-300'}`}
            >
              Cleaned Data Preview
            </button>
          </div>

          {/* Tab 1: Schema & Semantic Roles */}
          {activeTab === 'schema' && (
            <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 overflow-hidden shadow-xs">
              
              {/* Search Bar */}
              <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between gap-4">
                <div className="relative flex-1 max-w-sm">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    placeholder="Filter column name, type, or role..."
                    className="w-full pl-9 pr-3 py-1.5 rounded-lg text-xs bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 focus:outline-none focus:ring-1 focus:ring-blue-500 text-slate-900 dark:text-white"
                  />
                </div>
                <span className="text-xs text-slate-400">
                  Showing {filteredColumns.length} of {currentDataset.columns.length} columns
                </span>
              </div>

              {/* Table */}
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-600 dark:text-slate-300 font-bold border-b border-slate-200 dark:border-slate-800 uppercase tracking-wider">
                    <tr>
                      <th className="py-3 px-4">Column Name</th>
                      <th className="py-3 px-4">Physical Type</th>
                      <th className="py-3 px-4">Detected Semantic Role</th>
                      <th className="py-3 px-4">Nulls</th>
                      <th className="py-3 px-4">Distinct</th>
                      <th className="py-3 px-4">Sample Values</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200 dark:divide-slate-800 text-slate-700 dark:text-slate-300">
                    {filteredColumns.map((col) => (
                      <tr key={col.name} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/40 transition">
                        <td className="py-3 px-4 font-bold text-slate-900 dark:text-white font-mono">
                          {col.name}
                        </td>
                        <td className="py-3 px-4">
                          <span className="px-2 py-0.5 rounded-md text-[11px] font-semibold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
                            {col.physical_type}
                          </span>
                        </td>
                        <td className="py-3 px-4">
                          <span className={`px-2 py-0.5 rounded-md text-[11px] font-semibold ${
                            col.semantic_role === 'monetary' ? 'bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300' :
                            col.semantic_role === 'target_candidate' ? 'bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300' :
                            col.semantic_role === 'datetime' ? 'bg-cyan-100 dark:bg-cyan-950 text-cyan-700 dark:text-cyan-300' :
                            col.semantic_role === 'identifier' ? 'bg-slate-100 dark:bg-slate-800 text-slate-500' :
                            'bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300'
                          }`}>
                            {col.semantic_role}
                          </span>
                        </td>
                        <td className="py-3 px-4">
                          {col.null_count} ({col.null_percentage}%)
                        </td>
                        <td className="py-3 px-4">
                          {col.unique_count}
                        </td>
                        <td className="py-3 px-4 font-mono text-slate-500 dark:text-slate-400 truncate max-w-xs">
                          {col.sample_values.slice(0, 3).map(v => String(v)).join(', ')}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Tab 2: Quality Assessment */}
          {activeTab === 'quality' && (
            <div className="space-y-6">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
                  <span className="text-xs font-bold text-slate-400 uppercase">Completeness</span>
                  <p className="text-2xl font-black text-slate-900 dark:text-white mt-1">
                    {currentDataset.quality_score.completeness_score}%
                  </p>
                  <p className="text-[11px] text-slate-500 mt-1">Cell completeness ratio</p>
                </div>
                <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
                  <span className="text-xs font-bold text-slate-400 uppercase">Uniqueness</span>
                  <p className="text-2xl font-black text-slate-900 dark:text-white mt-1">
                    {currentDataset.quality_score.uniqueness_score}%
                  </p>
                  <p className="text-[11px] text-slate-500 mt-1">Zero exact row duplicates</p>
                </div>
                <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
                  <span className="text-xs font-bold text-slate-400 uppercase">Validity</span>
                  <p className="text-2xl font-black text-slate-900 dark:text-white mt-1">
                    {currentDataset.quality_score.validity_score}%
                  </p>
                  <p className="text-[11px] text-slate-500 mt-1">Type conformity score</p>
                </div>
                <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
                  <span className="text-xs font-bold text-slate-400 uppercase">Consistency</span>
                  <p className="text-2xl font-black text-slate-900 dark:text-white mt-1">
                    {currentDataset.quality_score.consistency_score}%
                  </p>
                  <p className="text-[11px] text-slate-500 mt-1">Variance stability index</p>
                </div>
              </div>

              <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
                <h4 className="text-sm font-bold text-slate-900 dark:text-white mb-3">
                  Detected Quality Insights & Recommendations
                </h4>
                <ul className="space-y-2 text-xs text-slate-600 dark:text-slate-300">
                  {currentDataset.quality_score.recommendations.map((rec, i) => (
                    <li key={i} className="flex items-start gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                      <span>{rec}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          {/* Tab 3: Cleaning Lineage */}
          {activeTab === 'lineage' && (
            <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
              <h4 className="text-sm font-bold text-slate-900 dark:text-white mb-2">
                Automated Cleaning Lineage Log ({currentDataset.cleaning_lineage.length} steps)
              </h4>
              {currentDataset.cleaning_lineage.length === 0 ? (
                <p className="text-xs text-slate-500">No data cleaning steps required; dataset is pristine.</p>
              ) : (
                <div className="space-y-3">
                  {currentDataset.cleaning_lineage.map((step, idx) => (
                    <div key={idx} className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 flex items-start justify-between gap-4">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-bold text-xs text-slate-900 dark:text-white">{step.step_name}</span>
                          <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300">
                            {step.action_type}
                          </span>
                        </div>
                        <p className="text-xs text-slate-600 dark:text-slate-300 mt-1">{step.description}</p>
                      </div>
                      <span className="text-[10px] text-slate-400 font-mono">Step {idx + 1}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Tab 4: Cleaned Data Preview */}
          {activeTab === 'preview' && (
            <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 overflow-hidden shadow-xs">
              <div className="p-4 border-b border-slate-200 dark:border-slate-800">
                <span className="text-xs font-bold text-slate-600 dark:text-slate-300 uppercase">
                  Cleaned Records Sample (First 15 Rows)
                </span>
              </div>
              <div className="overflow-x-auto max-h-96">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 dark:bg-slate-800 text-slate-600 dark:text-slate-300 font-bold sticky top-0 border-b border-slate-200 dark:border-slate-800">
                    <tr>
                      {currentDataset.columns.map(c => (
                        <th key={c.name} className="py-2.5 px-3 whitespace-nowrap">{c.name}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                    {(currentDataset.preview_rows || []).map((row, rIdx) => (
                      <tr key={rIdx} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/40">
                        {currentDataset.columns.map(c => (
                          <td key={c.name} className="py-2 px-3 whitespace-nowrap font-mono text-slate-700 dark:text-slate-300">
                            {row[c.name] !== null && row[c.name] !== undefined ? String(row[c.name]) : '-'}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

        </div>
      )}

    </div>
  );
};
