"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import {
  ApiClientError,
  deleteAssignmentSubmission,
  downloadAssignmentBrief,
  uploadAssignmentSubmission,
} from "../lib/api/client";
import { StatusBadge } from "./status-badge";
import type { AssignmentItem } from "../lib/api/generated";
import type { AssignmentPage, AssignmentStatus } from "../lib/api/client";
import { Pagination } from "./student-content";

const statusTone = { pending: "warning", submitted: "success", graded: "success", expired: "danger" } as const;

const statusLabels: Record<AssignmentStatus, string> = {
  pending: "Pending",
  submitted: "Submitted",
  graded: "Graded",
  expired: "Expired",
};

function formatAssignmentDate(value: string, timezone: string) {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeZone: timezone,
  }).format(new Date(value));
}

function Deadline({ item }: { item: AssignmentItem }) {
  if (item.days_left === null) return <span>Expired</span>;
  return <span>{item.days_left} {item.days_left === 1 ? "day" : "days"} left</span>;
}

function BriefAction({ item }: { item: AssignmentItem }) {
  const [error, setError] = useState("");
  if (!item.brief_available) return <p>No brief attached</p>;
  return (
    <div>
      <button
        className="text-button"
        type="button"
        onClick={() => {
          setError("");
          void downloadAssignmentBrief(item.id).catch(() => setError("The brief could not be downloaded."));
        }}
      >
        Download assignment brief (PDF)
      </button>
      {error && <p role="alert">{error}</p>}
    </div>
  );
}

export function AssignmentCollection({
  result,
  page,
  pageSize,
  onPageChange,
}: {
  result: AssignmentPage;
  page: number;
  pageSize: number;
  onPageChange: (page: number) => void;
}) {
  return (
    <>
      <p className="assignment-notice" role="note">
        Submissions close at the deadline. Late submissions are not accepted.
      </p>
      <p className="result-count" aria-live="polite">{result.total} assignments</p>
      <div className="assignment-grid">
        {result.items.map((item) => (
          <article className="assignment-card" key={item.id}>
            <div className="assignment-card-heading">
              <p className="eyebrow">{item.course_code} · {item.course_title}</p>
              <StatusBadge tone={statusTone[item.status]}>{statusLabels[item.status]}</StatusBadge>
            </div>
            <h2><Link href={`/assignments/${encodeURIComponent(item.id)}`}>{item.title}</Link></h2>
            <dl>
              <div><dt>Type</dt><dd>{item.assignment_type}</dd></div>
              <div><dt>Total marks</dt><dd>{item.total_marks}</dd></div>
              <div><dt>Starts</dt><dd>{formatAssignmentDate(item.starts_at, item.timezone)}</dd></div>
              <div><dt>Deadline</dt><dd>{formatAssignmentDate(item.deadline_at, item.timezone)}</dd></div>
              <div><dt>Time remaining</dt><dd><Deadline item={item} /></dd></div>
              <div><dt>Submission</dt><dd>{statusLabels[item.status]}</dd></div>
            </dl>
            <BriefAction item={item} />
            <Link className="assignment-action" href={`/assignments/${encodeURIComponent(item.id)}`}>
              {item.submission_open ? "Submit assignment" : "View assignment"}
            </Link>
          </article>
        ))}
      </div>
      <Pagination page={page} pageSize={pageSize} total={result.total} onPageChange={onPageChange} />
    </>
  );
}

export function AssignmentDetailContent({
  item,
  onRefresh,
}: {
  item: AssignmentItem;
  onRefresh: () => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) {
      setError("Choose a PDF file to submit.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await uploadAssignmentSubmission(item.id, file);
      setFile(null);
      onRefresh();
    } catch (cause) {
      const code = cause instanceof ApiClientError ? cause.code : "";
      setError(code === "submission_too_large"
        ? "This file exceeds the university upload limit."
        : "The PDF could not be submitted. Check that it is a valid, unencrypted PDF.");
    } finally {
      setBusy(false);
    }
  }

  async function removeSubmission() {
    setBusy(true);
    setError("");
    try {
      await deleteAssignmentSubmission(item.id);
      onRefresh();
    } catch {
      setError("The submission could not be deleted. It may be graded or past the deadline.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel detail-card assignment-detail">
      <p className="eyebrow">{item.course_code} · {item.course_title}</p>
      <h1>{item.title}</h1>
      <p aria-label="Assignment status"><StatusBadge tone={statusTone[item.status]}>{statusLabels[item.status]}</StatusBadge></p>
      <dl>
        <div><dt>Type</dt><dd>{item.assignment_type}</dd></div>
        <div><dt>Total marks</dt><dd>{item.total_marks}</dd></div>
        <div><dt>Starts</dt><dd>{formatAssignmentDate(item.starts_at, item.timezone)}</dd></div>
        <div><dt>Deadline</dt><dd>{formatAssignmentDate(item.deadline_at, item.timezone)}</dd></div>
        <div><dt>Time remaining</dt><dd><Deadline item={item} /></dd></div>
      </dl>
      <h2>Instructions</h2>
      <p>{item.description || "No additional instructions provided."}</p>
      <BriefAction item={item} />
      {item.submission_file_name && (
        <p>Current submission: <strong>{item.submission_file_name}</strong></p>
      )}
      {item.status === "graded" && (
        <div><p>Submission graded.</p>
          {item.marks_obtained != null && <p>Marks earned <strong>{item.marks_obtained} / {item.total_marks}</strong></p>}
          {item.feedback && <p style={{whiteSpace:"pre-wrap"}}>Feedback {item.feedback}</p>}</div>
      )}
      {item.can_delete_submission && (
        <button className="retry" type="button" disabled={busy} onClick={() => void removeSubmission()}>
          Delete current submission
        </button>
      )}
      {item.submission_open && (
        <form className="assignment-upload" onSubmit={(event) => void submit(event)}>
          <label htmlFor="assignment-pdf">Upload PDF</label>
          <input
            id="assignment-pdf"
            type="file"
            accept=".pdf,application/pdf"
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          />
          <p>Only PDF files are accepted. The server verifies the file contents.</p>
          <button className="sign-in" type="submit" disabled={busy}>
            {busy ? "Submitting…" : "Submit PDF"}
          </button>
        </form>
      )}
      {item.status === "expired" && <p className="assignment-notice">This assignment is expired. Submissions are closed.</p>}
      {error && <p className="form-error" role="alert">{error}</p>}
    </section>
  );
}
