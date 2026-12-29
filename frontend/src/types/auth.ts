export type UserRole = "admin" | "manager" | "agent";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  organization_id: number;
  agent_id: number | null;
}
