import Link from "next/link";
import type { Meeting } from "../../../lib/api/client";

export const labels = {
  open: "Not taken", not_started: "Not started", submitted: "Submitted",
  locked: "Locked", auto_absent: "Marked absent automatically",
  cancelled: "Cancelled", holiday: "Holiday",
};

export function MeetingList({ items }: { items: Meeting[] }) {
  return <div className="roll-list">{items.map(item => {
    const action = !item.can_edit ? "View roster" : item.status === "open" ? "Take attendance" :
      item.status === "auto_absent" ? "Review attendance" : "Edit attendance";
    return <article key={item.session_key} className="panel roll-meeting">
      <div className="roll-time"><strong>{item.start_time.slice(0,5)} – {item.end_time.slice(0,5)}</strong>
        <time dateTime={item.class_date}>{item.class_date}</time></div>
      <div><h2>{item.code} · {item.title}</h2>
        <span>Section {item.section} · {item.room ?? "Room pending"} · {item.kind === "regular" ? "Regular" : "Makeup"}</span>
      </div>
      <span className={"roll-state " + item.status}>{labels[item.status]}</span>
      {item.status !== "cancelled" && item.status !== "holiday" &&
        <Link className="button button-secondary" href={"/faculty/attendance/" + item.session_key}>
          {action}<span className="sr-only"> for {item.code} at {item.start_time.slice(0,5)}</span>
        </Link>}
    </article>;
  })}</div>;
}
