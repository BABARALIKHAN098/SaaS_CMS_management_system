import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import { AttendanceChart, GpaChart } from "../components/academic-charts";

afterEach(cleanup);

const course = {
  enrollment_id: "one", course_offering_id: "a", course_code: "CS101",
  course_title: "Algorithms", total_classes: 4, present: 2, late: 1, absent: 1,
  leave: 0, percent: 75, at_risk: false,
};

it("prioritizes risk and switches to a course at the minimum", () => {
  const items = [course, { ...course, enrollment_id: "two", course_code: "CS102", percent: 0, at_risk: true }];
  render(<AttendanceChart data={{ items, page: 1, total: 2, page_size: 10, minimum_percent: 75 }} />);
  expect(screen.getByText("0.0%")).toBeVisible();
  expect(screen.getByText("Below minimum")).toBeVisible();
  fireEvent.change(screen.getByRole("combobox"), { target: { value: "one" } });
  expect(screen.getByText("75.0%")).toBeVisible();
  expect(screen.getByText("Meets minimum")).toBeVisible();
});

it("keeps missing attendance separate from zero", () => {
  render(<AttendanceChart data={{ items: [{ ...course, percent: null }], page: 1, total: 1, page_size: 10, minimum_percent: 75 }} />);
  expect(screen.getByText("No countable classes")).toBeVisible();
  expect(screen.queryByText("0.0%")).toBeNull();
});

it("keeps a shared scale and distinguishes unpublished grades", () => {
  render(<GpaChart terms={[{ term_id: "t", name: "Spring", gpa: "0.00" }]}
    semesters={[{ semester_number: 1, gpa: "4.50" }, { semester_number: 2, gpa: null }]} />);
  expect(screen.getByText("0.00")).toBeVisible();
  expect(screen.getByText(/Chart range.*5/)).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: "Semester" }));
  expect(screen.getByText("4.50")).toBeVisible();
  expect(screen.getByText("No published results")).toBeVisible();
  expect(screen.getByRole("button", { name: "Semester" })).toHaveAttribute("aria-pressed", "true");
});

it("omits unavailable controls for empty history", () => {
  render(<GpaChart terms={[]} semesters={[]} />);
  expect(screen.getByText("No completed terms are available.")).toBeVisible();
  expect(screen.queryByRole("button")).toBeNull();
});
