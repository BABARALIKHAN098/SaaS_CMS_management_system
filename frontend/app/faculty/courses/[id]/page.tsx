"use client";

import { useCallback, useState } from "react";
import { useParams } from "next/navigation";
import { EmptyState } from "../../../../components/page-states";
import { facultyCourse, facultyStudents } from "../../../../lib/api/client";
import { CourseTable, FacultyData } from "../../shared";

const days = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"];

function Students({ id }: { id: string }) {
  const [page, setPage] = useState(1);
  const load = useCallback(() => facultyStudents(id, page), [id, page]);
  return <FacultyData key={page} load={load}>{data => <>
    {!data.items.length ? <EmptyState>No enrolled students.</EmptyState> :
      <CourseTable title="Enrolled students" columns={["Registration number","Name","Program","Status"]}
        rows={data.items.map(item => ({id: item.registration_number, cells: [
          item.registration_number, item.full_name, item.program_name, item.enrollment_status
        ]}))} />}
    <div className="faculty-actions">
      <button className="button button-secondary" disabled={page === 1} onClick={() => setPage(page-1)}>Previous</button>
      <span aria-live="polite">Page {page} of {Math.max(1,Math.ceil(data.total/data.page_size))}</span>
      <button className="button button-secondary" disabled={page*data.page_size >= data.total} onClick={() => setPage(page+1)}>Next</button>
    </div>
  </>}</FacultyData>;
}

export default function CourseDetail() {
  const { id } = useParams<{ id: string }>();
  const [students, setStudents] = useState(false);
  const load = useCallback(() => facultyCourse(id), [id]);
  return <FacultyData key={id} load={load}>{course => <>
    <header className="page-heading"><p className="eyebrow">{course.term_name} / Section {course.section}</p>
      <h1>{course.code} - {course.title}</h1>
      <p>{course.credit_hours} credit hours / {course.room ?? "Room pending"}</p>
    </header>
    <div className="faculty-actions" role="group" aria-label="Course sections">
      <button className="button button-secondary" aria-pressed={!students} onClick={() => setStudents(false)}>Overview</button>
      <button className="button button-secondary" aria-pressed={students} onClick={() => setStudents(true)}>Students ({course.enrolled_count})</button>
    </div>
    {students ? <Students id={id} /> : <section className="panel faculty-list">
      <h2>Weekly timetable</h2>
      {!course.timetable.length && <p>No classes scheduled.</p>}
      {course.timetable.map((slot, i) => <article key={i}><strong>{days[slot.weekday]}</strong>
        <p>{slot.start_time.slice(0,5)} - {slot.end_time.slice(0,5)} / {slot.room ?? "Room pending"}</p></article>)}
    </section>}
  </>}</FacultyData>;
}
