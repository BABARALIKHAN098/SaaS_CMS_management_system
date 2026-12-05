import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AttendancePanel, AtRiskPanel, CoursesPanel, MakeupPanel } from "../components/dashboard-panels";

afterEach(cleanup);

describe("dashboard panels", () => {
  it("shows the null attendance dash explanation", () => {
    render(<AttendancePanel data={{ overall_attendance_percent: null } as never} status="success" onRetry={vi.fn()} />);
    expect(screen.getByLabelText("Attendance unavailable")).toHaveTextContent("—");
    expect(screen.getByText("No countable classes have been recorded."));
  });

  it("shows loading and error states with retry", () => {
    const retry = vi.fn();
    render(<CoursesPanel data={null} status="error" onRetry={retry} />);
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(retry).toHaveBeenCalledOnce();
  });

  it("shows an empty at-risk state", () => {
    render(<AtRiskPanel data={{ at_risk_courses: [] } as never} status="success" onRetry={vi.fn()} />);
    expect(screen.getByText("No courses are below the attendance threshold."));
  });
  it("shows makeup states and a timetable link", () => {
    const retry = vi.fn();
    const { rerender } = render(<MakeupPanel data={null} status="loading" onRetry={retry} />);
    expect(screen.getByLabelText("Loading")).toBeInTheDocument();
    rerender(<MakeupPanel data={{ timezone: "UTC", items: [], page: 1, page_size: 3, total: 0 }} status="empty" onRetry={retry} />);
    expect(screen.getByText("No upcoming makeup classes.")).toBeInTheDocument();
    rerender(<MakeupPanel data={null} status="error" onRetry={retry} />);
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(retry).toHaveBeenCalledOnce();
    rerender(<MakeupPanel data={null} status="expired" onRetry={retry} />);
    expect(screen.getByText(/session expired/i)).toBeInTheDocument();
  });
});
