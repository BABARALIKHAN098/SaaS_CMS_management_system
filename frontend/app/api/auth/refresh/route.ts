import { NextRequest, NextResponse } from "next/server";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function POST(request: NextRequest) {
  const refreshToken = request.cookies.get("refresh_token")?.value;
  if (!refreshToken) return NextResponse.json({ code: "unauthorized", message: "Unauthorized", request_id: "unknown" }, { status: 401 });

  const response = await fetch(`${API_URL}/api/v1/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
  const payload = await response.json();
  if (!response.ok) {
    const next = NextResponse.json(payload, { status: response.status });
    next.cookies.delete("refresh_token");
    return next;
  }

  const next = NextResponse.json({ access_token: payload.access_token, role: payload.role, tenant_slug: payload.tenant_slug });
  next.headers.set("Cache-Control", "no-store");
  next.cookies.set("refresh_token", payload.refresh_token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge: 60 * 60 * 24 * 7,
  });
  return next;
}
