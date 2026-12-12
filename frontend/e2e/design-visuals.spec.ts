import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const widths = [360, 768, 1024, 1440, 1920];
const tenants = [
  { host: "localhost", name: "demo-a", username: "A-FIC-001" },
  { host: "demo-b.localhost", name: "demo-b", username: "B-FIC-001" },
] as const;

for (const tenant of tenants) {
  for (const colorScheme of ["light", "dark"] as const) {
    test(`visual audit ${tenant.name} ${colorScheme}`, async ({ page }, info) => {
      test.skip(!process.env.SPEC08_VISUALS, "Enable the screenshot matrix with SPEC08_VISUALS=1.");
      test.setTimeout(240_000);
      await page.emulateMedia({ colorScheme, reducedMotion: "reduce" });
      const base = `http://${tenant.host}:3000`;
      const capture = async (route: string) => {
        const name = route.replace(/^\//, "").replaceAll("/", "-");
        for (const width of widths) {
          await page.setViewportSize({ width, height: 900 });
          expect(await page.locator("html").evaluate((node) => node.scrollWidth <= node.clientWidth), `${route} at ${width}px`).toBe(true);
          if (width === 360) {
            const targets = await page.locator(".topbar button:visible").evaluateAll((buttons) =>
              buttons.map((button) => ({ width: button.getBoundingClientRect().width, height: button.getBoundingClientRect().height })),
            );
            expect(targets.every(({ width, height }) => width >= 44 && height >= 44)).toBe(true);
          }
          await page.screenshot({ path: info.outputPath(`${name}-${width}.png`), fullPage: true });
        }
        const result = await new AxeBuilder({ page }).analyze();
        expect(result.violations.map(({ id, nodes }) => ({ id, targets: nodes.map((node) => node.target) })), route).toEqual([]);
      };

      await page.goto(base + "/login");
      await expect(page.getByRole("heading", { level: 1 })).toHaveText("Student Portal");
      await expect(page.locator(".login-brand")).toHaveText(tenant.name === "demo-a" ? /Demo University A$/ : /Demo University B$/);
      await capture("/login");
      await page.getByLabel("Username", { exact: true }).fill(tenant.username);
      await page.getByLabel("Password", { exact: true }).fill("demo-only-change-me");
      await page.getByRole("button", { name: "Sign in" }).click();
      await expect(page).toHaveURL(/\/dashboard$/);
      await expect(page.locator(".module-tile").first()).toBeVisible();
      await capture("/dashboard");

      const routes = [
        ["/courses", ".responsive-table tbody tr", "/courses/"],
        ["/attendance", ".attendance-rule", "/attendance/"],
        ["/assignments", ".assignment-card", "/assignments/"],
        ["/profile", ".panel dl", ""],
        ["/timetable", ".class-list, .empty-state", ""],
        ["/exams", ".responsive-table tbody tr, .empty-state", ""],
        ["/grades", "main a[href^='/grades/']", "/grades/"],
        ["/results", "main section article", ""],
        ["/fees", "main .responsive-table tbody tr", ""],
        ["/events", "main a[href^='/events/']", "/events/"],
        ["/announcements", "main article h2", ""],
        ["/help-desk", "main a[href^='/help-desk/']", "/help-desk/"],
        ["/library", "main article h2", ""],
        ["/contacts", "main article h2", ""],
        ["/calendar", "main article h2", ""],
      ] as const;

      for (const [route, ready, detailPrefix] of routes) {
        await page.goto(base + route);
        await expect(page.locator(ready).first()).toBeVisible();
        const detail = detailPrefix ? await page.locator(`main a[href^="${detailPrefix}"]`).filter({ visible: true }).first().getAttribute("href", { timeout: 2000 }).catch(() => null) : null;
        await capture(route);
        if (route === "/attendance" || route === "/exams" || route === "/timetable") {
          await page.emulateMedia({ media: "print" });
          await expect(page.locator(".topbar")).toBeHidden();
          await expect(page.locator("main h1")).toBeVisible();
          await page.emulateMedia({ media: "screen" });
        }
        if (detail) {
          await page.goto(base + detail);
          await expect(page.locator("main .panel, main .responsive-table, main .empty-state").first()).toBeVisible();
          await expect(page.locator(".skeleton")).toHaveCount(0);
          await capture(detail);
          if (detail.startsWith("/courses/")) {
            for (const [section, ready] of [
              ["syllabus", "main article h2"],
              ["contents", "main details summary"],
              ["online-classes", "main article h2"],
            ]) {
              const resource = detail + "/" + section;
              await page.goto(base + resource);
              await expect(page.locator(ready).first()).toBeVisible();
              await capture(resource);
            }
          }
        }
      }
    });
  }
}
