"use client";

import { useCallback, useState } from "react";
import { BackLink, ErrorState, LoadingState, SessionExpiredState, usePageTitle } from "../../components/page-states";
import { PageShell } from "../../components/page-shell";
import { useAuth } from "../../components/providers";
import { useResource } from "../../components/use-resource";
import { MakeupSection, TimetableDayView, TimetableWeekView } from "../../components/timetable-content";
import { getMakeupClasses, getTimetableDay, getTimetableWeek } from "../../lib/api/client";

function toIsoDate(date: Date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

export default function TimetablePage() {
  usePageTitle("Class Timetable");
  const auth = useAuth();
  const [view, setView] = useState<"day" | "week">("day");
  const [date, setDate] = useState(() => toIsoDate(new Date()));
  const [makeupPage] = useState(1);
  const pageSize = 100;

  const weekLoad = useCallback(() => getTimetableWeek(), []);
  const dayLoad = useCallback(() => getTimetableDay(date), [date]);
  const makeupLoad = useCallback(() => getMakeupClasses({ page: makeupPage, pageSize }), [makeupPage]);
  const week = useResource(weekLoad, (result) => result.items.length === 0, false, auth.status === "signed-in" && view === "week");
  const day = useResource(dayLoad, (result) => result.items.length === 0, false, auth.status === "signed-in" && view === "day");
  const makeup = useResource(makeupLoad, (result) => result.items.length === 0, false, auth.status === "signed-in");

  const shiftDate = (amount: number) => {
    const next = new Date(`${date}T12:00:00`);
    next.setDate(next.getDate() + amount);
    setDate(toIsoDate(next));
  };

  if (auth.sessionExpired) {
    return <PageShell><SessionExpiredState /></PageShell>;
  }

  return (
    <PageShell>
      <BackLink href="/dashboard">Back to dashboard</BackLink>
      <header className="page-heading"><p className="eyebrow">Schedule</p><h1>Class Timetable</h1></header>

      {makeup.status === "loading" && <LoadingState label="Loading makeup classes" />}
      {makeup.status === "error" && <ErrorState onRetry={makeup.retry} />}
      {(makeup.status === "success" || makeup.status === "empty") && makeup.data && (
        <MakeupSection items={makeup.status === "empty" ? [] : makeup.data.items} timezone={makeup.data.timezone} />
      )}

      <div className="list-toolbar" role="group" aria-label="Timetable view">
        <label htmlFor="timetable-view">View</label>
        <select id="timetable-view" value={view} onChange={(event) => setView(event.target.value as "day" | "week")}>
          <option value="day">Day</option>
          <option value="week">Week</option>
        </select>
      </div>

      {view === "day" && (
        <>
          <div className="date-filters">
            <button type="button" onClick={() => shiftDate(-1)} aria-label="Previous day">Previous day</button>
            <label htmlFor="timetable-date">Date</label>
            <input id="timetable-date" type="date" value={date} onChange={(event) => setDate(event.target.value)} />
            <button type="button" onClick={() => shiftDate(1)} aria-label="Next day">Next day</button>
          </div>
          {day.status === "loading" && <LoadingState label="Loading day timetable" />}
          {day.status === "error" && <ErrorState onRetry={day.retry} />}
          {(day.status === "success" || day.status === "empty") && day.data && <TimetableDayView items={day.status === "empty" ? [] : day.data.items} timezone={day.data.timezone} />}
        </>
      )}

      {view === "week" && (
        <>
          {week.status === "loading" && <LoadingState label="Loading week timetable" />}
          {week.status === "error" && <ErrorState onRetry={week.retry} />}
          {(week.status === "success" || week.status === "empty") && week.data && <TimetableWeekView items={week.status === "empty" ? [] : week.data.items} timezone={week.data.timezone} />}
        </>
      )}
    </PageShell>
  );
}
