"use client";

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import type { PublicTenantBranding } from "../lib/api/generated";
import {
  getPublicBranding,
  getProfile,
  getTheme,
  login,
  logout,
  silentRefresh,
} from "../lib/api/client";
import type { MeProfile } from "../lib/api/generated";
import { buildBrandColors } from "../lib/brand-color";
import { getTenantSlug } from "../lib/tenant";
import { sanitizeReturnTo } from "../lib/return-to";

type AuthStatus = "signed-out" | "loading" | "signed-in";
type AuthContextValue = {
  status: AuthStatus;
  sessionExpired: boolean;
  profile: MeProfile | null;
  signIn: (username: string, password: string, returnTo?: string | null) => Promise<void>;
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
  const [signedOutNotice, setSignedOutNotice] = useState(false);
  const [profile, setProfile] = useState<MeProfile | null>(null);
  const [theme, setTheme] = useState<PublicTenantBranding>({
    name: "Student Portal",
    logo_url: null,
    primary_color: "#2563EB",
    login_background_url: null,
  });

  useEffect(() => {
    const { brand, hover, onBrand } = buildBrandColors(theme.primary_color);
    const { style } = document.documentElement;
    style.setProperty("--brand", brand);
    style.setProperty("--brand-hover", hover);
    style.setProperty("--on-brand", onBrand);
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
      .then(async () => Promise.all([getTheme(), getProfile()]))
      .then(([signedInTheme, currentProfile]) => {
        if (!active) return;
        setTheme(signedInTheme);
        setProfile(currentProfile);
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
    if (process.env.NODE_ENV === "development" && pathname === "/design") return;
    if (status === "signed-out" && pathname !== "/login") {
      const returnTo = `${pathname}${window.location.search}`;
      router.replace(`/login?returnTo=${encodeURIComponent(returnTo)}`);
    }
    if (status === "signed-in" && pathname === "/login") {
      const returnTo = new URLSearchParams(window.location.search).get("returnTo");
      router.replace(sanitizeReturnTo(returnTo, window.location.origin));
    }
  }, [pathname, router, status]);

  const signIn = useCallback(async (username: string, password: string, returnTo?: string | null) => {
    setSignedOutNotice(false);
    setStatus("loading");
    await login(slug, username, password);
    const [signedInTheme, currentProfile] = await Promise.all([getTheme(), getProfile()]);
    setTheme(signedInTheme);
    setProfile(currentProfile);
    setSessionExpired(false);
    setStatus("signed-in");
    router.replace(sanitizeReturnTo(returnTo, window.location.origin));
  }, [router, slug]);

  const signOut = useCallback(async () => {
    await logout();
    setSignedOutNotice(true);
    setStatus("signed-out");
    setProfile(null);
    setSessionExpired(false);
    router.replace("/login");
  }, [router]);

  return (
    <AuthContext.Provider value={{ status, sessionExpired, profile, signIn, signOut, clearSessionExpired: () => setSessionExpired(false) }}>
      <ThemeContext.Provider value={theme}>
        {children}
        <div role="status" className={signedOutNotice ? "portal-toast" : "sr-only"}>
          {signedOutNotice && <>Signed out <button type="button" onClick={() => setSignedOutNotice(false)} aria-label="Dismiss sign-out message">×</button></>}
        </div>
      </ThemeContext.Provider>
    </AuthContext.Provider>
  );
}
