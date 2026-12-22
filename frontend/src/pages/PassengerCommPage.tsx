import React, { useCallback, useEffect, useState } from 'react';
import { MessageSquare, CheckCircle2, Send, Edit3, Plus, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { PassengerNotification } from '../types';
import { GlassCard, LoadingState, Modal, StatusBadge } from '../components/ui';

export const PassengerCommPage: React.FC<{
  notify: (type: 'success' | 'error' | 'info', msg: string) => void;
  refreshTick: number;
}> = ({ notify, refreshTick }) => {
  const [items, setItems] = useState<PassengerNotification[]>([]);
  const [deliveryMode, setDeliveryMode] = useState('simulated');
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState<PassengerNotification | null>(null);
  const [editTitle, setEditTitle] = useState('');
  const [editMessage, setEditMessage] = useState('');
  const [creating, setCreating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [draft, setDraft] = useState({
    flight_number: 'AI101',
    channel: 'SMS',
    category: 'Flight Delay',
    title: 'Flight AI101 Schedule Update',
    message:
      'Dear Passenger, Flight AI101 has been delayed due to adverse weather conditions. Our airport operations team is working to minimize inconvenience. Please check the latest departure information through the airport information desk.',
    recipient_group: 'All Booked Passengers',
  });

  const load = useCallback(async () => {
    try {
      const res = await api.getNotifications();
      setItems(res.items || []);
      setDeliveryMode(res.delivery_mode || 'simulated');
    } catch (err: any) {
      notify('error', err.message || 'Failed to load notifications.');
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    load();
  }, [load, refreshTick]);

  const handleSaveEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editing) return;
    setSaving(true);
    try {
      await api.editNotification(editing.id, { title: editTitle, message: editMessage });
      notify('success', 'Notification updated.');
      setEditing(null);
      await load();
    } catch (err: any) {
      notify('error', err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.createNotification(draft);
      notify('success', 'Draft notification created.');
      setCreating(false);
      await load();
    } catch (err: any) {
      notify('error', err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleApprove = async (id: string) => {
    try {
      await api.approveNotification(id);
      notify('success', 'Notification approved for dispatch.');
      await load();
    } catch (err: any) {
      notify('error', err.message);
    }
  };

  const handleSend = async (id: string) => {
    try {
      await api.sendNotification(id);
      notify('success', `Notification sent (${deliveryMode} delivery).`);
      await load();
    } catch (err: any) {
      notify('error', err.message);
    }
  };

  if (loading) return <LoadingState label="Loading passenger communications..." />;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="rounded-xl border border-amber-400/30 bg-amber-500/10 px-3.5 py-2 text-xs text-amber-200">
          Delivery Channel: <strong className="uppercase">{deliveryMode}</strong> — Human approval is strictly required
          before dispatching any passenger message.
        </div>
        <button onClick={() => setCreating(true)} className="btn-primary">
          <Plus className="h-4 w-4" /> New Notification
        </button>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        {items.map((n) => (
          <GlassCard key={n.id} hover className="flex flex-col justify-between p-5">
            <div>
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  <MessageSquare className="h-4 w-4 text-cyan-400" />
                  <span className="font-mono text-xs font-bold text-cyan-300">{n.flight_number}</span>
                  <span className="rounded bg-navy-800 px-2 py-0.5 text-[10px] text-slate-300">{n.channel}</span>
                  <span className="rounded bg-navy-800 px-2 py-0.5 text-[10px] text-slate-400">{n.category}</span>
                </div>
                <StatusBadge value={n.status} />
              </div>

              <h3 className="mt-3 text-sm font-bold text-white">{n.title}</h3>
              <div className="mt-2 rounded-xl border border-slate-700/60 bg-navy-900/80 p-3.5 text-xs leading-relaxed text-slate-200">
                {n.message}
              </div>

              <div className="mt-2.5 flex flex-wrap gap-x-4 gap-y-1 text-[10px] text-slate-400">
                <span>Audience: {n.recipient_group}</span>
                <span>Source: {n.generated_by}</span>
                {n.approved_by && <span className="text-emerald-300">Approved by {n.approved_by}</span>}
              </div>
            </div>

            <div className="mt-4 flex flex-wrap items-center justify-end gap-2 border-t border-slate-700/50 pt-3">
              <button
                onClick={() => {
                  setEditing(n);
                  setEditTitle(n.title);
                  setEditMessage(n.message);
                }}
                className="btn-secondary py-1.5 text-xs"
              >
                <Edit3 className="h-3.5 w-3.5" /> Edit
              </button>
              {n.status !== 'Approved' && !n.status.startsWith('Sent') && (
                <button
                  onClick={() => handleApprove(n.id)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-500/35 bg-emerald-500/15 px-3 py-1.5 text-xs font-semibold text-emerald-200 hover:bg-emerald-500/25"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                </button>
              )}
              {!n.status.startsWith('Sent') && (
                <button
                  onClick={() => handleSend(n.id)}
                  disabled={n.status !== 'Approved'}
                  className="btn-primary py-1.5 text-xs"
                >
                  <Send className="h-3.5 w-3.5" /> Send ({deliveryMode})
                </button>
              )}
            </div>
          </GlassCard>
        ))}
      </div>

      <Modal open={!!editing} onClose={() => setEditing(null)} title="Edit Passenger Notification">
        <form onSubmit={handleSaveEdit} className="space-y-3">
          <div>
            <label className="mb-1 block text-xs text-slate-300">Title</label>
            <input className="input-aero" required value={editTitle} onChange={(e) => setEditTitle(e.target.value)} />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Message</label>
            <textarea rows={5} className="input-aero" required value={editMessage} onChange={(e) => setEditMessage(e.target.value)} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setEditing(null)} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving && <Loader2 className="h-4 w-4 animate-spin" />} Save Changes
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={creating} onClose={() => setCreating(false)} title="Draft Passenger Notification">
        <form onSubmit={handleCreate} className="space-y-3">
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="mb-1 block text-xs text-slate-300">Flight</label>
              <input className="input-aero" required value={draft.flight_number} onChange={(e) => setDraft({ ...draft, flight_number: e.target.value })} />
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-300">Channel</label>
              <select className="input-aero" value={draft.channel} onChange={(e) => setDraft({ ...draft, channel: e.target.value })}>
                {['SMS', 'Email', 'App Push', 'Terminal Display'].map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-300">Category</label>
              <select className="input-aero" value={draft.category} onChange={(e) => setDraft({ ...draft, category: e.target.value })}>
                {['Flight Delay', 'Flight Cancellation', 'Gate Change', 'Boarding Update', 'Flight Diversion', 'Alternative Arrangement'].map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Title</label>
            <input className="input-aero" required value={draft.title} onChange={(e) => setDraft({ ...draft, title: e.target.value })} />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Message</label>
            <textarea rows={4} className="input-aero" required value={draft.message} onChange={(e) => setDraft({ ...draft, message: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setCreating(false)} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={saving} className="btn-primary">Create Draft</button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
