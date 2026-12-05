"use client";

import { useCallback, useState } from "react";
import { BackLink, EmptyState, ErrorState, LoadingState, SessionExpiredState, usePageTitle } from "../../components/page-states";
import { PageShell } from "../../components/page-shell";
import { ExamCollection } from "../../components/exams-content";
import { useAuth } from "../../components/providers";
import { useResource } from "../../components/use-resource";
import { getExams } from "../../lib/api/client";

export default function ExamsPage() {
  usePageTitle("Exam Datesheet");
  const auth = useAuth();
  const [examType, setExamType] = useState<"" | "mid_term" | "final_term">("");
  const load = useCallback(
    () => getExams(examType === "" ? undefined : examType),
    [examType]
  );
  const resource = useResource(load, (result) => result.items.length === 0, false, auth.status === "signed-in");

  if (auth.sessionExpired || resource.status === "expired") return <PageShell><SessionExpiredState /></PageShell>;
  return (
    <PageShell>
      <BackLink href="/dashboard">Back to dashboard</BackLink>
      <header className="page-heading"><p className="eyebrow">Assessments</p><h1>Exam Datesheet</h1></header>
      <div className="list-toolbar">
        <label htmlFor="exam-filter">Exam type</label>
        <select id="exam-filter" value={examType} onChange={(event) => setExamType(event.target.value as "" | "mid_term" | "final_term")}>
          <option value="">All</option>
          <option value="mid_term">Mid term</option>
          <option value="final_term">Final term</option>
        </select>
      </div>
      {resource.status === "loading" && <LoadingState />}
      {resource.status === "error" && <ErrorState onRetry={resource.retry} />}
      {resource.status === "empty" && <EmptyState>No exams scheduled yet.</EmptyState>}
      {resource.status === "success" && resource.data && <ExamCollection items={resource.data.items} timezone={resource.data.timezone} />}
    </PageShell>
  );
}
