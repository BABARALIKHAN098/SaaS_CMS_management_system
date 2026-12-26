import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const password = process.env.DEMO_PASSWORD ?? "demo-only-change-me";
const api = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000") + "/api/v1";

async function signIn(page: Page, username = "faculty01") {
  await page.goto("/login");
  await page.getByRole("textbox", {name:"Username",exact:true}).fill(username);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button",{name:"Sign in"}).click();
  await expect(page).toHaveURL(/dashboard$/);
}

async function checkPage(page: Page) {
  await expect(page.getByRole("heading",{level:1})).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  const result = await new AxeBuilder({page}).analyze();
  expect(result.violations.map(v => [v.id,v.nodes.map(n => n.target)])).toEqual([]);
}

test("faculty reads an assigned roster and signs out", async ({page}) => {
  test.setTimeout(180000);
  await signIn(page);
  await expect(page).toHaveURL(/faculty\/dashboard$/);
  await checkPage(page);
  await page.getByRole("main").getByRole("link",{name:"My Courses"}).click();
  await expect(page.getByRole("table")).toBeVisible();
  await checkPage(page);
  await page.getByRole("table").getByRole("link").first().click();
  await expect(page.getByText("Weekly timetable")).toBeVisible();
  await checkPage(page);
  await page.getByRole("button",{name:/Students/}).click();
  await expect(page.getByText(/Page 1 of/)).toBeVisible();
  await checkPage(page);
  await page.getByRole("button",{name:/Account/}).click();
  await page.getByRole("menuitem",{name:"Sign out"}).click();
  await expect(page).toHaveURL(/login/);
});

test("faculty isolation on reload and cross-role redirects", async ({page,request}) => {
  test.setTimeout(120000);
  await signIn(page);
  for (const tenant_slug of ["demo-a","demo-b"]) {
    const response = await request.post(api+"/auth/login",{data:{tenant_slug,username:"faculty02",password}});
    expect(response.ok()).toBeTruthy();
    const token = (await response.json()).access_token;
    const list = await request.get(api+"/faculty/courses",{headers:{Authorization:"Bearer "+token}});
    const id = (await list.json())[0].offering_id;
    await page.goto("/faculty/courses/"+id);
    await expect(page.getByText("We could not find that page")).toBeVisible();
  }
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/faculty\/dashboard$/);
  await page.context().clearCookies();
  await signIn(page,"A-FIC-001");
  await page.goto("/faculty/courses");
  await expect(page).toHaveURL(/^https?:\/\/[^/]+\/dashboard$/);
});

test("faculty viewport and theme matrix",async ({page})=>{
  test.setTimeout(300000);
  await signIn(page);
  async function matrix(table = false) {
    for(const colorScheme of ["light","dark"] as const) {
      await page.emulateMedia({colorScheme});
      for(const width of [360,768,1024,1440,1920]) {
        await page.setViewportSize({width,height:900});
        await checkPage(page);
        if (table) await expect(page.getByRole("table")).toHaveCount(width<640 ? 0 : 1);
      }
    }
  }
  await matrix();
  await page.goto("/faculty/courses");
  await expect(page.getByRole("table")).toBeVisible();
  await matrix(true);
  await page.getByRole("table").getByRole("link").first().click();
  await expect(page.getByText("Weekly timetable")).toBeVisible();
  await matrix();
  await page.getByRole("button",{name:/Students/}).click();
  await expect(page.getByText(/Page 1 of/)).toBeVisible();
  await matrix(true);
});
