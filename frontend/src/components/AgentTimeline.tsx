import React from 'react';
import { motion } from 'framer-motion';
import {
  Plane,
  CloudLightning,
  DoorOpen,
  Users,
  Briefcase,
  MessageSquare,
  Cpu,
  CheckCircle2,
  AlertTriangle,
  Loader2,
  Clock,
} from 'lucide-react';
import { AgentInfo } from '../types';
import { StatusBadge } from './ui';

const AGENT_ICONS: Record<string, React.ReactNode> = {
  flight_ops: <Plane className="h-4 w-4" />,
  weather: <CloudLightning className="h-4 w-4" />,
  gate_mgmt: <DoorOpen className="h-4 w-4" />,
  crew_mgmt: <Users className="h-4 w-4" />,
  baggage: <Briefcase className="h-4 w-4" />,
  passenger_comm: <MessageSquare className="h-4 w-4" />,
  coordinator: <Cpu className="h-4 w-4" />,
};

export const AgentTimeline: React.FC<{ agents: AgentInfo[] }> = ({ agents }) => (
  <div className="relative space-y-3 pl-6">
    <div className="absolute left-[11px] top-3 bottom-3 w-px bg-gradient-to-b from-cyan-400/60 via-cyan-500/25 to-slate-700" />
    {agents.map((a, idx) => {
      const done = a.status === 'Completed';
      const warn = a.status === 'Requires Attention';
      const active = a.status === 'Analysing';
      const fail = a.status === 'Failed';
      const dotClass = done
        ? 'bg-emerald-400 shadow-[0_0_12px_rgba(52,211,153,0.7)]'
        : warn
        ? 'bg-orange-400 shadow-[0_0_12px_rgba(251,146,60,0.7)]'
        : active
        ? 'bg-cyan-400 animate-pulse shadow-[0_0_14px_rgba(34,211,238,0.9)]'
        : fail
        ? 'bg-rose-500'
        : 'bg-slate-600';

      return (
        <motion.div
          key={a.agent_id}
          initial={{ opacity: 0, x: -10 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: idx * 0.05 }}
          className="relative rounded-xl border border-slate-700/60 bg-navy-900/75 p-3.5"
        >
          <span className={`absolute -left-[22px] top-5 h-3 w-3 rounded-full border-2 border-navy-950 ${dotClass}`} />
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <div className="flex h-7 w-7 items-center justify-center rounded-lg border border-cyan-400/20 bg-navy-800 text-cyan-300">
                {AGENT_ICONS[a.agent_id] || <Cpu className="h-4 w-4" />}
              </div>
              <div>
                <p className="text-sm font-semibold text-white">
                  <span className="mr-1.5 font-mono text-xs text-cyan-400">0{idx + 1}</span>
                  {a.name}
                </p>
                <p className="text-[11px] text-slate-400">{a.assigned_task}</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              {a.execution_ms > 0 && (
                <span className="inline-flex items-center gap-1 font-mono text-[10px] text-slate-400">
                  <Clock className="h-3 w-3" /> {a.execution_ms}ms
                </span>
              )}
              {active ? (
                <span className="inline-flex items-center gap-1 text-xs font-medium text-cyan-300">
                  <Loader2 className="h-3.5 w-3.5 animate-spin" /> Running
                </span>
              ) : done ? (
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
              ) : warn ? (
                <AlertTriangle className="h-4 w-4 text-orange-400" />
              ) : null}
              <StatusBadge value={a.status} />
            </div>
          </div>
          {a.findings && <p className="mt-2 text-xs leading-relaxed text-slate-300">{a.findings}</p>}
        </motion.div>
      );
    })}
  </div>
);
