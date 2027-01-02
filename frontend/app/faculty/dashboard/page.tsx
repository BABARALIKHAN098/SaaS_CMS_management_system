"use client";

import Link from "next/link";
import { useAuth } from "../../../components/providers";
import { EmptyState } from "../../../components/page-states";
import { facultyDashboard } from "../../../lib/api/client";
import { MeetingList } from "../attendance/meeting-list";
import { FacultyData } from "../shared";

export default function FacultyDashboard() {
  const { displayName } = useAuth();
  return <FacultyData load={facultyDashboard}>{data => <>
    <header className="page-heading"><p className="eyebrow">{data.term_name ?? "Faculty dashboard"}</p>
      <h1>Welcome, {displayName}</h1></header>
    <div className="faculty-grid">
      <section className="panel"><Link href="/faculty/courses">My Courses</Link><strong>{data.offering_count}</strong></section>
      <section className="panel">Enrolled students<strong>{data.enrolled_count}</strong></section>
      <section className="panel">Classes today<strong>{data.classes.length}</strong></section>
    </div>
    <section className="faculty-list">
      <div className="faculty-actions"><h2>Classes awaiting attendance</h2>
        <Link href="/faculty/attendance">View all dates</Link></div>
      {data.awaiting.length ? <MeetingList items={data.awaiting}/> : <p>No classes awaiting attendance.</p>}
    </section>
    {!data.offering_count ? <EmptyState>{data.term_name ? "No courses assigned this term." : "There is no current term."}</EmptyState> :
      <section className="panel faculty-list"><h2>Today&rsquo;s classes</h2>
        {!data.classes.length && <p>No classes scheduled today.</p>}
        {data.classes.map((slot, i) => <article key={i}>
          <Link href={"/faculty/courses/" + slot.offering_id}>{slot.code} - {slot.title}</Link>
          <p>{slot.start_time.slice(0,5)} - {slot.end_time.slice(0,5)} / Section {slot.section} / {slot.room ?? "Room pending"}</p>
        </article>)}
      </section>}
    <h2>Coursework</h2>
    <div className="faculty-grid"><Link className="panel" href="/faculty/assignments">Assignments</Link>
      <Link className="panel" href="/faculty/grading">Grading</Link></div>
    <h2>Coming soon</h2>
    <div className="faculty-grid">{["Announcements"].map(name =>
      <div key={name} className="panel" aria-disabled="true">{name}</div>)}</div>
  </>}</FacultyData>;
}
