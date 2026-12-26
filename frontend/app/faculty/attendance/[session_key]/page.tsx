"use client";

import { useCallback } from "react";
import { useParams } from "next/navigation";
import { attendanceRoster } from "../../../../lib/api/client";
import { FacultyData } from "../../shared";
import { AttendanceEditor } from "../roster";

export default function AttendanceSessionPage() {
  const {session_key: key} = useParams<{session_key: string}>();
  const load = useCallback(() => attendanceRoster(key), [key]);
  return <FacultyData key={key} load={load}>{data => <AttendanceEditor initial={data}/>}</FacultyData>;
}
