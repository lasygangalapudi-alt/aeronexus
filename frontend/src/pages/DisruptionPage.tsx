import React, { useCallback, useEffect, useState } from 'react';
import { AlertTriangle, Play, CheckCircle2, Loader2, Send } from 'lucide-react';
import { api } from '../services/api';
import { Disruption, PageId } from '../types';
import { GlassCard, LoadingState, StatusBadge } from '../components/ui';

const DISRUPTION_TYPES = [
  'Flight Delay',
  'Flight Cancellation',
  'Weather Disruption',
  'Flight Diversion',
  'Gate Conflict',
  'Crew Unavailability',
  'Baggage Delay',
];

export const DisruptionPage: React.FC<{
  onNavigate: (p: PageId) => void;
  notify: (type: 'success' | 'error' | 'info', msg: string) => void;
  refreshTick: number;
}> = ({ onNavigate, notify, refreshTick }) => {
  const [disruptions, setDisruptions] = useState<Disruption[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);
  const [severityFilter, setSeverityFilter] = useState('All');

  const now = new Date();
  const plus90 = new Date(now.getTime() + 90 * 60_000);
  const [form, setForm] = useState({
    flight_number: 'AI101',
    aircraft_type: 'B787-8',
    origin: 'DEL',
    destination: 'BOM',
    scheduled_departure: now.toISOString().slice(0, 16),
    actual_departure: plus90.toISOString().slice(0, 16),
    disruption_type: 'Weather Disruption',
    duration_minutes: 90,
    severity: 'High',
    reason: 'Adverse weather — severe thunderstorm cells and crosswind gusts above approach minima.',
    additional_info: 'Potential gate overlap on T3-G12 and crew duty-time limit check required.',
    auto_run_agents: true,
  });

  const load = useCallback(async () => {
    try {
      const res = await api.getDisruptions({ severity: severityFilter });
      setDisruptions(res.items || []);
    } catch (err: any) {
      notify('error', err.message || 'Failed to load disruptions.');
    } finally {
      setLoading(false);
    }
  }, [severityFilter, notify]);

  useEffect(() => {
    load();
  }, [load, refreshTick]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await api.reportDisruption({
        ...form,
        scheduled_departure: new Date(form.scheduled_departure).toISOString(),
        actual_departure: new Date(form.actual_departure).toISOString(),
      });
      notify(
        'success',
        res.orchestration
          ? `Disruption logged & 7-agent plan ${res.orchestration.recovery_plan?.id || ''} generated!`
          : 'Disruption logged successfully.'
      );
      await load();
      if (res.orchestration) onNavigate('agents');
    } catch (err: any) {
      notify('error', err.message || 'Failed to submit disruption.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDemo = async () => {
    setDemoLoading(true);
    try {
      await api.runAi101Demo();
      notify('success', 'AI101 demonstration scenario executed across all 7 AI agents!');
      await load();
      onNavigate('agents');
    } catch (err: any) {
      notify('error', err.message);
    } finally {
      setDemoLoading(false);
    }
  };

  const handleResolve = async (id: string) => {
    try {
      await api.resolveDisruption(id);
      notify('success', 'Disruption marked Resolved.');
      await load();
    } catch (err: any) {
      notify('error', err.message);
    }
  };

  return (
    <div className="grid gap-6 xl:grid-cols-5">
      {/* Reporting Form */}
      <GlassCard className="xl:col-span-2">
        <div className="mb-4 flex items-start justify-between gap-2">
          <div>
            <h2 className="text-base font-bold text-white">Report Operational Disruption</h2>
            <p className="text-xs text-slate-400">
              Submitting automatically triggers all 7 AI agents via LangGraph.
            </p>
          </div>
          <AlertTriangle className="h-5 w-5 text-amber-400" />
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-300">Flight Number</label>
              <input className="input-aero" required value={form.flight_number} onChange={(e) => setForm({ ...form, flight_number: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-300">Aircraft Type</label>
              <select className="input-aero" value={form.aircraft_type} onChange={(e) => setForm({ ...form, aircraft_type: e.target.value })}>
                {['B787-8', 'B787-9', 'B777-300ER', 'A350-900', 'A320neo', 'A321neo', 'B737-800', 'ATR 72-600'].map((a) => (
                  <option key={a} value={a}>{a}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-300">Origin</label>
              <input className="input-aero" required maxLength={4} value={form.origin} onChange={(e) => setForm({ ...form, origin: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-300">Destination</label>
              <input className="input-aero" required maxLength={4} value={form.destination} onChange={(e) => setForm({ ...form, destination: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-300">Scheduled Departure</label>
              <input type="datetime-local" className="input-aero text-xs" required value={form.scheduled_departure} onChange={(e) => setForm({ ...form, scheduled_departure: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-300">Actual / Est. Departure</label>
              <input type="datetime-local" className="input-aero text-xs" required value={form.actual_departure} onChange={(e) => setForm({ ...form, actual_departure: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-300">Disruption Type</label>
              <select className="input-aero text-xs" value={form.disruption_type} onChange={(e) => setForm({ ...form, disruption_type: e.target.value })}>
                {DISRUPTION_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-300">Duration (min)</label>
              <input type="number" min={0} className="input-aero" value={form.duration_minutes} onChange={(e) => setForm({ ...form, duration_minutes: Number(e.target.value) })} />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-[11px] font-medium text-slate-300">Severity</label>
            <div className="grid grid-cols-4 gap-2">
              {['Low', 'Medium', 'High', 'Critical'].map((sev) => (
                <button
                  type="button"
                  key={sev}
                  onClick={() => setForm({ ...form, severity: sev })}
                  className={`rounded-xl border py-1.5 text-xs font-semibold transition ${
                    form.severity === sev
                      ? 'border-cyan-400 bg-cyan-500/20 text-cyan-200'
                      : 'border-slate-700 bg-navy-900/60 text-slate-400 hover:text-white'
                  }`}
                >
                  {sev}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="mb-1 block text-[11px] font-medium text-slate-300">Reason for Disruption</label>
            <textarea rows={2} required className="input-aero" value={form.reason} onChange={(e) => setForm({ ...form, reason: e.target.value })} />
          </div>

          <div>
            <label className="mb-1 block text-[11px] font-medium text-slate-300">Additional Information</label>
            <textarea rows={2} className="input-aero" value={form.additional_info} onChange={(e) => setForm({ ...form, additional_info: e.target.value })} />
          </div>

          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={form.auto_run_agents}
              onChange={(e) => setForm({ ...form, auto_run_agents: e.target.checked })}
              className="rounded border-slate-600 bg-navy-900 text-cyan-400"
            />
            Automatically trigger 7-agent AI workflow after submission
          </label>

          <div className="flex flex-wrap gap-2 pt-2">
            <button type="submit" disabled={submitting} className="btn-primary flex-1">
              {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
              Submit Disruption
            </button>
            <button type="button" onClick={handleDemo} disabled={demoLoading} className="btn-secondary">
              {demoLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
              AI101 Demo
            </button>
          </div>
        </form>
      </GlassCard>

      {/* Active & Historical Disruptions */}
      <div className="space-y-4 xl:col-span-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-bold text-white">Reported Disruptions ({disruptions.length})</h2>
          <select className="input-aero w-36" value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)}>
            {['All', 'Critical', 'High', 'Medium', 'Low'].map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </div>

        {loading ? (
          <LoadingState />
        ) : (
          <div className="space-y-3">
            {disruptions.map((d) => (
              <GlassCard key={d.id} hover className="p-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-sm font-bold text-cyan-300">{d.flight_number}</span>
                      <span className="text-xs text-slate-400">{d.aircraft_type} · {d.origin} → {d.destination}</span>
                      {d.is_demo_scenario && (
                        <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-cyan-200">
                          DEMO SCENARIO
                        </span>
                      )}
                    </div>
                    <p className="mt-1 text-sm font-semibold text-white">
                      {d.disruption_type} — {d.duration_minutes} min impact
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge value={d.severity} />
                    <StatusBadge value={d.status} />
                  </div>
                </div>
                <p className="mt-2 text-xs text-slate-300">{d.reason}</p>
                {d.additional_info && <p className="mt-1 text-[11px] text-slate-400">{d.additional_info}</p>}
                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-700/60 pt-2.5">
                  <span className="font-mono text-[10px] text-slate-500">ID: {d.id} · {d.created_at.slice(0, 19).replace('T', ' ')} UTC</span>
                  <div className="flex gap-2">
                    {d.status !== 'Resolved' && (
                      <button
                        onClick={() => handleResolve(d.id)}
                        className="inline-flex items-center gap-1 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-1 text-[11px] font-medium text-emerald-300 hover:bg-emerald-500/20"
                      >
                        <CheckCircle2 className="h-3 w-3" /> Resolve
                      </button>
                    )}
                    <button
                      onClick={() => onNavigate('agents')}
                      className="inline-flex items-center gap-1 rounded-lg border border-cyan-400/25 px-2.5 py-1 text-[11px] font-medium text-cyan-300 hover:bg-cyan-500/10"
                    >
                      Inspect Agents →
                    </button>
                  </div>
                </div>
              </GlassCard>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
