import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";
import { AnnouncementCard } from "../components/announcement-card";

afterEach(cleanup);

test("renders announcement markup as literal text", () => {
  const body = "<script>fictional text</script>";
  const { container } = render(<AnnouncementCard item={{
    id: "fixture",
    title: "Campus notice",
    body,
    pinned: false,
    published_at: "2026-01-01T00:00:00Z",
  }} />);
  expect(screen.getByText(body)).toBeInTheDocument();
  expect(container.querySelector("script")).toBeNull();
});
