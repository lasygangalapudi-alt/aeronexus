import React, { useCallback, useEffect, useState } from 'react';
import { Plus, Search, History, Plane, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { Disruption, Flight } from '../types';
import { GlassCard, LoadingState, Modal, StatusBadge } from '../components/ui';

export const FlightOperationsPage: React.FC<{
  notify: (type: 'success' | 'error' | 'info', msg: string) => void;
  refreshTick: number;
}> = ({ notify, refreshTick }) => {
  const [flights, setFlights] = useState<Flight[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('All');
  const [addOpen, setAddOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [historyData, setHistoryData] = useState<{ flight: Flight; disruptions: Disruption[] } | null>(null);

  const [form, setForm] = useState({
    flight_number: '',
    airline: 'Air India',
    aircraft_type: 'A320neo',
    origin: 'DEL',
    destination: 'BOM',
    scheduled_departure: new Date(Date.now() + 3600_000).toISOString().slice(0, 16),
    estimated_departure: new Date(Date.now() + 3600_000).toISOString().slice(0, 16),
    gate: 'T3-G16',
    terminal: 'T3',
    passengers_count: 170,
  });

  const load = useCallback(async () => {
    try {
      const res = await api.getFlights({ status: statusFilter, search });
      setFlights(res.items || []);
    } catch (err: any) {
      notify('error', err.message || 'Failed to load flights.');
    } finally {
      setLoading(false);
    }
  }, [statusFilter, search, notify]);

  useEffect(() => {
    load();
  }, [load, refreshTick]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.createFlight({
        ...form,
        scheduled_departure: new Date(form.scheduled_departure).toISOString(),
        estimated_departure: new Date(form.estimated_departure).toISOString(),
      });
      notify('success', `Flight ${form.flight_number.toUpperCase()} added to schedule.`);
      setAddOpen(false);
      await load();
    } catch (err: any) {
      notify('error', err.message);
    } finally {
      setSaving(false);
    }
  };

  const openHistory = async (fn: string) => {
    try {
      const res = await api.getFlightHistory(fn);
      setHistoryData(res);
    } catch (err: any) {
      notify('error', err.message);
    }
  };

  if (loading) return <LoadingState label="Loading flight schedule..." />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              className="input-aero w-64 pl-9"
              placeholder="Search flight, route, gate..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            className="input-aero w-40"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            {['All', 'On Time', 'Boarding', 'Delayed', 'Cancelled', 'Diverted'].map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </div>
        <button onClick={() => setAddOpen(true)} className="btn-primary">
          <Plus className="h-4 w-4" /> Add Flight
        </button>
      </div>

      <GlassCard className="overflow-x-auto p-0">
        <table className="w-full min-w-[820px] text-left text-xs">
          <thead className="border-b border-slate-700/70 bg-navy-900/70 text-[11px] uppercase tracking-wider text-slate-400">
            <tr>
              <th className="px-4 py-3">Flight</th>
              <th className="px-4 py-3">Aircraft</th>
              <th className="px-4 py-3">Route</th>
              <th className="px-4 py-3">STD / ETD (UTC)</th>
              <th className="px-4 py-3">Gate</th>
              <th className="px-4 py-3">Pax</th>
              <th className="px-4 py-3">Delay</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Source</th>
              <th className="px-4 py-3 text-right">History</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {flights.map((f) => (
              <tr key={f.flight_number} className="transition hover:bg-navy-800/45">
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    <Plane className="h-3.5 w-3.5 text-cyan-400" />
                    <div>
                      <p className="font-mono font-bold text-white">{f.flight_number}</p>
                      <p className="text-[10px] text-slate-400">{f.airline}</p>
                    </div>
                  </div>
                </td>
                <td className="px-4 py-3 font-mono text-slate-300">{f.aircraft_type}</td>
                <td className="px-4 py-3 font-semibold text-slate-200">{f.origin} → {f.destination}</td>
                <td className="px-4 py-3 font-mono text-slate-300">
                  <div>{f.scheduled_departure.slice(11, 16)}</div>
                  <div className={f.delay_minutes > 0 ? 'text-amber-300' : 'text-slate-500'}>
                    {f.estimated_departure.slice(11, 16)}
                  </div>
                </td>
                <td className="px-4 py-3 font-mono text-cyan-300">{f.gate || '—'}</td>
                <td className="px-4 py-3 font-mono text-slate-300">{f.passengers_count}</td>
                <td className="px-4 py-3 font-mono">
                  <span className={f.delay_minutes > 0 ? 'text-amber-300 font-semibold' : 'text-slate-500'}>
                    {f.delay_minutes > 0 ? `+${f.delay_minutes}m` : '0m'}
                  </span>
                </td>
                <td className="px-4 py-3"><StatusBadge value={f.status} /></td>
                <td className="px-4 py-3">
                  <span className="rounded bg-amber-500/10 px-2 py-0.5 text-[10px] font-medium text-amber-300">
                    {f.data_source}
                  </span>
                </td>
                <td className="px-4 py-3 text-right">
                  <button
                    onClick={() => openHistory(f.flight_number)}
                    className="inline-flex items-center gap-1 rounded-lg border border-cyan-400/20 px-2.5 py-1 text-[11px] text-cyan-300 hover:bg-cyan-500/10"
                  >
                    <History className="h-3 w-3" /> Logs
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </GlassCard>

      <Modal open={addOpen} onClose={() => setAddOpen(false)} title="Add Simulated Flight">
        <form onSubmit={handleAdd} className="grid gap-3 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs text-slate-300">Flight Number</label>
            <input className="input-aero" required placeholder="e.g. AI305" value={form.flight_number} onChange={(e) => setForm({ ...form, flight_number: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Airline</label>
            <input className="input-aero" required value={form.airline} onChange={(e) => setForm({ ...form, airline: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Aircraft Type</label>
            <select className="input-aero" value={form.aircraft_type} onChange={(e) => setForm({ ...form, aircraft_type: e.target.value })}>
              {['A320neo', 'A321neo', 'B737-800', 'B737 MAX 8', 'B787-8', 'B787-9', 'B777-300ER', 'A350-900', 'ATR 72-600'].map((a) => (
                <option key={a} value={a}>{a}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Passengers</label>
            <input type="number" className="input-aero" value={form.passengers_count} onChange={(e) => setForm({ ...form, passengers_count: Number(e.target.value) })} />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Origin (IATA)</label>
            <input className="input-aero" required maxLength={3} value={form.origin} onChange={(e) => setForm({ ...form, origin: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Destination (IATA)</label>
            <input className="input-aero" required maxLength={3} value={form.destination} onChange={(e) => setForm({ ...form, destination: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Scheduled Departure</label>
            <input type="datetime-local" className="input-aero" required value={form.scheduled_departure} onChange={(e) => setForm({ ...form, scheduled_departure: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Estimated Departure</label>
            <input type="datetime-local" className="input-aero" required value={form.estimated_departure} onChange={(e) => setForm({ ...form, estimated_departure: e.target.value })} />
          </div>
          <div className="sm:col-span-2 flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setAddOpen(false)} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving && <Loader2 className="h-4 w-4 animate-spin" />} Save Flight
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={!!historyData}
        onClose={() => setHistoryData(null)}
        title={`Disruption History — ${historyData?.flight.flight_number || ''}`}
        subtitle={`${historyData?.flight.origin || ''} → ${historyData?.flight.destination || ''} · ${historyData?.flight.aircraft_type || ''}`}
      >
        {historyData && historyData.disruptions.length === 0 ? (
          <p className="py-6 text-center text-sm text-slate-400">No disruptions recorded for this flight.</p>
        ) : (
          <div className="space-y-3">
            {historyData?.disruptions.map((d) => (
              <div key={d.id} className="rounded-xl border border-slate-700/70 bg-navy-900/70 p-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-white">{d.disruption_type} ({d.duration_minutes} min)</span>
                  <StatusBadge value={d.severity} />
                </div>
                <p className="mt-1 text-xs text-slate-300">{d.reason}</p>
                <p className="mt-1 font-mono text-[10px] text-slate-500">{d.created_at}</p>
              </div>
            ))}
          </div>
        )}
      </Modal>
    </div>
  );
};
