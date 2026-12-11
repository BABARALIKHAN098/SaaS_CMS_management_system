"use client";

import { AnnouncementCard } from "../../components/announcement-card";
import { PageShell } from "../../components/page-shell";
import { BackLink, EmptyState, ErrorState, LoadingState, SessionExpiredState, usePageTitle } from "../../components/page-states";
import { useAuth } from "../../components/providers";
import { hasNoItems, useResource } from "../../components/use-resource";
import { getAnnouncements } from "../../lib/api/client";

export default function AnnouncementsPage() {
  const auth = useAuth();
  const notices = useResource(getAnnouncements, hasNoItems, false, auth.status === "signed-in");
  usePageTitle("Announcements");
  if (auth.sessionExpired || notices.status === "expired") return <PageShell><SessionExpiredState /></PageShell>;

  return (
    <PageShell>
      <BackLink href="/dashboard">Back to dashboard</BackLink>
      <header className="page-heading"><h1>Announcements</h1></header>
      {notices.status === "loading" && <LoadingState />}
      {notices.status === "error" && <ErrorState onRetry={notices.retry} />}
      {notices.status === "empty" && <EmptyState>No announcements are available.</EmptyState>}
      {notices.status === "success" && (
        <section className="panel-grid" aria-label="Campus announcements">
          {notices.data?.items.map((item) => <AnnouncementCard key={item.id} item={item} />)}
        </section>
      )}
    </PageShell>
  );
}
