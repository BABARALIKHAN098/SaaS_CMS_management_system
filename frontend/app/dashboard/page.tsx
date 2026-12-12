"use client";

import { PortalIcon } from "../../components/portal-icon";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { ModuleArt } from "./module-art";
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
    ["Academic Calendar", "/calendar", true, "calendar"],
    ["Class Timetable", "/timetable", true, "timetable"],
    ["Exam Datesheet", "/exams", true, "exams"],
    ["Assignments", "/assignments", true, "assignments"],
    ["Grades and Results", "/grades", true, "grades"],
    ["Fees and Ledger", "/fees", true, "fees"],
    ["Events", "/events", true, "events"],
    ["Announcements", "/announcements", true, "announcements"],
    ["Help Desk", "/help-desk", true, "help"],
    ["Office Contacts", "/contacts", true, "contacts"],
    ["Library Search", "/library", true, "library"],
    ["My Results", "/results", true, "results"],
    ["PLO Attainment", "#", false, "plo"],
    ["QEC Proforma", "#", false, "qec"],
  ] as const;

  return (
    <PageShell>
      <header className="student-header">
        <svg className="avatar" aria-hidden="true" viewBox="0 0 60 60"><circle cx="30" cy="23" r="15" /><path d="M6 52Q8 42 18 39Q30 48 42 39Q52 42 54 52V60H6Z" /></svg>
        <div>
          <h1>{data?.full_name ?? "Loading student..."}</h1>
          <p>{data?.registration_number ?? ""}{data?.current_term_name ? ` · ${data.current_term_name}` : ""}</p>
        </div>
      </header>

      <section className="tile-grid" aria-label="Campus modules">
        {tiles.filter(([, href]) => href !== "/library" || modules.data?.enabled.includes("library")).map(([label, href, enabled, icon]) => (
          <a key={label} className={`module-tile ${enabled ? "" : "disabled"}`} href={enabled ? href : undefined} aria-disabled={!enabled} tabIndex={enabled ? 0 : -1}>
            <span className="tile-icon"><ModuleArt name={icon} /></span>
            <strong>{label}</strong>
            {!enabled && <small>Coming soon</small>}
          </a>
        ))}
      </section>

      <nav className="panel quick-links" aria-label="Quick links">
        <Link href="/timetable">My timetable</Link>
        <Link href="/assignments">My assignments</Link>
        <Link href="/calendar">Academic dates</Link>
        <Link href="/results">My results</Link>
      </nav>
      <div className="dashboard-summary">
        <section className="summary-metrics" aria-label="Student overview">
          <article className="panel">
            <h2><PortalIcon name="gpa" />Cumulative GPA</h2>
            {results.status === "loading" && <p>Loading GPA…</p>}
            {results.status === "success" && (results.data?.cgpa_including_failed != null ? <strong>{results.data.cgpa_including_failed}</strong> : <p>No published results</p>)}
            {results.status === "error" && <button type="button" onClick={results.retry}>Retry GPA</button>}
            {results.status === "expired" && <p>Session expired</p>}
            <a href="/results">View results</a>
          </article>
          <article className="panel">
            <h2><PortalIcon name="wallet" />Fee balance</h2>
            {fees.status === "loading" && <p>Loading balance…</p>}
            {fees.status === "success" && fees.data && <strong>{formatFee(fees.data.balance_minor, fees.data.currency)}</strong>}
            {fees.status === "error" && <button type="button" onClick={fees.retry}>Retry balance</button>}
            {fees.status === "expired" && <p>Session expired</p>}
            <a href="/fees">View account entries</a>
          </article>
          <AttendancePanel data={data} status={status} onRetry={load} />
          <CoursesPanel data={data} status={status} onRetry={load} />
        </section>
        <section className="summary-tasks" aria-label="Course activity">
          <AtRiskPanel data={data} status={status} onRetry={load} />
          <MakeupPanel data={makeup.data} status={makeup.status} onRetry={makeup.retry} />
          <AssignmentsPanel data={assignments.data} status={assignments.status} onRetry={assignments.retry} />
        </section>
        <section className="summary-news" aria-label="Campus updates">
          <article className="panel">
            <h2><PortalIcon name="timetable" />Upcoming events</h2>
            {events.status === "loading" && <p>Loading events…</p>}
            {events.status === "empty" && <p>No upcoming events.</p>}
            {events.status === "error" && <button type="button" onClick={events.retry}>Retry events</button>}
            {events.status === "success" && <ul>{events.data?.items.slice(0, 3).map((item) => <li key={item.id}><Link href={"/events/" + item.id}>{item.title}</Link><time dateTime={item.starts_at}>{new Date(item.starts_at).toLocaleDateString("en-GB", { day: "numeric", month: "short" })}</time></li>)}</ul>}
            <Link href="/events">View campus events</Link>
          </article>
          <article className="panel">
            <h2><PortalIcon name="notices" />Latest announcements</h2>
            {notices.status === "loading" && <p>Loading announcements…</p>}
            {notices.status === "empty" && <p>No announcements are available.</p>}
            {notices.status === "error" && <button type="button" onClick={notices.retry}>Retry announcements</button>}
            {notices.status === "success" && <ul>{notices.data?.items.slice(0, 3).map((item) => <li key={item.id}><span>{item.title}</span><time dateTime={item.published_at}>{new Date(item.published_at).toLocaleDateString("en-GB", { day: "numeric", month: "short" })}</time></li>)}</ul>}
            <Link href="/announcements">View campus announcements</Link>
          </article>
        </section>
      </div>
    </PageShell>
  );
}
