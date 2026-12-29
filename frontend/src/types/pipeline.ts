export interface PipelineStageSummary {
  stage: string;
  leads_count: number;
  deals_count: number;
  total_agreed_value_egp: number;
}

export interface PipelineSummary {
  stages: PipelineStageSummary[];
  total_leads: number;
  total_deals: number;
  total_closed_won_value_egp: number;
}
