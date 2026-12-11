"use client";

import { StatusBadge } from "./status-badge";
import type { ExamItem } from "../lib/api/client";

function typeLabel(type: ExamItem["exam_type"]) {
  return type === "mid_term" ? "Mid term" : "Final term";
}

export function isPastExam(examDate: string) {
  return examDate < new Date().toISOString().slice(0, 10);
}

export function ExamCollection({ items, timezone }: { items: ExamItem[]; timezone: string }) {
  return (
    <>
      <div className="responsive-table-wrap">
        <table className="responsive-table">
          <caption className="sr-only">Exam datesheet</caption>
          <thead><tr>{["Course code", "Title", "Exam type", "Date", "Start", "End", "Room"].map((label) => <th scope="col" key={label}>{label}</th>)}</tr></thead>
          <tbody>{items.map((item) => (
            <tr key={`${item.course_code}-${item.exam_type}`}>
              <td>{item.course_code}</td><td>{item.course_title}</td><td><StatusBadge>{typeLabel(item.exam_type)}</StatusBadge> {isPastExam(item.exam_date) && <StatusBadge tone="success">Completed</StatusBadge>}</td><td>{item.exam_date}</td><td>{item.start_time}</td><td>{item.end_time}</td><td>{item.room ?? "—"}</td>
            </tr>
          ))}</tbody>
        </table>
      </div>
      <div className="mobile-card-list" aria-label="Exam cards">
        {items.map((item) => (
          <article className="data-card" key={`${item.course_code}-${item.exam_type}`}>
            <h2>{item.course_code} · {item.course_title}</h2>
            <dl>
              <div><dt>Exam type</dt><dd><StatusBadge>{typeLabel(item.exam_type)}</StatusBadge></dd></div>
              <div><dt>Date</dt><dd>{item.exam_date}</dd></div>
              <div><dt>Time</dt><dd>{item.start_time}–{item.end_time}</dd></div>
              <div><dt>Room</dt><dd>{item.room ?? "—"}</dd></div>
              {isPastExam(item.exam_date) && <div><dt>Status</dt><dd>Completed</dd></div>}
            </dl>
          </article>
        ))}
      </div>
      <p className="timezone-note">Times shown in {timezone}</p>
    </>
  );
}
