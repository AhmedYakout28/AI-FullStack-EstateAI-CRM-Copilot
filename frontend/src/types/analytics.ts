export interface CountItem {
  label: string;
  count: number;
}

export interface PriceRangeBucket {
  label: string;
  properties_count: number;
}

export interface AnalyticsBreakdown {
  lead_source_breakdown: CountItem[];
  activity_type_breakdown: CountItem[];
  price_range_distribution: PriceRangeBucket[];
}
