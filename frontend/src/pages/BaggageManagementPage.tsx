import React, { useCallback, useEffect, useState } from 'react';
import { Briefcase, AlertTriangle } from 'lucide-react';
import { api } from '../services/api';
import { BaggageRecord } from '../types';
import { GlassCard, LoadingState, StatusBadge } from '../components/ui';

export const BaggageManagementPage: React.FC<{
  notify: (type: 'success' | 'error' | 'info', msg: string) => void;
}> = ({ notify }) => {
  const [records, setRecords] = useState<BaggageRecord[]>([]);
  const [atRisk, setAtRisk] = useState(0);
  const [statusFilter, setStatusFilter] = useState('All');
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      const res = await api.getBaggage({ status: statusFilter });
      setRecords(res.items || []);
      setAtRisk(res.at_risk_count || 0);
    } catch (err: any) {
      notify('error', err.message || 'Failed to load baggage records.');
    } finally {
      setLoading(false);
    }
  }, [statusFilter, notify]);

  useEffect(() => {
    load();
  }, [load]);

  const markStatus = async (bid: string, status: string) => {
    try {
      await api.updateBaggage(bid, { status });
      notify('success', `Baggage ${bid} updated to ${status}.`);
      await load();
    } catch (err: any) {
      notify('error', err.message);
    }
  };

  if (loading) return <LoadingState label="Loading baggage reconciliation feed..." />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 rounded-xl border border-orange-500/30 bg-orange-500/10 px-3.5 py-2 text-xs text-orange-200">
          <AlertTriangle className="h-4 w-4 text-orange-400" />
          <strong>{atRisk}</strong> baggage item(s) impacted by delays, cancellations, or transfer risk
        </div>
        <select className="input-aero w-48" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          {['All', 'Transfer Risk', 'Delayed', 'Held', 'Rerouted', 'Checked In', 'In Transit', 'Loaded'].map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
      </div>

      <GlassCard className="overflow-x-auto p-0">
        <table className="w-full min-w-[820px] text-left text-xs">
          <thead className="border-b border-slate-700/70 bg-navy-900/70 text-[11px] uppercase tracking-wider text-slate-400">
            <tr>
              <th className="px-4 py-3">Baggage ID</th>
              <th className="px-4 py-3">Passenger Ref</th>
              <th className="px-4 py-3">Flight</th>
              <th className="px-4 py-3">Current Location</th>
              <th className="px-4 py-3">Transfer</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3 text-right">Recovery Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {records.map((b) => (
              <tr key={b.baggage_id} className="hover:bg-navy-800/45">
                <td className="px-4 py-3 font-mono font-bold text-white">
                  <span className="inline-flex items-center gap-1.5">
                    <Briefcase className="h-3.5 w-3.5 text-cyan-400" /> {b.baggage_id}
                  </span>
                </td>
                <td className="px-4 py-3 font-mono text-slate-300">{b.passenger_ref}</td>
                <td className="px-4 py-3 font-mono text-cyan-300">{b.flight_number}</td>
                <td className="px-4 py-3 text-slate-200">
                  <div>{b.current_location}</div>
                  {b.notes && <div className="text-[10px] text-slate-500">{b.notes}</div>}
                </td>
                <td className="px-4 py-3 font-mono text-slate-300">
                  {b.transfer_flight ? (
                    <span>
                      {b.transfer_flight}{' '}
                      {b.transfer_window_minutes != null && (
                        <span className={b.transfer_window_minutes < 45 ? 'text-rose-300' : 'text-emerald-300'}>
                          ({b.transfer_window_minutes}m)
                        </span>
                      )}
                    </span>
                  ) : (
                    'Terminating'
                  )}
                </td>
                <td className="px-4 py-3"><StatusBadge value={b.status} /></td>
                <td className="px-4 py-3 text-right">
                  <div className="inline-flex gap-1.5">
                    <button
                      onClick={() => markStatus(b.baggage_id, 'Rerouted')}
                      className="rounded-lg border border-cyan-400/25 px-2 py-1 text-[10px] text-cyan-300 hover:bg-cyan-500/10"
                    >
                      Reroute
                    </button>
                    <button
                      onClick={() => markStatus(b.baggage_id, 'Loaded')}
                      className="rounded-lg border border-emerald-400/25 px-2 py-1 text-[10px] text-emerald-300 hover:bg-emerald-500/10"
                    >
                      Mark Loaded
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </GlassCard>
    </div>
  );
};
