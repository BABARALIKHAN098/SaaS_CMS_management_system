import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { CourseTable, FacultyData } from "../app/faculty/shared";

vi.mock("../components/providers", () => ({
  useAuth: () => ({ status: "signed-in", faculty: true }),
}));

describe("faculty components", () => {
  it("renders an accessible course table and matching mobile cards", () => {
    render(<CourseTable title="Courses" columns={["Course","Room"]} rows={[{id:"1",cells:["Computing","Lab 12"]}]} />);
    expect(screen.getByRole("table",{name:"Courses"})).toBeInTheDocument();
    expect(screen.getAllByText("Lab 12")).toHaveLength(2);
  });

  it("supports loading and recovery after a request failure", async () => {
    const load=vi.fn().mockRejectedValueOnce(new Error()).mockResolvedValue("Available");
    render(<FacultyData load={load}>{value => <p>{String(value)}</p>}</FacultyData>);
    expect(screen.getByLabelText("Loading content")).toBeInTheDocument();
    (await screen.findByRole("button",{name:"Retry"})).click();
    expect(await screen.findByText("Available")).toBeInTheDocument();
  });
});
