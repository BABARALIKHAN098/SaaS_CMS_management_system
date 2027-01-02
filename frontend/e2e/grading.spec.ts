import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const password = process.env.DEMO_PASSWORD ?? "demo-only-change-me";
const api = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000") + "/api/v1";

async function signIn(page: Page, username = "faculty01") {
  page.setDefaultTimeout(30000);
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


test("faculty grades a PDF, releases feedback and publishes a midterm",async({page,browser})=>{
  test.setTimeout(300000);
  await signIn(page);
  const student=await browser.newPage();
  await signIn(student,"A-FIC-001");
  await student.goto("/assignments");
  await page.goto("/faculty/assignments");
  await page.getByRole("link",{name:"New assignment"}).click();
  await expect(page.getByLabel("Title",{exact:true})).toBeVisible();
  await checkPage(page);
  const title="Review "+Date.now();
  const stamp=(time:number)=>new Date(time-new Date().getTimezoneOffset()*60000).toISOString().slice(0,16);
  await page.getByLabel("Title",{exact:true}).fill(title);
  await page.getByLabel("Total marks").fill("20");
  await page.getByLabel("Start",{exact:true}).fill(stamp(Date.now()-3600000));
  const deadline=Math.ceil((Date.now()+65000)/60000)*60000;
  await page.getByLabel("Deadline").fill(stamp(deadline));
  const created=page.waitForResponse(r=>r.url().endsWith("/assignments")&&r.request().method()==="POST");
  await page.getByRole("button",{name:"Publish",exact:true}).click();
  const {id}=await (await created).json();
  await expect(page).toHaveURL(/faculty\/assignments$/);
  await student.goto("/assignments/"+id);
  const pdf = Buffer.from(
    "JVBERi0xLjMKJeLjz9MKMSAwIG9iago8PAovUHJvZHVjZXIgKHB5cGRmKQo+PgplbmRvYmoKMiAwIG9iago8PAovVHlwZSAvUGFnZXMKL0NvdW50IDEKL0tpZHMgWyA0IDAgUiBdCj4+CmVuZG9iagozIDAgb2JqCjw8Ci9UeXBlIC9DYXRhbG9nCi9QYWdlcyAyIDAgUgo+PgplbmRvYmoKNCAwIG9iago8PAovVHlwZSAvUGFnZQovUmVzb3VyY2VzIDw8Cj4+Ci9NZWRpYUJveCBbIDAuMCAwLjAgNzIgNzIgXQovUGFyZW50IDIgMCBSCj4+CmVuZG9iagp4cmVmCjAgNQowMDAwMDAwMDAwIDY1NTM1IGYgCjAwMDAwMDAwMTUgMDAwMDAgbiAKMDAwMDAwMDA1NCAwMDAwMCBuIAowMDAwMDAwMTEzIDAwMDAwIG4gCjAwMDAwMDAxNjIgMDAwMDAgbiAKdHJhaWxlcgo8PAovU2l6ZSA1Ci9Sb290IDMgMCBSCi9JbmZvIDEgMCBSCj4+CnN0YXJ0eHJlZgoyNTQKJSVFT0YK",
    "base64",
  );

  await student.getByLabel("Upload PDF").setInputFiles({name:"task.pdf",mimeType:"application/pdf",buffer:pdf});
  await student.getByRole("button",{name:"Submit PDF"}).click();
  await expect(student.getByText(/Current submission/)).toBeVisible();
  await page.goto("/faculty/assignments/"+id+"/submissions");
  await checkPage(page);
  await page.setViewportSize({width:375,height:812});
  await checkPage(page);
  await page.waitForTimeout(Math.max(0,deadline-Date.now()+1000));
  await page.reload();
  await page.getByLabel("Marks for A-FIC-001").fill("17.25");
  await page.getByLabel("Feedback for A-FIC-001").fill("Strong evidence");
  await page.getByRole("button",{name:"Save grade"}).click();
  await expect(page.getByText(/1 graded/)).toBeVisible();
  await student.reload();
  await expect(student.getByText("Submission graded.")).toBeVisible();
  await expect(student.getByText(/Strong evidence/)).toHaveCount(0);
  page.on("dialog",dialog=>dialog.accept());
  await page.getByRole("button",{name:"Publish grades"}).click();
  await expect(page.getByRole("button",{name:"Unpublish"})).toBeVisible();
  await student.reload();
  await expect(student.getByText(/Strong evidence/)).toBeVisible();
  await student.close();
  await page.goto("/faculty/grading");
  await page.getByRole("combobox",{name:"Course"}).selectOption({index:1});
  const name="Midterm "+Date.now();
  await expect(page.getByRole("link",{name:"Fictional midterm"})).toHaveCount(0);
  await page.getByLabel("Name",{exact:true}).fill(name);
  await page.getByLabel("Category").fill("Midterm");
  await page.getByLabel("Total marks").fill("50");
  await page.getByLabel("Weight (%)").fill("10");
  await page.getByRole("button",{name:"Create assessment"}).click();
  await page.getByRole("link",{name}).last().click();
  await expect(page.getByLabel(/Marks for/).first()).toBeVisible();
  await checkPage(page);
  for(const input of await page.getByLabel(/Marks for/).all())await input.fill("40");
  await page.getByRole("button",{name:"Save marks"}).click();
  await expect(page.getByRole("button",{name:"Publish results"})).toBeEnabled();
  await page.getByRole("button",{name:"Publish results"}).click();
  await expect(page.getByRole("button",{name:"Unpublish"})).toBeVisible();
});

test("another instructor cannot view an assignment",async({page,request})=>{
  await signIn(page,"faculty02");
  const auth=await request.post(api+"/auth/login",{data:{tenant_slug:"demo-a",username:"faculty01",password}});
  const list=await request.get(api+"/faculty/assignments",{headers:{Authorization:"Bearer "+(await auth.json()).access_token}});
  const item=(await list.json()).items[0];
  await page.goto("/faculty/assignments/"+item.id);
  await expect(page.getByText("We could not find that page")).toBeVisible();
});
