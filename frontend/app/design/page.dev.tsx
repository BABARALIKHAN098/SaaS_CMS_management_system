"use client";

import { useEffect, useState } from "react";
import { DateRangeFilter } from "../../components/date-range-filter";
import { LoadingSkeleton, ProgressBar } from "../../components/dashboard-panels";
import { BackLink, EmptyState, ErrorState } from "../../components/page-states";
import { Pagination } from "../../components/student-content";
import { StatusBadge } from "../../components/status-badge";

export default function DesignGallery() {
  const [dark, setDark] = useState(false);
  const [message, setMessage] = useState("");
  const [page, setPage] = useState(1);

  useEffect(() => {
    const root = document.documentElement;
    const previous = root.dataset.colorMode;
    root.dataset.colorMode = dark ? "dark" : "light";
    return () => {
      if (previous === undefined) delete root.dataset.colorMode;
      else root.dataset.colorMode = previous;
    };
  }, [dark]);

  return (
    <main className={`page-content design-gallery ${dark ? "design-dark" : "design-light"}`}>
      <header className="page-heading">
        <h1 id="component-guide">Portal design guide</h1>
        <button type="button" className="button button-secondary" aria-pressed={dark} onClick={() => setDark(!dark)}>Dark preview</button>
      </header>
      <section className="panel">
        <h2>Buttons</h2>
        <div className="design-examples">{["primary", "secondary", "ghost", "danger"].map((variant) => (
          <div key={variant} className="design-examples">
            {["small", "standard", "large"].map((size) => <button key={size} className={`button button-${variant} button-${size}`}>{variant} {size}</button>)}
          </div>
        ))}</div>
        <div className="design-examples">
          <button className="button button-primary" disabled>Disabled</button>
          <button className="sign-in design-loading" aria-busy="true" disabled><span className="button-spinner" aria-hidden="true" />Saving</button>
        </div>
      </section>
      <section className="panel">
        <h2>Forms</h2>
        <DateRangeFilter onApply={() => setMessage("Date filter applied.")} />
        <div className="design-examples">
          <label>Student name <input defaultValue="Fictional Student" /></label>
          <label>Term <select><option>Fall term</option></select></label>
          <label><input type="checkbox" defaultChecked /> Remember selection</label>
          <label><input type="radio" name="view" defaultChecked /> Weekly view</label>
          <label>Unavailable field <input disabled /></label>
          <label>Required field <input aria-invalid="true" aria-describedby="gallery-error" /></label>
        </div>
        <p className="form-error" id="gallery-error"><span aria-hidden="true">⚠ </span>Enter a value to continue.</p>
      </section>
      <section className="panel">
        <h2>Attendance and assignment statuses</h2>
        <div className="design-examples">
          <StatusBadge tone="success">Present</StatusBadge><StatusBadge tone="danger">Absent</StatusBadge>
          <StatusBadge tone="warning">Late</StatusBadge><StatusBadge>Leave</StatusBadge>
          <StatusBadge tone="danger">At risk</StatusBadge><StatusBadge tone="warning">Pending</StatusBadge>
          <StatusBadge tone="success">Submitted</StatusBadge><StatusBadge tone="success">Graded</StatusBadge>
          <StatusBadge tone="danger">Expired</StatusBadge>
        </div>
        <ProgressBar value={68} threshold={75} label="Example attendance" />
        <p>68% attendance · 75% minimum</p>
      </section>
      <section className="panel">
        <h2>Table and card</h2>
        <div className="responsive-table-wrap">
          <table className="responsive-table">
            <caption>Example enrolled course</caption>
            <thead><tr><th scope="col">Course</th><th scope="col">Status</th></tr></thead>
            <tbody><tr><td>FIC 101</td><td><StatusBadge>Enrolled</StatusBadge></td></tr></tbody>
          </table>
        </div>
        <article className="data-card"><h3>FIC 101</h3><p>Fictional course</p></article>
      </section>
      <section className="panel">
        <h2>Navigation</h2>
        <BackLink href="#component-guide">Back to guide</BackLink>
        <Pagination page={page} pageSize={5} total={15} onPageChange={setPage} />
      </section>
      <section className="panel" aria-label="Loading example"><LoadingSkeleton /></section>
      <EmptyState>No fictional results match this filter.</EmptyState>
      <ErrorState onRetry={() => setMessage("Retry requested.")} />
      <p role="status">{message}</p>
    </main>
  );
}
