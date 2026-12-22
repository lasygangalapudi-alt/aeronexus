import React, { useCallback, useEffect, useState } from 'react';
import {
  Plane,
  CheckCircle2,
  Clock,
  XCircle,
  GitBranch,
  DoorOpen,
  Users,
  AlertTriangle,
  CloudLightning,
  Cpu,
  ClipboardCheck,
  Play,
  ArrowRight,
  Loader2,
} from 'lucide-react';
import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  Tooltip,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
} from 'recharts';
import { api } from '../services/api';
import { AuditLog, DashboardMetrics, PageId } from '../types';
import { GlassCard, KpiCard, LoadingState, StatusBadge } from '../components/ui';

export const OverviewPage: React.FC<{
  onNavigate: (p: PageId) => void;
  notify: (type: 'success' | 'error' | 'info', msg: string) => void;
  refreshTick: number;
}> = ({ onNavigate, notify, refreshTick }) => {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [timeline, setTimeline] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [runningDemo, setRunningDemo] = useState(false);

  const load = useCallback(async () => {
    try {
      const [m, t] = await Promise.all([api.getDashboardMetrics(), api.getTimeline()]);
      setMetrics(m);
      setTimeline(t.items || []);
    } catch (err: any) {
      notify('error', err.message || 'Failed to load dashboard metrics.');
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    load();
  }, [load, refreshTick]);

  const handleRunDemo = async () => {
    setRunningDemo(true);
    notify('info', 'Launching 7-agent AI101 weather delay demonstration...');
    try {
      await api.runAi101Demo();
      notify('success', 'AI101 multi-agent recovery plan generated! View in AI Agents or Recovery Plans.');
      await load();
      onNavigate('agents');
    } catch (err: any) {
      notify('error', err.message || 'Demo run failed.');
    } finally {
      setRunningDemo(false);
    }
  };

  if (loading || !metrics) return <LoadingState label="Initializing command-center telemetry..." />;
  const { kpis, weather, recovery_plan_summary } = metrics;

  return (
    <div className="space-y-6">
      {/* Banner / Quick Scenario Launcher */}
      <GlassCard className="flex flex-wrap items-center justify-between gap-4 border-cyan-400/25 bg-gradient-to-r from-navy-850/90 via-navy-800/80 to-cyan-950/40">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full border border-cyan-400/35 bg-cyan-500/15 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-cyan-200">
              Built-in Demo Scenario
            </span>
            <span className="text-xs text-slate-400">
              {metrics.system_status.llm_mode_label}
            </span>
          </div>
          <h2 className="text-base font-bold text-white sm:text-lg">
            Flight AI101 — 90-Minute Adverse Weather Delay
          </h2>
          <p className="max-w-2xl text-xs text-slate-300">
            Triggers all 7 LangGraph agents to evaluate Gate T3-G12 conflict with UK955, Capt. CP-101 duty-time limit,
            3 at-risk baggage transfers, passenger notices, and a structured recovery plan.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <button onClick={handleRunDemo} disabled={runningDemo} className="btn-primary">
            {runningDemo ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            Run AI101 Scenario
          </button>
          <button onClick={() => onNavigate('disruptions')} className="btn-secondary">
            Report Disruption <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </GlassCard>

      {/* 8 Operational KPIs */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <KpiCard index={0} label="Total Flights" value={kpis.total_flights} sub="Simulated schedule" icon={<Plane className="h-5 w-5" />} />
        <KpiCard index={1} label="On-Time Flights" value={kpis.on_time_flights} sub="Nominal / Boarding" icon={<CheckCircle2 className="h-5 w-5 text-emerald-400" />} accent="text-emerald-300" />
        <KpiCard index={2} label="Delayed Flights" value={kpis.delayed_flights} sub="Active delay impact" icon={<Clock className="h-5 w-5 text-amber-400" />} accent="text-amber-300" />
        <KpiCard index={3} label="Cancelled Flights" value={kpis.cancelled_flights} sub="Rebooking active" icon={<XCircle className="h-5 w-5 text-rose-400" />} accent="text-rose-300" />
        <KpiCard index={4} label="Diverted Flights" value={kpis.diverted_flights} sub="Reposition pending" icon={<GitBranch className="h-5 w-5 text-sky-400" />} accent="text-sky-300" />
        <KpiCard index={5} label="Available Gates" value={`${kpis.available_gates}/${kpis.total_gates}`} sub={`${kpis.gate_conflicts} conflict(s) detected`} icon={<DoorOpen className="h-5 w-5 text-cyan-400" />} />
        <KpiCard index={6} label="Crew Availability" value={`${kpis.available_crew}/${kpis.total_crew}`} sub="Duty-time compliant" icon={<Users className="h-5 w-5 text-emerald-400" />} accent="text-emerald-300" />
        <KpiCard index={7} label="Active Disruptions" value={kpis.active_disruptions} sub="Monitored by AI" icon={<AlertTriangle className="h-5 w-5 text-orange-400" />} accent="text-orange-300" />
      </div>

      {/* Charts + Weather */}
      <div className="grid gap-5 lg:grid-cols-3">
        <GlassCard>
          <h3 className="text-sm font-bold text-white">Flight Status Distribution</h3>
          <p className="text-xs text-slate-400">Live simulated operational mix</p>
          <div className="mt-3 h-56">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={metrics.status_distribution}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={52}
                  outerRadius={82}
                  paddingAngle={4}
                >
                  {metrics.status_distribution.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0b1730',
                    borderColor: 'rgba(34,211,238,0.3)',
                    borderRadius: 12,
                    fontSize: 12,
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
            {metrics.status_distribution.map((s) => (
              <div key={s.name} className="flex items-center justify-between rounded-lg bg-navy-900/70 px-2.5 py-1.5">
                <span className="flex items-center gap-1.5 text-slate-300">
                  <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: s.color }} />
                  {s.name}
                </span>
                <span className="font-mono font-bold text-white">{s.value}</span>
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard>
          <h3 className="text-sm font-bold text-white">Disruption Severity</h3>
          <p className="text-xs text-slate-400">Classified by operational impact</p>
          <div className="mt-3 h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={metrics.severity_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0b1730',
                    borderColor: 'rgba(34,211,238,0.3)',
                    borderRadius: 12,
                    fontSize: 12,
                  }}
                />
                <Bar dataKey="value" radius={[8, 8, 0, 0]}>
                  {metrics.severity_distribution.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-3 flex items-center justify-between rounded-xl border border-slate-700/60 bg-navy-900/70 px-3 py-2 text-xs">
            <span className="text-slate-300">Recovery Plans Pending Approval</span>
            <span className="font-mono font-bold text-amber-300">{recovery_plan_summary.pending_approval}</span>
          </div>
        </GlassCard>

        <GlassCard className="flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-white">Weather Advisory</h3>
              <StatusBadge value={weather?.risk_level || 'Low'} />
            </div>
            <p className="mt-0.5 text-xs text-slate-400">Simulated METAR · {weather?.airport_code || 'DEL'}</p>
            {weather && (
              <div className="mt-4 space-y-3">
                <div className="flex items-start gap-3 rounded-xl border border-orange-400/20 bg-orange-500/10 p-3">
                  <CloudLightning className="mt-0.5 h-5 w-5 shrink-0 text-orange-300" />
                  <div>
                    <p className="text-xs font-semibold text-white">{weather.condition}</p>
                    <p className="mt-0.5 text-[11px] text-orange-100/80">{weather.runway_advisory}</p>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2.5 text-xs">
                  <div className="rounded-lg bg-navy-900/70 p-2.5">
                    <p className="text-slate-400">Visibility</p>
                    <p className="mt-0.5 font-mono text-sm font-bold text-white">{weather.visibility_km} km</p>
                  </div>
                  <div className="rounded-lg bg-navy-900/70 p-2.5">
                    <p className="text-slate-400">Wind / Gusts</p>
                    <p className="mt-0.5 font-mono text-sm font-bold text-white">
                      {weather.wind_speed_kts} / {weather.gusts_kts} kt
                    </p>
                  </div>
                  <div className="rounded-lg bg-navy-900/70 p-2.5">
                    <p className="text-slate-400">Ceiling</p>
                    <p className="mt-0.5 font-mono text-sm font-bold text-white">{weather.ceiling_ft} ft</p>
                  </div>
                  <div className="rounded-lg bg-navy-900/70 p-2.5">
                    <p className="text-slate-400">Temp</p>
                    <p className="mt-0.5 font-mono text-sm font-bold text-white">{weather.temperature_c}°C</p>
                  </div>
                </div>
                <p className="text-[11px] leading-relaxed text-slate-400">{weather.forecast_next_2h}</p>
              </div>
            )}
          </div>
          <div className="mt-4 flex items-center justify-between border-t border-slate-700/60 pt-3">
            <span className="flex items-center gap-1.5 text-xs text-slate-300">
              <ClipboardCheck className="h-4 w-4 text-cyan-400" />
              {recovery_plan_summary.total} recovery plan(s)
            </span>
            <button onClick={() => onNavigate('recovery')} className="text-xs font-semibold text-cyan-300 hover:text-cyan-200">
              View Plans →
            </button>
          </div>
        </GlassCard>
      </div>

      {/* Bottom Row: Recent Disruption Alerts, AI Agent Activity Feed, Operational Timeline */}
      <div className="grid gap-5 lg:grid-cols-3">
        <GlassCard>
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-bold text-white">Recent Disruption Alerts</h3>
            <button onClick={() => onNavigate('disruptions')} className="text-xs text-cyan-300 hover:underline">
              Manage
            </button>
          </div>
          <div className="space-y-2.5">
            {metrics.recent_disruptions.map((d) => (
              <div key={d.id} className="rounded-xl border border-slate-700/60 bg-navy-900/70 p-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs font-bold text-cyan-300">{d.flight_number}</span>
                  <StatusBadge value={d.severity} />
                </div>
                <p className="mt-1 text-xs font-medium text-white">{d.disruption_type} · {d.duration_minutes} min</p>
                <p className="mt-0.5 line-clamp-2 text-[11px] text-slate-400">{d.reason}</p>
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard>
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-bold text-white">AI Agent Activity Feed</h3>
            <button onClick={() => onNavigate('agents')} className="text-xs text-cyan-300 hover:underline">
              Control Center
            </button>
          </div>
          {metrics.recent_agent_feed.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-700 p-6 text-center text-xs text-slate-400">
              <Cpu className="mx-auto mb-2 h-6 w-6 text-cyan-400/70" />
              No agent runs yet. Click <strong>Run AI101 Scenario</strong> above to activate all 7 agents.
            </div>
          ) : (
            <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
              {metrics.recent_agent_feed.map((a) => (
                <div key={a.id} className="rounded-xl border border-slate-700/60 bg-navy-900/70 p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-white">{a.agent_name}</span>
                    <StatusBadge value={a.status} />
                  </div>
                  <p className="mt-1 line-clamp-2 text-[11px] text-slate-300">{a.findings}</p>
                  <p className="mt-1 font-mono text-[10px] text-slate-500">
                    {a.flight_number} · {a.execution_ms}ms
                  </p>
                </div>
              ))}
            </div>
          )}
        </GlassCard>

        <GlassCard>
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-bold text-white">Operational Activity Timeline</h3>
            <button onClick={() => onNavigate('audit')} className="text-xs text-cyan-300 hover:underline">
              Full Audit
            </button>
          </div>
          <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
            {timeline.slice(0, 8).map((ev) => (
              <div key={ev.id} className="border-l-2 border-cyan-500/40 pl-3 py-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-100">{ev.event}</span>
                  <span className="font-mono text-[10px] text-slate-500">
                    {String(ev.timestamp).slice(11, 16)}
                  </span>
                </div>
                <p className="text-[11px] text-slate-400">{ev.description}</p>
                <p className="text-[10px] text-cyan-400/80">{ev.actor}</p>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>
    </div>
  );
};
