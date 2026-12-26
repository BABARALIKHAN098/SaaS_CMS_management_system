"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiClientError, saveAttendance, type RollCall, type Mark } from "../../../lib/api/client";
import { EmptyState } from "../../../components/page-states";
import { labels } from "./meeting-list";

const options = ["present","absent","late","leave"] as const;
const title = {present:"Present", absent:"Absent", late:"Late", leave:"Leave"};
type Student = RollCall["students"][number];
type Choice = Mark["status"];

function useWarnOnLeave(dirty: boolean) {
  useEffect(() => {
    if (!dirty) return;
    function warn(event: BeforeUnloadEvent) {
      event.preventDefault();
      event.returnValue = true;
    }
    function leaving(event: MouseEvent) {
      if (!(event.target instanceof Element)) return;
      const exit = event.target.closest("a[href], [role=menuitem]");
      if (exit && !window.confirm("Leave without saving the attendance changes?")) {
        event.preventDefault();
        event.stopPropagation();
      }
    }
    let restoring = false;
    function back(event: PopStateEvent) {
      if (restoring) {
        restoring = false;
        event.stopImmediatePropagation();
        return;
      }
      if (!window.confirm("Discard unsaved attendance changes?")) {
        event.stopImmediatePropagation();
        restoring = true;
        history.go(1);
      }
    }
    window.addEventListener("beforeunload", warn);
    document.addEventListener("click", leaving, true);
    window.addEventListener("popstate", back, true);
    return () => {
      window.removeEventListener("beforeunload", warn);
      document.removeEventListener("click", leaving, true);
      window.removeEventListener("popstate", back, true);
    };
  }, [dirty]);
}

export function StatusChoice({student, disabled, onSelect}: {
  student: Student; disabled: boolean; onSelect: (value: Choice) => void;
}) {
  return <fieldset className="roll-choice" disabled={disabled}>
    <legend className="sr-only">Attendance for {student.registration_number}</legend>
    {options.map(status => <label key={status}>
      <input type="radio" name={student.enrollment_id} checked={student.status === status}
        value={status} onChange={() => onSelect(status)} />
      <span>{title[status]}</span>
    </label>)}
  </fieldset>;
}

export function AttendanceEditor({initial}: {initial: RollCall}) {
  const [roll, setRoll] = useState(initial);
  const [rows, setRows] = useState(initial.students);
  const [seconds, setSeconds] = useState(initial.remaining_seconds);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);
  const {meeting} = roll;
  const dirty = rows.some((s,i) => s.status !== roll.students[i].status || s.remark !== roll.students[i].remark);
  useWarnOnLeave(dirty);
  useEffect(() => {
    if (!roll.meeting.can_edit) return;
    const until = Date.now() + roll.remaining_seconds*1000;
    const timer = window.setInterval(() => {
      const left = Math.max(0, Math.ceil((until-Date.now())/1000));
      setSeconds(left);
      if (!left) window.clearInterval(timer);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [roll]);
  const expired = meeting.deadline !== null && seconds <= 0;
  const readOnly = !meeting.can_edit || expired;
  const counts = {present:0, absent:0, late:0, leave:0, unmarked:0};
  for (const row of rows) counts[row.status ?? "unmarked"]++;
  function change(next: Student[]) {
    setRows(next);
    setSaved(false);
    setError("");
  }
  function update(index: number, patch: Partial<Student>) {
    change(rows.map((row,i) => i === index ? {...row, ...patch} : row));
  }
  async function submit() {
    if (saving || readOnly || counts.unmarked) return;
    setSaving(true);
    setError("");
    try {
      const records: Mark[] = rows.flatMap(({enrollment_id,status,remark}) =>
        status ? [{enrollment_id,status,remark}] : []);
      const result = await saveAttendance(meeting.session_key,roll.version,records);
      setRoll(result);
      setRows(result.students);
      setSeconds(result.remaining_seconds);
      setSaved(true);
    } catch (cause) {
      setError(cause instanceof ApiClientError ? cause.message : "Save failed. Check your connection and try again.");
    } finally {
      setSaving(false);
    }
  }
  return <>
    <Link href="/faculty/attendance" className="back-link">← Back to attendance</Link>
    <header className="page-heading">
      <p className="eyebrow">{meeting.class_date} · {meeting.start_time.slice(0,5)} – {meeting.end_time.slice(0,5)}</p>
      <h1>{meeting.code} · {meeting.title}</h1>
      <p>Section {meeting.section} · {meeting.room ?? "Room pending"} · {meeting.kind}</p>
    </header>
    <div className="panel roll-banner">
      <strong>{expired && meeting.status !== "open" ? "Locked" : labels[meeting.status]}</strong>
      {meeting.status === "auto_absent" && <p>No attendance was submitted before the deadline. Review the automatic absences.</p>}
      {readOnly ? <span>{expired && meeting.status === "open" ? "Submission closed. Awaiting automatic marking." : "Read only"}</span> :
        <span>{meeting.status === "open" ? "Time to submit" : "Time to edit"} · <strong role="timer">
          {Math.floor(seconds/3600)}h {Math.floor(seconds%3600/60)}m {seconds%60}s
        </strong></span>}
    </div>
    {!rows.length ? <EmptyState>No eligible students for this meeting.</EmptyState> : <>
      <div className="roll-counts">
        <strong>{rows.length} students</strong>
        {options.map(s => <span key={s}>{title[s]} <b>{counts[s]}</b></span>)}
        <span>Unmarked <b>{counts.unmarked}</b></span>
      </div>
      <div className="faculty-actions">
        {!readOnly && <button type="button" className="button button-secondary" disabled={saving}
          onClick={() => change(rows.map(student => ({...student,status:"present"})))}>Mark all present</button>}
        <span>Remarks are visible to students.</span>
      </div>
      <div className="responsive-table-wrap roll-wrap">
        <table className="roll-table">
          <caption className="sr-only">Attendance roster</caption>
          <thead><tr><th scope="col">Student</th><th scope="col">Attendance</th><th scope="col">Remark</th></tr></thead>
          <tbody>{rows.map((student,i) => <tr key={student.enrollment_id}>
            <th scope="row"><strong>{student.full_name}</strong><small>{student.registration_number}</small></th>
            <td><StatusChoice student={student} disabled={saving || readOnly} onSelect={status => update(i,{status})}/></td>
            <td><input aria-label={"Remark for " + student.registration_number} placeholder="Optional"
              value={student.remark ?? ""} maxLength={500} readOnly={readOnly || saving}
              onChange={e => update(i,{remark:e.target.value || null})}/></td>
          </tr>)}</tbody>
        </table>
      </div>
      <div className="panel faculty-actions roll-footer">
        {error && <div role="alert">{error} <button className="button button-secondary"
          onClick={() => window.location.reload()}>Reload roster</button></div>}
        <span role="status">{saved ? "Attendance saved" : dirty ? "Unsaved changes" : ""}
          {counts.unmarked > 0 && !readOnly ? " · " + counts.unmarked + " unmarked" : ""}</span>
        {!readOnly && <button type="button" className="button button-primary" onClick={submit}
          disabled={!dirty || saving || counts.unmarked > 0} aria-busy={saving}>
          {saving ? "Saving…" : "Save attendance"}</button>}
      </div>
    </>}
    <Link href={"/faculty/courses/" + meeting.offering_id + "?tab=attendance"}>Course attendance summary</Link>
  </>;
}
