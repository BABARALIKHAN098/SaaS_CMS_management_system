"use client";

import Link from "next/link";
import { useCallback, useState } from "react";
import { PageShell } from "../../components/page-shell";
import { BackLink, EmptyState, ErrorState, LoadingState, SessionExpiredState, usePageTitle } from "../../components/page-states";
import { useAuth } from "../../components/providers";
import { hasNoItems, useResource } from "../../components/use-resource";
import { createHelpTicket, getHelpTickets } from "../../lib/api/client";

export default function HelpDeskPage() {
  const auth = useAuth();
  const [page, setPage] = useState(1);
  const load = useCallback(() => getHelpTickets(page), [page]);
  const tickets = useResource(load, hasNoItems, false, auth.status === "signed-in");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  usePageTitle("Help Desk");

  if (auth.sessionExpired || tickets.status === "expired") return <PageShell><SessionExpiredState /></PageShell>;
  return <PageShell>
    <BackLink href="/dashboard">Back to dashboard</BackLink>
    <header className="page-heading"><h1>Help Desk</h1></header>
    <section className="panel">
      <h2>Open a ticket</h2>
      <form className="service-form" onSubmit={async (event) => {
        event.preventDefault();
        const form = event.currentTarget;
        const values = new FormData(form);
        setBusy(true);
        setMessage("");
        try {
          await createHelpTicket({
            category: String(values.get("category") ?? ""),
            subject: String(values.get("subject") ?? ""),
            description: String(values.get("description") ?? ""),
          });
          form.reset();
          setPage(1);
          tickets.retry();
          setMessage("Your ticket was created.");
        } catch {
          setMessage("The ticket could not be created. Check your entries or try again later.");
        } finally {
          setBusy(false);
        }
      }}>
        <label htmlFor="ticket-category">Category</label><input id="ticket-category" name="category" maxLength={80} required />
        <label htmlFor="ticket-subject">Subject</label><input id="ticket-subject" name="subject" maxLength={160} required />
        <label htmlFor="ticket-description">Description</label><textarea id="ticket-description" name="description" required maxLength={3000} rows={4} />
        <button disabled={busy} type="submit">Create ticket</button>
        {message && <p role="status">{message}</p>}
      </form>
    </section>
    <section className="panel">
      <h2>Your tickets</h2>
      {tickets.status === "loading" && <LoadingState />}
      {tickets.status === "error" && <ErrorState onRetry={tickets.retry} />}
      {tickets.status === "empty" && <EmptyState>You haven’t opened any tickets.</EmptyState>}
      {tickets.status === "success" && <ul>{tickets.data?.items.map((ticket) => <li key={ticket.id}>
        <Link href={"/help-desk/" + ticket.id}>{ticket.subject}</Link> · {ticket.status.replaceAll("_", " ")}
      </li>)}</ul>}
      {(page > 1 || tickets.data?.items.length === 20) && <nav className="pagination" aria-label="Help Desk pages">
        <button type="button" disabled={page === 1 || tickets.status === "loading"} onClick={() => { tickets.beginLoading(); setPage(page - 1); }}>Previous</button>
        <p>Page {page}</p>
        <button type="button" disabled={tickets.data?.items.length !== 20 || tickets.status === "loading"} onClick={() => { tickets.beginLoading(); setPage(page + 1); }}>Next</button>
      </nav>}
    </section>
  </PageShell>;
}
