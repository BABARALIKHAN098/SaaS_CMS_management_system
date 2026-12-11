import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  AssignmentCollection,
  AssignmentDetailContent,
} from "../components/assignments-content";
import { setAccessToken } from "../lib/api/client";
import type { AssignmentItem } from "../lib/api/generated";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  setAccessToken(null);
});

const assignment: AssignmentItem = {
  id: "assignment-1",
  course_code: "FIC101",
  course_title: "Fictional Course",
  title: "Fictional research brief",
  description: "Use only fictional case details.",
  assignment_type: "assignment",
  total_marks: 25,
  starts_at: "2026-12-01T00:00:00Z",
  deadline_at: "2026-12-20T00:00:00Z",
  timezone: "UTC",
  days_left: 14,
  availability: "Available to enrolled students",
  brief_available: false,
  status: "pending",
  submission_file_name: null,
  submission_open: true,
  can_delete_submission: false,
};

describe("assignment pages", () => {
  it("shows assignment cards, missing brief text, status, and deadline", () => {
    render(
      <AssignmentCollection
        result={{ items: [{ ...assignment, days_left: null, status: "expired" }], page: 1, page_size: 12, total: 1 }}
        page={1}
        pageSize={12}
        onPageChange={vi.fn()}
      />,
    );
    expect(screen.getByRole("heading", { name: "Fictional research brief" })).toBeInTheDocument();
    expect(screen.getAllByText("Expired").length).toBeGreaterThan(0);
    expect(screen.getByText("No brief attached")).toBeInTheDocument();
    expect(screen.getByText(/Late submissions are not accepted/)).toBeInTheDocument();
  });

  it("uploads a PDF without overriding the browser multipart content type", async () => {
    setAccessToken("test-token");
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({
        status: "submitted",
        file_name: "fictional.pdf",
        file_size: 128,
        submitted_at: "2026-12-06T10:00:00Z",
      }), { status: 201, headers: { "Content-Type": "application/json" } }),
    );
    vi.stubGlobal("fetch", fetchMock);
    const refresh = vi.fn();
    render(<AssignmentDetailContent item={assignment} onRefresh={refresh} />);

    fireEvent.change(screen.getByLabelText("Upload PDF"), {
      target: { files: [new File(["%PDF-1.7"], "fictional.pdf", { type: "application/pdf" })] },
    });
    fireEvent.click(screen.getByRole("button", { name: "Submit PDF" }));

    await waitFor(() => expect(refresh).toHaveBeenCalledOnce());
    const headers = new Headers(fetchMock.mock.calls[0][1].headers);
    expect(headers.get("Authorization")).toBe("Bearer test-token");
    expect(headers.has("Content-Type")).toBe(false);
    expect(fetchMock.mock.calls[0][1].body).toBeInstanceOf(FormData);
  });
});
