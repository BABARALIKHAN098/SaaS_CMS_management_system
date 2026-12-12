import type { Metadata } from "next";
import { headers } from "next/headers";
import type { ReactNode } from "react";
import "./tokens.css";
import "./globals.css";
import "./modules.css";
import { colorModeScript } from "../lib/color-mode";
import { AppProviders } from "../components/providers";

export const metadata: Metadata = {
  title: "Student Portal",
  description: "A fictional campus student portal.",
};

export default async function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  const nonce = process.env.NODE_ENV === "production" ? (await headers()).get("x-nonce") ?? undefined : undefined;
  return (
    <html lang="en" suppressHydrationWarning>
      <head><script nonce={nonce} dangerouslySetInnerHTML={{ __html: colorModeScript }} /></head>
      <body>
        <AppProviders>{children}</AppProviders>
      </body>
    </html>
  );
}
