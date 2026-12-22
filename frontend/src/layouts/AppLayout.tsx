import React, { useEffect, useState } from 'react';
import {
  LayoutDashboard,
  Plane,
  AlertTriangle,
  Cpu,
  DoorOpen,
  Users,
  Briefcase,
  MessageSquare,
  ClipboardCheck,
  ScrollText,
  Settings,
  PanelLeftClose,
  PanelLeftOpen,
  LogOut,
  Wifi,
  WifiOff,
  Database,
  Sparkles,
  Radar,
  Menu,
  X,
} from 'lucide-react';
import { PageId, SystemStatus, User } from '../types';

const NAV_ITEMS: { id: PageId; label: string; icon: React.ReactNode }[] = [
  { id: 'overview', label: 'Overview', icon: <LayoutDashboard className="h-4 w-4" /> },
  { id: 'flights', label: 'Flight Operations', icon: <Plane className="h-4 w-4" /> },
  { id: 'disruptions', label: 'Disruption Management', icon: <AlertTriangle className="h-4 w-4" /> },
  { id: 'agents', label: 'AI Agent Control Center', icon: <Cpu className="h-4 w-4" /> },
  { id: 'gates', label: 'Gate Management', icon: <DoorOpen className="h-4 w-4" /> },
  { id: 'crew', label: 'Crew Management', icon: <Users className="h-4 w-4" /> },
  { id: 'baggage', label: 'Baggage Management', icon: <Briefcase className="h-4 w-4" /> },
  { id: 'notifications', label: 'Passenger Communications', icon: <MessageSquare className="h-4 w-4" /> },
  { id: 'recovery', label: 'Recovery Plans', icon: <ClipboardCheck className="h-4 w-4" /> },
  { id: 'audit', label: 'Audit Logs', icon: <ScrollText className="h-4 w-4" /> },
  { id: 'settings', label: 'Settings', icon: <Settings className="h-4 w-4" /> },
];

export const AppLayout: React.FC<{
  activePage: PageId;
  onNavigate: (p: PageId) => void;
  user: User;
  onLogout: () => void;
  wsConnected: boolean;
  systemStatus: SystemStatus | null;
  children: React.ReactNode;
}> = ({ activePage, onNavigate, user, onLogout, wsConnected, systemStatus, children }) => {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [clock, setClock] = useState(new Date());

  useEffect(() => {
    const id = window.setInterval(() => setClock(new Date()), 1000);
    return () => window.clearInterval(id);
  }, []);

  const currentLabel = NAV_ITEMS.find((n) => n.id === activePage)?.label || 'Overview';

  const SidebarContent = (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between border-b border-cyan-400/15 px-4 py-4">
        <div className="flex items-center gap-2.5 overflow-hidden">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 to-sky-600 text-navy-950 shadow-glow">
            <Radar className="h-5 w-5" />
          </div>
          {!collapsed && (
            <div className="min-w-0">
              <p className="truncate text-sm font-extrabold tracking-wide text-white">
                AERO<span className="text-cyan-400">NEXUS</span>
              </p>
              <p className="truncate text-[10px] font-medium uppercase tracking-widest text-cyan-300/80">
                Ops Command AI
              </p>
            </div>
          )}
        </div>
        <button
          onClick={() => setCollapsed((c) => !c)}
          className="hidden rounded-lg p-1.5 text-slate-400 hover:bg-navy-800 hover:text-cyan-300 lg:inline-flex"
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
        </button>
        <button
          onClick={() => setMobileOpen(false)}
          className="rounded-lg p-1.5 text-slate-400 hover:bg-navy-800 hover:text-white lg:hidden"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-2.5 py-3">
        {NAV_ITEMS.map((item) => {
          const active = activePage === item.id;
          return (
            <button
              key={item.id}
              onClick={() => {
                onNavigate(item.id);
                setMobileOpen(false);
              }}
              title={collapsed ? item.label : undefined}
              className={`group flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-xs font-medium transition ${
                active
                  ? 'border border-cyan-400/35 bg-cyan-500/15 text-cyan-200 shadow-glow'
                  : 'border border-transparent text-slate-400 hover:bg-navy-800/70 hover:text-slate-100'
              }`}
            >
              <span className={active ? 'text-cyan-300' : 'text-slate-400 group-hover:text-cyan-300'}>
                {item.icon}
              </span>
              {!collapsed && <span className="truncate">{item.label}</span>}
            </button>
          );
        })}
      </nav>

      <div className="border-t border-cyan-400/15 p-3">
        {!collapsed && (
          <div className="mb-2.5 rounded-xl border border-slate-700/60 bg-navy-900/70 p-2.5">
            <p className="truncate text-xs font-semibold text-white">{user.name}</p>
            <p className="truncate text-[10px] uppercase tracking-wider text-cyan-300">{user.role}</p>
          </div>
        )}
        <button
          onClick={onLogout}
          className="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-700/70 bg-navy-800/60 px-3 py-2 text-xs font-medium text-slate-300 transition hover:border-rose-500/40 hover:bg-rose-500/15 hover:text-rose-200"
        >
          <LogOut className="h-3.5 w-3.5" />
          {!collapsed && <span>Sign Out</span>}
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen">
      {/* Desktop Sidebar */}
      <aside
        className={`hidden shrink-0 border-r border-cyan-400/15 bg-navy-900/80 backdrop-blur-xl transition-all duration-200 lg:block ${
          collapsed ? 'w-[72px]' : 'w-64'
        }`}
      >
        <div className="sticky top-0 h-screen">{SidebarContent}</div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-64 border-r border-cyan-400/20 bg-navy-900 shadow-2xl">{SidebarContent}</div>
          <div className="flex-1 bg-navy-950/75 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      {/* Main Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 border-b border-cyan-400/15 bg-navy-950/75 px-4 py-3 backdrop-blur-xl sm:px-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setMobileOpen(true)}
                className="rounded-lg border border-slate-700 p-1.5 text-slate-300 lg:hidden"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div>
                <h1 className="text-base font-bold text-white sm:text-lg">{currentLabel}</h1>
                <p className="text-[11px] text-slate-400">
                  DEL Hub · Indira Gandhi International (Simulated Feed)
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2 text-[11px]">
              {/* Explicit Simulated Data Indicator */}
              <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-400/35 bg-amber-500/10 px-2.5 py-1 font-semibold text-amber-200">
                SIMULATED DATA
              </span>
              {systemStatus && (
                <>
                  <span
                    className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-1 font-medium ${
                      systemStatus.llm_provider === 'demo'
                        ? 'border-sky-400/30 bg-sky-500/10 text-sky-200'
                        : 'border-emerald-400/30 bg-emerald-500/10 text-emerald-200'
                    }`}
                  >
                    <Sparkles className="h-3 w-3" />
                    {systemStatus.llm_provider === 'demo' ? 'AI Demo Mode' : systemStatus.llm_provider.toUpperCase()}
                  </span>
                  <span className="hidden items-center gap-1 rounded-full border border-slate-700 bg-navy-800/80 px-2.5 py-1 font-medium text-slate-300 sm:inline-flex">
                    <Database className="h-3 w-3 text-cyan-400" />
                    {systemStatus.db_mode === 'mongodb' ? 'MongoDB' : 'Local JSON Store'}
                  </span>
                </>
              )}
              <span
                className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-1 font-medium ${
                  wsConnected
                    ? 'border-emerald-400/30 bg-emerald-500/10 text-emerald-300'
                    : 'border-rose-400/30 bg-rose-500/10 text-rose-300'
                }`}
              >
                {wsConnected ? <Wifi className="h-3 w-3" /> : <WifiOff className="h-3 w-3" />}
                {wsConnected ? 'Live WS' : 'Reconnecting'}
              </span>
              <span className="hidden font-mono text-xs text-cyan-300 md:inline">
                {clock.toISOString().slice(11, 19)} UTC
              </span>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6">{children}</main>
      </div>
    </div>
  );
};
