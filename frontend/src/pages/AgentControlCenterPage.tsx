import React, { useCallback, useEffect, useState } from 'react';
import { Play, Cpu, Loader2, Sparkles, ArrowRight, CheckCircle2 } from 'lucide-react';
import { api } from '../services/api';
import { AgentInfo, Disruption, PageId } from '../types';
import { GlassCard, LoadingState, StatusBadge } from '../components/ui';
import { AgentTimeline } from '../components/AgentTimeline';

export const AgentControlCenterPage: React.FC<{
  onNavigate: (p: PageId) => void;
  notify: (type: 'success' | 'error' | 'info', msg: string) => void;
  liveAgentUpdate: any;
}> = ({ onNavigate, notify, liveAgentUpdate }) => {
  const [agents, setAgents] = useState<AgentInfo[]>([]);
  const [disruptions, setDisruptions] = useState<Disruption[]>([]);
  const [selectedDisruption, setSelectedDisruption] = useState<string>('dis-ai101-demo');
  const [llmLabel, setLlmLabel] = useState('');
  const [engine, setEngine] = useState('');
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [lastPlanId, setLastPlanId] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [agRes, dRes] = await Promise.all([api.getAgents(), api.getDisruptions()]);
      setAgents(agRes.agents || []);
      setLlmLabel(agRes.llm_mode_label || '');
      setEngine(agRes.orchestration_engine || '');
      const list = dRes.items || [];
      setDisruptions(list);
      if (list.length > 0 && !list.some((d: Disruption) => d.id === selectedDisruption)) {
        setSelectedDisruption(list[0].id);
      }
    } catch (err: any) {
      notify('error', err.message || 'Failed to load agents.');
    } finally {
      setLoading(false);
    }
  }, [notify, selectedDisruption]);

  useEffect(() => {
    load();
  }, [load]);

  // Apply real-time WebSocket progress updates directly to the agent cards & timeline
  useEffect(() => {
    if (!liveAgentUpdate) return;
    setAgents((prev) =>
      prev.map((a) =>
        a.agent_id === liveAgentUpdate.agent_id
          ? {
              ...a,
              status: liveAgentUpdate.status,
              progress: liveAgentUpdate.progress,
              assigned_task: liveAgentUpdate.assigned_task,
              findings: liveAgentUpdate.findings || a.findings,
              recommendations:
                liveAgentUpdate.recommendations && liveAgentUpdate.recommendations.length > 0
                  ? liveAgentUpdate.recommendations
                  : a.recommendations,
              execution_ms: liveAgentUpdate.execution_ms || a.execution_ms,
              flight_number: liveAgentUpdate.flight_number || a.flight_number,
            }
          : a
      )
    );
  }, [liveAgentUpdate]);

  const handleRunAgents = async () => {
    setRunning(true);
    setLastPlanId(null);
    notify('info', 'Starting 7-agent LangGraph orchestration workflow...');
    try {
      const res = await api.runAgents({ disruption_id: selectedDisruption });
      setLastPlanId(res.recovery_plan?.id || null);
      notify(
        'success',
        `Workflow completed! Recovery Plan ${res.recovery_plan?.id || ''} ready for human review.`
      );
      await load();
    } catch (err: any) {
      notify('error', err.message || 'Multi-agent run failed.');
    } finally {
      setRunning(false);
    }
  };

  if (loading) return <LoadingState label="Connecting to AI Agent Control Center..." />;

  return (
    <div className="space-y-6">
      {/* Control Header */}
      <GlassCard className="flex flex-wrap items-center justify-between gap-4 border-cyan-400/30 bg-gradient-to-r from-navy-850/90 to-cyan-950/30">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <span className="inline-flex items-center gap-1 rounded-full border border-cyan-400/30 bg-cyan-500/15 px-2.5 py-0.5 font-semibold text-cyan-200">
              <Cpu className="h-3 w-3" /> {engine}
            </span>
            <span className="inline-flex items-center gap-1 rounded-full border border-sky-400/30 bg-sky-500/10 px-2.5 py-0.5 font-semibold text-sky-200">
              <Sparkles className="h-3 w-3" /> {llmLabel}
            </span>
          </div>
          <h2 className="text-lg font-bold text-white">Multi-Agent Disruption Orchestration</h2>
          <p className="text-xs text-slate-300">
            Select a disruption and trigger all 7 specialized AI agents. Findings stream in real time over WebSockets.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            className="input-aero w-60 text-xs"
            value={selectedDisruption}
            onChange={(e) => setSelectedDisruption(e.target.value)}
          >
            {disruptions.map((d) => (
              <option key={d.id} value={d.id}>
                {d.flight_number} — {d.disruption_type} ({d.duration_minutes}m)
              </option>
            ))}
          </select>
          <button onClick={handleRunAgents} disabled={running} className="btn-primary shadow-glow-strong">
            {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            RUN AI AGENTS
          </button>
        </div>
      </GlassCard>

      {lastPlanId && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-emerald-500/35 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200">
          <span className="flex items-center gap-2 font-medium">
            <CheckCircle2 className="h-4 w-4 text-emerald-400" />
            All 7 agents completed. Recovery Plan <strong className="font-mono">{lastPlanId}</strong> generated.
          </span>
          <button onClick={() => onNavigate('recovery')} className="btn-secondary text-xs">
            Open Recovery Plan <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {/* 7 Agent Cards */}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {agents.map((a) => (
          <GlassCard key={a.agent_id} hover className={`flex flex-col justify-between ${a.agent_id === 'coordinator' ? 'md:col-span-2 xl:col-span-3 border-cyan-400/35' : ''}`}>
            <div>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-cyan-400">{a.department}</p>
                  <h3 className="text-sm font-bold text-white">{a.name}</h3>
                </div>
                <StatusBadge value={a.status} />
              </div>
              <p className="mt-1.5 text-[11px] text-slate-400">{a.assigned_task}</p>

              {/* Progress Bar */}
              <div className="mt-3">
                <div className="mb-1 flex justify-between text-[10px] text-slate-400">
                  <span>Analysis Progress</span>
                  <span className="font-mono text-cyan-300">{a.progress}%</span>
                </div>
                <div className="h-1.5 overflow-hidden rounded-full bg-navy-900">
                  <div
                    className={`h-full rounded-full transition-all duration-500 ${
                      a.status === 'Requires Attention'
                        ? 'bg-gradient-to-r from-orange-500 to-amber-400'
                        : a.status === 'Completed'
                        ? 'bg-gradient-to-r from-emerald-500 to-cyan-400'
                        : 'bg-gradient-to-r from-cyan-500 to-sky-400'
                    }`}
                    style={{ width: `${a.progress}%` }}
                  />
                </div>
              </div>

              {a.findings && (
                <div className="mt-3 rounded-xl border border-slate-700/60 bg-navy-900/75 p-3">
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">Latest Findings</p>
                  <p className="mt-1 text-xs leading-relaxed text-slate-200">{a.findings}</p>
                </div>
              )}

              {(a.recommendations || []).length > 0 && (
                <div className="mt-3">
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">Recommendations</p>
                  <ul className="mt-1.5 space-y-1 text-[11px] text-slate-300">
                    {(a.recommendations || []).slice(0, 3).map((rec, i) => (
                      <li key={i} className="flex gap-1.5">
                        <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-cyan-400" />
                        <span>{rec}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>

            <div className="mt-3 flex items-center justify-between border-t border-slate-700/50 pt-2 text-[10px] text-slate-500">
              <span>{a.flight_number ? `Target: ${a.flight_number}` : 'Standby'}</span>
              <span className="font-mono">{a.execution_ms ? `${a.execution_ms} ms` : '—'}</span>
            </div>
          </GlassCard>
        ))}
      </div>

      {/* Visual Execution Timeline */}
      <GlassCard>
        <div className="mb-4">
          <h3 className="text-sm font-bold text-white">Agent Execution Timeline</h3>
          <p className="text-xs text-slate-400">Sequential LangGraph orchestration flow from detection to Central Coordinator</p>
        </div>
        <AgentTimeline agents={agents} />
      </GlassCard>
    </div>
  );
};
