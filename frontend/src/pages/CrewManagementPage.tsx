import React, { useCallback, useEffect, useState } from 'react';
import { ShieldAlert, ShieldCheck, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { CrewMember, Flight } from '../types';
import { GlassCard, LoadingState, Modal, StatusBadge } from '../components/ui';

export const CrewManagementPage: React.FC<{
  notify: (type: 'success' | 'error' | 'info', msg: string) => void;
  refreshTick: number;
}> = ({ notify, refreshTick }) => {
  const [crew, setCrew] = useState<CrewMember[]>([]);
  const [flights, setFlights] = useState<Flight[]>([]);
  const [limits, setLimits] = useState({ max_duty_hours: 14, min_rest_hours: 10 });
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<CrewMember | null>(null);
  const [flightNumber, setFlightNumber] = useState('AI101');
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    try {
      const [cRes, fRes] = await Promise.all([api.getCrew(), api.getFlights()]);
      setCrew(cRes.items || []);
      setLimits(cRes.limits || { max_duty_hours: 14, min_rest_hours: 10 });
      setFlights(fRes.items || []);
    } catch (err: any) {
      notify('error', err.message || 'Failed to load crew roster.');
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    load();
  }, [load, refreshTick]);

  const handleAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected) return;
    const fl = flights.find((f) => f.flight_number === flightNumber);
    if (!fl) return;
    setSaving(true);
    try {
      await api.assignCrew(selected.crew_id, {
        flight_number: fl.flight_number,
        aircraft_type: fl.aircraft_type,
        projected_flight_hours: 2.5,
      });
      notify('success', `Compliant crew ${selected.crew_id} assigned to ${fl.flight_number}.`);
      setSelected(null);
      await load();
    } catch (err: any) {
      notify('error', err.message || 'Assignment blocked by safety regulations.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState label="Validating crew duty-time & rest limits..." />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-cyan-400/20 bg-navy-850/70 px-4 py-3 text-xs">
        <div className="flex items-center gap-2 text-slate-200">
          <ShieldCheck className="h-4 w-4 text-emerald-400" />
          Regulatory Limits Enforced: Max Duty <strong className="font-mono text-cyan-300">{limits.max_duty_hours}h</strong> ·
          Min Rest <strong className="font-mono text-cyan-300">{limits.min_rest_hours}h</strong>
        </div>
        <span className="text-slate-400">Safety constraints cannot be overridden by AI or operators.</span>
      </div>

      <GlassCard className="overflow-x-auto p-0">
        <table className="w-full min-w-[880px] text-left text-xs">
          <thead className="border-b border-slate-700/70 bg-navy-900/70 text-[11px] uppercase tracking-wider text-slate-400">
            <tr>
              <th className="px-4 py-3">Crew Member</th>
              <th className="px-4 py-3">Role</th>
              <th className="px-4 py-3">Assigned Flight</th>
              <th className="px-4 py-3">Availability</th>
              <th className="px-4 py-3">Duty Hours</th>
              <th className="px-4 py-3">Rest Hours</th>
              <th className="px-4 py-3">Qualification</th>
              <th className="px-4 py-3">Safety Check</th>
              <th className="px-4 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {crew.map((m) => (
              <tr key={m.crew_id} className="hover:bg-navy-800/45">
                <td className="px-4 py-3">
                  <p className="font-semibold text-white">{m.name}</p>
                  <p className="font-mono text-[10px] text-cyan-400">{m.crew_id}</p>
                </td>
                <td className="px-4 py-3 text-slate-300">{m.role}</td>
                <td className="px-4 py-3 font-mono text-cyan-300">{m.assigned_flight || 'Standby'}</td>
                <td className="px-4 py-3"><StatusBadge value={m.availability} /></td>
                <td className="px-4 py-3">
                  <div className="w-28">
                    <div className="flex justify-between font-mono text-[11px]">
                      <span className={m.duty_hours >= limits.max_duty_hours - 2.5 ? 'text-rose-300 font-bold' : 'text-slate-200'}>
                        {m.duty_hours}h
                      </span>
                      <span className="text-slate-500">/{limits.max_duty_hours}h</span>
                    </div>
                    <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-navy-900">
                      <div
                        className={`h-full rounded-full ${
                          m.duty_hours >= limits.max_duty_hours - 2.5 ? 'bg-rose-500' : 'bg-cyan-400'
                        }`}
                        style={{ width: `${Math.min(100, (m.duty_hours / limits.max_duty_hours) * 100)}%` }}
                      />
                    </div>
                  </div>
                </td>
                <td className="px-4 py-3 font-mono">
                  <span className={m.rest_hours < limits.min_rest_hours ? 'text-rose-300 font-bold' : 'text-emerald-300'}>
                    {m.rest_hours}h
                  </span>
                </td>
                <td className="px-4 py-3">
                  <StatusBadge value={m.qualification_status} />
                  <p className="mt-1 text-[10px] text-slate-500">{(m.certified_aircraft || []).join(', ')}</p>
                </td>
                <td className="px-4 py-3">
                  {m.has_conflict ? (
                    <span className="inline-flex items-center gap-1 text-[11px] font-medium text-rose-300">
                      <ShieldAlert className="h-3.5 w-3.5" /> Alert
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-300">
                      <ShieldCheck className="h-3.5 w-3.5" /> OK
                    </span>
                  )}
                </td>
                <td className="px-4 py-3 text-right">
                  <button
                    onClick={() => setSelected(m)}
                    className="rounded-lg border border-cyan-400/25 px-2.5 py-1 text-[11px] text-cyan-300 hover:bg-cyan-500/10"
                  >
                    Assign
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </GlassCard>

      <Modal
        open={!!selected}
        onClose={() => setSelected(null)}
        title={`Validate Crew Assignment — ${selected?.name || ''}`}
        subtitle={`${selected?.crew_id || ''} · ${selected?.role || ''} · Duty ${selected?.duty_hours}h / Rest ${selected?.rest_hours}h`}
      >
        <form onSubmit={handleAssign} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs text-slate-300">Target Flight</label>
            <select className="input-aero" value={flightNumber} onChange={(e) => setFlightNumber(e.target.value)}>
              {flights.map((f) => (
                <option key={f.flight_number} value={f.flight_number}>
                  {f.flight_number} ({f.aircraft_type})
                </option>
              ))}
            </select>
          </div>
          <p className="rounded-xl border border-amber-400/25 bg-amber-500/10 p-3 text-xs text-amber-100">
            Assignment will be rejected automatically if projected duty exceeds {limits.max_duty_hours}h, rest is below{' '}
            {limits.min_rest_hours}h, crew is Unqualified, or aircraft type rating does not match.
          </p>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setSelected(null)} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving && <Loader2 className="h-4 w-4 animate-spin" />} Validate & Assign
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
