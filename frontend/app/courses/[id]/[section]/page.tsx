"use client";

import { useCallback, useState } from "react";
import { useParams } from "next/navigation";
import { PageShell } from "../../../../components/page-shell";
import { BackLink, EmptyState, ErrorState, LoadingState, NotFoundState, SessionExpiredState, usePageTitle } from "../../../../components/page-states";
import { useAuth } from "../../../../components/providers";
import { useResource } from "../../../../components/use-resource";
import { downloadCourseMaterial, getCourseContents, getCourseSyllabus, getOnlineClasses } from "../../../../lib/api/client";
import type { components } from "../../../../lib/api/schema";

const titles = {
  syllabus: "Syllabus",
  contents: "Course Contents",
  "online-classes": "Online Classes",
} as const;

type Section = keyof typeof titles;
type Material = components["schemas"]["MaterialItem"];
type Content =
  | { section: "syllabus"; data: components["schemas"]["SyllabusResponse"] }
  | { section: "contents"; data: components["schemas"]["MaterialList"] }
  | { section: "online-classes"; data: components["schemas"]["SessionList"] };

function MaterialFolder({ items, parent, parents, download }: {
  items: Material[];
  parent: string | null;
  parents: ReadonlySet<string>;
  download: (item: Material) => void;
}) {
  const children = items.filter((item) => item.parent_id === parent && !parents.has(item.id));
  return children.length > 0 && <ul>{children.map((item) => (
    <li key={item.id}>
      {item.kind === "folder" && <details>
        <summary>{item.title}</summary>
        <MaterialFolder items={items} parent={item.id} parents={new Set([...parents, item.id])} download={download} />
      </details>}
      {item.kind === "link" && (item.url ? (
        <a href={item.url} target="_blank" rel="noopener noreferrer">{item.title}</a>
      ) : <span>{item.title} · Link unavailable</span>)}
      {item.kind === "pdf" && <button type="button" onClick={() => download(item)}>Download {item.title} (PDF)</button>}
    </li>
  ))}</ul>;
}

export default function CourseResourcesPage() {
  const { id, section: slug } = useParams<{ id: string; section: string }>();
  const section = Object.hasOwn(titles, slug) ? slug as Section : null;
  const auth = useAuth();
  const [downloadError, setDownloadError] = useState(false);
  const load = useCallback(async (): Promise<Content> => {
    if (section === "syllabus") return { section, data: await getCourseSyllabus(id) };
    if (section === "contents") return { section, data: await getCourseContents(id) };
    return { section: "online-classes", data: await getOnlineClasses(id) };
  }, [id, section]);
  const resource = useResource(load, undefined, true, section !== null && auth.status === "signed-in");
  const title = section ? titles[section] : "Course resources";
  usePageTitle(title);

  if (auth.sessionExpired || resource.status === "expired") return <PageShell><SessionExpiredState /></PageShell>;
  if (!section || resource.status === "not-found") return <PageShell><NotFoundState /></PageShell>;
  const content = resource.status === "success" && resource.data?.section === section ? resource.data : null;
  const date = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short", timeZone: auth.profile?.timezone ?? "UTC" });

  return <PageShell>
    <BackLink href={"/courses/" + id}>Back to course</BackLink>
    <header className="page-heading"><h1>{title}</h1></header>
    {resource.status === "loading" && <LoadingState />}
    {resource.status === "error" && <ErrorState onRetry={resource.retry} />}
    {content?.section === "syllabus" && (content.data.syllabus ? <article className="panel">
      <h2>Overview</h2><p>{content.data.syllabus.overview}</p>
      <h2>Learning outcomes</h2><p>{content.data.syllabus.outcomes}</p>
      <h2>Grading</h2><p>{content.data.syllabus.grading}</p>
    </article> : <EmptyState>The syllabus has not been posted.</EmptyState>)}
    {content?.section === "contents" && (content.data.items.length ? <section className="panel" aria-label="Course materials">
      <MaterialFolder items={content.data.items} parent={null} parents={new Set()} download={(item) => {
        setDownloadError(false);
        void downloadCourseMaterial(id, item.id, item.title + ".pdf").catch(() => setDownloadError(true));
      }} />
      {downloadError && <p role="alert">The material could not be downloaded.</p>}
    </section> : <EmptyState>No materials have been posted.</EmptyState>)}
    {content?.section === "online-classes" && (content.data.items.length ? <section className="panel-grid" aria-label="Online sessions">
      {content.data.items.map((item) => <article className="panel" key={item.url + item.starts_at}>
        <h2>{item.title}</h2><p>{date.format(new Date(item.starts_at))}</p>
        <a href={item.url} target="_blank" rel="noopener noreferrer">Open meeting link</a>
      </article>)}
    </section> : <EmptyState>No online sessions have been posted.</EmptyState>)}
  </PageShell>;
}
