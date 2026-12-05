import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test("demo-a login, refresh, and sign out", async ({ page }) => {
  await page.goto("/login");
  await page.getByRole("textbox", { name: "Username", exact: true }).fill("A-FIC-001");
  await page.getByLabel("Password").fill("demo-only-change-me");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole("heading", { name: /Fictional Student A/ })).toBeVisible();

  await page.reload();
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole("heading", { name: /Fictional Student A/ })).toBeVisible();

  await page.getByRole("button", { name: "Account" }).click();
  await page.getByRole("menuitem", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/login$/);
});

test("demo-b login page uses a different theme", async ({ page }) => {
  await page.goto("http://demo-b.localhost:3000/login");
  await expect(page.getByRole("heading", { name: "Demo University B" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
  const accessibility = await new AxeBuilder({ page }).analyze();
  expect(accessibility.violations).toEqual([]);
});
