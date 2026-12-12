"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { COLOR_MODE_KEY } from "../lib/color-mode";
import { getStudentPreferences, saveStudentTheme } from "../lib/api/client";

const preference = "(prefers-color-scheme: dark)";
const changeEvent = "portal-color-mode-change";
type Mode = "dark" | "light";

function subscribe(listener: () => void) {
  const query = window.matchMedia(preference);
  query.addEventListener("change", listener);
  window.addEventListener(changeEvent, listener);
  return () => {
    query.removeEventListener("change", listener);
    window.removeEventListener(changeEvent, listener);
  };
}

function isDark() {
  const mode = document.documentElement.dataset.colorMode;
  return mode ? mode === "dark" : window.matchMedia(preference).matches;
}

function applyMode(mode: Mode) {
  document.documentElement.dataset.colorMode = mode;
  try {
    window.localStorage.setItem(COLOR_MODE_KEY, mode);
  } catch {
    // The current page can still change appearance when storage is blocked.
  }
  window.dispatchEvent(new Event(changeEvent));
}

export function ColorModeToggle({ persist = false }: { persist?: boolean }) {
  const dark = useSyncExternalStore(subscribe, isDark, () => false);
  const changed = useRef(false);
  const [pending, setPending] = useState(false);
  const [saveFailed, setSaveFailed] = useState(false);

  useEffect(() => {
    if (!persist) return;
    let active = true;
    void getStudentPreferences().then(({ color_mode }) => {
      if (active && !changed.current && color_mode) applyMode(color_mode);
    }).catch(() => undefined);
    return () => { active = false; };
  }, [persist]);

  async function toggle() {
    const mode = isDark() ? "light" : "dark";
    changed.current = true;
    applyMode(mode);
    if (!persist) return;

    setPending(true);
    setSaveFailed(false);
    try {
      await saveStudentTheme(mode);
    } catch {
      setSaveFailed(true);
    } finally {
      setPending(false);
    }
  }

  return <>
    <button className="color-mode-toggle" type="button" aria-pressed={dark} disabled={pending} onClick={() => void toggle()}>Dark mode</button>
    {saveFailed && <span className="theme-save-message" role="status">Theme changed on this device only.</span>}
  </>;
}
