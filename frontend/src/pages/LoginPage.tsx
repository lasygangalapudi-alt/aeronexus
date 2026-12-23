import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Radar, ShieldCheck, Cpu, Plane, Loader2, AlertTriangle } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { api } from '../services/api';

export const LoginPage: React.FC = () => {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<'login' | 'register' | 'forgot'>('login');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('admin@aeronexus.aero');
  const [password, setPassword] = useState('AeroAdmin@2026');
  const [role, setRole] = useState<'operator' | 'admin'>('operator');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [tempPassword, setTempPassword] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setTempPassword('');
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(email, password);
      } else if (mode === 'register') {
        await register(name, email, password, role);
      } else {
        const res = await api.forgotPassword(email);
        setTempPassword(res.temp_password);
      }
    } catch (err: any) {
      setError(err.message || 'Authentication failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden p-4">
      <div className="pointer-events-none absolute -top-40 left-1/4 h-96 w-96 rounded-full bg-cyan-500/15 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-32 right-1/4 h-96 w-96 rounded-full bg-blue-600/15 blur-3xl" />

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="grid w-full max-w-5xl gap-6 md:grid-cols-5"
      >
        {/* Left Branding Panel */}
        <div className="glass-panel flex flex-col justify-between p-8 md:col-span-3">
          <div>
            <div className="inline-flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-cyan-400 to-sky-600 text-navy-950 shadow-glow-strong">
                <Radar className="h-6 w-6" />
              </div>
              <div>
                <h1 className="text-2xl font-extrabold tracking-tight text-white">
                  AERO<span className="text-cyan-400">NEXUS</span>
                </h1>
                <p className="text-xs font-medium uppercase tracking-[0.22em] text-cyan-300/80">
                  Airport Disruption Management AI
                </p>
              </div>
            </div>

            <h2 className="mt-8 text-3xl font-bold leading-tight text-white">
              Intelligent Multi-Agent Command Center for Rapid Aviation Recovery
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-300">
              Coordinate seven specialized AI agents — Flight Ops, Weather, Gates, Crew, Baggage, Passenger
              Communications, and the Central Coordinator — with hard safety constraint enforcement and full
              human-in-the-loop governance.
            </p>
          </div>

          <div className="mt-8 grid gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-cyan-400/15 bg-navy-900/65 p-3">
              <Cpu className="h-5 w-5 text-cyan-400" />
              <p className="mt-2 text-xs font-semibold text-white">7 AI Agents</p>
              <p className="text-[11px] text-slate-400">LangGraph orchestrated</p>
            </div>
            <div className="rounded-xl border border-cyan-400/15 bg-navy-900/65 p-3">
              <ShieldCheck className="h-5 w-5 text-emerald-400" />
              <p className="mt-2 text-xs font-semibold text-white">Safety First</p>
              <p className="text-[11px] text-slate-400">Hard FDP & gate checks</p>
            </div>
            <div className="rounded-xl border border-cyan-400/15 bg-navy-900/65 p-3">
              <Plane className="h-5 w-5 text-sky-400" />
              <p className="mt-2 text-xs font-semibold text-white">AI101 Scenario</p>
              <p className="text-[11px] text-slate-400">Built-in live demo</p>
            </div>
          </div>
        </div>

        {/* Right Auth Card */}
        <div className="glass-panel flex flex-col justify-center p-7 md:col-span-2">
          <div className="mb-5 flex rounded-xl border border-slate-700/70 bg-navy-900/80 p-1">
            <button
              type="button"
              onClick={() => { setMode('login'); setError(''); setTempPassword(''); }}
              className={`flex-1 rounded-lg py-1.5 text-xs font-semibold transition ${
                mode === 'login' ? 'bg-cyan-500/20 text-cyan-200' : 'text-slate-400 hover:text-white'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => { setMode('register'); setError(''); setTempPassword(''); }}
              className={`flex-1 rounded-lg py-1.5 text-xs font-semibold transition ${
                mode === 'register' ? 'bg-cyan-500/20 text-cyan-200' : 'text-slate-400 hover:text-white'
              }`}
            >
              Create Account
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-3.5">
            {mode === 'register' && (
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-300">Full Name</label>
                <input
                  className="input-aero"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g. Ananya Rao"
                  required
                />
              </div>
            )}
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-300">
                {mode === 'forgot' ? 'Registered Email' : 'Email or Username'}
              </label>
              <input
                type="text"
                className="input-aero"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            {mode !== 'forgot' && (
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-300">Password</label>
                <input
                  type="password"
                  className="input-aero"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                />
              </div>
            )}
            {mode === 'register' && (
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-300">Role</label>
                <select
                  className="input-aero"
                  value={role}
                  onChange={(e) => setRole(e.target.value as 'admin' | 'operator')}
                >
                  <option value="operator">Airport Operator</option>
                  <option value="admin">Administrator</option>
                </select>
              </div>
            )}

            {tempPassword && (
              <div className="rounded-xl border border-emerald-500/35 bg-emerald-500/15 px-3 py-2 text-xs text-emerald-200">
                <p className="font-semibold">Temporary password ready:</p>
                <p className="mt-1 font-mono text-sm font-bold">{tempPassword}</p>
                <p className="mt-1 text-emerald-300/80">Copy it, go back to Sign In, and log in.</p>
              </div>
            )}

            {error && (
              <div className="flex items-center gap-2 rounded-xl border border-rose-500/35 bg-rose-500/15 px-3 py-2 text-xs text-rose-200">
                <AlertTriangle className="h-4 w-4 shrink-0" />
                {error}
              </div>
            )}

            <button type="submit" disabled={submitting} className="btn-primary w-full">
              {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
              {mode === 'login' ? 'Access Command Center' : mode === 'register' ? 'Register & Enter' : 'Reset Password'}
            </button>

            {mode === 'login' && (
              <button
                type="button"
                onClick={() => { setMode('forgot'); setError(''); setTempPassword(''); }}
                className="w-full text-center text-[11px] text-cyan-300/80 hover:text-cyan-200"
              >
                Forgot password?
              </button>
            )}
            {mode === 'forgot' && (
              <button
                type="button"
                onClick={() => { setMode('login'); setError(''); setTempPassword(''); }}
                className="w-full text-center text-[11px] text-slate-400 hover:text-white"
              >
                ← Back to Sign In
              </button>
            )}
          </form>

          {mode === 'login' && (
            <div className="mt-5 rounded-xl border border-cyan-400/15 bg-navy-900/70 p-3 text-[11px] text-slate-400">
              <p className="mb-1.5 font-semibold text-cyan-300">Demo Credentials (Quick Fill)</p>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setEmail('admin@aeronexus.aero');
                    setPassword('AeroAdmin@2026');
                  }}
                  className="rounded-lg border border-slate-700 bg-navy-800 px-2.5 py-1 text-[11px] text-slate-200 hover:border-cyan-400/50"
                >
                  Admin
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setEmail('operator@aeronexus.aero');
                    setPassword('AeroOps@2026');
                  }}
                  className="rounded-lg border border-slate-700 bg-navy-800 px-2.5 py-1 text-[11px] text-slate-200 hover:border-cyan-400/50"
                >
                  Operator
                </button>
              </div>
              <p className="mt-2 font-mono text-[10px] text-slate-500">
                admin@aeronexus.aero · operator@aeronexus.aero
              </p>
            </div>
          )}
        </div>
      </motion.div>
    </div>
  );
};
