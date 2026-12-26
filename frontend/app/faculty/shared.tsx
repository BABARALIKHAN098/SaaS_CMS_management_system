"use client";

import { type ReactNode } from "react";
import { ErrorState, LoadingState, NotFoundState, SessionExpiredState } from "../../components/page-states";
import { useAuth } from "../../components/providers";
import { useResource } from "../../components/use-resource";

export function FacultyData<T>({ load, children }: {
  load: () => Promise<T>;
  children: (data: T) => ReactNode;
}) {
  const auth = useAuth();
  const result = useResource(load, undefined, true, auth.status === "signed-in" && auth.faculty);
  if (result.status === "expired" || auth.sessionExpired) return <SessionExpiredState />;
  if (result.status === "not-found") return <NotFoundState href="/faculty/courses" />;
  if (result.status === "error") return <ErrorState onRetry={result.retry} />;
  if (!result.data) return <LoadingState />;
  return children(result.data);
}

export function CourseTable({ title, columns, rows }: {
  title: string; columns: string[]; rows: { id: string; cells: ReactNode[] }[];
}) {
  return <>
    <div className="responsive-table-wrap"><table className="responsive-table">
      <caption className="sr-only">{title}</caption>
      <thead><tr>{columns.map(label => <th scope="col" key={label}>{label}</th>)}</tr></thead>
      <tbody>{rows.map(row => <tr key={row.id}>{row.cells.map((cell, i) =>
        <td key={columns[i]}>{cell}</td>)}</tr>)}</tbody>
    </table></div>
    <div className="mobile-card-list">{rows.map(row => <article className="data-card" key={row.id}>
      <h2>{row.cells[0]}</h2><dl>{columns.slice(1).map((label, i) =>
        <div key={label}><dt>{label}</dt><dd>{row.cells[i+1]}</dd></div>)}</dl>
    </article>)}</div>
  </>;
}
