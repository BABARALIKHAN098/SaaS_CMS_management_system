import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test("production build serves a nonce policy and secure session cookies", async ({ page }) => {
  test.skip(!process.env.PORTAL_PRODUCTION_SMOKE, "Run against a production build");
  const initial = await page.goto("/login");
  const policy = (await initial?.headerValue("content-security-policy")) ?? "";
  const nonce = policy.match(/'nonce-([^']+)'/)?.[1];
  expect(Boolean(nonce)).toBe(true);
  expect(policy.includes("unsafe-inline") && policy.includes("style-src")).toBe(true);
  expect(policy.split(";").find((directive) => directive.trim().startsWith("script-src"))).not.toMatch(/unsafe-inline|unsafe-eval/);
  expect(policy).toContain("frame-ancestors 'none'");
  expect(await initial?.headerValue("strict-transport-security")).toContain("max-age=");
  expect(await initial?.headerValue("x-frame-options")).toBe("DENY");
  const next = await page.reload();
  const nextPolicy = await next?.headerValue("content-security-policy");
  expect(nextPolicy).not.toBe(policy);
  const activeNonce = nextPolicy?.match(/'nonce-([^']+)'/)?.[1];
  expect(await page.locator("head script[nonce]").first().evaluate(
    (element) => (element as HTMLScriptElement).nonce,
  )).toBe(activeNonce);

  await page.getByLabel("Username", { exact: true }).fill("A-FIC-001");
  await page.getByLabel("Password", { exact: true }).fill("demo-only-change-me");
  const login = page.waitForResponse((response) => response.url().endsWith("/api/auth/login"));
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  const auth = await login;
  expect(auth.ok()).toBe(true);
  const cookie = (await auth.headerValue("set-cookie")) ?? "";
  for (const flag of ["httponly", "secure", "samesite=lax"]) {
    expect(cookie.toLowerCase().includes(flag), "Missing cookie flag " + flag).toBe(true);
  }
  expect(await auth.headerValue("cache-control")).toBe("no-store");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Fictional Student A01");

  await page.reload();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Fictional Student A01");
  const result = await new AxeBuilder({ page }).analyze();
  expect(result.violations.map(({ id }) => id)).toEqual([]);
});
