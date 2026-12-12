"use client";

import { useState } from "react";
import type { AttendanceSummaryPage } from "../lib/api/generated";
import type { components } from "../lib/api/schema";
import styles from "./academic-charts.module.css";

export function AttendanceChart({ data }: { data: AttendanceSummaryPage }) {
  const [selected, setSelected] = useState("");
  const course = data.items.find(item => item.enrollment_id === selected)
    ?? data.items.find(item => item.at_risk)
    ?? data.items[0];
  if (!course) return null;

  const { percent, at_risk: risk } = course;
  const counts = [
    ["Present", course.present], ["Late", course.late],
    ["Absent", course.absent], ["Leave", course.leave],
  ] as const;

  return (
    <section className={styles.chart} aria-labelledby="attendance-breakdown">
      <div className={styles.header}>
        <h2 id="attendance-breakdown">Course overview</h2>
        <select aria-label="Choose course on this page" value={course.enrollment_id}
          onChange={event => setSelected(event.target.value)}>
          {data.items.map(item => (
            <option key={item.enrollment_id} value={item.enrollment_id}>
              {item.course_code} &middot; {item.course_title}
            </option>
          ))}
        </select>
      </div>
      <div className={styles.breakdown} aria-live="polite" aria-atomic="true">
        <div className={styles.ring} data-risk={risk}>
          <svg viewBox="0 0 100 100" aria-hidden="true" fill="none" strokeWidth="9">
            <circle cx="50" cy="50" r="44" stroke="var(--surface-muted)" />
            {percent !== null && <circle cx="50" cy="50" r="44" stroke="currentColor"
              transform="rotate(-90 50 50)" pathLength="100" strokeDasharray={percent + " 100"} />}
          </svg>
          <strong>{percent === null ? "N/A" : percent.toFixed(1) + "%"}</strong>
        </div>
        <div className={styles.course}>
          <strong>{course.course_code}</strong>
          <span>{course.course_title}</span>
          <span className={risk ? "badge badge-danger" : "badge"}>
            {percent === null ? "No countable classes" : risk ? "Below minimum" : "Meets minimum"}
          </span>
        </div>
        <dl className={styles.counts}>
          {counts.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}
        </dl>
      </div>
    </section>
  );
}

type History = Pick<components["schemas"]["Results"], "terms" | "semesters">;

export function GpaChart({ terms, semesters }: History) {
  const [bySemester, setBySemester] = useState(terms.length === 0);
  const rows = bySemester
    ? semesters.map(item => ({ label: "Semester " + item.semester_number, gpa: item.gpa, id: item.semester_number }))
    : terms.map(item => ({ label: item.name, gpa: item.gpa, id: item.term_id }));
  const published = [...terms, ...semesters].flatMap(item => item.gpa === null ? [] : [Number(item.gpa)]);
  const upper = Math.max(1, Math.ceil(Math.max(...published)));

  return (
    <section className={styles.chart} aria-labelledby="gpa-history">
      <div className={styles.header}>
        <h2 id="gpa-history">{bySemester ? "GPA by semester" : "GPA by term"}</h2>
        {terms.length > 0 && semesters.length > 0 && (
          <div className={styles.switcher} role="group" aria-label="Group GPA by">
            <button aria-pressed={!bySemester} onClick={() => setBySemester(false)}>Term</button>
            <button aria-pressed={bySemester} onClick={() => setBySemester(true)}>Semester</button>
          </div>
        )}
      </div>
      <div aria-live="polite">
        {!rows.length && <p>No completed terms are available.</p>}
        {rows.some(row => row.gpa !== null) && <p className={styles.scale}>Chart range 0 &ndash; {upper}</p>}
        {rows.map(row => (
          <div key={row.id} className={styles.row}>
            <span>{row.label}</span>
            {row.gpa === null ? <span className={styles.unpublished}>No published results</span> : (
              <>
                <div className={styles.track} aria-hidden="true">
                  <div style={{ width: Number(row.gpa) / upper * 100 + "%" }} />
                </div>
                <strong>{row.gpa}</strong>
              </>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
