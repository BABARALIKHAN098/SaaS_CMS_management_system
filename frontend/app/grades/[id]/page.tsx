"use client";

import { useCallback } from "react";
import { useParams } from "next/navigation";
import { PageShell } from "../../../components/page-shell";
import { BackLink, EmptyState, ErrorState, LoadingState, NotFoundState, SessionExpiredState, usePageTitle } from "../../../components/page-states";
import { useAuth } from "../../../components/providers";
import { useResource } from "../../../components/use-resource";
import { getGrade } from "../../../lib/api/client";

export default function GradeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const auth = useAuth();
  const load = useCallback(() => getGrade(id), [id]);
  const grade = useResource(load, undefined, true, auth.status === "signed-in");
  usePageTitle(grade.data?.course_title ?? "Grade details");

  if (auth.sessionExpired || grade.status === "expired") {
    return <PageShell><SessionExpiredState /></PageShell>;
  }

  return (
    <PageShell>
      <BackLink href="/grades">Back to grades</BackLink>
      {grade.status === "loading" && <LoadingState />}
      {grade.status === "error" && <ErrorState onRetry={grade.retry} />}
      {grade.status === "not-found" && <NotFoundState />}
      {grade.status === "success" && grade.data && (
        <>
          <header className="page-heading">
            <h1>{grade.data.course_title}</h1>
            <p>{grade.data.course_code}</p>
            <p>{grade.data.letter_grade ?? "— Grade pending publication"}</p>
          </header>
          <section className="panel">
            <h2>Published assessments</h2>
            {grade.data.assessments.length ? (
              <ul>
                {grade.data.assessments.map((assessment, index) => (
                  <li key={index}>
                    <strong>{assessment.name}</strong> ({assessment.category}) · {assessment.marks_obtained ?? "\u2014"} / {assessment.total_marks} · {assessment.weight}% weight
                  </li>
                ))}
              </ul>
            ) : <EmptyState>No assessment marks have been published.</EmptyState>}
          </section>
        </>
      )}
    </PageShell>
  );
}
