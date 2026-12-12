"use client";

import { useCallback, useState } from "react";
import { EmptyState, ErrorState, LoadingState, SessionExpiredState, usePageTitle } from "../../components/page-states";
import { AttendanceChart } from "../../components/academic-charts";
import { AttendanceCollection } from "../../components/student-content";
import { PageShell } from "../../components/page-shell";
import { useAuth } from "../../components/providers";
import { useResource } from "../../components/use-resource";
import { getAttendance } from "../../lib/api/client";
import type { AttendanceSummaryPage } from "../../lib/api/generated";

const isEmpty = (result: AttendanceSummaryPage) => result.total === 0;
const pageSize = 10;

export default function AttendancePage() {
  usePageTitle("My Attendance");
  const auth = useAuth();
  const [page, setPage] = useState(1);
  const load = useCallback(() => getAttendance({ page, pageSize }), [page]);
  const resource = useResource(load, isEmpty, false, auth.status === "signed-in");

  if (auth.sessionExpired || resource.status === "expired") return <PageShell><SessionExpiredState /></PageShell>;
  return (
    <PageShell>
      <header className="page-heading"><p className="eyebrow">Learning</p><h1>My Attendance</h1></header>
      {resource.data && resource.status !== "empty" && <p className="attendance-rule">Late counts as present; leave is not counted. University minimum: {resource.data.minimum_percent}%.</p>}
      {resource.status === "loading" && <LoadingState />}
      {resource.status === "error" && <ErrorState onRetry={resource.retry} />}
      {resource.status === "empty" && <><p className="attendance-rule">Late counts as present; leave is not counted. University minimum: {resource.data?.minimum_percent ?? "not provided"}.</p><EmptyState>No attendance courses are available for the current term.</EmptyState></>}
      {resource.status === "success" && resource.data && (
        <>
          <AttendanceChart key={page} data={resource.data} />
          <AttendanceCollection
            items={resource.data.items}
            threshold={resource.data.minimum_percent}
            page={page}
            pageSize={pageSize}
            total={resource.data.total}
            onPageChange={(nextPage) => {
              resource.beginLoading();
              setPage(nextPage);
            }}
          />
        </>
      )}
    </PageShell>
  );
}
