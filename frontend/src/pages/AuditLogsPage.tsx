import React, { useCallback, useEffect, useState } from 'react';
import { FileDown, RefreshCw } from 'lucide-react';
import { api } from '../services/api';
import { AuditLog } from '../types';
import { GlassCard, LoadingState, StatusBadge } from '../components/ui';

export const AuditLogsPage: React.FC<{
  notify: (type: 'success' | 'error' | 'info', msg: string) => void;
  refreshTick: number;
}> = ({ notify, refreshTick }) => {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [eventType, setEventType] = useState('All');
  const [severity, setSeverity] = useState('All');
  const [actor, setActor] = useState('');
  const [dateFrom, setDateFrom] = useState('');

  const load = useCallback(async () => {
    try {
      const res = await api.getAuditLogs({
        event_type: eventType,
        severity,
        actor,
        date_from: dateFrom || undefined,
      });
      setLogs(res.items || []);
    } catch (err: any) {
      notify('error', err.message || 'Failed to load audit logs.');
    } finally {
      setLoading(false);
    }
  }, [eventType, severity, actor, dateFrom, notify]);

  useEffect(() => {
    load();
  }, [load, refreshTick]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <select className="input-aero w-36 text-xs" value={eventType} onChange={(e) => setEventType(e.target.value)}>
            {['All', 'disruption', 'agent', 'conflict', 'recovery', 'approval', 'execution', 'notification', 'gate', 'crew', 'baggage', 'auth', 'settings'].map((t) => (
              <option key={t} value={t}>{t}</option>
            ))}
          </select>
          <select className="input-aero w-32 text-xs" value={severity} onChange={(e) => setSeverity(e.target.value)}>
            {['All', 'Info', 'Warning', 'Low', 'Medium', 'High', 'Critical'].map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <input
            className="input-aero w-44 text-xs"
            placeholder="Filter agent / user..."
            value={actor}
            onChange={(e) => setActor(e.target.value)}
          />
          <input
            type="date"
            className="input-aero w-40 text-xs"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
          />
        </div>
        <div className="flex gap-2">
          <button onClick={load} className="btn-secondary text-xs">
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </button>
          <button
            onClick={() => api.downloadAuditCsv({ event_type: eventType, severity }).then(() => notify('success', 'CSV audit report downloaded.'))}
            className="btn-secondary text-xs"
          >
            <FileDown className="h-3.5 w-3.5" /> CSV
          </button>
          <button
            onClick={() => api.downloadAuditJson({ event_type: eventType, severity }).then(() => notify('success', 'JSON audit report downloaded.'))}
            className="btn-primary text-xs"
          >
            <FileDown className="h-3.5 w-3.5" /> JSON
          </button>
        </div>
      </div>

      {loading ? (
        <LoadingState />
      ) : (
        <GlassCard className="overflow-x-auto p-0">
          <table className="w-full min-w-[820px] text-left text-xs">
            <thead className="border-b border-slate-700/70 bg-navy-900/70 text-[11px] uppercase tracking-wider text-slate-400">
              <tr>
                <th className="px-4 py-3">Timestamp (UTC)</th>
                <th className="px-4 py-3">Event</th>
                <th className="px-4 py-3">Agent / User</th>
                <th className="px-4 py-3">Flight</th>
                <th className="px-4 py-3">Description</th>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {logs.map((l) => (
                <tr key={l.id} className="hover:bg-navy-800/45">
                  <td className="px-4 py-3 font-mono text-[11px] text-slate-400 whitespace-nowrap">
                    {String(l.timestamp).slice(0, 19).replace('T', ' ')}
                  </td>
                  <td className="px-4 py-3 font-semibold text-white whitespace-nowrap">{l.event}</td>
                  <td className="px-4 py-3 text-cyan-300">{l.actor}</td>
                  <td className="px-4 py-3 font-mono text-slate-300">{l.flight_number || '—'}</td>
                  <td className="px-4 py-3 text-slate-300 max-w-md">{l.description}</td>
                  <td className="px-4 py-3"><StatusBadge value={l.severity} /></td>
                  <td className="px-4 py-3"><StatusBadge value={l.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </GlassCard>
      )}
    </div>
  );
};
