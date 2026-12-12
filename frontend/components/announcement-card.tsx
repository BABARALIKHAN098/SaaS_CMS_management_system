import type { components } from "../lib/api/schema";

export function AnnouncementCard({ item }: { item: components["schemas"]["AnnouncementItem"] }) {
  return (
    <article className="panel">
      <h2>{item.title}</h2>
      {item.pinned && <span className="badge">Pinned</span>}
      <time dateTime={item.published_at}>{new Date(item.published_at).toLocaleDateString("en-GB", { dateStyle: "medium" })}</time>
      <p style={{ whiteSpace: "pre-wrap" }}>{item.body}</p>
    </article>
  );
}
