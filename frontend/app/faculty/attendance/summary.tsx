"use client";

import { useCallback, useState } from "react";
import { ProgressBar } from "../../../components/dashboard-panels";
import { EmptyState } from "../../../components/page-states";
import { courseAttendance } from "../../../lib/api/client";
import { CourseTable, FacultyData } from "../shared";

export function AttendanceSummary({id}: {id:string}) {
  const [page, setPage] = useState(1);
  const [risk, setRisk] = useState(false);
  const [order, setOrder] = useState<"asc" | "desc">("asc");
  const load = useCallback(() => courseAttendance(id,page,risk,order),[id,page,risk,order]);
  return <>
    <div className="faculty-actions roll-filters">
      <label><input type="checkbox" checked={risk}
        onChange={e => {setRisk(e.target.checked);setPage(1);}}/> At risk only</label>
      <label>Attendance order <select value={order}
        onChange={e => {setOrder(e.target.value === "desc" ? "desc" : "asc");setPage(1);}}>
        <option value="asc">Lowest first</option><option value="desc">Highest first</option>
      </select></label>
    </div>
    <FacultyData key={[page,risk,order].join("-")} load={load}>{data => <>
      <div className="faculty-grid">
        <section className="panel">Classes held<strong>{data.sessions_held}</strong></section>
        <section className="panel">Course average<strong>{data.average === null ? "N/A" : data.average + "%"}</strong></section>
        <section className="panel">Students at risk<strong>{data.at_risk_count}</strong></section>
      </div>
      <p>Minimum attendance: {data.minimum_percent}%</p>
      {data.items.length ? <CourseTable title="Attendance summary"
        columns={["Student","Registration","Present","Absent","Late","Leave","Attendance"]}
        rows={data.items.map(row => ({id:row.registration_number,cells:[
          row.full_name,row.registration_number,row.present,row.absent,row.late,row.leave,
          <div key="percent">{row.percent === null ? "No countable classes" : <>
            <strong>{row.percent}%</strong> {row.at_risk && <span className="roll-state auto_absent">At risk</span>}
            <ProgressBar value={row.percent} threshold={data.minimum_percent} label={row.full_name+" attendance"}/>
          </>}</div>
        ]}))}/> : <EmptyState>{risk ? "No students below the minimum." : "No enrolled students."}</EmptyState>}
      {data.total > data.page_size && <div className="faculty-actions">
        <button className="button button-secondary" disabled={page===1} onClick={()=>setPage(page-1)}>Previous</button>
        <span>Page {page} of {Math.ceil(data.total/data.page_size)}</span>
        <button className="button button-secondary" disabled={page*data.page_size>=data.total} onClick={()=>setPage(page+1)}>Next</button>
      </div>}
    </>}</FacultyData>
  </>;
}
