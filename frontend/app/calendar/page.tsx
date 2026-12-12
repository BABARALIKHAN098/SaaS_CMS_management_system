"use client";

import { useCallback, useState } from "react";
import { PageShell } from "../../components/page-shell";
import { BackLink, EmptyState, ErrorState, LoadingState, SessionExpiredState, usePageTitle } from "../../components/page-states";
import { useAuth } from "../../components/providers";
import { hasNoItems, useResource } from "../../components/use-resource";
import { getAcademicCalendar } from "../../lib/api/client";

const categories = { term: "Term dates", holiday: "Holiday", registration: "Registration", deadline: "Deadline" };
const date = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeZone: "UTC" });

export default function AcademicCalendarPage() {
  const auth = useAuth();
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [filters, setFilters] = useState({ start: "", end: "", page: 1 });
  const load = useCallback(() => getAcademicCalendar(filters), [filters]);
  const calendar = useResource(load, hasNoItems, false, auth.status === "signed-in");
  usePageTitle("Academic Calendar");

  if (auth.sessionExpired || calendar.status === "expired") return <PageShell><SessionExpiredState /></PageShell>;

  return <PageShell>
    <BackLink href="/dashboard">Back to dashboard</BackLink>
    <header className="page-heading"><h1>Academic Calendar</h1></header>
    <form className="list-toolbar" onSubmit={(event) => {
      event.preventDefault();
      calendar.beginLoading();
      setFilters({ start, end, page: 1 });
    }}>
      <label htmlFor="calendar-start">From</label>
      <input id="calendar-start" type="date" value={start} max={end || undefined} onChange={(event) => setStart(event.target.value)} />
      <label htmlFor="calendar-end">To</label>
      <input id="calendar-end" type="date" value={end} min={start || undefined} onChange={(event) => setEnd(event.target.value)} />
      <button type="submit">Apply dates</button>
    </form>
    {calendar.status === "loading" && <LoadingState />}
    {calendar.status === "error" && <ErrorState onRetry={calendar.retry} />}
    {calendar.status === "empty" && <EmptyState>No academic dates match this range.</EmptyState>}
    {calendar.status === "success" && <section className="panel-grid" aria-label="Academic dates">
      {calendar.data?.items.map((item) => <article className="panel" key={item.id}>
        <h2>{item.title}</h2>
        <p className="badge">{categories[item.category]}</p>
        <p>
          <time dateTime={item.starts_on}>{date.format(new Date(item.starts_on))}</time>
          {item.ends_on !== item.starts_on && <> through <time dateTime={item.ends_on}>{date.format(new Date(item.ends_on))}</time></>}
        </p>
        {item.description && <p>{item.description}</p>}
      </article>)}
    </section>}
    {(filters.page > 1 || calendar.data?.has_more) && <nav className="pagination" aria-label="Academic calendar pages">
      <button type="button" disabled={filters.page === 1 || calendar.status === "loading"} onClick={() => {
        calendar.beginLoading();
        setFilters({ ...filters, page: filters.page - 1 });
      }}>Previous</button>
      <p>Page {filters.page}</p>
      <button type="button" disabled={!calendar.data?.has_more || calendar.status === "loading"} onClick={() => {
        calendar.beginLoading();
        setFilters({ ...filters, page: filters.page + 1 });
      }}>Next</button>
    </nav>}
  </PageShell>;
}
