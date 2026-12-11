"use client";

import { useSyncExternalStore } from "react";
import { COLOR_MODE_KEY } from "../lib/color-mode";

const preference = "(prefers-color-scheme: dark)";
const changeEvent = "portal-color-mode-change";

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

export function ColorModeToggle() {
  const dark = useSyncExternalStore(subscribe, isDark, () => false);

  function toggle() {
    const mode = isDark() ? "light" : "dark";
    document.documentElement.dataset.colorMode = mode;
    try {
      window.localStorage.setItem(COLOR_MODE_KEY, mode);
    } catch {
      // The current page can still change appearance when storage is blocked.
    }
    window.dispatchEvent(new Event(changeEvent));
  }

  return <button className="color-mode-toggle" type="button" aria-pressed={dark} onClick={toggle}>Dark mode</button>;
}
