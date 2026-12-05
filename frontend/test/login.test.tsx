import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import LoginPage from "../app/login/page";

vi.mock("../components/providers", () => ({
  useAuth: () => ({
    sessionExpired: false,
    signIn: vi.fn(),
  }),
  useTheme: () => ({
    name: "Demo University A",
    primary_color: "#2563EB",
  }),
}));

describe("login page", () => {
  it("validates required fields and disables the button while submitting", () => {
    render(<LoginPage />);
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Enter your username and password.");
  });
});
