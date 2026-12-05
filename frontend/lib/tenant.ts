export function getTenantSlug(): string {
  if (typeof window !== "undefined") {
    const host = window.location.hostname;
    const suffix = ".localhost";
    if (host.endsWith(suffix)) {
      const subdomain = host.slice(0, -suffix.length);
      if (subdomain && subdomain !== "www") return subdomain;
    }
  }
  return process.env.NEXT_PUBLIC_TENANT_SLUG ?? "demo-a";
}
