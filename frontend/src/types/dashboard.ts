export interface StatCards {
  total_leads: number;
  hot_leads: number;
  active_properties: number;
  viewings_this_week: number;
  total_deals: number;
  conversion_rate_percent: number;
  overdue_followups: number;
}

export interface LeadStatusBucket {
  status: string;
  count: number;
}

export interface LocationBucket {
  location_name_ar: string;
  location_name_en: string;
  count: number;
}

export interface BudgetBucket {
  label: string;
  count: number;
}

export interface AgentLeaderboardRow {
  agent_id: number;
  full_name: string;
  won_deals: number;
  conversion_rate_percent: number;
}

export interface RecentActivityRow {
  id: number;
  lead_id: number;
  lead_name: string;
  activity_type: string;
  summary: string;
  occurred_at: string;
}

export interface DashboardSummary {
  stats: StatCards;
  lead_distribution_by_status: LeadStatusBucket[];
  property_distribution_by_location: LocationBucket[];
  budget_distribution: BudgetBucket[];
  top_agents: AgentLeaderboardRow[];
  recent_activities: RecentActivityRow[];
}
