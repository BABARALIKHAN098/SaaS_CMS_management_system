import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiClientError, getDashboard, setAccessToken } from "../lib/api/client";

afterEach(() => {
  vi.restoreAllMocks();
  setAccessToken(null);
});

describe("API client", () => {
  it("attaches the access token and maps API errors", async () => {
    setAccessToken("memory-only-token");
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        code: "forbidden",
        message: "Forbidden",
        request_id: "request-1",
      }), { status: 403, headers: { "Content-Type": "application/json" } }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(getDashboard()).rejects.toMatchObject({
      code: "forbidden",
      requestId: "request-1",
    });

    expect(fetchMock).toHaveBeenCalled();
    expect(fetchMock.mock.calls[0][1].headers.Authorization).toBe("Bearer memory-only-token");
  });

  it("never exposes a token through local or session storage", () => {
    setAccessToken("memory-only-token");
    expect(localStorage.getItem("access_token")).toBeNull();
    expect(sessionStorage.getItem("access_token")).toBeNull();
  });
});
