import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./tokens.css";
import "./globals.css";
import { colorModeScript } from "../lib/color-mode";
import { AppProviders } from "../components/providers";

export const metadata: Metadata = {
  title: "Student Portal",
  description: "A fictional campus student portal.",
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: colorModeScript }} /></head>
      <body>
        <AppProviders>{children}</AppProviders>
      </body>
    </html>
  );
}
