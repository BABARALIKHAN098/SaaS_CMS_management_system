"use client";

import { useCallback, useState } from "react";
import {
  AssignmentCollection,
} from "../../components/assignments-content";
import { BackLink, EmptyState, ErrorState, LoadingState, SessionExpiredState, usePageTitle } from "../../components/page-states";
import { PageShell } from "../../components/page-shell";
import { useAuth } from "../../components/providers";
import { hasNoItems, useResource } from "../../components/use-resource";
import { getAssignments, type AssignmentStatus } from "../../lib/api/client";

const pageSize = 12;

export default function AssignmentsPage() {
  usePageTitle("Assignments");
  const auth = useAuth();
  const [status, setStatus] = useState<AssignmentStatus | "">("");
  const [courseInput, setCourseInput] = useState("");
  const [course, setCourse] = useState("");
  const [page, setPage] = useState(1);
  const load = useCallback(
    () => getAssignments({ status, course, page, pageSize }),
    [course, page, status],
  );
  const resource = useResource(load, hasNoItems, false, auth.status === "signed-in");

  if (auth.sessionExpired || resource.status === "expired") {
    return <PageShell><SessionExpiredState /></PageShell>;
  }
  return (
    <PageShell>
      <BackLink href="/dashboard">Back to dashboard</BackLink>
      <header className="page-heading">
        <p className="eyebrow">Assessments</p>
        <h1>Assignments</h1>
      </header>
      <div className="list-toolbar assignment-filters">
        <label htmlFor="assignment-status">Status</label>
        <select
          id="assignment-status"
          value={status}
          onChange={(event) => {
            setStatus(event.target.value as AssignmentStatus | "");
            setPage(1);
          }}
        >
          <option value="">All statuses</option>
          <option value="pending">Pending</option>
          <option value="submitted">Submitted</option>
          <option value="graded">Graded</option>
          <option value="expired">Expired</option>
        </select>
        <label htmlFor="assignment-course">Course code</label>
        <input
          id="assignment-course"
          value={courseInput}
          maxLength={32}
          onChange={(event) => setCourseInput(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              setCourse(courseInput.trim());
              setPage(1);
            }
          }}
        />
        <button
          type="button"
          onClick={() => {
            setCourse(courseInput.trim());
            setPage(1);
          }}
        >
          Apply course filter
        </button>
      </div>
      {resource.status === "loading" && <LoadingState />}
      {resource.status === "error" && <ErrorState onRetry={resource.retry} />}
      {resource.status === "empty" && <EmptyState>No assignments match these filters.</EmptyState>}
      {resource.status === "success" && resource.data && (
        <AssignmentCollection
          result={resource.data}
          page={page}
          pageSize={pageSize}
          onPageChange={setPage}
        />
      )}
    </PageShell>
  );
}
