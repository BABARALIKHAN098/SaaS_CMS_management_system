import type { ApiError, Dashboard, PublicTenantBranding, PublicTheme } from "../api/generated";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

let accessToken: string | null = null;

export function setAccessToken(token: string | null) {
  accessToken = token;
}

export function getAccessToken() {
  return accessToken;
}

export class ApiClientError extends Error {
  code: string;
  requestId: string;

  constructor(error: ApiError) {
    super(error.message);
    this.code = error.code;
    this.requestId = error.request_id;
  }
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let error: ApiError;
    try {
      error = await response.json() as ApiError;
    } catch {
      error = { code: "request_failed", message: "Request failed", request_id: "unknown" };
    }
    throw new ApiClientError(error);
  }
  return response.json() as Promise<T>;
}

async function backendRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const makeRequest = () => fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      ...(init.headers ?? {}),
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      "Content-Type": "application/json",
    },
  });
  let response = await makeRequest();
  if (response.status === 401) {
    try {
      await silentRefresh();
      response = await makeRequest();
    } catch {
      setAccessToken(null);
      if (typeof window !== "undefined") {
        window.dispatchEvent(new CustomEvent("session-expired"));
      }
    }
  }
  return parseResponse<T>(response);
}

export async function getPublicBranding(slug: string) {
  return backendRequest<PublicTenantBranding>(
    `/api/v1/public/tenants/${encodeURIComponent(slug)}/branding`
  );
}

export async function getTheme() {
  return backendRequest<PublicTheme>("/api/v1/me/theme");
}

export async function getDashboard() {
  return backendRequest<Dashboard>("/api/v1/me/dashboard");
}

export async function login(
  tenantSlug: string,
  username: string,
  password: string
) {
  const response = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ tenant_slug: tenantSlug, username, password }),
  });
  if (!response.ok) {
    const error = await response.json() as ApiError;
    throw new ApiClientError(error);
  }
  const data = await response.json() as { access_token: string; profile: { full_name: string; registration_number: string; tenant_name: string } };
  setAccessToken(data.access_token);
  return data.profile;
}

export async function silentRefresh() {
  const response = await fetch("/api/auth/refresh", { method: "POST" });
  if (!response.ok) throw new Error("refresh_failed");
  const data = await response.json() as { access_token: string };
  setAccessToken(data.access_token);
  return data.access_token;
}

export async function logout() {
  await fetch("/api/auth/logout", { method: "POST" });
  setAccessToken(null);
}
