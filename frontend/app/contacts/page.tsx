"use client";

import { PageShell } from "../../components/page-shell";
import { BackLink, EmptyState, ErrorState, LoadingState, SessionExpiredState, usePageTitle } from "../../components/page-states";
import { useAuth } from "../../components/providers";
import { hasNoItems, useResource } from "../../components/use-resource";
import { getOfficeContacts } from "../../lib/api/client";

export default function ContactsPage() {
  const auth = useAuth();
  const contacts = useResource(getOfficeContacts, hasNoItems, false, auth.status === "signed-in");
  usePageTitle("Office Contacts");
  if (auth.sessionExpired || contacts.status === "expired") return <PageShell><SessionExpiredState /></PageShell>;
  return <PageShell>
    <BackLink href="/dashboard">Back to dashboard</BackLink>
    <header className="page-heading"><h1>Office Contacts</h1></header>
    {contacts.status === "loading" && <LoadingState />}
    {contacts.status === "error" && <ErrorState onRetry={contacts.retry} />}
    {contacts.status === "empty" && <EmptyState>No office contacts have been published.</EmptyState>}
    {contacts.status === "success" && <section className="panel-grid" aria-label="Campus offices">
      {contacts.data?.items.map((office) => <article className="panel" key={office.id}>
        <h2>{office.office_name}</h2><p>{office.role}</p>
        {office.phone && <p><a href={"tel:" + office.phone}>{office.phone}</a></p>}
        {office.email && <p><a href={"mailto:" + office.email}>{office.email}</a></p>}
        {office.hours && <p>{office.hours}</p>}
      </article>)}
    </section>}
  </PageShell>;
}
