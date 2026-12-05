"use client";

import { useCallback, useState } from "react";
import { useParams } from "next/navigation";
import { BackLink, EmptyState, ErrorState, LoadingState, NotFoundState, SessionExpiredState, usePageTitle } from "../../../components/page-states";
import { DateRangeFilter } from "../../../components/date-range-filter";
import { AttendanceRecordCollection, Pagination } from "../../../components/student-content";
import { PageShell } from "../../../components/page-shell";
import { useAuth } from "../../../components/providers";
import { useResource } from "../../../components/use-resource";
import { getAttendanceRecords } from "../../../lib/api/client";
import type { AttendanceRecordPage } from "../../../lib/api/generated";

const pageSize = 20;
const isEmpty = (result: AttendanceRecordPage) => result.total === 0;

export default function AttendanceDetailPage() {
  usePageTitle("Attendance details");
  const auth = useAuth();
  const params = useParams<{ enrollment_id: string }>();
  const id = params.enrollment_id;
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [page, setPage] = useState(1);
  const timezone = auth.profile?.timezone ?? "UTC";
  const load = useCallback(
    () => getAttendanceRecords(id, { page, pageSize, fromDate, toDate }),
    [fromDate, id, page, toDate]
  );
  const resource = useResource(load, isEmpty, true, auth.status === "signed-in");
  if (auth.sessionExpired || resource.status === "expired") return <PageShell><SessionExpiredState /></PageShell>;
  return (
    <PageShell>
      <BackLink href="/attendance">Back to attendance</BackLink>
      {resource.status === "not-found" ? <NotFoundState /> : (
        <>
          <header className="page-heading"><p className="eyebrow">Course records</p><h1>Attendance details</h1></header>
          <DateRangeFilter onApply={(from, to) => {
            resource.beginLoading();
            setPage(1);
            setFromDate(from);
            setToDate(to);
          }} />
          {resource.status === "loading" && <LoadingState />}
          {resource.status === "error" && <ErrorState onRetry={resource.retry} />}
          {resource.status === "empty" && <EmptyState>No attendance records match these dates.</EmptyState>}
          {resource.status === "success" && resource.data && (
            <>
              <AttendanceRecordCollection items={resource.data.items} timezone={timezone} />
              <Pagination page={page} pageSize={pageSize} total={resource.data.total} onPageChange={(nextPage) => {
                resource.beginLoading();
                setPage(nextPage);
              }} />
            </>
          )}
        </>
      )}
    </PageShell>
  );
}
