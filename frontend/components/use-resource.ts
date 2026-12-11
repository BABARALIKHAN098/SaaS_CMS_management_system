"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiClientError } from "../lib/api/client";

export type ResourceStatus = "loading" | "success" | "empty" | "error" | "expired" | "not-found";
const neverEmpty = () => false;

export function hasNoItems<T extends { items: unknown[] }>(result: T) {
  return result.items.length === 0;
}

export function useResource<T>(
  load: () => Promise<T>,
  isEmpty: (data: T) => boolean = neverEmpty,
  notFoundOnValidation = false,
  enabled = true
) {
  const [data, setData] = useState<T | null>(null);
  const [status, setStatus] = useState<ResourceStatus>("loading");
  const [version, setVersion] = useState(0);

  useEffect(() => {
    if (!enabled) return;
    let active = true;
    load().then((result) => {
      if (!active) return;
      setData(result);
      setStatus(isEmpty(result) ? "empty" : "success");
    }).catch((error: unknown) => {
      if (!active) return;
      if (error instanceof ApiClientError && error.code === "unauthorized") setStatus("expired");
      else if (
        error instanceof ApiClientError &&
        (error.code === "not_found" || (notFoundOnValidation && error.code === "invalid_request"))
      ) setStatus("not-found");
      else setStatus("error");
    });
    return () => { active = false; };
  }, [enabled, isEmpty, load, notFoundOnValidation, version]);

  const retry = useCallback(() => {
    setStatus("loading");
    setVersion((current) => current + 1);
  }, []);
  const beginLoading = useCallback(() => setStatus("loading"), []);

  return { data, status, retry, beginLoading };
}
