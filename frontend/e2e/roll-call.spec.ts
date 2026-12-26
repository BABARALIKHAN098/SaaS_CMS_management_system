import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const api=(process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000")+"/api/v1";
const password=process.env.DEMO_PASSWORD ?? "demo-only-change-me";

async function login(page:Page,username:string) {
  await page.goto("/login");
  await page.getByRole("textbox",{name:"Username",exact:true}).fill(username);
  await page.getByLabel("Password",{exact:true}).fill(password);
  await page.getByRole("button",{name:"Sign in"}).click();
  await expect(page).toHaveURL(/dashboard$/);
}

async function audit(page:Page) {
  await expect(page.getByRole("heading",{level:1})).toBeVisible();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  const result=await new AxeBuilder({page}).analyze();
  expect(result.violations.map(v=>[v.id,v.nodes.map(n=>n.target)])).toEqual([]);
}

test("faculty submits, corrects and verifies attendance as a student",async ({page})=>{
  test.setTimeout(180000);
  await login(page,"faculty01");
  await page.getByRole("link",{name:"View all dates"}).click();
  await expect(page.getByLabel("Class date")).toBeVisible();
  await audit(page);
  await page.getByRole("link",{name:/attendance for FIC101 at 00:00/i}).click();
  await page.getByRole("button",{name:"Mark all present"}).click();
  const group=page.getByRole("group",{name:"Attendance for A-FIC-001"});
  await group.getByRole("radio",{name:"Present"}).focus();
  await page.keyboard.press("ArrowRight");
  await expect(group.getByRole("radio",{name:"Absent"})).toBeChecked();
  await page.getByLabel("Remark for A-FIC-001").fill("First attendance entry");
  page.once("dialog", dialog => dialog.dismiss());
  await page.getByRole("link",{name:"Back to attendance"}).click();
  await expect(page.getByText("Unsaved changes")).toBeVisible();
  await expect(page.getByLabel("Remark for A-FIC-001")).toHaveValue("First attendance entry");
  await page.getByRole("button",{name:"Save attendance"}).click();
  await expect(page.getByText("Attendance saved")).toBeVisible();
  await group.getByRole("radio",{name:"Late"}).check();
  await page.getByLabel("Remark for A-FIC-001").fill("Arrival confirmed");
  await page.getByRole("button",{name:"Save attendance"}).click();
  await expect(page.getByText("Attendance saved")).toBeVisible();
  await page.getByRole("link",{name:"Course attendance summary"}).click();
  await expect(page.getByText("Course average")).toBeVisible();
  await page.getByLabel("At risk only").check();
  await expect(page.getByRole("table",{name:"Attendance summary"})).toContainText("A-FIC-001");
  await audit(page);
  await page.getByRole("button",{name:/Account/}).click();
  await page.getByRole("menuitem",{name:"Sign out"}).click();
  await expect(page).toHaveURL(/login/);
  await login(page,"A-FIC-001");
  await page.goto("/attendance");
  await page.getByRole("link",{name:"FIC101",exact:true}).first().click();
  await expect(page.getByRole("row").filter({hasText:"Arrival confirmed"})).toContainText("late");
});

test("foreign class keys are inaccessible",async ({page,request})=>{
  await login(page,"faculty01");
  for(const tenant_slug of ["demo-a","demo-b"]) {
    const auth=await request.post(api+"/auth/login",{data:{tenant_slug,username:"faculty02",password}});
    const response=await request.get(api+"/faculty/attendance/classes",{
      headers:{Authorization:"Bearer "+(await auth.json()).access_token}});
    const key=(await response.json()).items[0].session_key;
    await page.goto("/faculty/attendance/"+key);
    await expect(page.getByText("We could not find that page")).toBeVisible();
  }
});

test("roster works across widths and themes",async({page})=>{
  test.setTimeout(180000);
  await login(page,"faculty01");
  await page.goto("/faculty/attendance");
  await page.getByRole("link",{name:/attendance for FIC101 at 00:00/i}).click();
  await expect(page.getByText("Mark all present")).toBeVisible();
  for (const colorScheme of ["light","dark"] as const) {
    await page.emulateMedia({colorScheme});
    for(const width of [360,640,768,1024,1440,1920]) {
      await page.setViewportSize({width,height:900});
      await audit(page);
      await expect(page.getByRole("radio").first()).toBeVisible();
      const box=await page.getByRole("radio").first().boundingBox();
      expect(box?.height).toBeGreaterThanOrEqual(44);
      expect(box?.width).toBeGreaterThanOrEqual(44);
    }
  }
});
