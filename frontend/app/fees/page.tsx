"use client";

import { useCallback, useState } from "react";
import { PageShell } from "../../components/page-shell";
import { BackLink, EmptyState, ErrorState, LoadingState, SessionExpiredState, usePageTitle } from "../../components/page-states";
import { useAuth } from "../../components/providers";
import { hasNoItems, useResource } from "../../components/use-resource";
import { getFeeLedger, getFeeSummary } from "../../lib/api/client";
import { formatFee } from "../../lib/fees";

const pageSize = 20;

export default function FeesPage() {
  const auth = useAuth();
  const enabled = auth.status === "signed-in";
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [filters, setFilters] = useState({ start: "", end: "", page: 1 });
  const summary = useResource(getFeeSummary, undefined, false, enabled);
  const load = useCallback(() => getFeeLedger({ ...filters, pageSize }), [filters]);
  const ledger = useResource(load, hasNoItems, false, enabled);
  usePageTitle("Fees and Ledger");

  if (auth.sessionExpired || summary.status === "expired" || ledger.status === "expired") {
    return <PageShell><SessionExpiredState /></PageShell>;
  }
  const current = ledger.status === "success" ? ledger.data : null;

  return (
    <PageShell>
      <BackLink href="/dashboard">Back to dashboard</BackLink>
      <header className="page-heading"><h1>Fees and Ledger</h1></header>
      {summary.status === "loading" && <LoadingState label="Loading balance" />}
      {summary.status === "error" && <ErrorState onRetry={summary.retry} />}
      {summary.status === "success" && summary.data && (
        <section className="panel" aria-labelledby="balance-heading">
          <h2 id="balance-heading">Current balance</h2>
          <p className="metric-value">{formatFee(summary.data.balance_minor, summary.data.currency)}</p>
          {summary.data.latest_entry_date && <p>Latest entry {summary.data.latest_entry_date}</p>}
        </section>
      )}
      <section className="panel" aria-labelledby="ledger-heading">
        <h2 id="ledger-heading">Account entries</h2>
        <form className="list-toolbar" onSubmit={(event) => {
          event.preventDefault();
          ledger.beginLoading();
          setFilters({ start, end, page: 1 });
        }}>
          <label htmlFor="ledger-start">From</label>
          <input id="ledger-start" type="date" value={start} max={end || undefined} onChange={(event) => setStart(event.target.value)} />
          <label htmlFor="ledger-end">To</label>
          <input id="ledger-end" type="date" value={end} min={start || undefined} onChange={(event) => setEnd(event.target.value)} />
          <button type="submit">Apply dates</button>
        </form>
        {ledger.status === "loading" && <LoadingState label="Loading entries" />}
        {ledger.status === "error" && <ErrorState onRetry={ledger.retry} />}
        {ledger.status === "empty" && <EmptyState>No account entries match these dates.</EmptyState>}
        {current && (
          <>
            <div className="responsive-table-wrap ledger-table">
              <table className="responsive-table" aria-label="Account entries">
                <thead><tr>
                  <th scope="col">Date</th><th scope="col">Description</th><th scope="col">Debit</th>
                  <th scope="col">Credit</th><th scope="col">Balance</th>
                </tr></thead>
                <tbody>{current.items.map((entry) => (
                  <tr key={entry.id}>
                    <td data-label="Date">{entry.entry_date}</td>
                    <td data-label="Description">{entry.description}</td>
                    <td data-label="Debit">{formatFee(entry.debit_minor, current.currency)}</td>
                    <td data-label="Credit">{formatFee(entry.credit_minor, current.currency)}</td>
                    <td data-label="Balance">{formatFee(entry.balance_minor, current.currency)}</td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
            {current.total > pageSize && (
              <nav className="pagination" aria-label="Ledger pagination">
                <button type="button" disabled={current.page === 1} onClick={() => {
                  ledger.beginLoading();
                  setFilters({ ...filters, page: current.page - 1 });
                }}>Previous</button>
                <span>Page {current.page} of {Math.ceil(current.total / pageSize)}</span>
                <button type="button" disabled={current.page * pageSize >= current.total} onClick={() => {
                  ledger.beginLoading();
                  setFilters({ ...filters, page: current.page + 1 });
                }}>Next</button>
              </nav>
            )}
          </>
        )}
      </section>
    </PageShell>
  );
}
