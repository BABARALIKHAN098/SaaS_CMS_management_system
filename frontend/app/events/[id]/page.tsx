"use client";

import { useCallback } from "react";
import { useParams } from "next/navigation";
import { PageShell } from "../../../components/page-shell";
import { BackLink, ErrorState, LoadingState, NotFoundState, SessionExpiredState, usePageTitle } from "../../../components/page-states";
import { useAuth } from "../../../components/providers";
import { useResource } from "../../../components/use-resource";
import { getCampusEvent } from "../../../lib/api/client";

export default function EventDetailPage() {
  const { id } = useParams<{ id: string }>();
  const auth = useAuth();
  const load = useCallback(() => getCampusEvent(id), [id]);
  const event = useResource(load, undefined, true, auth.status === "signed-in");
  usePageTitle(event.data?.title ?? "Event");
  if (auth.sessionExpired || event.status === "expired") return <PageShell><SessionExpiredState /></PageShell>;
  if (event.status === "not-found") return <PageShell><BackLink href="/events">Back to events</BackLink><NotFoundState /></PageShell>;
  const item = event.status === "success" ? event.data : null;
  const time = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short", timeZone: auth.profile?.timezone ?? "UTC" });

  return (
    <PageShell>
      <BackLink href="/events">Back to events</BackLink>
      <header className="page-heading"><h1>{item?.title ?? "Event details"}</h1></header>
      {event.status === "loading" && <LoadingState />}
      {event.status === "error" && <ErrorState onRetry={event.retry} />}
      {item && <article className="panel">
        <dl>
          <dt>Starts</dt><dd>{time.format(new Date(item.starts_at))}</dd>
          <dt>Ends</dt><dd>{time.format(new Date(item.ends_at))}</dd>
          {item.venue && <><dt>Venue</dt><dd>{item.venue}</dd></>}
          {item.organiser && <><dt>Organiser</dt><dd>{item.organiser}</dd></>}
        </dl>
        {item.description && <p>{item.description}</p>}
      </article>}
    </PageShell>
  );
}
