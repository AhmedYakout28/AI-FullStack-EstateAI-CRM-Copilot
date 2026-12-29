const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

function requestHeaders(json = false): HeadersInit {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (json) headers["Content-Type"] = "application/json";
  return headers;
}

async function parseError(response: Response): Promise<string> {
  const body = await response.text().catch(() => "");
  if (!body) return `Request failed: ${response.status}`;
  try {
    const parsed = JSON.parse(body) as { detail?: string | { message?: string }; error?: { message?: string } };
    if (parsed.error && typeof parsed.error.message === "string") return parsed.error.message;
    if (typeof parsed.detail === "string") return parsed.detail;
    if (parsed.detail && typeof parsed.detail.message === "string") return parsed.detail.message;
  } catch {
    // Fall back to the raw response body below.
  }
  return body.slice(0, 500);
}

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 15_000);
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      cache: "no-store",
      ...init,
      headers: { ...requestHeaders(Boolean(init.body) && !(typeof FormData !== "undefined" && init.body instanceof FormData)), ...(init.headers ?? {}) },
      credentials: "include",
      signal: controller.signal,
    });
    if (!response.ok) throw new ApiError(response.status, await parseError(response));
    if (response.status === 204) return undefined as T;
    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError(408, "انتهت مهلة الاتصال بالخادم.");
    }
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

export function apiGet<T>(path: string): Promise<T> {
  return request<T>(path);
}

export function apiPatch<T>(path: string, payload: unknown): Promise<T> {
  return request<T>(path, { method: "PATCH", body: JSON.stringify(payload) });
}

export function apiPost<T>(path: string, payload?: unknown): Promise<T> {
  return request<T>(path, { method: "POST", body: payload === undefined ? undefined : JSON.stringify(payload) });
}

export function apiDelete(path: string): Promise<void> {
  return request<void>(path, { method: "DELETE" });
}

export function apiFetch<T = unknown>(path: string, init: RequestInit = {}): Promise<T> { return request<T>(path, init); }
