import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AttendancePanel, AtRiskPanel, CoursesPanel } from "../components/dashboard-panels";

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
});
