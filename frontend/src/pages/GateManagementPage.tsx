import React, { useCallback, useEffect, useState } from 'react';
import { DoorOpen, AlertTriangle, ShieldCheck, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { Flight, Gate, GateConflict } from '../types';
import { GlassCard, LoadingState, Modal, StatusBadge } from '../components/ui';

export const GateManagementPage: React.FC<{
  notify: (type: 'success' | 'error' | 'info', msg: string) => void;
  refreshTick: number;
}> = ({ notify, refreshTick }) => {
  const [gates, setGates] = useState<Gate[]>([]);
  const [conflicts, setConflicts] = useState<GateConflict[]>([]);
  const [flights, setFlights] = useState<Flight[]>([]);
  const [loading, setLoading] = useState(true);
  const [assignModal, setAssignModal] = useState<Gate | null>(null);
  const [assignFlight, setAssignFlight] = useState('UK955');
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    try {
      const [gRes, fRes] = await Promise.all([api.getGates(), api.getFlights()]);
      setGates(gRes.items || []);
      setConflicts(gRes.conflicts || []);
      setFlights(fRes.items || []);
    } catch (err: any) {
      notify('error', err.message || 'Failed to load gates.');
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    load();
  }, [load, refreshTick]);

  const handleAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!assignModal) return;
    const fl = flights.find((f) => f.flight_number === assignFlight);
    if (!fl) return;
    setSaving(true);
    try {
      const start = new Date(fl.estimated_departure);
      const end = new Date(start.getTime() + 75 * 60_000);
      await api.assignGate(assignModal.gate_number, {
        flight_number: fl.flight_number,
        aircraft_type: fl.aircraft_type,
        start_time: start.toISOString(),
        end_time: end.toISOString(),
      });
      notify('success', `Assigned ${fl.flight_number} to verified compatible Gate ${assignModal.gate_number}.`);
      setAssignModal(null);
      await load();
    } catch (err: any) {
      notify('error', err.message || 'Gate assignment blocked by safety validator.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState label="Checking stand availability & gate conflicts..." />;

  return (
    <div className="space-y-5">
      {conflicts.length > 0 && (
        <div className="rounded-2xl border border-orange-500/40 bg-orange-500/10 p-4">
          <div className="flex items-center gap-2 text-sm font-bold text-orange-200">
            <AlertTriangle className="h-4 w-4 text-orange-400" />
            {conflicts.length} Active Gate Conflict(s) Detected
          </div>
          <div className="mt-2 space-y-1.5">
            {conflicts.map((c, idx) => (
              <p key={idx} className="text-xs text-orange-100/90">
                <strong className="font-mono">{c.gate_number}</strong> · {c.type}: {c.description}
              </p>
            ))}
          </div>
        </div>
      )}

      <div className="flex items-center justify-between">
        <p className="text-xs text-slate-400">
          Hard safety validation prevents incompatible aircraft types or overlapping turnaround slots.
        </p>
        <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-[11px] font-medium text-emerald-300">
          <ShieldCheck className="h-3.5 w-3.5" /> Constraint Guard Active
        </span>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {gates.map((g) => (
          <GlassCard key={g.gate_number} hover className="flex flex-col justify-between p-4">
            <div>
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-2">
                  <DoorOpen className="h-4 w-4 text-cyan-400" />
                  <div>
                    <p className="font-mono text-sm font-bold text-white">{g.gate_number}</p>
                    <p className="text-[10px] text-slate-400">Terminal {g.terminal}</p>
                  </div>
                </div>
                <StatusBadge value={g.status} />
              </div>

              <div className="mt-3 space-y-1.5 text-xs">
                <div className="flex justify-between">
                  <span className="text-slate-400">Assigned Flight</span>
                  <span className="font-mono font-semibold text-cyan-300">{g.assigned_flight || 'None'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Compatibility</span>
                  <span className="text-right text-slate-200">{(g.aircraft_compatibility || []).join(', ')}</span>
                </div>
                {g.available_slot && (
                  <div className="flex justify-between">
                    <span className="text-slate-400">Next Slot (UTC)</span>
                    <span className="font-mono text-slate-300">{g.available_slot.slice(11, 16)}</span>
                  </div>
                )}
              </div>
              {g.notes && <p className="mt-2 text-[11px] text-slate-400">{g.notes}</p>}
            </div>

            <button
              onClick={() => setAssignModal(g)}
              className="btn-secondary mt-4 w-full py-1.5 text-xs"
            >
              Validate & Assign Flight
            </button>
          </GlassCard>
        ))}
      </div>

      <Modal
        open={!!assignModal}
        onClose={() => setAssignModal(null)}
        title={`Assign Flight to Gate ${assignModal?.gate_number || ''}`}
        subtitle={`Certified for: ${(assignModal?.aircraft_compatibility || []).join(', ')} · Status: ${assignModal?.status || ''}`}
      >
        <form onSubmit={handleAssign} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs text-slate-300">Select Flight</label>
            <select
              className="input-aero"
              value={assignFlight}
              onChange={(e) => setAssignFlight(e.target.value)}
            >
              {flights.map((f) => (
                <option key={f.flight_number} value={f.flight_number}>
                  {f.flight_number} ({f.aircraft_type}) — Current: {f.gate || 'None'}
                </option>
              ))}
            </select>
          </div>
          <p className="rounded-xl border border-cyan-400/20 bg-navy-900/70 p-3 text-xs text-slate-300">
            The backend validates aircraft-gate compatibility, maintenance locks, and overlapping turnaround
            windows. Unsafe assignments are automatically blocked (HTTP 409) and logged to the audit trail.
          </p>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setAssignModal(null)} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving && <Loader2 className="h-4 w-4 animate-spin" />} Run Check & Assign
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
