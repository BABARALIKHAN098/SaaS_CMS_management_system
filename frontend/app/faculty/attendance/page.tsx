"use client";

import { useCallback, useState } from "react";
import { attendanceClasses } from "../../../lib/api/client";
import { EmptyState } from "../../../components/page-states";
import { FacultyData } from "../shared";
import { MeetingList } from "./meeting-list";

function move(day: string, amount: number) {
  const date = new Date(day + "T00:00:00Z");
  date.setUTCDate(date.getUTCDate() + amount);
  return date.toISOString().slice(0, 10);
}

export default function AttendancePage() {
  const [selected, select] = useState("");
  const load = useCallback(() => attendanceClasses(selected), [selected]);
  return <>
    <header className="page-heading"><p className="eyebrow">Teaching</p><h1>Attendance</h1></header>
    <FacultyData key={selected} load={load}>{({day, timezone, items}) => <>
      <div className="panel faculty-actions roll-dates">
        <button className="button button-secondary" onClick={() => select(move(day,-1))}>Previous day</button>
        <input type="date" aria-label="Class date" value={day} onChange={e => select(e.target.value)} />
        <button className="button button-secondary" onClick={() => select(move(day,1))}>Next day</button>
        <button className="button button-secondary" onClick={() => select("")}>Today</button>
        <span>{timezone} · {items.length} {items.length === 1 ? "class" : "classes"}</span>
      </div>
      {items.length ? <MeetingList items={items}/> : <EmptyState>No classes scheduled on this date.</EmptyState>}
    </>}</FacultyData>
  </>;
}
