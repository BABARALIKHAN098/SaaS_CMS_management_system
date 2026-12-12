# Phase 1 | Student portal UI and charts

## Outcome and scope

Help a student see which courses need attention, compare published results and find the next class or deadline on a phone or laptop. Preserve tenant branding, keyboard navigation, existing links, permissions, print views and authenticated API contracts. Keep the existing login and dashboard module launcher. This phase covers presentation and interaction. Changes to academic rules, payment processing and new staff workflows belong in later phases.

## Delivery sequence

Each row is a separately reviewable change. Work starts with the two data views because they exercise actual academic data, responsive layouts and accessible controls.

| Order | Area and files | Implementation | Acceptance |
| --- | --- | --- | --- |
| 1 | Foundation in frontend/components and app/tokens.css | Reuse semantic surface, text, focus, danger and brand tokens. Scope chart styles with a CSS module. Use native controls and visible numeric equivalents. | No chart dependency, new request or fixed school colors. Controls work with keyboard and touch. |
| 2 | Attendance in app/attendance/page.tsx | Add a course selector, percentage ring, minimum and present, late, absent and leave counts. Default to an at-risk course on the current page. Keep the table, phone cards and pagination. | Changing course updates the entire summary together. Unknown attendance has no filled arc. Switching pages never shows stale details. |
| 3 | Results in app/results/page.tsx | Combine term and semester lists into a chart with a period selector. Preserve CGPA cards and classmate comparison. Draw horizontal bars with visible exact values. | Zero, unpublished grades and empty histories are distinct. Single-period data remains useful. Both groupings use a common zero baseline and upper bound. |
| 4 | Dashboard in app/dashboard/page.tsx and components/dashboard-panels.tsx | Retain the module grid. Group dated assignments and makeup sessions into a chronological agenda with source links. Keep risk alerts visible. Consolidate repeated links and show the active term near the student name. | Each enabled module remains reachable. Only use actual due timestamps and tenant timezone. Keep separate lists if timestamps are unavailable. One failed feed cannot hide the others. |
| 5 | Schedule and coursework in components/timetable-content.tsx, assignments-content.tsx and student-content.tsx | Add a highlighted current day and a narrow-screen agenda. Make course resources easy to reach from each course. Group assignment due time, status and submission action. | Week and day views preserve selected date. Overlaps remain visible. Expired and submitted states use text. Upload validation and existing filters still work. |
| 6 | Navigation and remaining modules in components/page-shell.tsx and app/modules.css | Review desktop sidebar and mobile drawer, visible focus, active route and target sizes. Align ledger, help desk, library and calendar controls. Recheck long profile values and multi-line titles. | Test 320, 390, 768, 1024 and 1440 CSS pixels. No page-level horizontal overflow. Local table scrolling only where a card view would lose context. |
| 7 | Release checks in frontend/test and frontend/e2e | Add component tests and browser journeys, compare both demo tenants and appearances, run accessibility checks and review print previews. | All new checks pass. Record existing failures separately. Verify login, logout, deep links, session expiry and browser Back. |

## Data and interaction rules

- Use the active attendance page from getAttendance. Display the API percentage, minimum and risk flag directly. Never average paginated percentages or convert missing records to zero.
- Use getResults once. Keep the server period order and decimal strings. Use the next whole number at or above the largest published GPA across both series, with a minimum chart range of one. This range is a plotting aid, independent of university policy.
- Use visible text for status and values. Decorative graphics are hidden from screen readers. Native controls have labels and focus rings. No hover-only details or required animation.
- Keep state local to the current student view. No academic values in analytics, storage or URLs. Preserve loading, retry, empty and session-expired paths.

## Verification and rollout

1. In frontend run the unit suite, TypeScript check and lint on changed files. Exercise zero values, null values, long labels, threshold boundaries, page changes and a GPA above four.
2. With seeded demo accounts open Attendance and Results. Switch course and period by keyboard and touch. Check that labels, counts and bars change consistently. Review both color modes and zoom at 200%.
3. Before release run the existing Playwright student journeys plus accessibility scans with both tenants. Compare desktop and mobile screenshots using fictional data. Check that changing the chart selection generates no API call.
4. Review each change independently. If a chart fails, restore its prior page markup and remove the component import. No database rollback is needed. Keep the original attendance records available throughout.

## Initial delivery

The first implementation covers rows 1 through 3. Rows 4 through 7 remain scheduled work. Update this section as each review finishes.

### First review

- TypeScript and targeted ESLint checks passed. All 40 frontend tests passed, including four chart tests.
- Checked Demo A at 320, 390, 768, 1024 and 1440 pixels in Chromium. Both chart pages fit the viewport. Switching courses updated the ring and counts. The period switch changed the GPA grouping.
- Demo A has one published term. Multiple periods, missing results and a GPA above four were exercised with component fixtures. Cross-tenant checks, the full browser suite, accessibility scans and print review remain open.
