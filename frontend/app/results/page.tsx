"use client";

import { PageShell } from "../../components/page-shell";
import { BackLink, EmptyState, ErrorState, LoadingState, SessionExpiredState, usePageTitle } from "../../components/page-states";
import { useAuth } from "../../components/providers";
import { useResource } from "../../components/use-resource";
import { getResults } from "../../lib/api/client";

function Gpa({ value }: { value: string | null }) {
  return <p className={value == null ? undefined : "metric-value"}>{value ?? "— No published results"}</p>;
}

export default function ResultsPage() {
  const auth = useAuth();
  const results = useResource(getResults, undefined, false, auth.status === "signed-in");
  usePageTitle("Results");
  if (auth.sessionExpired || results.status === "expired") {
    return <PageShell><SessionExpiredState /></PageShell>;
  }
  const data = results.status === "success" ? results.data : null;
  const comparison = data?.comparison;

  return (
    <PageShell>
      <BackLink href="/grades">Back to grades</BackLink>
      <header className="page-heading"><h1>Results</h1></header>
      {results.status === "loading" && <LoadingState />}
      {results.status === "error" && <ErrorState onRetry={results.retry} />}
      {data && (
        <>
          <section className="panel-grid two-columns" aria-label="Cumulative GPA">
            <article className="panel"><h2>CGPA including failed courses</h2><Gpa value={data.cgpa_including_failed} /></article>
            <article className="panel"><h2>CGPA excluding failed courses</h2><Gpa value={data.cgpa_excluding_failed} /></article>
          </section>
          {comparison && (
            <section className="panel">
              <h2>Classmate comparison</h2>
              <p>Your CGPA {comparison.student_cgpa} · Highest CGPA {comparison.highest_cgpa}</p>
              <p>{comparison.ahead} ahead · {comparison.behind} behind</p>
              <meter aria-label="Your CGPA relative to the highest CGPA" max={Number(comparison.highest_cgpa) || 1} value={Number(comparison.student_cgpa)} />
            </section>
          )}
          <section aria-labelledby="term-gpa">
            <h2 id="term-gpa">GPA by term</h2>
            {data.terms.length ? (
              <div className="panel-grid">
                {data.terms.map((term) => <article key={term.term_id} className="panel"><h3>{term.name}</h3><Gpa value={term.gpa} /></article>)}
              </div>
            ) : <EmptyState>No completed terms are available.</EmptyState>}
          </section>
          {data.semesters.length > 0 && (
            <section aria-labelledby="semester-gpa">
              <h2 id="semester-gpa">GPA by semester</h2>
              <ul>
                {data.semesters.map((semester) => <li key={semester.semester_number}>Semester {semester.semester_number} · {semester.gpa ?? "— No published results"}</li>)}
              </ul>
            </section>
          )}
        </>
      )}
    </PageShell>
  );
}
