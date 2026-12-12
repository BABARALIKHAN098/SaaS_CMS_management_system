"use client";

import Link from "next/link";
import { StatusBadge } from "./status-badge";
import type {
  AttendanceRecordItem,
  AttendanceSummaryItem,
  EnrollmentDetail,
  EnrollmentPage,
  MeProfile,
} from "../lib/api/generated";
import { ProgressBar } from "./dashboard-panels";
import type { ChangeEvent } from "react";

export function EnrollmentCollection({
  result,
  statusFilter,
  onStatusChange,
  page,
  pageSize,
  onPageChange,
}: {
  result: EnrollmentPage;
  statusFilter: "enrolled" | "completed" | "dropped";
  onStatusChange: (event: ChangeEvent<HTMLSelectElement>) => void;
  page: number;
  pageSize: number;
  onPageChange: (page: number) => void;
}) {
  const columns = ["Course code", "Title", "Credits", "Section", "Instructor", "Room"];
  const row = (item: EnrollmentPage["items"][number]) => (
    <>
      <td><Link href={`/courses/${encodeURIComponent(item.id)}`}>{item.course_code}</Link></td>
      <td>{item.course_title}</td><td>{item.credit_hours}</td><td>{item.section}</td><td>{item.instructor_name}</td><td>{item.room ?? "—"}</td>
    </>
  );
  return (
    <>
      <div className="list-toolbar">
        <label htmlFor="course-status">Status</label>
        <select id="course-status" value={statusFilter} onChange={onStatusChange}>
          <option value="enrolled">Enrolled</option><option value="completed">Completed</option><option value="dropped">Dropped</option>
        </select>
        <span aria-live="polite">{result.total} total</span>
      </div>
      <table className="responsive-table">
        <caption className="sr-only">Enrolled courses</caption>
        <thead><tr>{columns.map((column) => <th scope="col" key={column}>{column}</th>)}</tr></thead>
        <tbody>{result.items.map((item) => <tr key={item.id}>{row(item)}</tr>)}</tbody>
      </table>
      <div className="mobile-card-list" aria-label="Course cards">
        {result.items.map((item) => <article className="data-card" key={item.id}>
          <h2><Link href={`/courses/${encodeURIComponent(item.id)}`}>{item.course_code} · {item.course_title}</Link></h2>
          <dl><div><dt>Credits</dt><dd>{item.credit_hours}</dd></div><div><dt>Section</dt><dd>{item.section}</dd></div><div><dt>Instructor</dt><dd>{item.instructor_name}</dd></div><div><dt>Room</dt><dd>{item.room ?? "—"}</dd></div></dl>
        </article>)}
      </div>
      <Pagination page={page} pageSize={pageSize} total={result.total} onPageChange={onPageChange} />
    </>
  );
}

export function Pagination({ page, pageSize, total, onPageChange }: { page: number; pageSize: number; total: number; onPageChange: (page: number) => void }) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  return (
    <nav className="pagination" aria-label="Pagination">
      <button type="button" aria-disabled={page <= 1} onClick={() => { if (page > 1) onPageChange(page - 1); }}>Previous</button>
      <span aria-live="polite">Page {page} of {pages} · {total} total</span>
      <button type="button" aria-disabled={page >= pages} onClick={() => { if (page < pages) onPageChange(page + 1); }}>Next</button>
    </nav>
  );
}

export function CourseDetailContent({ item }: { item: EnrollmentDetail }) {
  return (
    <>
      <section className="panel detail-card">
        <h1>{item.course_code} · {item.course_title}</h1>
        <dl>
          <div><dt>Credits</dt><dd>{item.credit_hours}</dd></div>
          <div><dt>Description</dt><dd>{item.description ?? "—"}</dd></div>
          <div><dt>Section</dt><dd>{item.section}</dd></div>
          <div><dt>Instructor</dt><dd>{item.instructor_name}</dd></div>
          <div><dt>Room</dt><dd>{item.room ?? "—"}</dd></div>
          <div><dt>Term</dt><dd>{item.term_name}</dd></div>
          <div><dt>Schedule note</dt><dd>{item.schedule_note ?? "—"}</dd></div>
        </dl>
        <Link href={`/attendance/${encodeURIComponent(item.id)}`}>View this course&apos;s attendance</Link>
      </section>
      {item.status === "enrolled" && (
        <div className="panel-grid course-resources">
          <section className="panel"><h2><Link href={"/courses/" + item.id + "/syllabus"}>Syllabus</Link></h2></section>
          <section className="panel"><h2><Link href={"/courses/" + item.id + "/contents"}>Course Contents</Link></h2></section>
          <section className="panel"><h2><Link href={"/courses/" + item.id + "/online-classes"}>Online Classes</Link></h2></section>
        </div>
      )}
    </>
  );
}

export function AttendanceCollection({ items, page, pageSize, total, onPageChange, threshold }: { threshold?: number; items: AttendanceSummaryItem[]; page: number; pageSize: number; total: number; onPageChange: (page: number) => void }) {
  const rows = items.map((item) => (
    <tr key={item.enrollment_id}>
      <td><Link href={`/attendance/${encodeURIComponent(item.enrollment_id)}`}>{item.course_code}</Link></td>
      <td>{item.course_title}</td><td>{item.total_classes}</td><td>{item.present}</td><td>{item.late}</td><td>{item.absent}</td><td>{item.leave}</td>
      <td>{item.percent === null ? <><strong>—</strong><small className="block">Not enough classes recorded yet</small></> : <>{item.percent.toFixed(1)}%<ProgressBar value={item.percent} threshold={threshold} label={`${item.course_code} attendance`} /></>}</td>
      <td>{item.at_risk && <strong className="risk-label">Warning: below minimum</strong>}</td>
    </tr>
  ));
  return (
    <>
      <div className="responsive-table-wrap">
        <table className="responsive-table attendance-table">
          <caption className="sr-only">Course attendance summaries</caption>
          <thead><tr>{["Course code", "Course", "Total classes", "Present", "Late", "Absent", "Leave", "Percentage", "Risk"].map((label) => <th scope="col" key={label}>{label}</th>)}</tr></thead>
          <tbody>{rows}</tbody>
        </table>
      </div>
      <div className="mobile-card-list">
        {items.map((item) => <article className="data-card" key={item.enrollment_id}>
          <h2><Link href={`/attendance/${encodeURIComponent(item.enrollment_id)}`}>{item.course_code} · {item.course_title}</Link></h2>
          <dl>{[["Total classes", item.total_classes], ["Present", item.present], ["Late", item.late], ["Absent", item.absent], ["Leave", item.leave]].map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
          {item.percent === null ? <p><strong>—</strong> Not enough classes recorded yet</p> : <><p>{item.percent.toFixed(1)}%</p><ProgressBar value={item.percent} threshold={threshold} label={`${item.course_code} attendance`} /></>}
          {item.at_risk && <p className="risk-label">Warning: below minimum</p>}
        </article>)}
      </div>
      <Pagination page={page} pageSize={pageSize} total={total} onPageChange={onPageChange} />
    </>
  );
}

export function AttendanceRecordCollection({ items, timezone }: { items: AttendanceRecordItem[]; timezone: string }) {
  const tone = { present: "success", late: "warning", absent: "danger", leave: "info" } as const;
  return (
    <>
      <table className="responsive-table">
        <caption className="sr-only">Attendance records</caption>
        <thead><tr><th scope="col">Class date</th><th scope="col">Status</th><th scope="col">Remarks</th></tr></thead>
        <tbody>{items.map((item, index) => <tr key={`${item.class_date}-${index}`}><td>{formatDate(item.class_date, timezone)}</td><td><StatusBadge tone={tone[item.status]}>{item.status}</StatusBadge></td><td>{item.remarks ?? "—"}</td></tr>)}</tbody>
      </table>
      <div className="mobile-card-list">
        {items.map((item, index) => <article className="data-card" key={`${item.class_date}-${index}`}><h2>{formatDate(item.class_date, timezone)}</h2><p><StatusBadge tone={tone[item.status]}>{item.status}</StatusBadge></p><p>{item.remarks ?? "—"}</p></article>)}
      </div>
    </>
  );
}

export function ProfileContent({ profile }: { profile: MeProfile }) {
  const sections: Array<{ title: string; details: Array<[string, string | null]> }> = [
    { title: "Personal details", details: [["Full name", profile.full_name], ["Registration number", profile.registration_number], ["Email", profile.email], ["Phone", profile.phone]] },
    { title: "Academic details", details: [["Program", profile.program_name], ["Department", profile.department_name], ["Current term", profile.current_term_name], ["Status", profile.status]] },
  ];
  return (
    <div className="panel-grid two-columns profile-details">
      {sections.map(({ title, details }) => (
        <section className="panel" key={title}><h2>{title}</h2><dl>{details.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value || "—"}</dd></div>)}</dl></section>
      ))}
    </div>
  );
}

export function formatDate(value: string, timezone: string) {
  const [year, month, day] = value.split("-").map(Number);
  const targetDay = Date.UTC(year, month - 1, day);
  const formatter = new Intl.DateTimeFormat("en", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    timeZone: timezone,
  });
  let instant = targetDay + 12 * 60 * 60 * 1000;
  for (let attempt = 0; attempt < 2; attempt += 1) {
    const parts = formatter.formatToParts(new Date(instant));
    const part = (type: Intl.DateTimeFormatPartTypes) => Number(parts.find((item) => item.type === type)?.value);
    const displayedDay = Date.UTC(part("year"), part("month") - 1, part("day"));
    instant += targetDay - displayedDay;
  }
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeZone: timezone })
    .format(new Date(instant));
}
