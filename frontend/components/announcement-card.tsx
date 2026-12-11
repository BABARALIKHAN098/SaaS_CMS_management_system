import type { components } from "../lib/api/schema";

export function AnnouncementCard({ item }: { item: components["schemas"]["AnnouncementItem"] }) {
  return (
    <article className="panel">
      <h2>{item.title}</h2>
      {item.pinned && <p>Pinned</p>}
      <p style={{ whiteSpace: "pre-wrap" }}>{item.body}</p>
    </article>
  );
}
