"use client";

import { useCallback, useState } from "react";
import { PageShell } from "../../components/page-shell";
import { BackLink, EmptyState, ErrorState, LoadingState, NotFoundState, SessionExpiredState, usePageTitle } from "../../components/page-states";
import { useAuth } from "../../components/providers";
import { hasNoItems, useResource } from "../../components/use-resource";
import { searchLibrary } from "../../lib/api/client";

export default function LibraryPage() {
  const auth = useAuth();
  const [term, setTerm] = useState("");
  const [request, setRequest] = useState({ query: "", page: 1 });
  const load = useCallback(() => searchLibrary(request.query, request.page), [request]);
  const catalog = useResource(load, hasNoItems, false, auth.status === "signed-in");
  usePageTitle("Library Search");
  if (auth.sessionExpired || catalog.status === "expired") return <PageShell><SessionExpiredState /></PageShell>;
  if (catalog.status === "not-found") return <PageShell><NotFoundState /></PageShell>;

  return <PageShell>
    <BackLink href="/dashboard">Back to dashboard</BackLink>
    <header className="page-heading"><h1>Library Search</h1></header>
    <form className="list-toolbar" onSubmit={(event) => {
      event.preventDefault();
      catalog.beginLoading();
      setRequest({ query: term.trim(), page: 1 });
    }}>
      <label htmlFor="library-search">Title, author, or ISBN</label>
      <input id="library-search" value={term} onChange={(event) => setTerm(event.target.value)} maxLength={100} />
      <button type="submit">Search</button>
    </form>
    {catalog.status === "loading" && <LoadingState />}
    {catalog.status === "error" && <ErrorState onRetry={catalog.retry} />}
    {catalog.status === "empty" && <EmptyState>No titles match your search.</EmptyState>}
    {catalog.status === "success" && <section className="panel-grid" aria-label="Library results">
      {catalog.data?.items.map((item) => <article className="panel" key={item.id}>
        <h2>{item.title}</h2><p>{item.author}</p><p className="badge">{item.availability}</p>
        {item.category && <p>Category {item.category}</p>}
        {item.isbn && <p>ISBN {item.isbn}</p>}
        {item.shelf_location && <p>Shelf {item.shelf_location}</p>}
      </article>)}
    </section>}
    {(request.page > 1 || catalog.data?.items.length === 20) && <nav className="pagination" aria-label="Library results pages">
      <button type="button" disabled={request.page === 1 || catalog.status === "loading"} onClick={() => {
        catalog.beginLoading();
        setRequest({ ...request, page: request.page - 1 });
      }}>Previous</button>
      <p>Page {request.page}</p>
      <button type="button" disabled={catalog.data?.items.length !== 20 || catalog.status === "loading"} onClick={() => {
        catalog.beginLoading();
        setRequest({ ...request, page: request.page + 1 });
      }}>Next</button>
    </nav>}
  </PageShell>;
}
