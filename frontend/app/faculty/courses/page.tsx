"use client";

import Link from "next/link";
import { EmptyState } from "../../../components/page-states";
import { facultyCourses } from "../../../lib/api/client";
import { CourseTable, FacultyData } from "../shared";

export default function FacultyCourses() {
  return <FacultyData load={facultyCourses}>{courses => <>
    <header className="page-heading"><p className="eyebrow">{courses[0]?.term_name ?? "Current term"}</p><h1>My Courses</h1></header>
    {!courses.length ? <EmptyState>No courses assigned this term.</EmptyState> :
      <CourseTable title="Assigned courses" columns={["Course","Section","Credits","Room","Enrolled"]}
        rows={courses.map(item => ({id: item.offering_id, cells: [
          <Link key="course" href={"/faculty/courses/" + item.offering_id}>{item.code} - {item.title}</Link>,
          item.section, item.credit_hours, item.room ?? "Pending", item.enrolled_count
        ]}))} />}
  </>}</FacultyData>;
}
