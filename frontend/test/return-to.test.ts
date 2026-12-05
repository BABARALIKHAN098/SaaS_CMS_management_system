import { describe, expect, it } from "vitest";
import { sanitizeReturnTo } from "../lib/return-to";

describe("sanitizeReturnTo", () => {
  const origin = "https://portal.example.test";

  it("accepts an internal path with query and fragment", () => {
    expect(sanitizeReturnTo("/courses/123?status=enrolled#details", origin))
      .toBe("/courses/123?status=enrolled#details");
  });

  it.each([
    "https://evil.example/steal",
    "//evil.example/steal",
    "/\\evil.example",
    "",
  ])("rejects unsafe return targets: %s", (candidate) => {
    expect(sanitizeReturnTo(candidate, origin)).toBe("/dashboard");
  });
});
