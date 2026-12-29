import type { User } from "@/types/auth";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export function getAccessToken(): string | null {
  // Browser authentication is intentionally cookie-based. The HttpOnly session
  // cookie cannot be read by JavaScript, which materially reduces token theft risk.
  return null;
}

export function setAccessToken(_token: string): void {
  // Kept as a compatibility no-op for older callers.
}

export function clearAccessToken(): void {
  // Server-side logout clears the HttpOnly cookie.
}

export async function login(email: string, password: string): Promise<{ access_token?: string; user: User }> {
  const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    credentials: "include",
    body: JSON.stringify({ email, password }),
    cache: "no-store",
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error?.message ?? data.detail ?? "تعذر تسجيل الدخول");
  return data;
}

export async function logout(): Promise<void> {
  await fetch(`${API_BASE_URL}/api/auth/logout`, { method: "POST", credentials: "include", cache: "no-store" });
}
