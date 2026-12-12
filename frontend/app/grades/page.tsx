"use client";

import Link from "next/link";
import { PageShell } from "../../components/page-shell";
import { BackLink, EmptyState, ErrorState, LoadingState, SessionExpiredState, usePageTitle } from "../../components/page-states";
import { useAuth } from "../../components/providers";
import { hasNoItems, useResource } from "../../components/use-resource";
import { getGrades } from "../../lib/api/client";

export default function GradesPage() {
  const auth = useAuth();
  const grades = useResource(getGrades, hasNoItems, false, auth.status === "signed-in");
  usePageTitle("Grades");
  if (auth.sessionExpired || grades.status === "expired") {
    return <PageShell><SessionExpiredState /></PageShell>;
  }

  return (
    <PageShell>
      <BackLink href="/dashboard">Back to dashboard</BackLink>
      <header className="page-heading">
        <h1>Grades</h1>
        <p>Current term grades and published assessment marks.</p>
        <Link href="/results">View results and GPA</Link>
      </header>
      {grades.status === "loading" && <LoadingState />}
      {grades.status === "error" && <ErrorState onRetry={grades.retry} />}
      {grades.status === "empty" && <EmptyState>No courses are listed for this term.</EmptyState>}
      {grades.status === "success" && (
        <section className="panel-grid" aria-label="Current term grades">
          {grades.data?.items.map((grade) => (
            <article className="panel" key={grade.enrollment_id}>
              <h2><Link href={"/grades/" + grade.enrollment_id}>{grade.course_title}</Link></h2>
              <p>{grade.course_code}</p>
              <p className={grade.letter_grade ? "metric-value" : undefined}>{grade.letter_grade ?? "— Pending publication"}</p>
            </article>
          ))}
        </section>
      )}
    </PageShell>
  );
}
