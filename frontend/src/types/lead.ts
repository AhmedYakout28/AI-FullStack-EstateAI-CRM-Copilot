export type LeadStatusValue =
  | "new"
  | "contacted"
  | "qualified"
  | "viewing"
  | "negotiation"
  | "reservation"
  | "closed_won"
  | "closed_lost";

export type LeadTemperatureValue = "hot" | "warm" | "cold";

export type LeadSourceValue =
  | "website"
  | "facebook"
  | "instagram"
  | "referral"
  | "walk_in"
  | "phone_inquiry"
  | "property_portal";

export type PropertyTypeValue =
  | "apartment"
  | "duplex"
  | "penthouse"
  | "studio"
  | "villa"
  | "townhouse";

export type PurchasePurposeValue = "living" | "investment";

export interface Lead {
  id: number;
  name: string;
  email: string | null;
  phone: string;
  source: LeadSourceValue;
  budget_min_egp: number;
  budget_max_egp: number;
  preferred_location_ids: number[];
  preferred_property_type: PropertyTypeValue | null;
  preferred_bedrooms: number | null;
  purpose: PurchasePurposeValue;
  purchase_timeline_days: number;
  assigned_agent_id: number | null;
  requires_elevator: boolean;
  requires_furnished: boolean;
  requires_sea_view: boolean;
  status: LeadStatusValue;
  lead_score: number;
  lead_temperature: LeadTemperatureValue;
  last_contact_at: string | null;
  next_follow_up_at: string | null;
  is_demo: boolean;
  demo_public_id: string | null;
  demo_persona: string | null;
  created_at: string;
  updated_at: string;
}
