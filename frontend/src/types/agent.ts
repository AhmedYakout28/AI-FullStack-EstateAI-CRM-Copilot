export interface Agent {
  id: number;
  full_name: string;
  email: string;
  phone: string;
  hire_date: string | null;
  is_active: boolean;
  demo_public_id: string | null;
}
