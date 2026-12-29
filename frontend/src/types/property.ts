export type FinishingStatusValue =
  | "super_lux"
  | "lux"
  | "semi_finished"
  | "core_and_shell"
  | "needs_renovation";

export type PropertyAvailabilityValue = "available" | "under_negotiation" | "reserved" | "sold";

export type SellerTypeValue = "owner" | "agent" | "developer_resale";

export interface Location {
  id: number;
  name_ar: string;
  name_en: string;
  parent_id: number | null;
  level: "zone" | "neighborhood";
  is_coastal: boolean;
}

export interface Property {
  id: number;
  title: string;
  description: string;
  location_id: number;
  location: Location;
  property_type: string;
  price_egp: number;
  currency: string;
  commission_percent: number;
  area_sqm: number;
  bedrooms: number;
  bathrooms: number;
  floor: number;
  total_floors: number;
  building_age_years: number;
  finishing_status: FinishingStatusValue;
  has_elevator: boolean;
  is_furnished: boolean;
  has_sea_view: boolean;
  has_balcony: boolean;
  has_parking: boolean;
  availability: PropertyAvailabilityValue;
  seller_type: SellerTypeValue;
  is_demo: boolean;
  demo_public_id: string | null;
  created_at: string;
  updated_at: string;
}
