import React, { useCallback, useEffect, useState } from 'react';
import { AuthProvider, useAuth } from './hooks/useAuth';
import { useRealtime } from './hooks/useRealtime';
import { AppLayout } from './layouts/AppLayout';
import { LoginPage } from './pages/LoginPage';
import { OverviewPage } from './pages/OverviewPage';
import { FlightOperationsPage } from './pages/FlightOperationsPage';
import { DisruptionPage } from './pages/DisruptionPage';
import { AgentControlCenterPage } from './pages/AgentControlCenterPage';
import { GateManagementPage } from './pages/GateManagementPage';
import { CrewManagementPage } from './pages/CrewManagementPage';
import { BaggageManagementPage } from './pages/BaggageManagementPage';
import { PassengerCommPage } from './pages/PassengerCommPage';
import { RecoveryPlansPage } from './pages/RecoveryPlansPage';
import { AuditLogsPage } from './pages/AuditLogsPage';
import { SettingsPage } from './pages/SettingsPage';
import { api } from './services/api';
import { PageId, SystemStatus } from './types';
import { LoadingState, Toast } from './components/ui';

const Workspace: React.FC = () => {
  const { user, loading, logout } = useAuth();
  const [activePage, setActivePage] = useState<PageId>('overview');
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);
  const [refreshTick, setRefreshTick] = useState(0);
  const [liveAgentUpdate, setLiveAgentUpdate] = useState<any>(null);
  const [toast, setToast] = useState<{ type: 'success' | 'error' | 'info'; message: string } | null>(null);

  const notify = useCallback((type: 'success' | 'error' | 'info', message: string) => {
    setToast({ type, message });
    window.setTimeout(() => {
      setToast((prev) => (prev?.message === message ? null : prev));
    }, 5000);
  }, []);

  const { connected } = useRealtime((msg) => {
    if (msg.event === 'agent_progress') {
      setLiveAgentUpdate(msg.data);
    } else if (
      ['flight_updated', 'gate_updated', 'disruption_alert', 'disruption_updated', 'recovery_plan_created', 'recovery_plan_updated', 'notification_created', 'notification_sent', 'agent_run_completed'].includes(msg.event)
    ) {
      setRefreshTick((t) => t + 1);
    }
  });

  useEffect(() => {
    api.getPublicStatus().then(setSystemStatus).catch(() => {});
  }, [refreshTick]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <LoadingState label="Restoring AeroNexus session..." />
      </div>
    );
  }

  if (!user) return <LoginPage />;

  return (
    <AppLayout
      activePage={activePage}
      onNavigate={setActivePage}
      user={user}
      onLogout={logout}
      wsConnected={connected}
      systemStatus={systemStatus}
    >
      {activePage === 'overview' && (
        <OverviewPage onNavigate={setActivePage} notify={notify} refreshTick={refreshTick} />
      )}
      {activePage === 'flights' && <FlightOperationsPage notify={notify} refreshTick={refreshTick} />}
      {activePage === 'disruptions' && (
        <DisruptionPage onNavigate={setActivePage} notify={notify} refreshTick={refreshTick} />
      )}
      {activePage === 'agents' && (
        <AgentControlCenterPage
          onNavigate={setActivePage}
          notify={notify}
          liveAgentUpdate={liveAgentUpdate}
        />
      )}
      {activePage === 'gates' && <GateManagementPage notify={notify} refreshTick={refreshTick} />}
      {activePage === 'crew' && <CrewManagementPage notify={notify} refreshTick={refreshTick} />}
      {activePage === 'baggage' && <BaggageManagementPage notify={notify} />}
      {activePage === 'notifications' && (
        <PassengerCommPage notify={notify} refreshTick={refreshTick} />
      )}
      {activePage === 'recovery' && (
        <RecoveryPlansPage onNavigate={setActivePage} notify={notify} refreshTick={refreshTick} />
      )}
      {activePage === 'audit' && <AuditLogsPage notify={notify} refreshTick={refreshTick} />}
      {activePage === 'settings' && <SettingsPage notify={notify} />}

      <Toast toast={toast} onClose={() => setToast(null)} />
    </AppLayout>
  );
};

export default function App() {
  return (
    <AuthProvider>
      <Workspace />
    </AuthProvider>
  );
}
