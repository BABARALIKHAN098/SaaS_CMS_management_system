"use client";

import { useCallback, useState } from "react";
import { EmptyState, ErrorState, LoadingState, SessionExpiredState, usePageTitle } from "../../components/page-states";
import { EnrollmentCollection } from "../../components/student-content";
import { PageShell } from "../../components/page-shell";
import { useAuth } from "../../components/providers";
import { useResource } from "../../components/use-resource";
import { getEnrollments } from "../../lib/api/client";
import type { EnrollmentPage } from "../../lib/api/generated";

const isEmpty = (result: EnrollmentPage) => result.total === 0;
const pageSize = 10;

export default function CoursesPage() {
  usePageTitle("Enrolled Courses");
  const auth = useAuth();
  const [statusFilter, setStatusFilter] = useState<"enrolled" | "completed" | "dropped">("enrolled");
  const [page, setPage] = useState(1);
  const load = useCallback(
    () => getEnrollments({ status: statusFilter, page, pageSize }),
    [page, statusFilter]
  );
  const resource = useResource(load, isEmpty, false, auth.status === "signed-in");

  if (auth.sessionExpired || resource.status === "expired") return <PageShell><SessionExpiredState /></PageShell>;
  return (
    <PageShell>
      <header className="page-heading"><p className="eyebrow">Learning</p><h1>Enrolled Courses</h1></header>
      {resource.status === "loading" && <LoadingState />}
      {resource.status === "error" && <ErrorState onRetry={resource.retry} />}
      {resource.status === "empty" && (
        <>
          <div className="list-toolbar">
            <label htmlFor="course-status">Status</label>
            <select id="course-status" value={statusFilter} onChange={(event) => {
              resource.beginLoading();
              setPage(1);
              setStatusFilter(event.target.value as typeof statusFilter);
            }}>
              <option value="enrolled">Enrolled</option><option value="completed">Completed</option><option value="dropped">Dropped</option>
            </select>
            <span>0 total</span>
          </div>
          <EmptyState>No courses match this status for the current term.</EmptyState>
        </>
      )}
      {resource.status === "success" && resource.data && (
        <EnrollmentCollection
          result={resource.data}
          statusFilter={statusFilter}
          onStatusChange={(event) => {
            resource.beginLoading();
            setPage(1);
            setStatusFilter(event.target.value as typeof statusFilter);
          }}
          page={page}
          pageSize={pageSize}
          onPageChange={(nextPage) => {
            resource.beginLoading();
            setPage(nextPage);
          }}
        />
      )}
    </PageShell>
  );
}
