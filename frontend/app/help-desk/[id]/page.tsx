"use client";

import { useCallback, useState } from "react";
import { useParams } from "next/navigation";
import { PageShell } from "../../../components/page-shell";
import { BackLink, ErrorState, LoadingState, NotFoundState, SessionExpiredState, usePageTitle } from "../../../components/page-states";
import { useAuth } from "../../../components/providers";
import { useResource } from "../../../components/use-resource";
import { getHelpTicket, replyToHelpTicket } from "../../../lib/api/client";

export default function HelpTicketPage() {
  const { id } = useParams<{ id: string }>();
  const auth = useAuth();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const load = useCallback(() => getHelpTicket(id), [id]);
  const ticket = useResource(load, undefined, true, auth.status === "signed-in");
  usePageTitle(ticket.data?.subject ?? "Help Desk ticket");
  if (auth.sessionExpired || ticket.status === "expired") return <PageShell><SessionExpiredState /></PageShell>;
  const data = ticket.status === "success" ? ticket.data : null;

  return <PageShell>
    <BackLink href="/help-desk">Back to Help Desk</BackLink>
    {ticket.status === "loading" && <LoadingState />}
    {ticket.status === "error" && <ErrorState onRetry={ticket.retry} />}
    {ticket.status === "not-found" && <NotFoundState />}
    {data && <article className="panel">
      <h1>{data.subject}</h1>
      <p>{data.category} · {data.status.replaceAll("_", " ")}</p>
      <p style={{ whiteSpace: "pre-wrap" }}>{data.description}</p>
      <h2>Replies</h2>
      {data.messages.length === 0 && <p>No replies yet.</p>}
      <ul>{data.messages.map((reply) => <li key={reply.id}>
        <strong>{reply.author_type === "staff" ? "Help Desk" : "You"}</strong>
        <p style={{ whiteSpace: "pre-wrap" }}>{reply.body}</p>
      </li>)}</ul>
      {["open", "in_progress"].includes(data.status) && <form className="service-form" onSubmit={async (event) => {
        event.preventDefault();
        const form = event.currentTarget;
        const values = new FormData(form);
        setBusy(true);
        setMessage("");
        try {
          await replyToHelpTicket(id, String(values.get("reply") ?? ""));
          form.reset();
          ticket.retry();
        } catch {
          setMessage("The reply could not be saved.");
        } finally {
          setBusy(false);
        }
      }}>
        <label htmlFor="ticket-reply">Reply</label>
        <textarea id="ticket-reply" name="reply" maxLength={3000} required rows={4} />
        <button disabled={busy} type="submit">Send reply</button>
        {message && <p role="alert">{message}</p>}
      </form>}
    </article>}
  </PageShell>;
}
