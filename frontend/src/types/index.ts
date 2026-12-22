export type PageId =
  | 'overview'
  | 'flights'
  | 'disruptions'
  | 'agents'
  | 'gates'
  | 'crew'
  | 'baggage'
  | 'notifications'
  | 'recovery'
  | 'audit'
  | 'settings';

export interface User {
  id: string;
  email: string;
  name: string;
  role: 'admin' | 'operator';
  department?: string;
}

export interface Flight {
  id: string;
  flight_number: string;
  airline: string;
  aircraft_type: string;
  origin: string;
  destination: string;
  scheduled_departure: string;
  estimated_departure: string;
  scheduled_arrival?: string;
  gate?: string | null;
  terminal?: string;
  status: 'On Time' | 'Delayed' | 'Cancelled' | 'Diverted' | 'Boarding' | 'Departed';
  delay_minutes: number;
  passengers_count: number;
  connecting_flights: string[];
  data_source: 'simulated' | 'live';
}

export interface Disruption {
  id: string;
  flight_number: string;
  aircraft_type: string;
  origin: string;
  destination: string;
  scheduled_departure: string;
  actual_departure: string;
  disruption_type: string;
  duration_minutes: number;
  severity: 'Low' | 'Medium' | 'High' | 'Critical';
  reason: string;
  additional_info?: string;
  status: string;
  is_demo_scenario?: boolean;
  data_source: string;
  created_at: string;
  last_run_id?: string;
}

export interface AgentInfo {
  agent_id: string;
  name: string;
  role: string;
  department: string;
  status: 'Idle' | 'Analysing' | 'Completed' | 'Requires Attention' | 'Failed';
  assigned_task: string;
  progress: number;
  findings: string;
  recommendations: string[];
  details: Record<string, any>;
  execution_ms: number;
  llm_mode: string;
  flight_number: string;
  last_updated: string | null;
  run_id: string | null;
}

export interface Gate {
  id: string;
  gate_number: string;
  terminal: string;
  status: 'Available' | 'Occupied' | 'Reserved' | 'Maintenance';
  assigned_flight: string | null;
  aircraft_compatibility: string[];
  occupied_from: string | null;
  occupied_until: string | null;
  available_slot: string | null;
  notes?: string;
}

export interface GateConflict {
  type: string;
  severity: string;
  gate_number: string;
  flight_number: string;
  description: string;
}

export interface CrewMember {
  id: string;
  crew_id: string;
  name: string;
  role: string;
  assigned_flight: string | null;
  availability: 'Available' | 'On Duty' | 'Rest Required' | 'Unavailable';
  duty_hours: number;
  rest_hours: number;
  qualification_status: 'Qualified' | 'Expiring Soon' | 'Unqualified';
  certified_aircraft: string[];
  duty_limit_ratio?: number;
  has_conflict?: boolean;
  safety_issues?: string[];
}

export interface BaggageRecord {
  id: string;
  baggage_id: string;
  passenger_ref: string;
  flight_number: string;
  status: string;
  current_location: string;
  transfer_flight: string | null;
  transfer_window_minutes: number | null;
  notes?: string;
}

export interface PassengerNotification {
  id: string;
  flight_number: string;
  disruption_id?: string;
  channel: 'SMS' | 'Email' | 'App Push' | 'Terminal Display';
  category: string;
  title: string;
  message: string;
  recipient_group: string;
  status: string;
  delivery_mode: string;
  generated_by: string;
  approved_by?: string;
  sent_at?: string;
  created_at: string;
}

export interface RecoveryRecommendation {
  id: string;
  action: string;
  responsible_department: string;
  priority: string;
  estimated_completion_time: string;
  dependencies: string;
  expected_outcome: string;
  confidence_level: number;
  constraint_validation: string;
  approval_status: 'AI Recommended' | 'Approved' | 'Rejected' | 'Executed';
  approved_by?: string | null;
  executed_at?: string | null;
}

export interface RecoveryPlan {
  id: string;
  disruption_id: string;
  flight_number: string;
  severity: string;
  status: string;
  llm_mode: string;
  disruption_summary: string;
  root_cause_analysis: string;
  affected_flights: string[];
  gate_recommendations_summary: string;
  crew_analysis_summary: string;
  baggage_recovery_summary: string;
  passenger_comm_summary: string;
  risk_assessment: string;
  expected_recovery_impact: string;
  conflicts_identified: string[];
  recommendations: RecoveryRecommendation[];
  agent_reasoning_chain: { agent: string; status: string; summary: string }[];
  created_at: string;
  updated_at: string;
}

export interface AuditLog {
  id: string;
  timestamp: string;
  event: string;
  event_type: string;
  severity: string;
  actor: string;
  description: string;
  status: string;
  flight_number?: string;
}

export interface SystemStatus {
  db_mode: string;
  data_source: string;
  llm_provider: string;
  llm_mode_label: string;
  notifications_live: boolean;
}

export interface DashboardMetrics {
  kpis: {
    total_flights: number;
    on_time_flights: number;
    delayed_flights: number;
    cancelled_flights: number;
    diverted_flights: number;
    available_gates: number;
    total_gates: number;
    available_crew: number;
    total_crew: number;
    active_disruptions: number;
    gate_conflicts: number;
  };
  status_distribution: { name: string; value: number; color: string }[];
  severity_distribution: { name: string; value: number; color: string }[];
  recent_disruptions: Disruption[];
  recent_agent_feed: any[];
  recovery_plan_summary: {
    total: number;
    pending_approval: number;
    approved: number;
    latest: RecoveryPlan | null;
  };
  weather: any;
  system_status: SystemStatus;
}
