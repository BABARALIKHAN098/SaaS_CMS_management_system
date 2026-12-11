export const COLOR_MODE_KEY = "portal-color-mode";

export const colorModeScript = `
try {
  const mode = localStorage.getItem(${JSON.stringify(COLOR_MODE_KEY)});
  if (mode === "light" || mode === "dark") document.documentElement.dataset.colorMode = mode;
} catch {}
`;
