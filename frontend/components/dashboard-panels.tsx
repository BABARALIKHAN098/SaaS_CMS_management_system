"use client";

import type { Dashboard } from "../lib/api/generated";
import type { AssignmentPage, MakeupClassPage } from "../lib/api/client";
import { PortalIcon } from "./portal-icon";
import Link from "next/link";

export function LoadingSkeleton() {
  return <div className="skeleton" role="status" aria-label="Loading" />;
}

export function ProgressBar({ value, label, threshold }: { value: number | null; label: string; threshold?: number }) {
  return (
    <div className="progress" role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={value ?? 0} aria-valuetext={threshold === undefined ? undefined : `${value ?? 0}%, minimum ${threshold}%`}>
      <div className="progress-fill" style={{ width: `${value ?? 0}%` }} />
      {threshold !== undefined && <span className="progress-threshold" style={{ insetInlineStart: `min(calc(100% - 2px), ${threshold}%)` }} title={`Minimum ${threshold}%`} aria-hidden="true" />}
    </div>
  );
}

export function AttendancePanel({ data, status, onRetry }: { data: Dashboard | null; status: "loading" | "success" | "error"; onRetry: () => void }) {
  if (status === "loading") return <section className="panel"><LoadingSkeleton /></section>;
  if (status === "error") return <section className="panel"><p>Attendance could not be loaded.</p><button className="retry" onClick={onRetry}>Retry</button></section>;
  const percent = data?.overall_attendance_percent ?? null;
  return (
    <section className="panel">
      <h2><PortalIcon name="attendance" />Attendance snapshot</h2>
      {percent === null ? <><strong aria-label="Attendance unavailable">—</strong><p>No countable classes have been recorded.</p></> : <><strong>{percent.toFixed(1)}%</strong><ProgressBar value={percent} label="Overall attendance" /></>}
      <Link href="/attendance">View attendance</Link>
    </section>
  );
}

export function CoursesPanel({ data, status, onRetry }: { data: Dashboard | null; status: "loading" | "success" | "error"; onRetry: () => void }) {
  if (status === "loading") return <section className="panel"><LoadingSkeleton /></section>;
  if (status === "error") return <section className="panel"><p>Courses could not be loaded.</p><button className="retry" onClick={onRetry}>Retry</button></section>;
  return <section className="panel"><h2><PortalIcon name="courses" />Enrolled courses</h2><strong>{data?.enrolled_courses ?? 0}</strong><Link href="/courses">View courses</Link></section>;
}

export function AtRiskPanel({ data, status, onRetry }: { data: Dashboard | null; status: "loading" | "success" | "error"; onRetry: () => void }) {
  if (status === "loading") return <section className="panel"><LoadingSkeleton /></section>;
  if (status === "error") return <section className="panel"><p>At-risk courses could not be loaded.</p><button className="retry" onClick={onRetry}>Retry</button></section>;
  const courses = data?.at_risk_courses ?? [];
  return (
    <section className="panel">
      <h2><PortalIcon name="alert" />At-risk courses</h2>
      {courses.length === 0 ? <p>No courses are below the attendance threshold.</p> : <ul>{courses.map((course) => <li key={course.enrollment_id}><Link href={`/attendance/${encodeURIComponent(course.enrollment_id)}`}>{course.course_code} — {course.title}</Link><strong>{course.percent.toFixed(1)}%</strong></li>)}</ul>}
    </section>
  );
}

export function MakeupPanel({ data, status, onRetry }: { data: MakeupClassPage | null; status: "loading" | "success" | "empty" | "error" | "expired" | "not-found"; onRetry: () => void }) {
  if (status === "loading") return <section className="panel"><LoadingSkeleton /></section>;
  if (status === "expired") return <section className="panel"><h2><PortalIcon name="clock" />Upcoming makeup classes</h2><p>Your session expired. Sign in again.</p></section>;
  if (status === "error") return <section className="panel"><h2><PortalIcon name="clock" />Upcoming makeup classes</h2><p>Makeup classes could not be loaded.</p><button className="retry" onClick={onRetry}>Retry</button></section>;
  const items = status === "empty" ? [] : (data?.items ?? []).slice(0, 3);
  return (
    <section className="panel">
      <h2><PortalIcon name="clock" />Upcoming makeup classes</h2>
      {items.length === 0 ? <p>No upcoming makeup classes.</p> : (
        <ul>{items.map((item) => (
          <li key={`${item.course_code}-${item.class_date}-${item.start_time}`}>
            <strong>{item.course_code}</strong>
            <time dateTime={item.class_date + "T" + item.start_time}>{new Date(item.class_date + "T00:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short" })} &middot; {item.start_time.slice(0, 5)}</time>
          </li>
        ))}</ul>
      )}
      <Link href="/timetable">View timetable</Link>
    </section>
  );
}

export function AssignmentsPanel({ data, status, onRetry }: { data: AssignmentPage | null; status: "loading" | "success" | "empty" | "error" | "expired" | "not-found"; onRetry: () => void }) {
  if (status === "loading") return <section className="panel"><LoadingSkeleton /></section>;
  if (status === "expired") return <section className="panel"><h2><PortalIcon name="assignments" />Upcoming assignments</h2><p>Your session expired. Sign in again.</p></section>;
  if (status === "error") return <section className="panel"><h2><PortalIcon name="assignments" />Upcoming assignments</h2><p>Assignments could not be loaded.</p><button className="retry" onClick={onRetry}>Retry</button></section>;
  const items = status === "empty" ? [] : (data?.items ?? []).slice(0, 3);
  return (
    <section className="panel">
      <h2><PortalIcon name="assignments" />Upcoming assignments</h2>
      {items.length === 0 ? <p>No pending assignments.</p> : (
        <ul>{items.map((item) => (
          <li key={item.id}>
            <Link href={`/assignments/${encodeURIComponent(item.id)}`}>
              <strong>{item.course_code}</strong> · {item.title}
            </Link>
            <span className="deadline">{item.days_left === null ? "Expired" : `${item.days_left} day${item.days_left === 1 ? "" : "s"} left`}</span>
          </li>
        ))}</ul>
      )}
      <Link href="/assignments">View assignments</Link>
    </section>
  );
}
