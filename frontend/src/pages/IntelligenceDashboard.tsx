import React, { useState, useEffect, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import { apiService } from '../services/api';
import { IntelligencePayload, EvidenceItem, PrescriptiveAction } from '../types';
import { 
  ResponsiveContainer, 
  LineChart, 
  Line, 
  AreaChart,
  Area,
  BarChart, 
  Bar, 
  ScatterChart,
  Scatter,
  PieChart,
  Pie,
  Legend,
  XAxis, 
  YAxis, 
  Tooltip, 
  CartesianGrid, 
  Cell 
} from 'recharts';
import { AnalystVisualization } from '../types';
import { 
  ShieldCheck, 
  BarChart3, 
  Cpu, 
  Download, 
  Share2, 
  Send, 
  Sparkles, 
  CheckCircle2, 
  AlertTriangle, 
  TrendingUp, 
  TrendingDown, 
  Info, 
  Sliders, 
  ChevronRight, 
  X, 
  RefreshCw,
  FileSpreadsheet,
  Layers,
  MessageSquare,
  HelpCircle,
  PhoneCall
} from 'lucide-react';

const chartColors = ['#2563eb', '#0f766e', '#d97706', '#7c3aed', '#dc2626', '#0891b2'];

const formatAxisLabel = (value: unknown, limit = 18) => {
  const label = String(value ?? '');
  return label.length > limit ? `${label.slice(0, limit - 1)}...` : label;
};

const getVisualizationHeight = (visualization: AnalystVisualization, dataCount: number, longestLabel: number) => {
  const type = visualization.chart_type;
  const dense = type === 'heatmap' || type === 'scatter' || type === 'area_stacked' || type === 'pie' || type === 'donut';
  const labelAllowance = Math.min(180, Math.max(0, longestLabel - 14) * 2);
  const rowAllowance = ['bar', 'pareto', 'grouped_bar', 'model_comparison', 'feature_importance', 'scenario_comparison', 'decision_matrix', 'resource_allocation', 'action_prioritization'].includes(type)
    ? Math.min(240, Math.max(0, dataCount - 6) * 18)
    : 0;
  return Math.min(760, Math.max(dense ? 430 : 360, 360 + labelAllowance + rowAllowance));
};

const VisualizationCard: React.FC<{
  visualization: AnalystVisualization;
  onEvidence: (evidenceId: string) => void;
}> = ({ visualization, onEvidence }) => {
  const type = visualization.chart_type;
  const source = visualization.source_columns?.join(' · ') || 'Calculated dataset fields';
  const chartData = visualization.data || visualization.data_points || visualization.items || visualization.bins || visualization.points || visualization.segments || visualization.slices || visualization.bars || [];
  const dataCount = Array.isArray(chartData) ? chartData.length : (visualization.cells?.length || visualization.series?.length || 0);
  const longestLabel = Array.isArray(chartData) ? Math.max(0, ...chartData.map((item: any) => String(item.label || item.category || item.segment || item.feature_name || item.resource || item.action || item.model || item.range || '').length)) : 0;
  const chartHeight = getVisualizationHeight(visualization, dataCount, longestLabel);
  const isDense = type === 'heatmap' || type === 'scatter' || type === 'area_stacked' || type === 'pie' || type === 'donut' || dataCount > 12;
  const isLine = type === 'line';
  const isArea = type === 'area' || type === 'area_stacked';
  const isPie = type === 'pie' || type === 'donut';
  const isScatter = type === 'scatter';
  const isHeatmap = type === 'heatmap';
  const isBox = type === 'box_plot';
  const isWaterfall = type === 'waterfall';
  const isHorizontal = type === 'bar' || type === 'pareto' || type === 'grouped_bar' || type === 'variance' || type === 'contribution' || type === 'model_comparison' || type === 'feature_importance' || type === 'scenario_comparison' || type === 'decision_matrix' || type === 'resource_allocation' || type === 'action_prioritization';

  const renderChart = () => {
    if (isHeatmap) {
      const columns = visualization.columns || [];
      return (
        <div className="grid gap-1 overflow-auto" style={{ gridTemplateColumns: `repeat(${Math.max(columns.length, 1)}, minmax(64px, 1fr))` }}>
          {(visualization.cells || []).map((cell: any, index: number) => (
            <div key={`${cell.row}-${cell.col}-${index}`} className="min-h-10 flex items-center justify-center rounded text-[10px] font-semibold text-white" style={{ backgroundColor: `rgba(37, 99, 235, ${Math.min(1, Math.max(0.12, Math.abs(cell.value || 0)))})` }} title={`${cell.row} / ${cell.col}: ${cell.value}`}>
              {Number(cell.value).toFixed(2)}
            </div>
          ))}
        </div>
      );
    }
    if (type === 'confusion_matrix') {
      const matrix = visualization.data?.matrix || [];
      const labels = visualization.data?.labels || [];
      return <div className="grid gap-1" style={{ gridTemplateColumns: `repeat(${Math.max(labels.length, 1)}, minmax(64px, 1fr))` }}>{matrix.flatMap((row: number[], rowIndex: number) => row.map((value, columnIndex) => <div key={`${rowIndex}-${columnIndex}`} className="min-h-12 flex flex-col items-center justify-center rounded bg-indigo-100 dark:bg-indigo-950 text-indigo-800 dark:text-indigo-200"><span className="text-[10px]">{labels[rowIndex]} / {labels[columnIndex]}</span><b>{value}</b></div>))}</div>;
    }
    if (type === 'roc_curve' || type === 'pr_curve') {
      const curve = visualization.data || {};
      const points = type === 'roc_curve' ? (curve.fpr || []).map((x: number, index: number) => ({ x, y: curve.tpr?.[index] })) : (curve.recall || []).map((x: number, index: number) => ({ x, y: curve.precision?.[index] }));
      return <ResponsiveContainer width="100%" height="100%"><LineChart data={points}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="x" type="number" /><YAxis dataKey="y" type="number" /><Tooltip /><Line dataKey="y" stroke="#7c3aed" dot={false} /></LineChart></ResponsiveContainer>;
    }
    if (type === 'calibration') {
      const curve = visualization.data || {};
      const points = (curve.mean_predicted || []).map((x: number, index: number) => ({ predicted: x, observed: curve.fraction_positive?.[index] }));
      return <ResponsiveContainer width="100%" height="100%"><LineChart data={points}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="predicted" type="number" /><YAxis dataKey="observed" type="number" /><Tooltip /><Line dataKey="observed" stroke="#0f766e" dot={{ r: 3 }} /></LineChart></ResponsiveContainer>;
    }
    if (type === 'prediction_distribution') {
      const distribution = visualization.data || {};
      const rows = distribution.bins || Object.entries(distribution.counts || {}).map(([label, count]) => ({ range: label, count }));
      return <ResponsiveContainer width="100%" height="100%"><BarChart data={rows}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="range" /><YAxis /><Tooltip /><Bar dataKey="count" fill="#d97706" /></BarChart></ResponsiveContainer>;
    }
    if (type === 'actual_vs_predicted') {
      const points = visualization.data?.points || [];
      return <ResponsiveContainer width="100%" height="100%"><LineChart data={points}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="actual" /><YAxis /><Tooltip /><Line dataKey="actual" stroke="#2563eb" dot={false} /><Line dataKey="predicted" stroke="#dc2626" dot={false} /></LineChart></ResponsiveContainer>;
    }
    if (type === 'residual_analysis') {
      const raw = visualization.data || {};
      const points = (raw.residual_sample || []).map((value: number, index: number) => ({ index: index + 1, residual: value }));
      return <ResponsiveContainer width="100%" height="100%"><LineChart data={points}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="index" /><YAxis /><Tooltip /><Line dataKey="residual" stroke="#dc2626" dot={{ r: 2 }} /></LineChart></ResponsiveContainer>;
    }
    if (type === 'prediction_interval') {
      const points = visualization.data?.points || [];
      return <ResponsiveContainer width="100%" height="100%"><LineChart data={points}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="x" /><YAxis /><Tooltip /><Line dataKey="predicted" stroke="#2563eb" /><Line dataKey="lower_95" stroke="#94a3b8" dot={false} /><Line dataKey="upper_95" stroke="#94a3b8" dot={false} /></LineChart></ResponsiveContainer>;
    }
    if (type === 'forecast') {
      const history = (visualization.data?.history || []).map((item: any) => ({ period: item.period, actual: item.actual }));
      const future = (visualization.data?.forecast || []).map((item: any) => ({ period: item.period, forecast: item.forecast, lower_95: item.lower_95, upper_95: item.upper_95 }));
      return <ResponsiveContainer width="100%" height="100%"><LineChart data={[...history, ...future]}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="period" /><YAxis /><Tooltip /><Line dataKey="actual" stroke="#2563eb" /><Line dataKey="forecast" stroke="#d97706" /><Line dataKey="lower_95" stroke="#94a3b8" dot={false} /><Line dataKey="upper_95" stroke="#94a3b8" dot={false} /></LineChart></ResponsiveContainer>;
    }
    if (type === 'sensitivity') {
      const first = visualization.data?.features?.[0];
      return <ResponsiveContainer width="100%" height="100%"><LineChart data={first?.sensitivity_curve || []}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="delta_pct" /><YAxis /><Tooltip /><Line dataKey="target_effect_pct" stroke="#0f766e" /></LineChart></ResponsiveContainer>;
    }
    if (type === 'decision_matrix' || type === 'resource_allocation') {
      const rows = type === 'decision_matrix' ? (visualization.data?.rows || []).map((row: any) => ({ label: row.action, value: row.weighted_score })) : (visualization.data?.allocations || []).map((row: any) => ({ label: row.resource, value: row.recommended_budget_share_pct }));
      return <ResponsiveContainer width="100%" height="100%"><BarChart data={rows} layout="vertical" margin={{ top: 12, right: 28, bottom: 18, left: 12 }}><CartesianGrid strokeDasharray="3 3" /><XAxis type="number" tick={{ fontSize: 11 }} /><YAxis dataKey="label" type="category" width={Math.min(190, Math.max(110, longestLabel * 7))} tickFormatter={(value) => formatAxisLabel(value)} tick={{ fontSize: 11 }} /><Tooltip labelFormatter={(value) => String(value)} /><Bar dataKey="value" fill="#0f766e" /></BarChart></ResponsiveContainer>;
    }
    if (type === 'model_comparison' || type === 'feature_importance' || type === 'scenario_comparison') {
      const rows = type === 'feature_importance' ? (visualization.data || []).map((row: any) => ({ label: row.feature_name, value: row.importance })) : type === 'scenario_comparison' ? (visualization.data || []).map((row: any) => ({ label: row.title, value: row.predicted_target_effect_pct })) : (visualization.data || []).map((row: any) => ({ label: row.model, value: row.r2_score ?? row.accuracy ?? row.silhouette_score ?? 0 }));
      return <ResponsiveContainer width="100%" height="100%"><BarChart data={rows} layout="vertical" margin={{ top: 12, right: 28, bottom: 18, left: 12 }}><CartesianGrid strokeDasharray="3 3" /><XAxis type="number" tick={{ fontSize: 11 }} /><YAxis dataKey="label" type="category" width={Math.min(210, Math.max(120, longestLabel * 7))} tickFormatter={(value) => formatAxisLabel(value)} tick={{ fontSize: 11 }} /><Tooltip labelFormatter={(value) => String(value)} /><Bar dataKey="value" fill="#6366f1" /></BarChart></ResponsiveContainer>;
    }
    if (isBox) {
      const boxes = visualization.by_segment || [visualization.overall];
      return <div className="grid sm:grid-cols-2 gap-3">{boxes.filter(Boolean).map((box: any, index: number) => (
        <div key={box.segment || index} className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/70 text-xs">
          <div className="font-bold text-slate-700 dark:text-slate-200 mb-2">{box.segment || 'Overall'}</div>
          <div className="h-3 rounded-full bg-blue-100 dark:bg-blue-950 relative"><span className="absolute inset-y-0 left-1/4 right-1/4 bg-blue-500 rounded" /><span className="absolute top-[-3px] bottom-[-3px] left-1/2 w-0.5 bg-slate-900 dark:bg-white" /></div>
          <div className="flex justify-between mt-2 text-slate-500"><span>{box.min}</span><span>Q1 {box.q1}</span><span>Med {box.median}</span><span>Q3 {box.q3}</span><span>{box.max}</span></div>
        </div>
      ))}</div>;
    }
    if (isPie) return <ResponsiveContainer width="100%" height="100%"><PieChart margin={{ top: 12, right: 24, bottom: 18, left: 24 }}><Pie data={chartData} dataKey="value" nameKey="label" cx="42%" cy="44%" outerRadius="68%" innerRadius={type === 'donut' ? '42%' : 0} label={chartData.length <= 5} labelLine={chartData.length <= 5}>{chartData.map((_: any, index: number) => <Cell key={index} fill={chartColors[index % chartColors.length]} />)}</Pie><Tooltip formatter={(value: any, _name: any, item: any) => [value, item?.payload?.label || 'Value']} /><Legend layout="vertical" align="right" verticalAlign="middle" wrapperStyle={{ maxHeight: 180, overflowY: 'auto', paddingLeft: 14, fontSize: 11 }} /></PieChart></ResponsiveContainer>;
    if (isScatter) return <ResponsiveContainer width="100%" height="100%"><ScatterChart><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="x" type="number" /><YAxis dataKey="y" type="number" /><Tooltip cursor={{ strokeDasharray: '3 3' }} /><Scatter data={chartData} fill="#2563eb" /></ScatterChart></ResponsiveContainer>;
    if (isLine || isArea) {
      if (type === 'area_stacked' && visualization.series) return <ResponsiveContainer width="100%" height="100%"><AreaChart margin={{ top: 16, right: 28, bottom: 32, left: 12 }}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="date" type="category" allowDuplicatedCategory={false} tick={{ fontSize: 10 }} /><YAxis /><Tooltip /><Legend wrapperStyle={{ paddingTop: 18, maxHeight: 72, overflowY: 'auto', fontSize: 11 }} />{visualization.series.map((series: any, index: number) => <Area key={series.name} data={series.data} dataKey="value" name={series.name} stackId="1" fill={chartColors[index % chartColors.length]} stroke={chartColors[index % chartColors.length]} />)}</AreaChart></ResponsiveContainer>;
      return <ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey={visualization.has_temporal_axis ? 'date' : 'index'} /><YAxis /><Tooltip /><Area type="monotone" dataKey="value" stroke="#2563eb" fill="#93c5fd" /></AreaChart></ResponsiveContainer>;
    }
    if (isWaterfall) {
      return <ResponsiveContainer width="100%" height="100%"><BarChart data={chartData}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="label" /><YAxis /><Tooltip /><Bar dataKey="value">{chartData.map((item: any, index: number) => <Cell key={index} fill={item.value >= 0 ? '#0f766e' : '#dc2626'} />)}</Bar></BarChart></ResponsiveContainer>;
    }
    if (isHorizontal || type === 'histogram') {
      const data = type === 'histogram' ? chartData : chartData.map((item: any) => ({ ...item, label: item.category || item.segment || item.label || item.feature_name || item.resource || item.action || item.model }));
      const dataKey = type === 'histogram' ? 'count' : (data[0]?.value !== undefined ? 'value' : 'mean');
      return <ResponsiveContainer width="100%" height="100%"><BarChart data={data} layout={isHorizontal ? 'vertical' : 'horizontal'} margin={{ top: 16, right: 28, bottom: 28, left: 12 }}><CartesianGrid strokeDasharray="3 3" /><XAxis type={isHorizontal ? 'number' : 'category'} dataKey={isHorizontal ? undefined : (type === 'histogram' ? 'range' : 'label')} tickFormatter={(value) => formatAxisLabel(value, 14)} interval={data.length > 10 ? 'preserveStartEnd' : 0} tick={{ fontSize: 10 }} /><YAxis type={isHorizontal ? 'category' : 'number'} dataKey={isHorizontal ? 'label' : undefined} width={isHorizontal ? Math.min(210, Math.max(92, longestLabel * 7)) : undefined} tickFormatter={(value) => formatAxisLabel(value)} tick={{ fontSize: 10 }} /><Tooltip labelFormatter={(value) => String(value)} /><Bar dataKey={dataKey} fill="#2563eb" radius={[0, 4, 4, 0]} /></BarChart></ResponsiveContainer>;
    }
    return <div className="h-full flex items-center justify-center text-xs text-slate-400">Calculated data is available in the evidence record.</div>;
  };

  return <article className={`p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs min-w-0 ${isDense ? 'lg:col-span-2' : ''}`}>
    <div className="flex items-start justify-between gap-4 mb-4"><div className="min-w-0"><h4 className="text-sm font-bold text-slate-900 dark:text-white break-words leading-5">{visualization.title}</h4><p className="text-[11px] text-slate-500 mt-1 leading-4">{visualization.purpose}</p></div><span className={`text-[10px] font-bold px-2 py-1 rounded shrink-0 ${visualization.diagnostic_role === 'diagnostic' ? 'bg-amber-100 text-amber-700' : 'bg-blue-100 text-blue-700'}`}>{visualization.diagnostic_role || 'descriptive'}</span></div>
    <div className="w-full min-w-0" style={{ height: chartHeight }}>{renderChart()}</div>
    <div className="mt-5 pt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between gap-3 text-[11px] text-slate-500"><span className="truncate" title={source}>Source: <code>{source}</code></span>{visualization.evidence_id && <button onClick={() => onEvidence(visualization.evidence_id!)} className="text-blue-600 dark:text-blue-400 font-semibold hover:underline shrink-0">Why this chart?</button>}</div>
  </article>;
};

export const IntelligenceDashboard: React.FC = () => {
  const { runId } = useParams<{ runId?: string }>();
  const [activeTab, setActiveTab] = useState<'analyst' | 'datascience'>('analyst');
  const [payload, setPayload] = useState<IntelligencePayload | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Evidence Drawer State
  const [selectedEvidence, setSelectedEvidence] = useState<EvidenceItem | null>(null);
  const [isEvidenceDrawerOpen, setIsEvidenceDrawerOpen] = useState<boolean>(false);

  // Conversational Q&A State
  const [qaQuery, setQaQuery] = useState<string>('');
  const [qaHistory, setQaHistory] = useState<Array<{ query: string; answer: string; value?: any }>>([]);
  const [isQaLoading, setIsQaLoading] = useState<boolean>(false);
  const [isQaOpen, setIsQaOpen] = useState<boolean>(false);
  const qaInputRef = useRef<HTMLInputElement>(null);
  const qaScrollRef = useRef<HTMLDivElement>(null);

  // Auto-focus Q&A input when panel opens
  useEffect(() => {
    if (isQaOpen && qaInputRef.current) {
      setTimeout(() => qaInputRef.current?.focus(), 80);
    }
  }, [isQaOpen]);

  // Auto-scroll Q&A chat to bottom on new messages
  useEffect(() => {
    if (qaScrollRef.current) {
      qaScrollRef.current.scrollTop = qaScrollRef.current.scrollHeight;
    }
  }, [qaHistory]);

  // WhatsApp Alert Modal
  const [isWhatsAppOpen, setIsWhatsAppOpen] = useState<boolean>(false);
  const [whatsappPhone, setWhatsappPhone] = useState<string>('');
  const [whatsappStatus, setWhatsappStatus] = useState<string | null>(null);
  const [whatsappSending, setWhatsappSending] = useState<boolean>(false);

  const [exportError, setExportError] = useState<string | null>(null);
  const [exportingFormat, setExportingFormat] = useState<string | null>(null);

  const handleExport = async (format: 'pdf' | 'pptx' | 'cleaned-csv' | 'cleaned-xlsx' | 'powerbi') => {
    if (!payload) return;
    setExportingFormat(format);
    setExportError(null);
    try {
      await apiService.downloadExport(payload.run_id, format);
    } catch (err: any) {
      setExportError(err.message || `Export failed for ${format}.`);
    } finally {
      setExportingFormat(null);
    }
  };
  const [simulationSlider, setSimulationSlider] = useState<number>(10);

  // Load Intelligence Payload — with polling for in-progress runs
  useEffect(() => {
    let pollTimer: ReturnType<typeof setTimeout> | null = null;
    let cancelled = false;

    const fetchPayload = async () => {
      setLoading(true);
      setErrorMsg(null);
      try {
        let targetRunId = runId;
        if (!targetRunId) {
          const historyRes = await apiService.getHistory() as any;
          const runs: any[] = historyRes.history || [];
          const completedRun = runs.find((r) => r.status === 'completed' && r.result);
          if (completedRun) targetRunId = completedRun.id;
        }

        if (!targetRunId) {
          setErrorMsg('No active analysis run found. Please upload a dataset from the Dashboard first.');
          return;
        }

        // Check status first — if still running, poll instead of fetching payload
        const statusRes = await apiService.getAnalysisStatus(targetRunId) as any;
        if (statusRes.status === 'running' || statusRes.status === 'queued') {
          setLoading(false);
          setErrorMsg(`Analysis is still processing (${statusRes.progress_pct ?? 0}% — ${statusRes.current_message || statusRes.stage}). Refreshing automatically...`);
          if (!cancelled) {
            pollTimer = setTimeout(fetchPayload, 2000);
          }
          return;
        }

        if (statusRes.status === 'failed') {
          setErrorMsg(statusRes.error_message || 'Analysis failed. Please re-run from the Dashboard.');
          return;
        }

        const data = await apiService.getIntelligencePayload(targetRunId) as any;
        if (!cancelled) setPayload(data);
      } catch (err: any) {
        if (!cancelled) setErrorMsg(err.message || 'Failed to load verified intelligence data.');
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    fetchPayload();
    return () => {
      cancelled = true;
      if (pollTimer) clearTimeout(pollTimer);
    };
  }, [runId]);

  const openEvidence = (evidenceId: string) => {
    if (payload?.evidence_registry && payload.evidence_registry[evidenceId]) {
      setSelectedEvidence(payload.evidence_registry[evidenceId]);
      setIsEvidenceDrawerOpen(true);
    }
  };

  const handleAskQuestion = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!qaQuery.trim() || !payload) return;
    setIsQaLoading(true);
    try {
      const res: any = await apiService.askConversationalQuery(payload.run_id, qaQuery);
      setQaHistory(prev => [
        ...prev,
        { query: res.query, answer: res.answer, value: res.value }
      ]);
      setQaQuery('');
    } catch (err: any) {
      setQaHistory(prev => [
        ...prev,
        { query: qaQuery, answer: err.message || 'Could not calculate answer from current dataset columns.' }
      ]);
    } finally {
      setIsQaLoading(false);
    }
  };

  const handleSendWhatsApp = async () => {
    if (!whatsappPhone.trim() || !payload) return;
    setWhatsappSending(true);
    setWhatsappStatus(null);
    try {
      const res: any = await apiService.sendWhatsAppAlert(payload.run_id, whatsappPhone);
      setWhatsappStatus(res.message || 'WhatsApp verified summary alert dispatched!');
    } catch (err: any) {
      setWhatsappStatus(`Failed to send alert: ${err.message}`);
    } finally {
      setWhatsappSending(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center p-6 text-center">
        <div className="w-12 h-12 border-3 border-blue-600/30 border-t-blue-600 rounded-full animate-spin mb-4" />
        <h3 className="text-lg font-bold text-slate-800 dark:text-slate-200">
          Loading Verified Intelligence Engine...
        </h3>
        <p className="text-xs text-slate-500 mt-1">Retrieving cross-agent calculation telemetry</p>
      </div>
    );
  }

  if (errorMsg || !payload) {
    return (
      <div className="max-w-2xl mx-auto my-20 p-8 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-center shadow-md">
        <div className="w-12 h-12 rounded-xl bg-blue-50 dark:bg-blue-950 text-blue-600 dark:text-blue-400 flex items-center justify-center mx-auto mb-4">
          <Info className="w-6 h-6" />
        </div>
        <h3 className="text-lg font-bold text-slate-900 dark:text-white">Analysis Data Unavailable</h3>
        <p className="text-xs text-slate-500 dark:text-slate-400 mt-2 mb-6 leading-relaxed">
          {errorMsg || 'Please upload and run an automated dataset analysis on the Dashboard.'}
        </p>
        <Link
          to="/dashboard"
          className="px-6 py-2.5 rounded-xl text-xs font-semibold bg-blue-600 text-white hover:bg-blue-700 transition"
        >
          Go to Upload Dashboard
        </Link>
      </div>
    );
  }

  const { data_analyst: analyst, data_science: ds, narrative } = payload;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      
      {/* Top Intelligence Summary & Verification Bar */}
      <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex flex-col lg:flex-row lg:items-center justify-between gap-6">
        
        {/* Dataset Info & Verification Badge */}
        <div>
          <div className="flex flex-wrap items-center gap-2 mb-1.5">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-100 dark:bg-emerald-950/80 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
              <ShieldCheck className="w-3.5 h-3.5" />
              Verified Intelligence
            </span>
            <span className="text-xs text-slate-400 dark:text-slate-500 font-mono">
              Run: {payload.run_id}
            </span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-black text-slate-900 dark:text-white tracking-tight">
            {payload.dataset_name}
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Quality: <b>{payload.data_quality_score}/100</b> (Grade {payload.data_quality_grade}) • Dual Agents Executed Concurrently
          </p>
        </div>

        {/* Exports Dropdown & WhatsApp Notification */}
        <div className="flex flex-wrap items-center gap-3">
          
          {/* WhatsApp Alert Button */}
          <button
            onClick={() => setIsWhatsAppOpen(true)}
            className="px-3.5 py-2 rounded-xl text-xs font-semibold bg-emerald-50 dark:bg-emerald-950/60 hover:bg-emerald-100 dark:hover:bg-emerald-900 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 flex items-center gap-2 transition"
          >
            <PhoneCall className="w-3.5 h-3.5" />
            <span>WhatsApp Alert</span>
          </button>

          {/* Conversational Q&A Assistant Button */}
          <button
            onClick={() => {
              setIsQaOpen(prev => !prev);
            }}
            className="px-3.5 py-2 rounded-xl text-xs font-semibold bg-blue-50 dark:bg-blue-950/60 hover:bg-blue-100 dark:hover:bg-blue-900 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800 flex items-center gap-2 transition"
          >
            <MessageSquare className="w-3.5 h-3.5" />
            <span>Ask Dataset Q&A</span>
          </button>

          {/* Export Actions */}
          <div className="flex items-center gap-1.5 bg-slate-100 dark:bg-slate-800 p-1 rounded-xl border border-slate-200 dark:border-slate-700">
            <button
              onClick={() => handleExport('pdf')}
              disabled={!!exportingFormat}
              title="Download Executive PDF"
              className="px-2.5 py-1.5 rounded-lg text-xs font-bold hover:bg-white dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 transition disabled:opacity-50"
            >
              {exportingFormat === 'pdf' ? '...' : 'PDF'}
            </button>
            <button
              onClick={() => handleExport('pptx')}
              disabled={!!exportingFormat}
              title="Download Presentation Deck"
              className="px-2.5 py-1.5 rounded-lg text-xs font-bold hover:bg-white dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 transition disabled:opacity-50"
            >
              {exportingFormat === 'pptx' ? '...' : 'PPTX'}
            </button>
            <button
              onClick={() => handleExport('cleaned-xlsx')}
              disabled={!!exportingFormat}
              title="Download Cleaned Excel Bundle"
              className="px-2.5 py-1.5 rounded-lg text-xs font-bold hover:bg-white dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 transition disabled:opacity-50"
            >
              {exportingFormat === 'cleaned-xlsx' ? '...' : 'XLSX'}
            </button>
            <button
              onClick={() => handleExport('cleaned-csv')}
              disabled={!!exportingFormat}
              title="Download Cleaned CSV"
              className="px-2.5 py-1.5 rounded-lg text-xs font-bold hover:bg-white dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 transition disabled:opacity-50"
            >
              {exportingFormat === 'cleaned-csv' ? '...' : 'CSV'}
            </button>
            <button
              onClick={() => handleExport('powerbi')}
              disabled={!!exportingFormat}
              title="Download Power BI-Compatible Assets ZIP"
              className="px-2.5 py-1.5 rounded-lg text-xs font-bold bg-amber-100 dark:bg-amber-950 text-amber-800 dark:text-amber-300 hover:bg-amber-200 transition disabled:opacity-50"
            >
              {exportingFormat === 'powerbi' ? '...' : 'Power BI'}
            </button>
          </div>

        </div>

      </div>

      {/* Export Error */}
      {exportError && (
        <div className="p-4 rounded-xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 text-red-700 dark:text-red-300 text-xs flex items-center gap-3">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{exportError}</span>
          <button onClick={() => setExportError(null)} className="ml-auto text-red-400 hover:text-red-600"><X className="w-4 h-4" /></button>
        </div>
      )}

      {/* Executive Narrative Briefing (Groq / Verified Synthesis) */}
      <div className="p-6 rounded-2xl bg-gradient-to-br from-blue-50/70 via-white to-indigo-50/50 dark:from-slate-850 dark:via-slate-900 dark:to-slate-850 border border-blue-200/80 dark:border-blue-900/60 shadow-sm relative">
        <div className="flex items-center gap-2 mb-2">
          <Sparkles className="w-4 h-4 text-blue-600 dark:text-blue-400" />
          <span className="text-xs font-extrabold uppercase tracking-wider text-blue-700 dark:text-blue-300">
            Executive Intelligence Synthesis
          </span>
        </div>
        <h3 className="text-lg font-extrabold text-slate-900 dark:text-white leading-snug">
          {narrative?.executive_headline}
        </h3>
        
        <div className="grid md:grid-cols-3 gap-6 mt-4 pt-4 border-t border-blue-100 dark:border-slate-800">

          {/* WHAT HAPPENED */}
          <div className="p-4 rounded-xl bg-white/60 dark:bg-slate-800/50 border border-blue-100 dark:border-slate-700">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-2 h-2 rounded-full bg-blue-500 shrink-0" />
              <span className="text-[10px] font-extrabold uppercase tracking-widest text-blue-600 dark:text-blue-400">What Happened</span>
            </div>
            {narrative?.operational_overview ? (
              <ul className="space-y-2">
                {narrative.operational_overview
                  .split(/(?<=\.\s)|\n+/)
                  .map((s: string) => s.trim())
                  .filter((s: string) => s.length > 8)
                  .slice(0, 5)
                  .map((line: string, i: number) => {
                    const [first, ...rest] = line.split(/[,:–]/);
                    return (
                      <li key={i} className="flex gap-2 text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                        <span className="mt-0.5 w-4 h-4 rounded-full bg-blue-100 dark:bg-blue-900/60 text-blue-600 dark:text-blue-300 flex items-center justify-center shrink-0 text-[9px] font-black">{i + 1}</span>
                        <span><strong className="text-slate-900 dark:text-white">{first.trim()}{rest.length ? ':' : ''}</strong>{rest.length ? ' ' + rest.join(':').trim() : ''}</span>
                      </li>
                    );
                  })}
              </ul>
            ) : (
              <p className="text-xs text-slate-400 italic">Observed facts analysis is loading…</p>
            )}
          </div>

          {/* WHY IT HAPPENED */}
          <div className="p-4 rounded-xl bg-white/60 dark:bg-slate-800/50 border border-blue-100 dark:border-slate-700">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-2 h-2 rounded-full bg-amber-500 shrink-0" />
              <span className="text-[10px] font-extrabold uppercase tracking-widest text-amber-600 dark:text-amber-400">Why It Happened</span>
            </div>
            {narrative?.diagnostic_explanation ? (
              <ul className="space-y-2">
                {narrative.diagnostic_explanation
                  .split(/(?<=\.\s)|\n+/)
                  .map((s: string) => s.trim())
                  .filter((s: string) => s.length > 8)
                  .slice(0, 5)
                  .map((line: string, i: number) => {
                    const [first, ...rest] = line.split(/[,:–]/);
                    return (
                      <li key={i} className="flex gap-2 text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                        <span className="mt-0.5 w-4 h-4 rounded-full bg-amber-100 dark:bg-amber-900/60 text-amber-700 dark:text-amber-300 flex items-center justify-center shrink-0 text-[9px] font-black">{i + 1}</span>
                        <span><strong className="text-slate-900 dark:text-white">{first.trim()}{rest.length ? ':' : ''}</strong>{rest.length ? ' ' + rest.join(':').trim() : ''}</span>
                      </li>
                    );
                  })}
              </ul>
            ) : (
              <p className="text-xs text-slate-400 italic">Diagnostic explanation is loading…</p>
            )}
          </div>

          {/* STRATEGIC GUIDANCE */}
          <div className="p-4 rounded-xl bg-white/60 dark:bg-slate-800/50 border border-blue-100 dark:border-slate-700">
            <div className="flex items-center gap-2 mb-3">
              <span className="w-2 h-2 rounded-full bg-emerald-500 shrink-0" />
              <span className="text-[10px] font-extrabold uppercase tracking-widest text-emerald-600 dark:text-emerald-400">Strategic Guidance</span>
            </div>
            {(narrative?.strategic_recommendations || narrative?.strategic_outlook) ? (
              <ul className="space-y-2">
                {(narrative.strategic_recommendations || narrative.strategic_outlook)
                  .split(/(?<=\.\s)|\n+/)
                  .map((s: string) => s.trim())
                  .filter((s: string) => s.length > 8)
                  .slice(0, 5)
                  .map((line: string, i: number) => {
                    const [first, ...rest] = line.split(/[,:–]/);
                    return (
                      <li key={i} className="flex gap-2 text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                        <span className="mt-0.5 w-4 h-4 rounded-full bg-emerald-100 dark:bg-emerald-900/60 text-emerald-700 dark:text-emerald-300 flex items-center justify-center shrink-0 text-[9px] font-black">{i + 1}</span>
                        <span><strong className="text-slate-900 dark:text-white">{first.trim()}{rest.length ? ':' : ''}</strong>{rest.length ? ' ' + rest.join(':').trim() : ''}</span>
                      </li>
                    );
                  })}
              </ul>
            ) : (
              <p className="text-xs text-slate-400 italic">Strategic recommendations are loading…</p>
            )}
          </div>

        </div>
      </div>

      {/* Segmented Dual-Agent View Controller */}
      <div className="flex justify-center">
        <div className="inline-flex p-1.5 rounded-2xl bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
          <button
            onClick={() => setActiveTab('analyst')}
            className={`flex items-center gap-2.5 px-6 py-2.5 rounded-xl text-xs sm:text-sm font-bold transition-all ${
              activeTab === 'analyst'
                ? 'bg-white dark:bg-slate-700 text-blue-600 dark:text-blue-300 shadow-sm'
                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100'
            }`}
          >
            <BarChart3 className="w-4 h-4" />
            <span>Agent 1: Data Analyst (Descriptive & Diagnostic)</span>
          </button>
          <button
            onClick={() => setActiveTab('datascience')}
            className={`flex items-center gap-2.5 px-6 py-2.5 rounded-xl text-xs sm:text-sm font-bold transition-all ${
              activeTab === 'datascience'
                ? 'bg-white dark:bg-slate-700 text-indigo-600 dark:text-indigo-300 shadow-sm'
                : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100'
            }`}
          >
            <Cpu className="w-4 h-4" />
            <span>Agent 2: Data Scientist (Predictive & Prescriptive)</span>
          </button>
        </div>
      </div>

      {/* ========================================================================= */}
      {/* VIEW 1: DATA ANALYST AGENT (Descriptive & Diagnostic) */}
      {/* ========================================================================= */}
      {activeTab === 'analyst' && (
        <div className="space-y-8 animate-fade-in">
          
          {/* Verified KPI Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {(analyst.kpi_cards || []).map((kpi) => (
              <div
                key={kpi.id}
                className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs flex flex-col justify-between group hover:border-blue-300 transition"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
                      {kpi.title}
                    </span>
                    <span className="text-2xl font-black text-slate-900 dark:text-white mt-1 block">
                      {kpi.formatted_value}
                    </span>
                  </div>
                  {kpi.change_rate !== null && kpi.change_rate !== undefined && (
                    <span className={`inline-flex items-center text-xs font-bold px-2 py-0.5 rounded-md ${
                      kpi.change_direction === 'up'
                        ? 'bg-emerald-50 text-emerald-600 dark:bg-emerald-950/40'
                        : kpi.change_direction === 'down'
                        ? 'bg-rose-50 text-rose-600 dark:bg-rose-950/40'
                        : 'bg-slate-100 text-slate-600 dark:bg-slate-800'
                    }`}>
                      {kpi.change_direction === 'up' ? <TrendingUp className="w-3 h-3 mr-1" /> : <TrendingDown className="w-3 h-3 mr-1" />}
                      {kpi.change_rate > 0 ? `+${kpi.change_rate}%` : `${kpi.change_rate}%`}
                    </span>
                  )}
                </div>

                <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-[11px] text-slate-500">
                  <span>Col: <code className="font-mono text-slate-700 dark:text-slate-300">{kpi.source_column}</code></span>
                  <button
                    onClick={() => openEvidence(kpi.evidence_id)}
                    className="text-blue-600 dark:text-blue-400 font-semibold hover:underline flex items-center gap-1"
                  >
                    <span>Verify</span>
                    <ShieldCheck className="w-3 h-3" />
                  </button>
                </div>
              </div>
            ))}
          </div>

          {/* Dynamic validated visualization registry */}
          <section className="space-y-4">
            <div className="flex items-end justify-between gap-3">
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white">Descriptive & Diagnostic Visualizations</h3>
                <p className="text-xs text-slate-500 mt-1">Every chart below is selected from calculated dataset relationships and linked to verification evidence.</p>
              </div>
              <span className="text-xs font-mono font-bold text-slate-500">{analyst.visualizations?.length || 0} validated visuals</span>
            </div>
            {analyst.visualizations && analyst.visualizations.length > 0 ? (
              <div className="grid lg:grid-cols-2 gap-6">
                {analyst.visualizations.map((visualization, index) => <VisualizationCard key={`${visualization.chart_type}-${visualization.title}-${index}`} visualization={visualization} onEvidence={openEvidence} />)}
              </div>
            ) : (
              <div className="p-6 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 text-sm text-slate-500">No validated visualizations were returned for this analysis. Review the skipped-analysis reasons below.</div>
            )}
            {analyst.unsupported_analyses && analyst.unsupported_analyses.length > 0 && (
              <div className="p-4 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 text-xs text-amber-800 dark:text-amber-200">
                <div className="font-bold mb-2">Visualizations skipped because the dataset did not support them</div>
                <div className="grid md:grid-cols-2 gap-2">{analyst.unsupported_analyses.map((item, index) => <div key={`${item.analysis}-${index}`}><b>{item.analysis}:</b> {item.reason}</div>)}</div>
              </div>
            )}
          </section>

          {/* Diagnostic Driver Analysis & Correlation Engine */}
          <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-100 dark:border-slate-800 pb-4">
              <div>
                <h4 className="text-base font-bold text-slate-900 dark:text-white">
                  Diagnostic Driver & Covariance Matrix
                </h4>
                <p className="text-xs text-slate-500 mt-0.5">
                  ANOVA variance decomposition and bivariate Pearson correlations.
                </p>
              </div>

              {/* Critical Notice Badge */}
              <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-amber-800 dark:text-amber-300 text-[11px] font-semibold">
                <AlertTriangle className="w-3.5 h-3.5" />
                <span>ASSOCIATION DETECTED: Causal relationship is not automatically established.</span>
              </div>
            </div>

            {/* Drivers List */}
            <div className="grid md:grid-cols-2 gap-4">
              {(analyst.diagnostic_drivers || []).map((drv, idx) => (
                <div
                  key={idx}
                  className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 flex flex-col justify-between"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-sm text-slate-900 dark:text-white">{drv.driver_name}</span>
                        <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300">
                          {drv.direction}
                        </span>
                      </div>
                      <p className="text-xs text-slate-600 dark:text-slate-300 mt-1.5 leading-relaxed">
                        {drv.narrative}
                      </p>
                    </div>
                    <div className="text-right shrink-0">
                      <span className="text-lg font-black text-blue-600 dark:text-blue-400">
                        {drv.variance_explained_pct}%
                      </span>
                      <span className="text-[10px] text-slate-400 block">Variance Share</span>
                    </div>
                  </div>

                  <div className="mt-3 pt-2 border-t border-slate-200 dark:border-slate-700 flex justify-end">
                    <button
                      onClick={() => openEvidence(drv.evidence_id)}
                      className="text-[11px] text-blue-600 dark:text-blue-400 font-semibold hover:underline flex items-center gap-1"
                    >
                      <span>Inspect Formula & Provenance</span>
                      <ChevronRight className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>

            {/* Correlations Table */}
            {(analyst.correlations || []).length > 0 && (
              <div className="pt-4">
                <h5 className="text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-3">
                  Statistically Significant Pairwise Correlations
                </h5>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 dark:bg-slate-800 text-slate-500 font-semibold border-b border-slate-200 dark:border-slate-800">
                      <tr>
                        <th className="py-2.5 px-3">Variable A</th>
                        <th className="py-2.5 px-3">Variable B</th>
                        <th className="py-2.5 px-3">Coefficient (r)</th>
                        <th className="py-2.5 px-3">p-value</th>
                        <th className="py-2.5 px-3">Strength</th>
                        <th className="py-2.5 px-3 text-right">Evidence</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200 dark:divide-slate-800 text-slate-700 dark:text-slate-300">
                      {analyst.correlations.map((corr, cIdx) => (
                        <tr key={cIdx} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/40">
                          <td className="py-2.5 px-3 font-mono font-semibold">{corr.feature_a}</td>
                          <td className="py-2.5 px-3 font-mono font-semibold">{corr.feature_b}</td>
                          <td className="py-2.5 px-3 font-bold text-blue-600 dark:text-blue-400">
                            {corr.coefficient}
                          </td>
                          <td className="py-2.5 px-3 font-mono">{corr.p_value}</td>
                          <td className="py-2.5 px-3">{corr.strength}</td>
                          <td className="py-2.5 px-3 text-right">
                            <button
                              onClick={() => openEvidence(corr.evidence_id)}
                              className="text-blue-600 dark:text-blue-400 font-semibold hover:underline"
                            >
                              Trace
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>

        </div>
      )}

      {/* ========================================================================= */}
      {/* VIEW 2: DATA SCIENCE AGENT (Predictive & Prescriptive) */}
      {/* ========================================================================= */}
      {activeTab === 'datascience' && (
        <div className="space-y-8 animate-fade-in">
          
          {/* ML Overview Banner */}
          <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs flex flex-wrap items-center justify-between gap-6">
            <div>
              <div className="flex items-center gap-2 mb-1">
                <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-indigo-100 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300">
                  {ds.problem_type} Task
                </span>
                {ds.target_variable && (
                  <span className="text-xs text-slate-500 font-medium">
                    Target: <code className="font-mono font-bold text-slate-900 dark:text-white">{ds.target_variable}</code>
                  </span>
                )}
              </div>
              <h3 className="text-xl font-black text-slate-900 dark:text-white">
                Selected Best Model: {ds.best_model_name || 'Standard Cluster Engine'}
              </h3>
              <p className="text-xs text-slate-500 mt-0.5">
                Features utilized: {ds.feature_variables.slice(0, 5).join(', ')} {ds.feature_variables.length > 5 ? `+${ds.feature_variables.length - 5} more` : ''}
              </p>
            </div>

            {/* Core Model Metric Badges */}
            <div className="flex items-center gap-3">
              {Object.entries(ds.evaluation_metrics).slice(0, 3).map(([mKey, mVal]) => (
                <div key={mKey} className="px-4 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-center">
                  <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">
                    {mKey.replace('_', ' ')}
                  </span>
                  <span className="text-base font-black text-indigo-600 dark:text-indigo-400">
                    {typeof mVal === 'number' ? mVal.toFixed(3) : String(mVal)}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Structured science report overview */}
          <section className="grid lg:grid-cols-3 gap-5">
            <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3">Dataset & Problem Understanding</h4>
              <div className="grid grid-cols-2 gap-3 text-xs"><div><span className="text-slate-400 block">Rows</span><b>{ds.dataset_understanding?.rows ?? 'n/a'}</b></div><div><span className="text-slate-400 block">Features</span><b>{ds.dataset_understanding?.feature_count ?? ds.feature_variables.length}</b></div><div><span className="text-slate-400 block">Target</span><b>{ds.dataset_understanding?.target || ds.target_variable || 'None'}</b></div><div><span className="text-slate-400 block">Target type</span><b>{ds.dataset_understanding?.target_type || 'Unsupervised'}</b></div></div>
            </div>
            <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
              <h4 className="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400 mb-3 flex items-center gap-1.5">
                <TrendingUp className="w-3.5 h-3.5" /> Key Predictive Findings
              </h4>
              <ul className="space-y-2.5">
                {(ds.predictive_findings || []).slice(0, 6).map((finding: string, index: number) => {
                  const colonIdx = finding.indexOf(':');
                  const label = colonIdx > 0 && colonIdx < 40 ? finding.slice(0, colonIdx) : null;
                  const body = label ? finding.slice(colonIdx + 1).trim() : finding;
                  return (
                    <li key={index} className="flex gap-2 items-start">
                      <span className="mt-0.5 w-5 h-5 rounded bg-indigo-100 dark:bg-indigo-900/50 text-indigo-600 dark:text-indigo-300 flex items-center justify-center shrink-0 text-[9px] font-black">{index + 1}</span>
                      <span className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                        {label && <strong className="text-slate-900 dark:text-white">{label}: </strong>}{body}
                      </span>
                    </li>
                  );
                })}
                {!(ds.predictive_findings?.length) && <li className="text-xs text-slate-400 italic">No predictive findings available.</li>}
              </ul>
            </div>
            <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
              <h4 className="text-xs font-bold uppercase tracking-wider text-emerald-600 dark:text-emerald-400 mb-3 flex items-center gap-1.5">
                <Sliders className="w-3.5 h-3.5" /> Key Prescriptive Findings
              </h4>
              <ul className="space-y-2.5">
                {(ds.prescriptive_findings || []).slice(0, 6).map((finding: string, index: number) => {
                  const colonIdx = finding.indexOf(':');
                  const label = colonIdx > 0 && colonIdx < 40 ? finding.slice(0, colonIdx) : null;
                  const body = label ? finding.slice(colonIdx + 1).trim() : finding;
                  return (
                    <li key={index} className="flex gap-2 items-start">
                      <span className="mt-0.5 w-5 h-5 rounded bg-emerald-100 dark:bg-emerald-900/50 text-emerald-700 dark:text-emerald-300 flex items-center justify-center shrink-0 text-[9px] font-black">{index + 1}</span>
                      <span className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                        {label && <strong className="text-slate-900 dark:text-white">{label}: </strong>}{body}
                      </span>
                    </li>
                  );
                })}
                {!(ds.prescriptive_findings?.length) && <li className="text-xs text-slate-400 italic">No prescriptive findings available.</li>}
              </ul>
            </div>
          </section>

          {/* Model Comparison Leaderboard */}
          <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
            <h4 className="text-sm font-bold text-slate-900 dark:text-white uppercase tracking-wider mb-4">
              Real Model Comparison & Validation Leaderboard
            </h4>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 dark:bg-slate-800 text-slate-500 font-semibold border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="py-3 px-4">Candidate Model</th>
                    <th className="py-3 px-4">Primary Performance</th>
                    <th className="py-3 px-4">Validation Time</th>
                    <th className="py-3 px-4">Hyperparameters</th>
                    <th className="py-3 px-4 text-right">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800 text-slate-700 dark:text-slate-300">
                  {ds.model_benchmarks.map((b, bIdx) => (
                    <tr key={bIdx} className={b.is_best ? 'bg-indigo-50/40 dark:bg-indigo-950/20' : ''}>
                      <td className="py-3 px-4 font-bold text-slate-900 dark:text-white flex items-center gap-2">
                        {b.model_name}
                        {b.is_best && (
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-indigo-600 text-white">
                            BEST
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-4 font-mono font-bold text-indigo-600 dark:text-indigo-400">
                        {Object.entries(b.metrics).map(([k, v]) => `${k.toUpperCase()}: ${v}`).join(' | ')}
                      </td>
                      <td className="py-3 px-4 text-slate-500">{b.training_time_seconds}s</td>
                      <td className="py-3 px-4 font-mono text-[11px] text-slate-400">
                        {JSON.stringify(b.hyperparameters)}
                      </td>
                      <td className="py-3 px-4 text-right">
                        <span className="text-emerald-600 font-semibold">Validated ✓</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Row: Feature Importance & Model Diagnostics */}
          <div className="grid lg:grid-cols-2 gap-8">
            
            {/* Feature Importance Bar Chart */}
            <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs">
              <h4 className="text-sm font-bold text-slate-900 dark:text-white uppercase tracking-wider mb-1">
                Global Feature Importance & Explainability
              </h4>
              <p className="text-xs text-slate-500 mb-4">
                Permutation importance scores derived from out-of-fold validation set.
              </p>

              {ds.feature_importances && ds.feature_importances.length > 0 ? (
                <div style={{ height: Math.min(640, Math.max(360, 300 + ds.feature_importances.length * 26)) }}>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={[...ds.feature_importances].sort((a, b) => b.importance - a.importance)}
                      layout="vertical"
                      margin={{ top: 8, right: 40, left: 12, bottom: 8 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" opacity={0.6} />
                      <XAxis type="number" stroke="#94a3b8" fontSize={10} domain={[0, 'dataMax']} tickFormatter={(v) => v.toFixed(3)} />
                      <YAxis
                        dataKey="feature_name"
                        type="category"
                        stroke="#94a3b8"
                        fontSize={11}
                        width={Math.min(200, Math.max(100, Math.max(...ds.feature_importances.map(f => f.feature_name.length), 0) * 7))}
                        tickFormatter={(value) => formatAxisLabel(value, 24)}
                      />
                      <Tooltip
                        contentStyle={{ backgroundColor: '#0f172a', borderRadius: '8px', color: '#fff', fontSize: '11px' }}
                        formatter={(val: any) => [typeof val === 'number' ? val.toFixed(5) : val, 'Importance']}
                      />
                      <Bar dataKey="importance" radius={[0, 6, 6, 0]}>
                        {ds.feature_importances.map((_: any, idx: number) => (
                          <Cell key={idx} fill={chartColors[idx % chartColors.length]} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="flex items-center justify-center py-12 text-xs text-slate-400">
                  No feature importances were computed for this dataset and problem type.
                </div>
              )}
            </div>

            {/* Model Diagnostics & Quality Checks */}
            <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xs space-y-4">
              <h4 className="text-sm font-bold text-slate-900 dark:text-white uppercase tracking-wider">
                Automated ML Diagnostics & Guardrails
              </h4>

              <div className="space-y-3 pt-2 text-xs">
                <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 flex items-start justify-between gap-3">
                  <div>
                    <span className="font-bold text-slate-900 dark:text-white block">Data Leakage Check</span>
                    <span className="text-slate-500 mt-0.5 block">{ds.model_diagnostics.leakage_risk}</span>
                  </div>
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                </div>

                <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 flex items-start justify-between gap-3">
                  <div>
                    <span className="font-bold text-slate-900 dark:text-white block">Generalization & Overfitting</span>
                    <span className="text-slate-500 mt-0.5 block">{ds.model_diagnostics.overfitting_risk}</span>
                  </div>
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                </div>

                <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 flex items-start justify-between gap-3">
                  <div>
                    <span className="font-bold text-slate-900 dark:text-white block">Target Distribution Symmetry</span>
                    <span className="text-slate-500 mt-0.5 block">{ds.model_diagnostics.class_imbalance}</span>
                  </div>
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                </div>
              </div>
            </div>

          </div>

          {/* Complete Data Science Visualization Registry */}
          <section className="space-y-4">
            <div className="flex items-end justify-between gap-3">
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white">Predictive, Diagnostic & Prescriptive Visualizations</h3>
                <p className="text-xs text-slate-500 mt-1">Validated model outputs, uncertainty, errors, scenarios, and action prioritization from the selected problem type.</p>
              </div>
              <span className="text-xs font-mono font-bold text-slate-500">{ds.visualizations?.length || 0} validated visuals</span>
            </div>
            {ds.visualizations && ds.visualizations.length > 0 ? (
              <div className="grid lg:grid-cols-2 gap-6">
                {ds.visualizations.map((visualization, index) => <VisualizationCard key={`${visualization.chart_type}-${visualization.title}-${index}`} visualization={visualization} onEvidence={openEvidence} />)}
              </div>
            ) : (
              <div className="p-6 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 text-sm text-slate-500">No validated Data Science visualizations were returned.</div>
            )}
            {ds.unsupported_analyses && ds.unsupported_analyses.length > 0 && (
              <div className="p-4 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 text-xs text-amber-800 dark:text-amber-200">
                <div className="font-bold mb-2">Science analyses skipped for this dataset</div>
                <div className="grid md:grid-cols-2 gap-2">{ds.unsupported_analyses.map((item, index) => <div key={`${item.analysis}-${index}`}><b>{item.analysis}:</b> {item.reason}</div>)}</div>
              </div>
            )}
            {ds.model_limitations && ds.model_limitations.length > 0 && <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 text-xs text-slate-600 dark:text-slate-300"><b className="text-slate-900 dark:text-white">Model limitations:</b> {ds.model_limitations.join(' ')}</div>}
          </section>

          {/* Interactive What-If Scenario Simulator */}
          {ds.what_if_scenarios && ds.what_if_scenarios.length > 0 && (
            <div className="p-6 rounded-2xl bg-gradient-to-br from-indigo-50/60 via-white to-blue-50/50 dark:from-slate-850 dark:via-slate-900 dark:to-slate-850 border border-indigo-200 dark:border-indigo-900 shadow-sm space-y-6">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <Sliders className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
                    <h4 className="text-base font-bold text-slate-900 dark:text-white">
                      Interactive What-If Scenario Simulator
                    </h4>
                  </div>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Modulate primary predictive driver: <b>{ds.what_if_scenarios[0].driver_variable}</b>
                  </p>
                </div>
                <span className="text-xs font-mono font-bold px-3 py-1 rounded-lg bg-indigo-100 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300">
                  Simulation Delta: {simulationSlider > 0 ? `+${simulationSlider}%` : `${simulationSlider}%`}
                </span>
              </div>

              {/* Slider Controls */}
              <div className="space-y-3">
                <input
                  type="range"
                  min="-30"
                  max="30"
                  step="5"
                  value={simulationSlider}
                  onChange={(e) => setSimulationSlider(Number(e.target.value))}
                  className="w-full h-2 bg-slate-200 dark:bg-slate-700 rounded-lg appearance-none cursor-pointer accent-indigo-600"
                />
                <div className="flex justify-between text-[11px] text-slate-400 font-mono">
                  <span>-30%</span>
                  <span>-15%</span>
                  <span>0% (Baseline)</span>
                  <span>+15%</span>
                  <span>+30%</span>
                </div>
              </div>

              {/* Live Predicted Outcome */}
              <div className="p-4 rounded-xl bg-white dark:bg-slate-800 border border-indigo-100 dark:border-indigo-900 flex items-center justify-between">
                <div>
                  <span className="text-xs font-bold text-slate-500 uppercase">Estimated Impact on Target Outcome</span>
                  <p className="text-sm font-semibold text-slate-900 dark:text-white mt-0.5">
                    Adjusting '{ds.what_if_scenarios[0].driver_variable}' by {simulationSlider}% is projected to alter target metrics by approximately:
                  </p>
                </div>
                <div className="text-right">
                  {(() => {
                    // Find the closest pre-computed scenario to the slider value
                    const closest = ds.what_if_scenarios.reduce((prev, curr) =>
                      Math.abs(curr.simulated_delta_pct - simulationSlider) < Math.abs(prev.simulated_delta_pct - simulationSlider)
                        ? curr : prev
                    );
                    // Interpolate linearly between the closest scenario's effect
                    const ratio = closest.simulated_delta_pct !== 0
                      ? simulationSlider / closest.simulated_delta_pct
                      : 0;
                    const projected = closest.predicted_target_effect_pct * ratio;
                    return (
                      <>
                        <span className={`text-2xl font-black ${
                          projected >= 0 ? 'text-indigo-600 dark:text-indigo-400' : 'text-amber-600'
                        }`}>
                          {projected >= 0 ? `+${projected.toFixed(1)}%` : `${projected.toFixed(1)}%`}
                        </span>
                        <span className="text-[10px] text-slate-400 block font-mono">Projected Delta</span>
                      </>
                    );
                  })()}
                </div>
              </div>
            </div>
          )}

          {/* Prescriptive Decision Roadmap (Ranked Actions) — Groq-powered */}
          <div className="space-y-4">
            <div className="flex items-center justify-between gap-3">
              <div>
                <h4 className="text-base font-bold text-slate-900 dark:text-white">
                  Prescriptive Decision Roadmap (Ranked Actions)
                </h4>
                <p className="text-xs text-slate-500 mt-0.5">
                  Generated from validated ML results and dataset evidence. Groq interprets; Python calculates.
                </p>
              </div>
              <div className="flex gap-2 shrink-0">
                <span className="px-2 py-1 rounded-lg bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 text-[10px] font-bold border border-indigo-200 dark:border-indigo-800">ML Evidence</span>
                <span className="px-2 py-1 rounded-lg bg-violet-50 dark:bg-violet-950/60 text-violet-700 dark:text-violet-300 text-[10px] font-bold border border-violet-200 dark:border-violet-800">Groq Intelligence</span>
              </div>
            </div>

            <div className="space-y-5">
              {ds.prescriptive_actions.map((act, actIdx) => {
                const priorityColor = act.priority === 'High'
                  ? 'bg-red-100 dark:bg-red-950/60 text-red-700 dark:text-red-300 border-red-200 dark:border-red-800'
                  : act.priority === 'Medium'
                  ? 'bg-amber-100 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 border-amber-200 dark:border-amber-800'
                  : 'bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800';
                const confPct = Math.round((act.confidence || 0) * 100);
                // Use Groq-enriched fields if available, fall back to ML-computed values
                const finding = (act as any).groq_finding || act.action_description;
                const evidence = (act as any).groq_evidence || (act.kpi_impact ? `Importance score: ${(act as any).kpi_impact?.importance_score?.toFixed(4) || 'N/A'}, Estimated delta: ${act.expected_delta_pct}%` : null);
                const businessImpact = (act as any).groq_business_impact;
                const recommendedAction = (act as any).groq_recommended_action || act.expected_impact;
                const expectedOutcome = (act as any).groq_expected_outcome || act.expected_impact;
                const riskTradeoff = (act as any).groq_risk_tradeoff || `Risk Level: ${act.risk_level} | Implementation Cost: ${act.implementation_cost}`;
                const timeHorizon = (act as any).groq_time_horizon || act.timeframe || 'Not specified';
                const supportingMetrics = (act as any).groq_supporting_metrics;
                const confRationale = (act as any).groq_confidence_rationale;

                return (
                  <div
                    key={act.id}
                    className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden"
                  >
                    {/* Card Header */}
                    <div className="flex flex-wrap items-start justify-between gap-3 p-5 pb-4 border-b border-slate-100 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30">
                      <div className="flex items-center gap-3">
                        <span className="w-8 h-8 rounded-xl bg-indigo-100 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300 flex items-center justify-center text-xs font-black shrink-0">
                          #{actIdx + 1}
                        </span>
                        <div>
                          <h5 className="text-sm font-bold text-slate-900 dark:text-white leading-tight">{act.title}</h5>
                          <span className="text-[10px] text-slate-500">{act.category}</span>
                        </div>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <span className={`px-2.5 py-1 rounded-lg text-[10px] font-bold border ${priorityColor}`}>
                          {act.priority || 'Medium'} Priority
                        </span>
                        <span className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-400 text-[10px] font-bold">
                          {confPct}% Confidence
                        </span>
                      </div>
                    </div>

                    {/* Confidence Bar */}
                    <div className="px-5 pt-3 pb-0">
                      <div className="w-full h-1.5 rounded-full bg-slate-100 dark:bg-slate-800">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-violet-500 transition-all"
                          style={{ width: `${confPct}%` }}
                        />
                      </div>
                    </div>

                    {/* Evidence Grid — 10 fields */}
                    <div className="grid sm:grid-cols-2 gap-0 divide-y sm:divide-y-0 sm:divide-x divide-slate-100 dark:divide-slate-800 p-5 pt-4">

                      {/* Left Column */}
                      <div className="space-y-4 sm:pr-5">

                        {/* FINDING — Observed Facts */}
                        <div>
                          <div className="flex items-center gap-1.5 mb-1">
                            <span className="w-1.5 h-1.5 rounded-full bg-blue-500" />
                            <span className="text-[9px] font-extrabold uppercase tracking-widest text-blue-600 dark:text-blue-400">Observed Facts · Finding</span>
                          </div>
                          <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">{finding}</p>
                        </div>

                        {/* EVIDENCE — ML Predictions */}
                        {evidence && (
                          <div>
                            <div className="flex items-center gap-1.5 mb-1">
                              <span className="w-1.5 h-1.5 rounded-full bg-indigo-500" />
                              <span className="text-[9px] font-extrabold uppercase tracking-widest text-indigo-600 dark:text-indigo-400">ML Predictions · Evidence</span>
                            </div>
                            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed font-mono">{evidence}</p>
                          </div>
                        )}

                        {/* BUSINESS IMPACT — Groq Interpretation */}
                        {businessImpact && (
                          <div>
                            <div className="flex items-center gap-1.5 mb-1">
                              <span className="w-1.5 h-1.5 rounded-full bg-violet-500" />
                              <span className="text-[9px] font-extrabold uppercase tracking-widest text-violet-600 dark:text-violet-400">Groq Interpretation · Business Impact</span>
                            </div>
                            <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">{businessImpact}</p>
                          </div>
                        )}

                        {/* SUPPORTING METRICS */}
                        {supportingMetrics && (
                          <div>
                            <div className="flex items-center gap-1.5 mb-1">
                              <span className="w-1.5 h-1.5 rounded-full bg-slate-400" />
                              <span className="text-[9px] font-extrabold uppercase tracking-widest text-slate-500">Supporting Metrics</span>
                            </div>
                            <p className="text-[11px] font-mono text-slate-500 dark:text-slate-400 leading-relaxed">{supportingMetrics}</p>
                          </div>
                        )}

                      </div>

                      {/* Right Column */}
                      <div className="space-y-4 sm:pl-5 pt-4 sm:pt-0">

                        {/* RECOMMENDED ACTION — Recommended Decisions */}
                        <div>
                          <div className="flex items-center gap-1.5 mb-1">
                            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                            <span className="text-[9px] font-extrabold uppercase tracking-widest text-emerald-600 dark:text-emerald-400">Recommended Decision · Action</span>
                          </div>
                          <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed font-medium">{recommendedAction}</p>
                        </div>

                        {/* EXPECTED OUTCOME */}
                        <div>
                          <div className="flex items-center gap-1.5 mb-1">
                            <span className="w-1.5 h-1.5 rounded-full bg-teal-500" />
                            <span className="text-[9px] font-extrabold uppercase tracking-widest text-teal-600 dark:text-teal-400">Expected Outcome</span>
                          </div>
                          <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">{expectedOutcome}</p>
                        </div>

                        {/* RISK / TRADE-OFF */}
                        <div>
                          <div className="flex items-center gap-1.5 mb-1">
                            <span className="w-1.5 h-1.5 rounded-full bg-amber-500" />
                            <span className="text-[9px] font-extrabold uppercase tracking-widest text-amber-600 dark:text-amber-400">Risk / Trade-off</span>
                          </div>
                          <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">{riskTradeoff}</p>
                        </div>

                        {/* TIME HORIZON & CONFIDENCE RATIONALE */}
                        <div className="grid grid-cols-2 gap-3">
                          <div className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
                            <span className="text-[9px] font-bold text-slate-400 uppercase tracking-wider block">Time Horizon</span>
                            <span className="text-xs font-semibold text-slate-800 dark:text-slate-200 mt-0.5 block">{timeHorizon}</span>
                          </div>
                          <div className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
                            <span className="text-[9px] font-bold text-slate-400 uppercase tracking-wider block">Confidence</span>
                            <span className="text-xs font-semibold text-indigo-700 dark:text-indigo-400 mt-0.5 block">{confPct}%</span>
                          </div>
                        </div>

                        {confRationale && (
                          <p className="text-[10px] text-slate-400 leading-relaxed italic">{confRationale}</p>
                        )}

                      </div>
                    </div>

                  </div>
                );
              })}
            </div>
          </div>

        </div>
      )}

      {/* ========================================================================= */}
      {/* SLIDE-OUT VERIFIED EVIDENCE DRAWER */}
      {/* ========================================================================= */}
      {isEvidenceDrawerOpen && selectedEvidence && (
        <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/40 backdrop-blur-xs animate-fade-in">
          <div className="w-full max-w-lg bg-white dark:bg-slate-900 h-full p-6 shadow-2xl border-l border-slate-200 dark:border-slate-800 overflow-y-auto flex flex-col justify-between">
            <div className="space-y-6">
              
              {/* Drawer Header */}
              <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-4">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
                  <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                    Verified Calculation Lineage
                  </h3>
                </div>
                <button
                  onClick={() => setIsEvidenceDrawerOpen(false)}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-slate-800 dark:hover:text-white transition"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {/* Metric Title & Status */}
              <div>
                <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Inspected Metric</span>
                <h4 className="text-xl font-black text-slate-900 dark:text-white mt-0.5">
                  {selectedEvidence.metric_name}
                </h4>
                <div className="mt-2 flex items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded-md text-xs font-bold bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300">
                    {selectedEvidence.verification_status} ✓
                  </span>
                  <span className="text-xs text-slate-500">
                    Confidence: {(selectedEvidence.confidence_score * 100).toFixed(0)}%
                  </span>
                </div>
              </div>

              {/* Formula & Method */}
              <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 space-y-3 text-xs">
                <div>
                  <span className="text-slate-400 font-bold block">Mathematical Formula</span>
                  <code className="font-mono text-blue-600 dark:text-blue-400 font-bold block mt-0.5">
                    {selectedEvidence.calculation_formula}
                  </code>
                </div>
                <div>
                  <span className="text-slate-400 font-bold block">Aggregation Routine</span>
                  <span className="text-slate-700 dark:text-slate-300 block mt-0.5">
                    {selectedEvidence.aggregation_method}
                  </span>
                </div>
                <div>
                  <span className="text-slate-400 font-bold block">Source Column(s)</span>
                  <span className="font-mono text-slate-700 dark:text-slate-300 block mt-0.5">
                    {selectedEvidence.source_columns.join(', ')}
                  </span>
                </div>
                <div>
                  <span className="text-slate-400 font-bold block">Calculated Result Value</span>
                  <span className="font-mono font-bold text-slate-900 dark:text-white block mt-0.5">
                    {String(selectedEvidence.calculated_value)}
                  </span>
                </div>
              </div>

              {/* Sample Records Used */}
              <div>
                <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block mb-2">
                  Raw Record Evidence (First 5 Values)
                </span>
                <div className="flex flex-wrap gap-2">
                  {selectedEvidence.sample_values.map((val, idx) => (
                    <span key={idx} className="px-2.5 py-1 rounded bg-slate-100 dark:bg-slate-800 font-mono text-xs font-semibold text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
                      {String(val)}
                    </span>
                  ))}
                </div>
              </div>

              {/* Verification Notes */}
              <div>
                <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block mb-1">
                  Provenance Note
                </span>
                <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                  {selectedEvidence.verification_notes}
                </p>
              </div>

            </div>

            <button
              onClick={() => setIsEvidenceDrawerOpen(false)}
              className="w-full mt-6 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-semibold text-slate-700 dark:text-slate-300 hover:bg-slate-200 transition"
            >
              Close Verification Panel
            </button>
          </div>
        </div>
      )}

      {/* ========================================================================= */}
      {/* CONVERSATIONAL ANALYTICS Q&A DRAWER */}
      {/* ========================================================================= */}
      {isQaOpen && (
        <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-xl overflow-hidden animate-fade-in">
          {/* Q&A Header */}
          <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100 dark:border-slate-800 bg-gradient-to-r from-blue-50/60 to-white dark:from-slate-800/60 dark:to-slate-900">
            <div className="flex items-center gap-2.5">
              <div className="w-7 h-7 rounded-lg bg-blue-100 dark:bg-blue-950 flex items-center justify-center">
                <MessageSquare className="w-4 h-4 text-blue-600 dark:text-blue-400" />
              </div>
              <div>
                <h4 className="text-sm font-bold text-slate-900 dark:text-white">Dataset Q&A</h4>
                <p className="text-[10px] text-slate-500">Groq-powered · grounded in verified dataset evidence</p>
              </div>
            </div>
            <button onClick={() => setIsQaOpen(false)} className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800 transition">
              <X className="w-4 h-4" />
            </button>
          </div>

          {/* Q&A Chat Log */}
          <div ref={qaScrollRef} className="max-h-72 overflow-y-auto px-6 py-4 space-y-4">
            {qaHistory.length === 0 ? (
              <div className="py-6 text-center space-y-2">
                <HelpCircle className="w-8 h-8 text-blue-200 dark:text-slate-600 mx-auto" />
                <p className="text-xs text-slate-400">Ask any question about your uploaded dataset.</p>
                <div className="flex flex-wrap justify-center gap-2 mt-3">
                  {['What is the average revenue?', 'Top category for sales?', 'Which feature drives the target most?', 'How many records are in this dataset?'].map((q) => (
                    <button
                      key={q}
                      onClick={() => {
                        setQaQuery(q);
                        qaInputRef.current?.focus();
                      }}
                      className="px-2.5 py-1 rounded-lg bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 text-[10px] font-medium border border-blue-100 dark:border-blue-900 hover:bg-blue-100 transition"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              qaHistory.map((item, idx) => (
                <div key={idx} className="space-y-2">
                  {/* User message */}
                  <div className="flex justify-end">
                    <div className="max-w-[80%] px-3.5 py-2.5 rounded-2xl rounded-tr-sm bg-blue-600 text-white text-xs leading-relaxed">
                      {item.query}
                    </div>
                  </div>
                  {/* Assistant answer */}
                  <div className="flex justify-start">
                    <div className="max-w-[85%] px-3.5 py-2.5 rounded-2xl rounded-tl-sm bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200 text-xs leading-relaxed whitespace-pre-line">
                      {item.answer}
                    </div>
                  </div>
                </div>
              ))
            )}
            {isQaLoading && (
              <div className="flex justify-start">
                <div className="px-3.5 py-2.5 rounded-2xl rounded-tl-sm bg-slate-100 dark:bg-slate-800 text-slate-500 text-xs flex items-center gap-2">
                  <RefreshCw className="w-3 h-3 animate-spin" />
                  <span>Analyzing dataset…</span>
                </div>
              </div>
            )}
          </div>

          {/* Q&A Input */}
          <div className="px-6 py-4 border-t border-slate-100 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/30">
            <form onSubmit={handleAskQuestion} className="flex gap-2">
              <input
                ref={qaInputRef}
                type="text"
                value={qaQuery}
                onChange={(e) => setQaQuery(e.target.value)}
                placeholder="Ask any question about this dataset…"
                disabled={isQaLoading}
                className="flex-1 px-4 py-2.5 text-xs rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent placeholder:text-slate-400 disabled:opacity-60"
              />
              <button
                type="submit"
                disabled={isQaLoading || !qaQuery.trim()}
                className="px-4 py-2.5 rounded-xl bg-blue-600 text-white text-xs font-semibold hover:bg-blue-700 active:scale-95 transition disabled:opacity-40 flex items-center gap-1.5 shrink-0"
              >
                <Send className="w-3.5 h-3.5" />
                <span>Ask</span>
              </button>
            </form>
            <p className="text-[10px] text-slate-400 mt-2">Groq interprets · Python calculates · All answers grounded in verified dataset evidence</p>
          </div>
        </div>
      )}

      {/* ========================================================================= */}
      {/* TWILIO WHATSAPP ALERT MODAL */}
      {/* ========================================================================= */}
      {isWhatsAppOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-xs">
          <div className="w-full max-w-md bg-white dark:bg-slate-900 rounded-2xl p-6 border border-slate-200 dark:border-slate-800 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
              <div className="flex items-center gap-2">
                <PhoneCall className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
                <h4 className="text-base font-bold text-slate-900 dark:text-white">
                  Send WhatsApp Intelligence Alert
                </h4>
              </div>
              <button onClick={() => setIsWhatsAppOpen(false)} className="text-slate-400 hover:text-slate-700">
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
              Dispatches a verified executive summary, top prescriptive recommendation, and secure intelligence link via Twilio WhatsApp API.
            </p>

            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase mb-1">
                Recipient WhatsApp Phone Number
              </label>
              <input
                type="text"
                value={whatsappPhone}
                onChange={(e) => setWhatsappPhone(e.target.value)}
                placeholder="+14155238886 or +919876543210"
                className="w-full px-3.5 py-2 text-xs rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:ring-1 focus:ring-emerald-500 font-mono"
              />
            </div>

            {whatsappStatus && (
              <div className="p-3 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs text-slate-700 dark:text-slate-300">
                {whatsappStatus}
              </div>
            )}

            <div className="flex justify-end gap-3 pt-2">
              <button
                onClick={() => setIsWhatsAppOpen(false)}
                className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100 dark:hover:bg-slate-800 transition"
              >
                Cancel
              </button>
              <button
                onClick={handleSendWhatsApp}
                disabled={whatsappSending}
                className="px-5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold shadow-md shadow-emerald-600/20 transition disabled:opacity-50 flex items-center gap-1.5"
              >
                {whatsappSending ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
                <span>Send Alert</span>
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
};
