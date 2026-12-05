"use client";

import { useState, type FormEvent } from "react";

export function DateRangeFilter({ onApply }: { onApply: (fromDate: string, toDate: string) => void }) {
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const invalidRange = Boolean(fromDate && toDate && fromDate > toDate);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!invalidRange) onApply(fromDate, toDate);
  }

  return (
    <form className="date-filters" onSubmit={submit}>
      <label htmlFor="from-date">From date</label>
      <input id="from-date" type="date" value={fromDate} onChange={(event) => setFromDate(event.target.value)} />
      <label htmlFor="to-date">To date</label>
      <input id="to-date" type="date" value={toDate} onChange={(event) => setToDate(event.target.value)} />
      <button type="submit" disabled={invalidRange}>Apply dates</button>
      {invalidRange && <p className="form-error" role="alert">From date must be on or before the to date.</p>}
    </form>
  );
}
