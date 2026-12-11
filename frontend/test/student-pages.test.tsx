import { cleanup, fireEvent, render, renderHook, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { DateRangeFilter } from "../components/date-range-filter";
import { useResource } from "../components/use-resource";
import { EmptyState, ErrorState, LoadingState, NotFoundState, SessionExpiredState } from "../components/page-states";
import {
  AttendanceCollection,
  AttendanceRecordCollection,
  CourseDetailContent,
  EnrollmentCollection,
  ProfileContent,
  formatDate,
} from "../components/student-content";
import type { AttendanceSummaryItem, EnrollmentPage, MeProfile } from "../lib/api/generated";
import { TimetableDayView, TimetableWeekView, MakeupSection } from "../components/timetable-content";
import { ExamCollection } from "../components/exams-content";

afterEach(cleanup);

const enrollmentPage: EnrollmentPage = {
  items: [{
    id: "enrollment-1",
    status: "enrolled",
    course_code: "FIC101",
    course_title: "Fictional Course",
    credit_hours: 3,
    section: "A",
    instructor_name: "Fictional Instructor",
    room: "Fictional Room",
    term_name: "Fictional Term",
  }],
  page: 1,
  page_size: 2,
  total: 3,
};

const attendanceItem: AttendanceSummaryItem = {
  enrollment_id: "enrollment-1",
  course_offering_id: "offering-1",
  course_code: "FIC101",
  course_title: "Fictional Course",
  total_classes: 10,
  present: 6,
  late: 1,
  absent: 3,
  leave: 2,
  percent: 70,
  at_risk: true,
};

const profile: MeProfile = {
  full_name: "Fictional Student",
  registration_number: "A-FIC-001",
  email: "student@example.invalid",
  phone: null,
  program_name: "Fictional Program",
  department_name: "Fictional Department",
  current_term_name: "Fictional Term",
  status: "active",
  timezone: "America/Chicago",
};

describe("student page content", () => {
  it("renders day and week timetable views, makeup, cancelled, and empty states", () => {
    const regular = {
      course_code: "FIC101",
      course_title: "Fictional Course",
      instructor_name: "Fictional Instructor",
      weekday: 0,
      start_time: "09:00:00",
      end_time: "10:00:00",
      room: "Room 101",
      course_offering_id: "offering-1",
      type: "regular" as const,
      status: null,
    };
    const makeup = { ...regular, type: "makeup" as const, status: "cancelled" as const };
    const { rerender } = render(<TimetableDayView items={[regular, makeup]} timezone="UTC" />);
    expect(screen.getAllByText("Makeup").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Cancelled").length).toBeGreaterThan(0);
    rerender(<TimetableWeekView items={[regular]} timezone="UTC" />);
    expect(screen.getByRole("heading", { name: "Monday" })).toBeInTheDocument();
    rerender(<TimetableDayView items={[]} timezone="UTC" />);
    expect(screen.getByText("No classes are scheduled for this day.")).toBeInTheDocument();
  });

  it("renders the makeup section and the exams table and cards", () => {
    render(<MakeupSection items={[{
      course_code: "FIC101",
      course_title: "Fictional Course",
      instructor_name: "Fictional Instructor",
      class_date: "2026-12-10",
      start_time: "10:00:00",
      end_time: "11:00:00",
      room: "Room 101",
      reason: "Rescheduled",
    }]} timezone="UTC" />);
    expect(screen.getByRole("heading", { name: "Upcoming Makeup Classes" })).toBeInTheDocument();
    expect(screen.getByText("Rescheduled")).toBeInTheDocument();

    render(<ExamCollection items={[{
      course_code: "FIC101",
      course_title: "Fictional Course",
      exam_type: "mid_term",
      exam_date: "2026-12-20",
      start_time: "09:00:00",
      end_time: "11:00:00",
      room: "Exam Hall",
    }]} timezone="UTC" />);
    expect(screen.getByRole("table", { name: "Exam datesheet" })).toBeInTheDocument();
    expect(screen.getByLabelText("Exam cards")).toHaveTextContent("FIC101");
  });
  it("renders enrollment table, mobile cards, status filter, row link and pagination", () => {
    const changeStatus = vi.fn();
    const changePage = vi.fn();
    render(<EnrollmentCollection result={enrollmentPage} statusFilter="enrolled" onStatusChange={changeStatus} page={1} pageSize={2} onPageChange={changePage} />);
    expect(screen.getByRole("table", { name: "Enrolled courses" })).toBeInTheDocument();
    expect(screen.getByLabelText("Course cards")).toHaveTextContent("Fictional Instructor");
    expect(screen.getAllByRole("link", { name: /FIC101/ }).length).toBeGreaterThan(0);
    fireEvent.change(screen.getByLabelText("Status"), { target: { value: "completed" } });
    expect(changeStatus).toHaveBeenCalledOnce();
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    expect(changePage).toHaveBeenCalledWith(2);
  });

  it("shows detail metadata and clearly unavailable course panels", () => {
    render(<CourseDetailContent item={{
      ...enrollmentPage.items[0],
      enrolled_at: "2026-01-01T00:00:00Z",
      description: "Fictional course description",
      schedule_note: "Fictional schedule",
    }} />);
    expect(screen.getAllByRole("heading", { name: /FIC101/ }).length).toBeGreaterThan(0);
    expect(screen.getByText("Syllabus")).toBeInTheDocument();
    expect(screen.getByText("Course Contents")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Online Classes" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /attendance/i })).toHaveAttribute("href", "/attendance/enrollment-1");
  });

  it("renders attendance risk labels, null values, and a readable empty collection", () => {
    const noClasses = { ...attendanceItem, enrollment_id: "enrollment-2", percent: null, at_risk: false, total_classes: 0 };
    render(<AttendanceCollection items={[attendanceItem, noClasses]} page={1} pageSize={10} total={2} onPageChange={vi.fn()} />);
    expect(screen.getAllByText("Warning: below minimum").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Not enough classes recorded yet").length).toBeGreaterThan(0);
    expect(screen.getByRole("table", { name: "Course attendance summaries" })).toBeInTheDocument();
  });

  it("renders attendance statuses as text with symbols and preserves date in tenant timezone", () => {
    render(<AttendanceRecordCollection items={[{ class_date: "2026-04-01", status: "late", remarks: null }]} timezone="America/Los_Angeles" />);
    expect(screen.getAllByText("late").length).toBeGreaterThan(0);
    expect(formatDate("2026-04-01", "Pacific/Kiritimati")).toContain("Apr 1, 2026");
  });

  it("renders profile fallback dashes for missing values", () => {
    render(<ProfileContent profile={profile} />);
    expect(screen.getByText("Personal details")).toBeInTheDocument();
    expect(screen.getByText("Academic details")).toBeInTheDocument();
    expect(screen.getAllByText("—").length).toBeGreaterThan(0);
    expect(screen.queryByText("date_of_birth")).not.toBeInTheDocument();
  });

  it("uses the same friendly not-found state for inaccessible IDs", () => {
    render(<NotFoundState />);
    expect(screen.getByRole("heading", { name: "We could not find that page" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Back to courses" })).toHaveAttribute("href", "/courses");
  });

  it("renders the shared loading, empty, retryable error, and session-expired states", () => {
    const retry = vi.fn();
    const { rerender } = render(<LoadingState />);
    expect(screen.getByLabelText("Loading content")).toBeInTheDocument();
    rerender(<EmptyState>No courses are enrolled this term.</EmptyState>);
    expect(screen.getByRole("heading", { name: "Nothing here yet" })).toBeInTheDocument();
    rerender(<ErrorState onRetry={retry} />);
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(retry).toHaveBeenCalledOnce();
    rerender(<SessionExpiredState />);
    expect(screen.getByRole("heading", { name: "Your session expired" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Sign in" })).toHaveAttribute("href", "/login");
  });

  it("does not fetch protected resources until authentication is ready", async () => {
    const load = vi.fn().mockResolvedValue({ value: "private" });
    const { result, rerender } = renderHook(
      ({ enabled }) => useResource(load, undefined, false, enabled),
      { initialProps: { enabled: false } }
    );
    expect(result.current.status).toBe("loading");
    expect(load).not.toHaveBeenCalled();
    rerender({ enabled: true });
    await waitFor(() => expect(result.current.status).toBe("success"));
    expect(load).toHaveBeenCalledOnce();
  });

  it("rejects an invalid date range without calling the endpoint callback", () => {
    const onApply = vi.fn();
    render(<DateRangeFilter onApply={onApply} />);
    fireEvent.change(screen.getByLabelText("From date"), { target: { value: "2026-04-10" } });
    fireEvent.change(screen.getByLabelText("To date"), { target: { value: "2026-04-01" } });
    expect(screen.getByRole("alert")).toHaveTextContent("From date must be on or before the to date.");
    fireEvent.submit(screen.getByRole("button", { name: "Apply dates" }).closest("form")!);
    expect(onApply).not.toHaveBeenCalled();
    fireEvent.change(screen.getByLabelText("From date"), { target: { value: "2026-03-01" } });
    fireEvent.submit(screen.getByRole("button", { name: "Apply dates" }).closest("form")!);
    expect(onApply).toHaveBeenCalledWith("2026-03-01", "2026-04-01");
  });
});
