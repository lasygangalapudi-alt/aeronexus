import React from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle, CheckCircle2, Info, X, Loader2 } from 'lucide-react';

export const GlassCard: React.FC<{
  children: React.ReactNode;
  className?: string;
  hover?: boolean;
}> = ({ children, className = '', hover = false }) => (
  <div className={`${hover ? 'glass-panel-hover' : 'glass-panel'} p-5 ${className}`}>{children}</div>
);

export const StatusBadge: React.FC<{ value: string; className?: string }> = ({ value, className = '' }) => {
  const v = (value || '').toLowerCase();
  let tone = 'bg-slate-500/15 text-slate-300 border-slate-500/30';
  if (
    ['on time', 'available', 'completed', 'approved', 'executed', 'qualified', 'loaded', 'resolved', 'success', 'delivered', 'sent'].includes(v)
  ) {
    tone = 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30';
  } else if (
    ['delayed', 'medium', 'pending approval', 'ai recommended', 'reserved', 'analysing', 'in transit', 'expiring soon', 'monitoring', 'draft', 'partially approved', 'boarding', 'warning'].includes(v)
  ) {
    tone = 'bg-amber-500/15 text-amber-300 border-amber-500/30';
  } else if (
    ['high', 'requires attention', 'transfer risk', 'occupied', 'on duty', 'held', 'rerouted', 'sent (simulated)'].includes(v)
  ) {
    tone = 'bg-orange-500/15 text-orange-300 border-orange-500/30';
  } else if (
    ['cancelled', 'critical', 'failed', 'unqualified', 'unavailable', 'rest required', 'maintenance', 'blocked', 'rejected'].includes(v)
  ) {
    tone = 'bg-rose-500/15 text-rose-300 border-rose-500/30';
  } else if (['diverted', 'low', 'info', 'idle', 'active'].includes(v)) {
    tone = 'bg-cyan-500/15 text-cyan-300 border-cyan-500/30';
  }

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide ${tone} ${className}`}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current opacity-85" />
      {value}
    </span>
  );
};

export const KpiCard: React.FC<{
  label: string;
  value: string | number;
  sub?: string;
  icon: React.ReactNode;
  accent?: string;
  index?: number;
}> = ({ label, value, sub, icon, accent = 'text-cyan-300', index = 0 }) => (
  <motion.div
    initial={{ opacity: 0, y: 12 }}
    animate={{ opacity: 1, y: 0 }}
    transition={{ duration: 0.28, delay: index * 0.04 }}
    className="glass-panel-hover p-4"
  >
    <div className="flex items-start justify-between">
      <div>
        <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">{label}</p>
        <p className={`mt-2 font-mono text-2xl font-bold ${accent}`}>{value}</p>
        {sub && <p className="mt-1 text-xs text-slate-400">{sub}</p>}
      </div>
      <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-cyan-400/20 bg-navy-800/80 text-cyan-300">
        {icon}
      </div>
    </div>
  </motion.div>
);

export const Modal: React.FC<{
  open: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  children: React.ReactNode;
  maxWidth?: string;
}> = ({ open, onClose, title, subtitle, children, maxWidth = 'max-w-xl' }) => {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-navy-950/80 p-4 backdrop-blur-sm">
      <motion.div
        initial={{ opacity: 0, scale: 0.96 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.96 }}
        className={`w-full ${maxWidth} max-h-[90vh] overflow-y-auto rounded-2xl border border-cyan-400/25 bg-navy-850 p-6 shadow-2xl`}
      >
        <div className="mb-4 flex items-start justify-between gap-4 border-b border-slate-700/60 pb-3">
          <div>
            <h3 className="text-lg font-bold text-white">{title}</h3>
            {subtitle && <p className="mt-0.5 text-xs text-slate-400">{subtitle}</p>}
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 transition hover:bg-navy-700 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        {children}
      </motion.div>
    </div>
  );
};

export const Toast: React.FC<{
  toast: { type: 'success' | 'error' | 'info'; message: string } | null;
  onClose: () => void;
}> = ({ toast, onClose }) => {
  if (!toast) return null;
  const Icon = toast.type === 'success' ? CheckCircle2 : toast.type === 'error' ? AlertTriangle : Info;
  const style =
    toast.type === 'success'
      ? 'border-emerald-500/40 bg-emerald-950/90 text-emerald-200'
      : toast.type === 'error'
      ? 'border-rose-500/40 bg-rose-950/90 text-rose-200'
      : 'border-cyan-500/40 bg-navy-850/95 text-cyan-200';
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className={`fixed bottom-5 right-5 z-[60] flex max-w-md items-center gap-3 rounded-xl border px-4 py-3 text-sm shadow-2xl backdrop-blur-xl ${style}`}
    >
      <Icon className="h-4 w-4 shrink-0" />
      <span className="flex-1">{toast.message}</span>
      <button onClick={onClose} className="opacity-70 hover:opacity-100">
        <X className="h-3.5 w-3.5" />
      </button>
    </motion.div>
  );
};

export const LoadingState: React.FC<{ label?: string }> = ({ label = 'Loading operational data...' }) => (
  <div className="flex flex-col items-center justify-center py-16 text-slate-400">
    <Loader2 className="h-7 w-7 animate-spin text-cyan-400" />
    <p className="mt-3 text-sm">{label}</p>
  </div>
);

export const EmptyState: React.FC<{ title: string; description: string; action?: React.ReactNode }> = ({
  title,
  description,
  action,
}) => (
  <div className="glass-panel flex flex-col items-center justify-center py-12 text-center">
    <Info className="h-8 w-8 text-cyan-400/70" />
    <h4 className="mt-3 text-base font-semibold text-white">{title}</h4>
    <p className="mt-1 max-w-md text-sm text-slate-400">{description}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);
