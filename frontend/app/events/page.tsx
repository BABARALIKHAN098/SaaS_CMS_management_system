"use client";

import Link from "next/link";
import { useCallback, useState } from "react";
import { PageShell } from "../../components/page-shell";
import { BackLink, EmptyState, ErrorState, LoadingState, SessionExpiredState, usePageTitle } from "../../components/page-states";
import { useAuth } from "../../components/providers";
import { hasNoItems, useResource } from "../../components/use-resource";
import { getEvents } from "../../lib/api/client";

export default function EventsPage() {
  const auth = useAuth();
  const [period, setPeriod] = useState<"upcoming" | "past">("upcoming");
  const load = useCallback(() => getEvents(period), [period]);
  const events = useResource(load, hasNoItems, false, auth.status === "signed-in");
  usePageTitle("Events");
  if (auth.sessionExpired || events.status === "expired") return <PageShell><SessionExpiredState /></PageShell>;

  return (
    <PageShell>
      <BackLink href="/dashboard">Back to dashboard</BackLink>
      <header className="page-heading"><h1>Events</h1></header>
      <div className="list-toolbar">
        <label htmlFor="event-period">Show events</label>
        <select id="event-period" value={period} onChange={(change) => {
          events.beginLoading();
          setPeriod(change.target.value === "past" ? "past" : "upcoming");
        }}>
          <option value="upcoming">Upcoming</option><option value="past">Past</option>
        </select>
      </div>
      {events.status === "loading" && <LoadingState />}
      {events.status === "error" && <ErrorState onRetry={events.retry} />}
      {events.status === "empty" && <EmptyState>No {period} events.</EmptyState>}
      {events.status === "success" && (
        <section className="panel-grid" aria-label="Campus events">
          {events.data?.items.map((item) => <article className="panel" key={item.id}>
            <h2><Link href={"/events/" + item.id}>{item.title}</Link></h2>
            <time dateTime={item.starts_at}>{new Date(item.starts_at).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short", timeZone: auth.profile?.timezone ?? "UTC" })}</time>
            {item.venue && <p>{item.venue}</p>}
          </article>)}
        </section>
      )}
    </PageShell>
  );
}
