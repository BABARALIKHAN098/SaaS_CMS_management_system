export function sanitizeReturnTo(candidate: string | null | undefined, origin: string): string {
  if (!candidate || !candidate.startsWith("/") || candidate.startsWith("//") || candidate.includes("\\")) {
    return "/dashboard";
  }
  try {
    const target = new URL(candidate, origin);
    if (target.origin !== origin || target.username || target.password) return "/dashboard";
    return `${target.pathname}${target.search}${target.hash}`;
  } catch {
    return "/dashboard";
  }
}
