import React, { useCallback, useEffect, useState } from 'react';
import { Database, Sparkles, ShieldCheck, RotateCcw, Save, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/useAuth';
import { GlassCard, LoadingState, StatusBadge } from '../components/ui';

export const SettingsPage: React.FC<{
  notify: (type: 'success' | 'error' | 'info', msg: string) => void;
}> = ({ notify }) => {
  const { user } = useAuth();
  const [cfg, setCfg] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [resetting, setResetting] = useState(false);

  const load = useCallback(async () => {
    try {
      const res = await api.getSettings();
      setCfg(res);
    } catch (err: any) {
      notify('error', err.message || 'Failed to load settings.');
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    load();
  }, [load]);

  const handleSave = async () => {
    setSaving(true);
    try {
      const updated = await api.updateSettings({
        llm_provider: cfg.llm_provider,
        max_crew_duty_hours: Number(cfg.max_crew_duty_hours),
        min_crew_rest_hours: Number(cfg.min_crew_rest_hours),
      });
      setCfg(updated);
      notify('success', 'System settings updated.');
    } catch (err: any) {
      notify('error', err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleReset = async () => {
    setResetting(true);
    try {
      await api.resetDemoData();
      notify('success', 'Demo dataset reset to AI101 baseline.');
    } catch (err: any) {
      notify('error', err.message);
    } finally {
      setResetting(false);
    }
  };

  if (loading || !cfg) return <LoadingState label="Loading platform settings..." />;
  const isAdmin = user?.role === 'admin';

  return (
    <div className="grid gap-5 lg:grid-cols-2">
      <GlassCard>
        <div className="mb-4 flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-cyan-400" />
          <h3 className="text-sm font-bold text-white">AI & Multi-Agent Engine</h3>
        </div>
        <div className="space-y-3 text-xs">
          <div className="flex items-center justify-between rounded-xl bg-navy-900/70 p-3">
            <span className="text-slate-400">Active Mode</span>
            <span className="font-semibold text-cyan-300">{cfg.active_llm_label}</span>
          </div>
          <div className="flex items-center justify-between rounded-xl bg-navy-900/70 p-3">
            <span className="text-slate-400">Gemini API Key</span>
            <StatusBadge value={cfg.gemini_configured ? 'Active' : 'Idle'} />
          </div>
          <div className="flex items-center justify-between rounded-xl bg-navy-900/70 p-3">
            <span className="text-slate-400">OpenAI API Key</span>
            <StatusBadge value={cfg.openai_configured ? 'Active' : 'Idle'} />
          </div>
          <div>
            <label className="mb-1 block text-slate-300">Preferred LLM Provider</label>
            <select
              className="input-aero"
              disabled={!isAdmin}
              value={cfg.llm_provider}
              onChange={(e) => setCfg({ ...cfg, llm_provider: e.target.value })}
            >
              <option value="auto">Auto (Gemini → OpenAI → Demo Mode)</option>
              <option value="gemini">Google Gemini ({cfg.gemini_model})</option>
              <option value="openai">OpenAI ({cfg.openai_model})</option>
              <option value="demo">Deterministic Demo Mode</option>
            </select>
          </div>
        </div>
      </GlassCard>

      <GlassCard>
        <div className="mb-4 flex items-center gap-2">
          <Database className="h-5 w-5 text-cyan-400" />
          <h3 className="text-sm font-bold text-white">Database & Telemetry Status</h3>
        </div>
        <div className="space-y-3 text-xs">
          <div className="flex items-center justify-between rounded-xl bg-navy-900/70 p-3">
            <span className="text-slate-400">Storage Backend</span>
            <span className="font-mono font-semibold text-emerald-300">
              {cfg.db_mode === 'mongodb' ? 'MongoDB (Motor Live)' : 'Local Persisted JSON Fallback'}
            </span>
          </div>
          <div className="flex items-center justify-between rounded-xl bg-navy-900/70 p-3">
            <span className="text-slate-400">Database Name</span>
            <span className="font-mono text-white">{cfg.mongodb_db_name}</span>
          </div>
          <div className="flex items-center justify-between rounded-xl bg-navy-900/70 p-3">
            <span className="text-slate-400">Operational Data Source</span>
            <span className="rounded bg-amber-500/15 px-2 py-0.5 font-semibold text-amber-200">
              {cfg.data_source.toUpperCase()}
            </span>
          </div>
          <div className="flex items-center justify-between rounded-xl bg-navy-900/70 p-3">
            <span className="text-slate-400">Passenger Notification Delivery</span>
            <span className="text-slate-200">{cfg.notifications_live ? 'Live SMTP/Webhook' : 'Simulated Delivery'}</span>
          </div>
        </div>
      </GlassCard>

      <GlassCard>
        <div className="mb-4 flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-emerald-400" />
          <h3 className="text-sm font-bold text-white">Regulatory Safety Thresholds</h3>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 text-xs">
          <div>
            <label className="mb-1 block text-slate-300">Max Crew Duty Hours (FDP)</label>
            <input
              type="number"
              step="0.5"
              min="8"
              max="16"
              disabled={!isAdmin}
              className="input-aero"
              value={cfg.max_crew_duty_hours}
              onChange={(e) => setCfg({ ...cfg, max_crew_duty_hours: e.target.value })}
            />
          </div>
          <div>
            <label className="mb-1 block text-slate-300">Min Crew Rest Hours</label>
            <input
              type="number"
              step="0.5"
              min="8"
              max="24"
              disabled={!isAdmin}
              className="input-aero"
              value={cfg.min_crew_rest_hours}
              onChange={(e) => setCfg({ ...cfg, min_crew_rest_hours: e.target.value })}
            />
          </div>
        </div>
        <div className="mt-4 flex justify-between items-center">
          {!isAdmin && <span className="text-[11px] text-amber-300">Admin role required to edit settings.</span>}
          <button onClick={handleSave} disabled={!isAdmin || saving} className="btn-primary ml-auto text-xs">
            {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
            Save Configuration
          </button>
        </div>
      </GlassCard>

      <GlassCard>
        <div className="mb-4 flex items-center gap-2">
          <RotateCcw className="h-5 w-5 text-amber-400" />
          <h3 className="text-sm font-bold text-white">Demo Scenario Maintenance</h3>
        </div>
        <p className="text-xs leading-relaxed text-slate-300">
          Reset all simulated operational collections back to the default AeroNexus demonstration state (including
          Flight AI101 delayed 90 minutes, Gate T3-G12/UK955 overlap conflict, and Capt. CP-101 duty-time alert).
        </p>
        <div className="mt-4 flex justify-end">
          <button onClick={handleReset} disabled={!isAdmin || resetting} className="btn-danger">
            {resetting ? <Loader2 className="h-4 w-4 animate-spin" /> : <RotateCcw className="h-4 w-4" />}
            Reset Demo Dataset
          </button>
        </div>
      </GlassCard>
    </div>
  );
};
