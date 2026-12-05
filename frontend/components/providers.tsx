"use client";

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import type { PublicTenantBranding } from "../lib/api/generated";
import {
  getPublicBranding,
  getTheme,
  login,
  logout,
  silentRefresh,
} from "../lib/api/client";
import { getTenantSlug } from "../lib/tenant";

type AuthStatus = "signed-out" | "loading" | "signed-in";
type AuthContextValue = {
  status: AuthStatus;
  sessionExpired: boolean;
  signIn: (username: string, password: string) => Promise<{ profile: { full_name: string; registration_number: string; tenant_name: string } }>;
  signOut: () => Promise<void>;
  clearSessionExpired: () => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);
const ThemeContext = createContext<PublicTenantBranding | null>(null);

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used within AppProviders");
  return value;
}

export function useTheme() {
  return useContext(ThemeContext);
}

export function AppProviders({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const slug = getTenantSlug();
  const [status, setStatus] = useState<AuthStatus>("loading");
  const [sessionExpired, setSessionExpired] = useState(false);
  const [theme, setTheme] = useState<PublicTenantBranding>({
    name: slug === "demo-b" ? "Demo University B" : "Demo University A",
    logo_url: null,
    primary_color: slug === "demo-b" ? "#16A34A" : "#2563EB",
    login_background_url: null,
  });

  useEffect(() => {
    document.documentElement.style.setProperty("--theme", theme.primary_color);
  }, [theme.primary_color]);

  useEffect(() => {
    function onSessionExpired() {
      setSessionExpired(true);
      setStatus("signed-out");
      router.replace("/login");
    }
    window.addEventListener("session-expired", onSessionExpired);
    return () => window.removeEventListener("session-expired", onSessionExpired);
  }, [router]);

  useEffect(() => {
    let active = true;
    getPublicBranding(slug).then((branding) => {
      if (active) setTheme(branding);
    }).catch(() => undefined);
    silentRefresh()
      .then(() => getTheme())
      .then((signedInTheme) => {
        if (!active) return;
        setTheme(signedInTheme);
        setStatus("signed-in");
      })
      .catch(() => {
        if (!active) return;
        setStatus("signed-out");
      });
    return () => { active = false; };
  }, [slug]);

  useEffect(() => {
    if (status === "loading") return;
    if (status === "signed-out" && pathname !== "/login") {
      router.replace("/login");
    }
    if (status === "signed-in" && pathname === "/login") {
      router.replace("/dashboard");
    }
  }, [pathname, router, status]);

  const signIn = useCallback(async (username: string, password: string) => {
    setStatus("loading");
    const profile = await login(slug, username, password);
    const signedInTheme = await getTheme();
    setTheme(signedInTheme);
    setSessionExpired(false);
    setStatus("signed-in");
    router.replace("/dashboard");
    return { profile };
  }, [router, slug]);

  const signOut = useCallback(async () => {
    await logout();
    setStatus("signed-out");
    setSessionExpired(false);
    router.replace("/login");
  }, [router]);

  return (
    <AuthContext.Provider value={{ status, sessionExpired, signIn, signOut, clearSessionExpired: () => setSessionExpired(false) }}>
      <ThemeContext.Provider value={theme}>{children}</ThemeContext.Provider>
    </AuthContext.Provider>
  );
}
