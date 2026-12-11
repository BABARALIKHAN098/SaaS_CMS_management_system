import { afterEach, describe, expect, it, vi } from "vitest";
import {
  ApiClientError,
  getAccessToken,
  getDashboard,
  setAccessToken,
  silentRefresh,
} from "../lib/api/client";

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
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
    expect(new Headers(fetchMock.mock.calls[0][1].headers).get("Authorization"))
      .toBe("Bearer memory-only-token");
  });

  it("never exposes a token through local or session storage", () => {
    setAccessToken("memory-only-token");
    expect(localStorage.getItem("access_token")).toBeNull();
    expect(sessionStorage.getItem("access_token")).toBeNull();
  });

  it("shares one in-flight refresh across concurrent callers", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ access_token: "fresh-access-token" }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      })
    );
    vi.stubGlobal("fetch", fetchMock);

    const tokens = await Promise.all([silentRefresh(), silentRefresh()]);

    expect(fetchMock).toHaveBeenCalledOnce();
    expect(tokens).toEqual(["fresh-access-token", "fresh-access-token"]);
    expect(getAccessToken()).toBe("fresh-access-token");
  });
});
