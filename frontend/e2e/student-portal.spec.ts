import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const demoPassword = "demo-only-change-me";
const backend = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function signInAsDemoA(page: import("@playwright/test").Page) {
  await page.goto("/login");
  await page.getByRole("textbox", { name: "Username", exact: true }).fill("A-FIC-001");
  await page.getByLabel("Password").fill(demoPassword);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
}

async function expectAccessible(page: import("@playwright/test").Page, name: string) {
  await expect(page).toHaveTitle(/\S/);
  const heading = page.getByRole("heading", { level: 1 });
  await expect(heading).toHaveCount(1);
  await expect(heading).toBeVisible();
  const result = await new AxeBuilder({ page }).analyze();
  console.log(`Axe ${name}: ${result.violations.length} violations`);
  expect(result.violations).toEqual([]);
}

async function fetchEnrollments(request: import("@playwright/test").APIRequestContext, tenant: string, username: string) {
  const login = await request.post(`${backend}/api/v1/auth/login`, {
    data: { tenant_slug: tenant, username, password: demoPassword },
  });
  expect(login.ok()).toBeTruthy();
  const token = (await login.json()).access_token as string;
  const response = await request.get(`${backend}/api/v1/me/enrollments?status=enrolled&page=1&page_size=10`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  expect(response.ok()).toBeTruthy();
  return (await response.json()).items as Array<Record<string, string>>;
}

test("demo-a student completes the courses, attendance, and profile journey", async ({ page }) => {
  test.setTimeout(60_000);
  await signInAsDemoA(page);
  await expectAccessible(page, "dashboard");

  await expect(page.getByRole("link", { name: "Enrolled Courses" })).toHaveAttribute("href", "/courses");
  await expect(page.getByRole("link", { name: "My Attendance" })).toHaveAttribute("href", "/attendance");
  await expect(page.getByRole("link", { name: "My Profile" })).toHaveAttribute("href", "/profile");
  await expect(page.locator('a[href^="/attendance/"]')).toHaveCount(1);
  await page.getByRole("link", { name: "Enrolled Courses" }).click();
  await expect(page.getByRole("heading", { name: "Enrolled Courses" })).toBeVisible();
  await expect(page.locator(".list-toolbar")).toBeVisible();
  await expectAccessible(page, "enrolled courses");

  await page.getByLabel("Status").selectOption("completed");
  await expect(page.getByRole("heading", { name: "Nothing here yet" })).toBeVisible();
  await page.getByLabel("Status").selectOption("enrolled");
  const firstCourse = page.getByRole("link", { name: /FIC101/ }).first();
  await expect(firstCourse).toBeVisible();
  await firstCourse.click();
  await expect(page).toHaveURL(/\/courses\/[^/]+$/);
  await expect(page.getByRole("heading", { name: /FIC10/ })).toBeVisible();
  await expectAccessible(page, "course detail");

  await page.getByRole("link", { name: /View this course's attendance/ }).click();
  await expect(page.getByRole("heading", { name: "Attendance details" })).toBeVisible();
  await expectAccessible(page, "attendance detail");
  await page.getByRole("link", { name: /Back to attendance/ }).click();
  await expect(page.getByRole("heading", { name: "My Attendance" })).toBeVisible();
  await expectAccessible(page, "attendance summaries");
  await page.locator('a[href^="/attendance/"]').first().click();
  await expect(page.getByRole("heading", { name: "Attendance details" })).toBeVisible();
  await expectAccessible(page, "attendance records");

  await page.getByRole("navigation", { name: "Primary navigation" }).getByRole("link", { name: "Profile" }).click();
  await expect(page.getByRole("heading", { name: "My Profile" })).toBeVisible();
  await expectAccessible(page, "profile");
  await page.getByRole("navigation", { name: "Primary navigation" }).getByRole("link", { name: "Home" }).click();
  await expect(page.getByRole("heading", { name: /Fictional Student A01/ })).toBeVisible();
  await page.getByRole("button", { name: "Account" }).click();
  await page.getByRole("menuitem", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/login(?:\?.*)?$/);
});

test("demo-a uses timetable and exams without demo-b values", async ({ page }) => {
  await signInAsDemoA(page);
  await page.getByRole("link", { name: "Class Timetable" }).click();
  await expect(page).toHaveURL(/\/timetable$/);
  await expect(page.getByRole("heading", { name: "Class Timetable" })).toBeVisible();
  await expectAccessible(page, "class timetable");
  await page.getByLabel("View", { exact: true }).selectOption("week");
  await expect(page.getByRole("heading", { name: "Monday" })).toBeVisible();
  await page.getByLabel("View", { exact: true }).selectOption("day");
  await expect(page.getByText(/Makeup/).first()).toBeVisible();
  await expect(page.locator("body")).not.toContainText("Demo University B");

  await page.getByRole("link", { name: "Exams" }).click();
  await expect(page).toHaveURL(/\/exams$/);
  await expect(page.getByRole("heading", { name: "Exam Datesheet" })).toBeVisible();
  await page.getByLabel("Exam type").selectOption("mid_term");
  await expect(page.locator(".responsive-table")).toBeVisible();
  await expect(page.locator("body")).not.toContainText("Demo University B");
  await expectAccessible(page, "exam datesheet");

  await page.getByRole("navigation", { name: "Primary navigation" }).getByRole("link", { name: "Home" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await page.getByRole("button", { name: "Account" }).click();
  await page.getByRole("menuitem", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/login(?:\?.*)?$/);
});

test("demo-a can view, upload, and replace an assignment PDF", async ({ page }) => {
  await signInAsDemoA(page);
  await page.clock.setFixedTime(new Date());
  await page.getByRole("button", { name: "Menu", exact: true }).click();
  const assignmentsLink = page
    .getByRole("navigation", { name: "Primary navigation" })
    .getByRole("link", { name: "Assignments" });
  await expect(assignmentsLink).toHaveAttribute("href", "/assignments");
  await assignmentsLink.click();
  await expect(page).toHaveURL(/\/assignments$/);
  await page.getByLabel("Status").selectOption("pending");
  await expect(page.locator(".assignment-card").first()).toBeVisible();
  await expectAccessible(page, "assignments");

  await page.locator(".assignment-card").first().getByRole("link").first().click();
  await expect(page.getByRole("heading", { name: /Fictional Course Brief/ })).toBeVisible();
  const pdf = Buffer.from(
    "JVBERi0xLjMKJeLjz9MKMSAwIG9iago8PAovUHJvZHVjZXIgKHB5cGRmKQo+PgplbmRvYmoKMiAwIG9iago8PAovVHlwZSAvUGFnZXMKL0NvdW50IDEKL0tpZHMgWyA0IDAgUiBdCj4+CmVuZG9iagozIDAgb2JqCjw8Ci9UeXBlIC9DYXRhbG9nCi9QYWdlcyAyIDAgUgo+PgplbmRvYmoKNCAwIG9iago8PAovVHlwZSAvUGFnZQovUmVzb3VyY2VzIDw8Cj4+Ci9NZWRpYUJveCBbIDAuMCAwLjAgNzIgNzIgXQovUGFyZW50IDIgMCBSCj4+CmVuZG9iagp4cmVmCjAgNQowMDAwMDAwMDAwIDY1NTM1IGYgCjAwMDAwMDAwMTUgMDAwMDAgbiAKMDAwMDAwMDA1NCAwMDAwMCBuIAowMDAwMDAwMTEzIDAwMDAwIG4gCjAwMDAwMDAxNjIgMDAwMDAgbiAKdHJhaWxlcgo8PAovU2l6ZSA1Ci9Sb290IDMgMCBSCi9JbmZvIDEgMCBSCj4+CnN0YXJ0eHJlZgoyNTQKJSVFT0YK",
    "base64",
  );
  const upload = async () => {
    await page.getByLabel("Upload PDF").setInputFiles({
      name: "fictional-submission.pdf",
      mimeType: "application/pdf",
      buffer: pdf,
    });
    await page.getByRole("button", { name: "Submit PDF" }).click();
    await expect(page.getByText("Current submission: fictional-submission.pdf")).toBeVisible();
  };
  await upload();
  await page.getByRole("button", { name: "Delete current submission" }).click();
  await expect(page.getByRole("button", { name: "Submit PDF" })).toBeVisible();
  await upload();
  await expectAccessible(page, "assignment detail");
  await page.getByRole("button", { name: "Delete current submission" }).click();
  await expect(page.getByRole("button", { name: "Submit PDF" })).toBeVisible();
});

test("return-after-login returns to the requested internal path", async ({ page }) => {
  await page.goto("/courses");
  await expect(page).toHaveURL(/\/login\?returnTo=/);
  await page.getByRole("textbox", { name: "Username", exact: true }).fill("A-FIC-001");
  await page.getByLabel("Password").fill(demoPassword);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/courses$/);
});

test("foreign tenant and student IDs show the friendly not-found page without leaking values", async ({ page, request }) => {
  test.setTimeout(60_000);
  await signInAsDemoA(page);

  const demoBEnrollments = await fetchEnrollments(request, "demo-b", "B-FIC-001");
  const demoAOtherStudentEnrollments = await fetchEnrollments(request, "demo-a", "A-FIC-002");
  const foreignRecords = [
    { source: "other tenant", enrollment: demoBEnrollments[0], registration: "B-FIC-001", studentName: "Fictional Student B01" },
    { source: "other student", enrollment: demoAOtherStudentEnrollments[0], registration: "A-FIC-002", studentName: "Fictional Student A02" },
  ];

  for (const { source, enrollment, registration, studentName } of foreignRecords) {
    expect(enrollment.id).toBeTruthy();
    for (const route of ["courses", "attendance"]) {
      const apiPath = route === "courses" ? "enrollments" : "attendance";
      const responsePromise = page.waitForResponse((response) =>
        response.url().includes(`/api/v1/me/${apiPath}/${enrollment.id}`)
      );
      await page.goto(`/${route}/${enrollment.id}`);
      const response = await responsePromise;
      console.log(`Isolation ${source} ${route}: API ${response.status()}`);
      await expect(page.getByRole("heading", { name: "We could not find that page" })).toBeVisible();
      await expect(page.locator("body")).not.toContainText(registration);
      await expect(page.locator("body")).not.toContainText(studentName);
      await expect(page.locator("body")).not.toContainText(enrollment.id);
      await expectAccessible(page, `${route} not found`);
    }
  }
});

test("unknown and malformed course IDs use the same not-found page", async ({ page }) => {
  await signInAsDemoA(page);
  const unknownId = "123e4567-e89b-42d3-a456-426614174000";
  const unknownResponsePromise = page.waitForResponse((response) =>
    response.url().includes(`/api/v1/me/enrollments/${unknownId}`)
  );
  await page.goto(`/courses/${unknownId}`);
  const unknownResponse = await unknownResponsePromise;
  console.log(`Unknown enrollment API status: ${unknownResponse.status()}`);
  await expect(page.getByRole("heading", { name: "We could not find that page" })).toBeVisible();
  const unknownPage = await page.locator(".not-found").innerText();
  await page.goto("/courses/not-a-valid-id");
  await expect(page.getByRole("heading", { name: "We could not find that page" })).toBeVisible();
  expect(await page.locator(".not-found").innerText()).toBe(unknownPage);
  await expectAccessible(page, "malformed ID not found");
});

test("phone layouts use course cards and keep attendance summaries within the viewport", async ({ page }) => {
  await signInAsDemoA(page);
  for (const width of [390, 768, 1280]) {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/courses");
    await expect(page.locator(".list-toolbar")).toBeVisible();
    if (width <= 640) {
      await expect(page.locator(".mobile-card-list")).toBeVisible();
      await expect(page.locator(".responsive-table")).toBeHidden();
    } else {
      await expect(page.locator(".mobile-card-list")).toBeHidden();
      await expect(page.locator(".responsive-table")).toBeVisible();
    }
    await page.goto("/attendance");
    await expect(page.locator(".attendance-rule")).toBeVisible();
    if (width <= 640) {
      await expect(page.locator(".mobile-card-list")).toBeVisible();
      await expect(page.locator(".responsive-table")).toBeHidden();
    } else {
      await expect(page.locator(".mobile-card-list")).toBeHidden();
      await expect(page.locator(".responsive-table")).toBeVisible();
    }
    const dimensions = await page.evaluate(() => ({
      bodyWidth: document.body.scrollWidth,
      viewportWidth: document.documentElement.clientWidth,
    }));
    expect(dimensions.bodyWidth).toBeLessThanOrEqual(dimensions.viewportWidth);
  }
});

test("course filters, row links, and pagination controls are keyboard reachable with a visible focus ring", async ({ page }) => {
  await signInAsDemoA(page);
  await page.goto("/courses");
  await expect(page.getByLabel("Status")).toBeVisible();

  const targets = await page.evaluate(() => {
    const visible = (element: Element) => {
      const style = getComputedStyle(element);
      return style.display !== "none" && style.visibility !== "hidden" && element.getClientRects().length > 0;
    };
    const keys = new Set<string>(["id:course-status"]);
    document.querySelectorAll('a[href^="/courses/"]').forEach((element) => {
      if (visible(element)) keys.add(`href:${(element as HTMLAnchorElement).getAttribute("href")}`);
    });
    document.querySelectorAll(".pagination button").forEach((element) => {
      if (visible(element)) keys.add(`page:${element.textContent?.trim()}`);
    });
    return [...keys];
  });
  const reached = new Set<string>();
  const focusRings: boolean[] = [];
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
  for (let index = 0; index < 80 && reached.size < targets.length; index += 1) {
    await page.keyboard.press("Tab");
    const active = await page.evaluate(() => {
      const element = document.activeElement as HTMLElement | null;
      if (!element) return null;
      const key = element.id
        ? `id:${element.id}`
        : element instanceof HTMLAnchorElement
          ? `href:${element.getAttribute("href")}`
          : element.closest(".pagination")
            ? `page:${element.textContent?.trim()}`
            : null;
      const style = getComputedStyle(element);
      return { key, visibleRing: style.outlineStyle !== "none" && Number.parseFloat(style.outlineWidth) >= 2 };
    });
    if (active?.key && targets.includes(active.key)) {
      reached.add(active.key);
      focusRings.push(active.visibleRing);
    }
  }
  expect([...reached].sort()).toEqual([...targets].sort());
  expect(focusRings.every(Boolean)).toBe(true);
});

test("theme follows the operating system and preserves overrides across devices", async ({ page, browser }) => {
  test.setTimeout(60_000);
  await page.emulateMedia({ colorScheme: "dark", reducedMotion: "reduce" });
  await page.goto("/login");
  const root = page.locator("html");
  await expect(root).toHaveCSS("color-scheme", "light dark");
  await expect(page.locator(".login-panel")).toHaveCSS("background-color", "rgba(23, 34, 51, 0.94)");
  await expectAccessible(page, "dark login");
  await signInAsDemoA(page);
  const toggle = page.getByRole("button", { name: "Dark mode" });
  await expect(toggle).toHaveAttribute("aria-pressed", "true");
  await expectAccessible(page, "dark dashboard");
  const save = page.waitForResponse((response) => response.url().endsWith("/api/v1/me/preferences")
    && response.request().method() === "PUT");
  await toggle.click();
  expect((await save).ok()).toBe(true);
  await expect(root).toHaveAttribute("data-color-mode", "light");
  await page.reload();
  await expect(toggle).toHaveAttribute("aria-pressed", "false");
  await expect(root).toHaveCSS("color-scheme", "light");
  const skeletonMotion = await page.evaluate(() => {
    const skeleton = document.createElement("div");
    skeleton.className = "skeleton";
    document.body.append(skeleton);
    const animation = getComputedStyle(skeleton).animationName;
    skeleton.remove();
    return animation;
  });
  expect(skeletonMotion).toBe("none");
  const otherDevice = await browser.newContext({ baseURL: "http://localhost:3000", colorScheme: "dark" });
  try {
    const otherPage = await otherDevice.newPage();
    await signInAsDemoA(otherPage);
    await expect(otherPage.locator("html")).toHaveAttribute("data-color-mode", "light");
  } finally {
    await otherDevice.close();
  }
});

test("mobile navigation opens, closes with Escape, and restores focus", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await signInAsDemoA(page);
  const menu = page.getByRole("button", { name: "Menu", exact: true });
  await menu.click();
  const drawer = page.getByRole("dialog", { name: "Student portal menu" });
  await expect(drawer.getByRole("link", { name: "Assignments" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(drawer).toBeHidden();
  await expect(menu).toBeFocused();
});

test("desktop navigation and account actions are keyboard accessible", async ({ page }) => {
  await signInAsDemoA(page);
  const menu = page.getByRole("button", { name: "Menu", exact: true });
  const navigation = page.getByRole("navigation", { name: "Primary navigation" });
  await expect(navigation).toBeHidden();
  await menu.click();
  await expect(navigation.getByRole("link", { name: "Home" })).toHaveAttribute("aria-current", "page");
  await menu.click();
  await expect(navigation).toBeHidden();
  await menu.click();
  await expect(navigation).toBeVisible();
  const account = page.getByRole("button", { name: /Account/ });
  await account.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog", { name: "Account" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(account).toBeFocused();
});

test("the development gallery previews both themes without sign-in", async ({ page }) => {
  await page.goto("/design");
  await expect(page.getByRole("heading", { name: "Portal design guide" })).toBeVisible();
  await expectAccessible(page, "light gallery");
  await page.getByRole("button", { name: "Dark preview" }).click();
  await expect(page.locator(".design-gallery")).toHaveCSS("color-scheme", "dark");
  await expectAccessible(page, "dark gallery");
});

test("demo-a opens published grades and historical results", async ({ page }) => {
  test.setTimeout(60_000);
  await signInAsDemoA(page);
  await page.getByRole("link", { name: "Grades and Results" }).click();
  await expect(page.getByRole("heading", { name: "Grades", exact: true })).toBeVisible();
  await expectAccessible(page, "grades");
  await page.getByRole("link", { name: "Fictional Course 01" }).click();
  await expect(page.getByText("Fictional midterm")).toBeVisible();
  await expectAccessible(page, "grade detail");
  await page.getByRole("link", { name: "Back to grades" }).click();
  await page.getByRole("link", { name: "View results and GPA" }).click();
  await expect(page.getByRole("heading", { name: "CGPA including failed courses" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Classmate comparison" })).toBeVisible();
  await expectAccessible(page, "results");
});

test("demo-a views the fees ledger and filters entries", async ({ page }) => {
  await signInAsDemoA(page);
  await page.getByRole("link", { name: "Fees and Ledger", exact: true }).last().click();
  await expect(page.getByRole("heading", { name: "Fees and Ledger", exact: true })).toBeVisible();
  await expect(page.getByText("Fictional tuition assessment")).toBeVisible();
  await expect(page.getByText("Fictional scholarship credit")).toBeVisible();
  await expectAccessible(page, "fees and ledger");
  await page.getByLabel("From", { exact: true }).fill("2099-01-01");
  await page.getByRole("button", { name: "Apply dates" }).click();
  await expect(page.getByText("No account entries match these dates.")).toBeVisible();
});

test("demo-a checks events, announcements, and the notification inbox", async ({ page }) => {
  await signInAsDemoA(page);
  await page.getByRole("button", { name: "Notices (1 unread)", exact: true }).click();
  const inbox = page.getByRole("dialog", { name: "Notifications" });
  await inbox.getByRole("button", { name: "Mark Orientation reminder as read" }).click();
  await expect(inbox.getByText("Read", { exact: true })).toBeVisible();
  await inbox.getByRole("button", { name: "Close notifications" }).click();
  await expect(page.getByRole("button", { name: "Notices (0 unread)", exact: true })).toBeVisible();

  await page.getByRole("link", { name: "View campus events" }).click();
  await expect(page.getByRole("heading", { name: "Events", exact: true })).toBeVisible();
  await expectAccessible(page, "events");
  await page.getByRole("link", { name: "Fictional campus orientation" }).click();
  await expect(page.getByRole("heading", { name: "Fictional campus orientation", exact: true })).toBeVisible();
  await expect(page.getByText("Demo Student Center")).toBeVisible();
  await expectAccessible(page, "event detail");

  await page.getByRole("navigation", { name: "Primary navigation" }).getByRole("link", { name: "Announcements" }).click();
  await expect(page.getByRole("heading", { name: "Fictional orientation notice" })).toBeVisible();
  await expectAccessible(page, "announcements");
});

test("demo-a uses the help desk, library, and office contacts", async ({ page }) => {
  await signInAsDemoA(page);
  const navigation = page.getByRole("navigation", { name: "Primary navigation" });
  await page.getByRole("button", { name: "Menu", exact: true }).click();
  await navigation.getByRole("link", { name: "Help Desk" }).click();
  await page.getByRole("link", { name: "Fictional enrollment question" }).click();
  await expect(page.getByText("Open Enrolled Courses from your dashboard.")).toBeVisible();
  await expectAccessible(page, "help desk ticket");
  await navigation.getByRole("link", { name: "Help Desk" }).click();
  await expectAccessible(page, "help desk");
  const subject = "Browser test ticket " + Date.now();
  await page.getByLabel("Category", { exact: true }).fill("Student records");
  await page.getByLabel("Subject", { exact: true }).fill(subject);
  await page.getByLabel("Description", { exact: true }).fill("Fictional browser test question.");
  await page.getByRole("button", { name: "Create ticket", exact: true }).click();
  await page.getByRole("link", { name: subject, exact: true }).click();
  await page.getByLabel("Reply", { exact: true }).fill("Fictional browser test reply.");
  await page.getByRole("button", { name: "Send reply", exact: true }).click();
  await expect(page.getByText("Fictional browser test reply.")).toBeVisible();
  await navigation.getByRole("link", { name: "Library Search" }).click();
  await page.getByLabel("Title, author, or ISBN").fill("Fictional Guide");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Fictional Guide to Campus Research" })).toBeVisible();
  await expectAccessible(page, "library search");
  await navigation.getByRole("link", { name: "Office Contacts" }).click();
  await expect(page.getByRole("heading", { name: "Fictional Registrar Office" })).toBeVisible();
  await expectAccessible(page, "office contacts");
});

test("demo-a opens course resources and downloads an enrolled course PDF", async ({ page }) => {
  await signInAsDemoA(page);
  await page.getByRole("link", { name: "Enrolled Courses", exact: true }).click();
  await page.getByRole("link", { name: /FIC101/ }).first().click();
  await page.getByRole("link", { name: "Syllabus", exact: true }).click();
  await expect(page.getByText("Introduction to the fictional course.")).toBeVisible();
  await expectAccessible(page, "course syllabus");
  await page.getByRole("link", { name: /Back to course$/ }).click();
  await page.getByRole("link", { name: "Course Contents", exact: true }).click();
  await page.getByText("Week one", { exact: true }).click();
  await expectAccessible(page, "course contents");
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download Fictional study guide (PDF)" }).click();
  expect((await download).suggestedFilename()).toBe("Fictional study guide.pdf");
  await page.getByRole("link", { name: /Back to course$/ }).click();
  await page.getByRole("link", { name: "Online Classes", exact: true }).click();
  const meeting = page.getByRole("link", { name: "Open meeting link" });
  await expect(meeting).toHaveAttribute("rel", "noopener noreferrer");
  await expectAccessible(page, "online classes");
});

test("demo-a navigates from quick links to the academic calendar", async ({ page }) => {
  await signInAsDemoA(page);
  await page.getByRole("navigation", { name: "Quick links" }).getByRole("link", { name: "Academic dates" }).click();
  await expect(page.getByRole("heading", { name: "Fictional registration window" })).toBeVisible();
  await expectAccessible(page, "academic calendar");
  await page.getByLabel("From", { exact: true }).fill("2099-01-01");
  await page.getByRole("button", { name: "Apply dates" }).click();
  await expect(page.getByText("No academic dates match this range.")).toBeVisible();
});
