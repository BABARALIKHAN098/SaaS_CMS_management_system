"use client";

import { StatusBadge } from "./status-badge";
import type { MakeupClassItem, TimetableDayItem, WeekTimetableItem } from "../lib/api/client";

export const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

export function ClassEntry({ item, timezone }: { item: WeekTimetableItem | TimetableDayItem; timezone: string }) {
  const makeup = "type" in item && item.type === "makeup";
  const cancelled = "status" in item && item.status === "cancelled";
  return (
    <article className="class-entry">
      <h2>{item.course_code} · {item.course_title}</h2>
      <p>{item.instructor_name}</p>
      <p>{item.start_time}–{item.end_time} · {item.room ?? "Room not assigned"}</p>
      {makeup && <p><StatusBadge>Makeup</StatusBadge> {cancelled && <StatusBadge tone="danger">Cancelled</StatusBadge>}</p>}
      {timezone && <p className="timezone-note">{timezone}</p>}
    </article>
  );
}

export function MakeupSection({ items, timezone }: { items: MakeupClassItem[]; timezone: string }) {
  return (
    <section className="panel makeup-section" aria-labelledby="makeup-heading">
      <h2 id="makeup-heading">Upcoming Makeup Classes</h2>
      {items.length === 0 ? <p>No upcoming makeup classes.</p> : (
        <ul>
          {items.map((item) => (
            <li key={`${item.course_code}-${item.class_date}-${item.start_time}`}>
              <strong>{item.course_code} · {item.course_title}</strong>
              <span>{item.class_date} · {item.start_time}–{item.end_time}</span>
              <span>{item.instructor_name} · {item.room ?? "Room not assigned"}</span>
              {item.reason && <span>{item.reason}</span>}
            </li>
          ))}
        </ul>
      )}
      <p className="timezone-note">{timezone}</p>
    </section>
  );
}

export function TimetableDayView({ items, timezone }: { items: TimetableDayItem[]; timezone: string }) {
  if (items.length === 0) return <section className="panel empty-state"><h2>Nothing here yet</h2><p>No classes are scheduled for this day.</p></section>;
  return <div className="class-list" aria-label="Day timetable">{items.map((item) => <ClassEntry key={`${item.course_offering_id}-${item.start_time}-${item.type}`} item={item} timezone={timezone} />)}</div>;
}

export function TimetableWeekView({ items, timezone }: { items: WeekTimetableItem[]; timezone: string }) {
  if (items.length === 0) return <section className="panel empty-state"><h2>Nothing here yet</h2><p>No weekly classes are scheduled.</p></section>;
  return (
    <div className="week-timetable">
      {WEEKDAYS.map((day, weekday) => {
        const dayItems = items.filter((item) => item.weekday === weekday).sort((a, b) => a.start_time.localeCompare(b.start_time));
        return (
          <section className="week-day" key={day}>
            <h2>{day}</h2>
            {dayItems.length === 0 ? <p>No classes</p> : dayItems.map((item) => <ClassEntry key={`${item.course_offering_id}-${item.start_time}`} item={item} timezone={timezone} />)}
          </section>
        );
      })}
    </div>
  );
}
