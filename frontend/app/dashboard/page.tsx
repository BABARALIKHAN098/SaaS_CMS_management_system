"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { PortalIcon } from "../../components/portal-icon";
import { PageShell } from "../../components/page-shell";
import { AssignmentsPanel, AttendancePanel, AtRiskPanel, CoursesPanel, LoadingSkeleton, MakeupPanel } from "../../components/dashboard-panels";
import { useAuth } from "../../components/providers";
import { getAnnouncements, getAssignments, getDashboard, getEnabledModules, getEvents, getFeeSummary, getMakeupClasses, getResults } from "../../lib/api/client";
import { formatFee } from "../../lib/fees";
import type { Dashboard } from "../../lib/api/generated";
import { hasNoItems, useResource } from "../../components/use-resource";

type PanelStatus = "loading" | "success" | "error";

export default function DashboardPage() {
  const auth = useAuth();
  const [data, setData] = useState<Dashboard | null>(null);
  const [status, setStatus] = useState<PanelStatus>("loading");
  const events = useResource(getEvents, hasNoItems, false, auth.status === "signed-in");
  const notices = useResource(getAnnouncements, hasNoItems, false, auth.status === "signed-in");
  const modules = useResource(getEnabledModules, undefined, false, auth.status === "signed-in");
  const fees = useResource(getFeeSummary, undefined, false, auth.status === "signed-in");
  const results = useResource(getResults, undefined, false, auth.status === "signed-in");
  const makeupLoad = useCallback(() => getMakeupClasses({ page: 1, pageSize: 3 }), []);
  const makeup = useResource(makeupLoad, hasNoItems, false, auth.status === "signed-in");
  const assignmentsLoad = useCallback(
    () => getAssignments({ status: "pending", page: 1, pageSize: 3 }),
    [],
  );
  const assignments = useResource(assignmentsLoad, hasNoItems, false, auth.status === "signed-in");

  const load = useCallback(async () => {
    setStatus("loading");
    try {
      setData(await getDashboard());
      setStatus("success");
    } catch (cause) {
      if (cause instanceof Error && "code" in cause && String((cause as Error & { code: string }).code) === "Unauthorized") {
        auth.clearSessionExpired();
      }
      setStatus("error");
    }
  }, [auth]);

  useEffect(() => {
    if (auth.status !== "signed-in") return;
    let active = true;
    getDashboard()
      .then((dashboard) => {
        if (active) {
          setData(dashboard);
          setStatus("success");
        }
      })
      .catch(() => {
        if (active) setStatus("error");
      });
    return () => { active = false; };
  }, [auth.status]);

  if (auth.status !== "signed-in") return <main className="page-content"><LoadingSkeleton /></main>;

  const tiles = [
    ["Enrolled Courses", "/courses", true, "courses"],
    ["My Attendance", "/attendance", true, "attendance"],
    ["My Profile", "/profile", true, "profile"],
    ["Academic Calendar", "/calendar", true, "timetable"],
    ["Class Timetable", "/timetable", true, "timetable"],
    ["Exam Datesheet", "/exams", true, "exams"],
    ["Assignments", "/assignments", true, "assignments"],
    ["Grades and Results", "/grades", true, "courses"],
    ["Fees and Ledger", "/fees", true, "courses"],
    ["Events", "/events", true, "timetable"],
    ["Announcements", "/announcements", true, "notices"],
    ["Help Desk", "/help-desk", true, "notices"],
    ["Office Contacts", "/contacts", true, "profile"],
    ["Library Search", "/library", true, "courses"],
    ["PLO Attainment", "#", false, "courses"],
    ["QEC Proforma", "#", false, "notices"],
  ] as const;

  return (
    <PageShell>
      <header className="student-header">
        <div className="avatar" aria-hidden="true">{data?.full_name?.charAt(0) ?? "S"}</div>
        <div>
          <p className="eyebrow">Student dashboard</p>
          <h1>{data?.full_name ?? "Loading student..."}</h1>
          <p>{data?.registration_number ?? ""}{data?.current_term_name ? ` · ${data.current_term_name}` : ""}</p>
        </div>
      </header>

      <nav className="panel quick-links" aria-label="Quick links">
        <Link href="/timetable">My timetable</Link>
        <Link href="/assignments">My assignments</Link>
        <Link href="/calendar">Academic dates</Link>
        <Link href="/results">My results</Link>
      </nav>
      <section className="tile-grid" aria-label="Campus modules">
        {tiles.filter(([, href]) => href !== "/library" || modules.data?.enabled.includes("library")).map(([label, href, enabled, icon]) => (
          <a key={label} className={`module-tile ${enabled ? "" : "disabled"}`} href={enabled ? href : undefined} aria-disabled={!enabled} tabIndex={enabled ? 0 : -1}>
            <span className="tile-icon"><PortalIcon name={icon} /></span>
            <strong>{label}</strong>
            {!enabled && <small>Coming soon</small>}
          </a>
        ))}
      </section>

      <section className="panel-grid">
        <article className="panel">
          <h2>Cumulative GPA</h2>
          {results.status === "loading" && <p>Loading GPA…</p>}
          {results.status === "success" && <p>{results.data?.cgpa_including_failed ?? "— No published results"}</p>}
          {results.status === "error" && <button type="button" onClick={results.retry}>Retry GPA</button>}
          {results.status === "expired" && <p>Session expired</p>}
          <a href="/results">View results</a>
        </article>
        <article className="panel">
          <h2>Fee balance</h2>
          {fees.status === "loading" && <p>Loading balance…</p>}
          {fees.status === "success" && fees.data && <p>{formatFee(fees.data.balance_minor, fees.data.currency)}</p>}
          {fees.status === "error" && <button type="button" onClick={fees.retry}>Retry balance</button>}
          {fees.status === "expired" && <p>Session expired</p>}
          <a href="/fees">View account entries</a>
        </article>
        <article className="panel">
          <h2>Upcoming events</h2>
          {events.status === "loading" && <p>Loading events…</p>}
          {events.status === "empty" && <p>No upcoming events.</p>}
          {events.status === "error" && <button type="button" onClick={events.retry}>Retry events</button>}
          {events.status === "success" && <ul>{events.data?.items.slice(0, 3).map((item) => <li key={item.id}>{item.title}</li>)}</ul>}
          <Link href="/events">View campus events</Link>
        </article>
        <article className="panel">
          <h2>Latest announcements</h2>
          {notices.status === "loading" && <p>Loading announcements…</p>}
          {notices.status === "empty" && <p>No announcements are available.</p>}
          {notices.status === "error" && <button type="button" onClick={notices.retry}>Retry announcements</button>}
          {notices.status === "success" && <ul>{notices.data?.items.slice(0, 3).map((item) => <li key={item.id}>{item.title}</li>)}</ul>}
          <Link href="/announcements">View campus announcements</Link>
        </article>
        <AttendancePanel data={data} status={status} onRetry={load} />
        <CoursesPanel data={data} status={status} onRetry={load} />
        <AtRiskPanel data={data} status={status} onRetry={load} />
        <MakeupPanel data={makeup.data} status={makeup.status} onRetry={makeup.retry} />
        <AssignmentsPanel data={assignments.data} status={assignments.status} onRetry={assignments.retry} />
      </section>
    </PageShell>
  );
}
